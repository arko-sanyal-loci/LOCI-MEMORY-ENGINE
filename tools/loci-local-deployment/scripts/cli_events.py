"""Fail-closed parser for pinned llama.cpp b12969 completion JSONL.

Sources (official tag, reviewed 2026-12-04):
https://github.com/ggml-org/llama.cpp/blob/b12969/common/log.cpp#L107
https://github.com/ggml-org/llama.cpp/blob/b12969/tools/completion/completion.cpp#L667
https://github.com/ggml-org/llama.cpp/blob/b12969/tools/completion/completion.cpp#L777
https://github.com/ggml-org/llama.cpp/blob/b12969/tools/completion/completion.cpp#L928
https://github.com/ggml-org/llama.cpp/blob/b12969/src/llama.cpp#L306
https://github.com/ggml-org/llama.cpp/blob/b12969/src/llama-model.cpp#L2127

Caller must verify binary/model hashes, exit status and own stdout pipe. Requires
--verbose --log-jsonl --no-conversation --no-display-prompt --no-context-shift,
no sessions, interactive mode, reverse prompts, or speculative sampling.
This parser authenticates no arbitrary supplied log; it distinguishes backend
JSON envelopes from escaped user/model text within a trusted process stream.
Unknown JSON schemas fail; ordinary diagnostic messages are ignored except
errors/context faults. Device identity must match fresh caller discovery.
EOG proves backend termination, not semantic completeness or answer correctness.
No GPU/network/subprocess operations occur here. Live protocol validation still
required before enabling this with an installed binary.
"""
from dataclasses import dataclass
import json
import re


class EventRejected(ValueError):
    pass


def need(ok, why):
    if not ok:
        raise EventRejected(why)


def decode(line):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def reject_number(value):
        raise EventRejected('noninteger or nonfinite JSON number')
    try:
        obj = json.loads(line, object_pairs_hook=pairs, parse_constant=reject_number, parse_float=reject_number)
    except (ValueError, TypeError, RecursionError) as exc:
        raise EventRejected('invalid strict event JSON') from exc
    need(type(obj) is dict, 'unsupported event schema')
    if obj.get('type') == 'fit_memory_breakdown':
        need(set(obj) == {'type','data'} and type(obj['data']) is dict, 'invalid memory event')
        data = obj['data']
        need(set(data) == {'unit','rows'} and data['unit'] == 'MiB' and type(data['rows']) is list, 'invalid memory data')
        for row in data['rows']:
            need(type(row) is dict and row.get('kind') in ('device','host'), 'invalid memory row')
            fields = {'kind','name','self','model','context','compute'}
            if row['kind'] == 'device':
                fields |= {'description','total','free','unaccounted'}
            need(set(row) == fields, 'invalid memory fields')
            for key,value in row.items():
                need(type(value) is str if key in ('kind','name','description') else type(value) is int, 'invalid memory field type')
        return obj
    need(set(obj) == {'type', 'time', 'level', 'msg'}, 'unsupported event schema')
    need(obj['type'] == 'log' and obj['level'] in ('none','debug','info','warn','error','cont'), 'unsupported event type/level')
    need(type(obj['time']) is int and obj['time'] >= 0 and type(obj['msg']) is str, 'invalid event fields')
    return obj


@dataclass(frozen=True)
class Completion:
    output: str
    sampled_tokens: int  # includes terminal EOG, unlike eval-runs timing counter
    remaining_tokens: int
    device: str
    device_id: str
    layers: int
    completion_verified: bool = True
    placement_verified: bool = True


def parse_completion(stream, *, max_tokens, expected_device, expected_label, expected_device_id):
    need(type(max_tokens) is int and 1 <= max_tokens <= 512, 'invalid sample budget')
    need(type(stream) is str and 0 < len(stream.encode('utf-8')) <= 8*1024*1024, 'invalid event stream size')
    for item in (expected_device, expected_label, expected_device_id):
        need(type(item) is str and item and '\n' not in item, 'explicit device identity required')
    need(re.fullmatch(r'Vulkan\d+', expected_device) is not None and expected_device_id != 'unknown id', 'unverified device identity')
    device_pattern = re.compile(r'llama_prepare_model_devices: using device (\S+) \((.*)\) \(([^\n]+)\) - (\d+) MiB free\n')
    layer_pattern = re.compile(r'load_tensors: offloaded (\d+)/(\d+) layers to GPU\n')
    remaining = max_tokens
    sample_count = 0
    sample_output = False
    output = []
    eog = False
    marker = False
    terminal_newlines = False
    devices = []
    layers = []
    for line in stream.splitlines():
        need(bool(line.strip()), 'blank/non-JSON event line')
        event = decode(line)
        if event['type'] == 'fit_memory_breakdown':
            continue
        level, msg = event['level'], event['msg']
        need(level != 'error', 'backend error event')
        if level in ('warn','debug'):
            # Only inspect complete backend messages, never substrings inside
            # the prompt/tokens diagnostics which contain untrusted strings.
            if (re.fullmatch(r'\n*main: context full[^\n]*\n', msg)
                or msg.startswith('context full, swapping: ')
                or msg.startswith('<<input too long: skipped ')):
                raise EventRejected('context exhausted, shifted or truncated')
        if level == 'info':
            # Observed b12969 core diagnostic callbacks retain a literal \n
            # suffix; only normalize that suffix for these exact info patterns.
            diagnostic = msg[:-2] + '\n' if msg.endswith('\\n') else msg
            match = device_pattern.fullmatch(diagnostic)
            if match:
                need(not sample_count, 'late placement event')
                devices.append(match.groups()[:3])
            match = layer_pattern.fullmatch(diagnostic)
            if match:
                need(not sample_count, 'late offload event')
                layers.append(tuple(map(int,match.groups())))
        if level == 'debug':
            match = re.fullmatch(r'n_remain: (-?\d+)\n', msg)
            if match:
                need(not eog and remaining > 0, 'sampling after EOG/budget')
                next_remaining = int(match[1])
                need(next_remaining == remaining-1, 'nonsequential sampling counter')
                remaining = next_remaining
                sample_count += 1
                sample_output = False
            elif msg == 'found an EOG token\n':
                need(sample_count > 0 and not eog, 'unexpected/duplicate EOG')
                eog = True
        if level == 'none':
            if not eog:
                need(not (sample_output and remaining == 0), 'sample cap reached without EOG')
                need(sample_count > 0 and not sample_output, 'unattributed/duplicate output event')
                output.append(msg)
                sample_output = True
            elif not marker:
                need(msg == ' [end of text]\n', 'missing backend EOG marker event')
                marker = True
            else:
                need(not terminal_newlines and msg == '\n\n', 'unexpected output after EOG')
                terminal_newlines = True
    need(eog and marker and terminal_newlines, 'no complete EOG termination sequence (possibly capped)')
    need(bool(devices) and all(d == (expected_device,expected_label,expected_device_id) for d in devices), 'missing/ambiguous/wrong physical device')
    need(bool(layers) and all(a > 0 and a == b == layers[0][0] for a,b in layers), 'full GPU offload not established')
    text = ''.join(output)
    need(bool(text.strip()), 'empty model response')
    return Completion(text,sample_count,remaining,expected_device,expected_device_id,layers[0][0])
