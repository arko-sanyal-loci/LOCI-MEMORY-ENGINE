"""Pure, fail-closed checks for Ollama generation evidence, not a dispatcher.

/api/ps reports residency but cannot prove physical GPU identity. The caller
must obtain fresh trusted process/device evidence independently, before and
following generation, and supply its explicit attestation. These checks do
not authenticate endpoints, measure elapsed time, stop generation, or prevent
TOCTOU races. Plan.digest here must be the full Ollama manifest digest: a GGUF
blob hash is a different identifier and cannot be compared to /api/ps.digest.
"""
from dataclasses import dataclass
import json
import math
import re
from route_policy import Plan


class DispatchRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise DispatchRejected(message)


def positive_int(value, label, allow_zero=False):
    require(type(value) is int and value >= (0 if allow_zero else 1), f'invalid {label}')
    return value


def validate_plan(plan):
    require(isinstance(plan, Plan), 'typed Plan required')
    require(type(plan.model) is str and re.fullmatch(r'[\w./-]+:[\w.-]+', plan.model)
            and 'cloud' not in plan.model.lower(), 'explicit local model required')
    require(type(plan.digest) is str and re.fullmatch(r'[0-9a-f]{64}', plan.digest), 'full manifest digest required')
    require(type(plan.lane) is str and bool(plan.lane), 'physical lane required')
    require(type(plan.thinking) is bool, 'invalid thinking flag')
    require(type(plan.privacy) is str and plan.privacy in {'work', 'personal', 'public'}, 'invalid privacy scope')
    positive_int(plan.timeout_ms, 'deadline')
    require(100 <= plan.timeout_ms <= 300000, 'unbounded deadline')
    positive_int(plan.context_tokens, 'context budget')
    positive_int(plan.output_tokens, 'output budget')
    require(plan.context_tokens <= 32768 and plan.output_tokens <= 4096, 'unbounded plan')
    require(type(plan.retries) is int and plan.retries == 0, 'retries prohibited')


@dataclass(frozen=True)
class DeviceAttestation:
    lane: str
    physical_device_id: str
    expected_device_id: str
    verified: bool
    age_ms: int


def validate_residency(plan, ps, attestation, *, max_attestation_age_ms=5000):
    """Require exact loaded manifest and full reported VRAM residency.

    Equality of size_vram and size is deliberately conservative. Unsupported
    reporting schemas fail instead of assuming a CPU/GPU split is acceptable.
    """
    validate_plan(plan)
    positive_int(max_attestation_age_ms, 'attestation age ceiling')
    require(max_attestation_age_ms <= 5000, 'attestation ceiling exceeds 5 seconds')
    require(isinstance(attestation, DeviceAttestation), 'trusted device attestation required')
    require(attestation.verified is True and attestation.lane == plan.lane, 'unverified or wrong device lane')
    require(type(attestation.physical_device_id) is str and bool(attestation.physical_device_id)
            and attestation.physical_device_id == attestation.expected_device_id, 'physical device mismatch')
    positive_int(attestation.age_ms, 'attestation age', allow_zero=True)
    require(attestation.age_ms <= max_attestation_age_ms, 'stale device attestation')
    require(type(ps) is dict and type(ps.get('models')) is list, 'malformed ps payload')
    require(all(type(row) is dict for row in ps['models']), 'malformed ps model row')
    rows = [row for row in ps['models'] if row.get('name') == plan.model or row.get('model') == plan.model]
    require(len(rows) == 1, 'missing or ambiguous loaded model')
    row = rows[0]
    require(row.get('name') == plan.model and row.get('model') == plan.model, 'loaded model name mismatch')
    digest = row.get('digest')
    require(type(digest) is str and digest in (plan.digest, 'sha256:' + plan.digest), 'loaded manifest mismatch')
    size = positive_int(row.get('size'), 'loaded size')
    vram = positive_int(row.get('size_vram'), 'VRAM size')
    require(size == vram, 'model is not fully resident in reported VRAM')
    context = positive_int(row.get('context_length'), 'loaded context')
    require(context == plan.context_tokens, 'loaded context differs from admitted budget')
    return True


def strict_json(text):
    def constant(value):
        raise DispatchRejected('nonfinite JSON number')
    def finite_float(value):
        parsed = float(value)
        require(math.isfinite(parsed), 'nonfinite JSON number')
        return parsed
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result, 'duplicate JSON object key')
            result[key] = value
        return result
    try:
        return json.loads(text, parse_constant=constant, parse_float=finite_float, object_pairs_hook=pairs)
    except (ValueError, TypeError, RecursionError) as exc:
        raise DispatchRejected('response is not strict JSON') from exc


def validate_response(plan, response, *, require_json=False):
    """Accept only completed nonstreaming generate/chat output; no tool calls.

    eval_count must include all generated tokens including thinking according
    to the serving backend. Runtime must separately enforce this total; this
    function can only reject a reported overrun after it has happened.
    """
    validate_plan(plan)
    require(type(require_json) is bool, 'invalid JSON requirement')
    require(type(response) is dict, 'malformed response')
    require('error' not in response, 'server error')
    require(response.get('model') == plan.model, 'response model mismatch')
    require(response.get('done') is True and response.get('done_reason') == 'stop', 'incomplete or truncated generation')
    require('truncated' not in response or response['truncated'] is False, 'truncated response')
    count = positive_int(response.get('eval_count'), 'generated token count')
    prompt_count = positive_int(response.get('prompt_eval_count'), 'prompt token count')
    require(count <= plan.output_tokens and prompt_count + count <= plan.context_tokens, 'response exceeds token budget')
    has_generate = 'response' in response
    has_chat = 'message' in response
    require(has_generate != has_chat, 'ambiguous response shape')
    if has_generate:
        content, thinking = response['response'], response.get('thinking', '')
        require('tool_calls' not in response, 'unsupported tool calls')
    else:
        message = response['message']
        require(type(message) is dict and message.get('role') == 'assistant', 'malformed assistant message')
        require('tool_calls' not in message, 'unsupported tool calls')
        content, thinking = message.get('content'), message.get('thinking', '')
        require('thinking' not in response, 'ambiguous thinking field')
    require(type(content) is str and bool(content.strip()), 'empty or malformed response content')
    require(type(thinking) is str and (plan.thinking or not thinking), 'unexpected thinking output')
    return strict_json(content) if require_json else content
