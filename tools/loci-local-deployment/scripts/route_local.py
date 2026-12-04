#!/usr/bin/env python3
"""Bounded CLI orchestration, not an Ollama dispatcher or quality evaluator.

Caller supplies locally validated profiles/hardware snapshots; none ship as
production defaults. Identity is a GGUF SHA256 here (not an Ollama manifest).
run_local.py rechecks pinned artifacts, host, GPU identity and placement and
locks the lane. Hardware snapshots are admission hints, not runtime evidence.
Only coding/summary/classification with thinking off are supported. The helper
uses 2048 context and <=512 output tokens. Conservative UTF-8 byte accounting
plus 128 overhead is required; this is not exact tokenizer accounting. Output
is untrusted text and never executed. A process-group timeout bounds helper and
backend; no retries or fallback. Does not prove answer completeness/quality.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from route_policy import Request, Profile, Hardware, plan
from run_local import read_prompt


def load_json(path):
    path = Path(path)
    if path.is_symlink() or path.stat().st_uid != os.getuid() or not path.is_file():
        raise ValueError('configuration must be a locally owned regular non-symlink file')
    if path.stat().st_size > 131072:
        raise ValueError('configuration too large')
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate configuration key')
            out[key] = value
        return out
    value = json.loads(path.read_text(), object_pairs_hook=pairs)
    if type(value) is not dict:
        raise ValueError('configuration must be an object')
    return value


def relative_path(value):
    if type(value) is not str or not value or Path(value).is_absolute() or '..' in Path(value).parts:
        raise ValueError('artifact path must be home-relative without traversal')
    return value


def prepare(request, routing, runtime, prompt):
    if not isinstance(request, Request) or request.privacy not in {'work', 'personal'}:
        raise ValueError('explicit work or personal scope required')
    if request.task not in {'coding', 'summary', 'classification'} or request.thinking:
        raise ValueError('CLI task or thinking mode unsupported')
    if request.output_tokens > 512 or request.timeout_ms > 120000:
        raise ValueError('CLI budget exceeded')
    if type(prompt) is not bytes or not 1 <= len(prompt) <= 4096:
        raise ValueError('invalid prompt bytes')
    prompt.decode('utf-8', errors='strict')
    if request.input_tokens < len(prompt) + 128:
        raise ValueError('input budget must cover UTF-8 bytes plus 128 overhead')
    if type(routing) is not dict or set(routing) != {'profiles', 'hardware', 'cli_model'}:
        raise ValueError('invalid routing configuration shape')
    if type(routing['profiles']) is not list or type(routing['hardware']) is not list:
        raise ValueError('profile and hardware lists required')
    profiles = []
    for raw in routing['profiles']:
        if type(raw) is not dict:
            raise ValueError('invalid profile')
        fields = dict(raw)
        for key in ('tasks', 'complexities', 'privacy'):
            if type(fields.get(key)) is not list:
                raise ValueError('profile capability arrays required')
            fields[key] = frozenset(fields[key])
        profiles.append(Profile(**fields))
    hardware = [Hardware(**row) for row in routing['hardware']]
    selected = plan(request, profiles, hardware)
    if selected.lane not in {'intel', 'nvidia'} or selected.context_tokens != 2048:
        raise ValueError('profile incompatible with pinned CLI context/device')
    binding = routing['cli_model']
    if type(binding) is not dict or set(binding) != {'model', 'sha256', 'relative_path'}:
        raise ValueError('explicit CLI model binding required')
    if binding['model'] != selected.model or binding['sha256'] != selected.digest:
        raise ValueError('CLI binding differs from selected model identity')
    if type(runtime) is not dict or type(runtime.get('artifacts')) is not list:
        raise ValueError('invalid runtime configuration')
    for key in ('model', 'binary', 'lock_directory'):
        relative_path(runtime.get(key))
    if relative_path(binding['relative_path']) != runtime['model']:
        raise ValueError('runtime GGUF path differs from binding')
    paths = []
    for row in runtime['artifacts']:
        if type(row) is not dict:
            raise ValueError('invalid runtime artifact')
        paths.append(relative_path(row.get('relative_path')))
    if len(paths) != len(set(paths)):
        raise ValueError('ambiguous runtime artifact paths')
    if runtime['binary'] not in paths or runtime['model'] not in paths:
        raise ValueError('runtime binary and GGUF must both be pinned')
    model = runtime['artifacts'][paths.index(runtime['model'])]
    if model.get('sha256') != selected.digest:
        raise ValueError('runtime artifact hash differs from selected model')
    return selected


def bounded_process(command, timeout_seconds):
    process = subprocess.Popen(command, shell=False, start_new_session=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except BaseException:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise
    if process.returncode:
        raise ValueError('local helper failed; output withheld, no retry')
    return stdout, stderr


def execute(request, routing_path, runtime_path, prompt_path):
    routing, runtime = load_json(routing_path), load_json(runtime_path)
    prompt = read_prompt(Path(prompt_path))
    selected = prepare(request, routing, runtime, prompt)
    # Private snapshots prevent configuration/prompt mutation between admission
    # and helper reads. Helper still verifies actual binary/GGUF content itself.
    with tempfile.TemporaryDirectory(prefix='loci-route-') as directory:
        temp = Path(directory)
        runtime_file, prompt_file = temp/'runtime.json', temp/'prompt.txt'
        runtime_file.write_text(json.dumps(runtime)); runtime_file.chmod(0o600)
        prompt_file.write_bytes(prompt); prompt_file.chmod(0o600)
        command = [sys.executable, str(Path(__file__).with_name('run_local.py')),
                   '--lane', selected.lane, '--scope', request.privacy,
                   '--prompt-file', str(prompt_file), '--max-tokens', str(selected.output_tokens),
                   '--config', str(runtime_file)]
        output, receipt_text = bounded_process(command, selected.timeout_ms / 1000)
    try:
        receipt = json.loads(receipt_text)
    except (ValueError, TypeError):
        raise ValueError('malformed helper receipt') from None
    if (type(receipt) is not dict or receipt.get('lane') != selected.lane
        or receipt.get('scope') != request.privacy or receipt.get('placement_verified') is not True
        or receipt.get('completion_verified') is not True
        or receipt.get('backend') != 'local-llama.cpp-vulkan'
        or type(receipt.get('cloud_requests_by_this_runner')) is not int
        or receipt['cloud_requests_by_this_runner'] != 0):
        raise ValueError('helper evidence mismatch; output withheld')
    if type(output) is not str or not output.strip():
        raise ValueError('empty helper output')
    return output, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('routing-config', 'runtime-config', 'prompt-file'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--scope', required=True, choices=['work','personal'])
    parser.add_argument('--task', required=True, choices=['coding','summary','classification'])
    for name in ('complexity','input-tokens','output-tokens','timeout-ms'):
        parser.add_argument('--'+name, required=True, type=int)
    args = parser.parse_args()
    request = Request(args.task,args.complexity,args.input_tokens,args.output_tokens,args.timeout_ms,args.scope)
    output, receipt = execute(request,args.routing_config,args.runtime_config,args.prompt_file)
    print(json.dumps(receipt),file=sys.stderr)
    print(output,end='')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, OSError, subprocess.SubprocessError) as error:
        print('Local route stopped: '+str(error),file=sys.stderr)
        sys.exit(1)
