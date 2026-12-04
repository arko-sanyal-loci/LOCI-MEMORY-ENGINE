#!/usr/bin/env python3
"""Bounded, explicitly selected offline GPU inference; no cloud fallback."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import sys
import tempfile
import time

from cli_events import parse_completion, decode as decode_event

LANES = {"intel": "Intel(R) Graphics (BMG G31)", "nvidia": "NVIDIA GeForce RTX 5060 Ti"}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def select_device(output, lane):
    matches = re.findall(r"^[ \t]*(Vulkan\d+): " + re.escape(LANES[lane]) + r"(?:[ \t][^\n]*)?$", output, re.M)
    if len(matches) != 1:
        raise ValueError("Required physical GPU is missing or ambiguous; no fallback")
    return matches[0]


def configured_device_id(cfg, lane):
    ids = cfg.get("device_ids")
    if type(ids) is not dict:
        raise ValueError("Trusted local configuration requires explicit device_ids")
    value = ids.get(lane)
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]", value):
        raise ValueError("Missing or malformed pinned physical PCI device ID")
    return value


def read_prompt(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError("Prompt must be a regular file owned by the current user")
        data = stream.read(4097)
    if not data or len(data) > 4096:
        raise ValueError("Prompt must contain 1–4096 bytes")
    data.decode("utf-8", errors="strict")
    return data



def format_prompt(data, prompt_format):
    """Frame the pinned Qwen instruct model; reject role/control-token injection.

    Original user bytes retain the 1–4096 limit. Framing adds <=128 UTF-8
    bytes, matching route_local's conservative reserved overhead. This is
    explicit model configuration, not automatic template detection.
    """
    if prompt_format != "qwen2.5-coder-chatml":
        raise ValueError("Missing or unsupported pinned prompt_format")
    if type(data) is not bytes or not 1 <= len(data) <= 4096:
        raise ValueError("Prompt must contain 1–4096 bytes")
    data.decode("utf-8", errors="strict")
    if b"<|" in data or b"|>" in data:
        raise ValueError("User prompt contains reserved ChatML control delimiters")
    prefix = b"<|im_start|>system\nFollow requested format. No extra text.<|im_end|>\n<|im_start|>user\n"
    suffix = b"<|im_end|>\n<|im_start|>assistant\n"
    return prefix + data + suffix


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", required=True, choices=LANES)
    parser.add_argument("--scope", required=True, choices=("work", "personal"))
    parser.add_argument("--prompt-file", required=True, type=Path)
    parser.add_argument("--max-tokens", type=int, default=128)
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "references/runtime-artifacts.json")
    args = parser.parse_args()
    if not 1 <= args.max_tokens <= 512:
        raise ValueError("max-tokens must be 1–512")
    prompt = read_prompt(args.prompt_file)
    if args.config.is_symlink() or args.config.stat().st_uid != os.getuid():
        raise ValueError("Runtime configuration must be owned locally and not a symlink")
    cfg = json.loads(args.config.read_text())
    expected_device_id = configured_device_id(cfg, args.lane)
    prompt = format_prompt(prompt, cfg.get("prompt_format"))
    # Conservative UTF-8 byte ceiling (not an exact tokenizer count) leaves
    # room for the entire output within the fixed 2048-token context.
    if len(prompt) + args.max_tokens > 2048:
        raise ValueError("Framed prompt plus output exceeds conservative context budget")
    if socket.gethostname() != cfg["host"]:
        raise ValueError("Runtime is pinned to a different machine; revalidate before use")
    home = Path.home()
    for artifact in cfg["artifacts"]:
        path = home / artifact["relative_path"]
        if not path.resolve().is_relative_to(home.resolve()) or digest(path) != artifact["sha256"]:
            raise ValueError("Pinned model/runtime artifact verification failed")
    binary = home / cfg["binary"]
    model = home / cfg["model"]
    lockpath = home / cfg["lock_directory"] / ("." + args.lane + ".lock")
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
           "LD_LIBRARY_PATH": str(binary.parent),
           "VK_DRIVER_FILES": "/usr/share/vulkan/icd.d/" + ("intel_icd.json" if args.lane == "intel" else "nvidia_icd.json")}
    with lockpath.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("GPU lane is busy; retry explicitly, no fallback") from None
        listed = subprocess.run([str(binary), "--list-devices"], env=env, capture_output=True, text=True, timeout=10, check=True)
        device = select_device(listed.stdout + listed.stderr, args.lane)
        with tempfile.TemporaryDirectory(prefix="loci-local-infer-") as temporary:
            temp = Path(temporary)
            prompt_path = temp / "prompt.txt"
            prompt_path.write_bytes(prompt)
            prompt_path.chmod(0o600)
            command = [str(binary), "--offline", "--verbose", "--log-jsonl", "--no-context-shift", "-m", str(model), "-dev", device,
                       "-ngl", "99", "-c", "2048", "-n", str(args.max_tokens), "-t", "4",
                       "-f", str(prompt_path), "--no-display-prompt", "--no-conversation", "--temp", "0", "--seed", "42"]
            start = time.monotonic()
            with (temp / "output").open("w") as out, (temp / "runtime").open("w") as err:
                result = subprocess.run(command, env=env, stdout=out, stderr=err, timeout=120)
            if result.returncode:
                raise ValueError("Local backend failed; no output returned and no fallback")
            event_stream = (temp / "output").read_text()
            completed = parse_completion(event_stream, max_tokens=args.max_tokens,
                expected_device=device, expected_label=LANES[args.lane],
                expected_device_id=expected_device_id)
            # Backend-generated structured diagnostics only; never grep raw
            # prompt/model text for placement, counters or completion markers.
            events = [decode_event(line) for line in event_stream.splitlines()]
            timings = [event["msg"].strip() for event in events
                       if event.get("type") == "log" and event.get("level") == "info"
                       and event["msg"].startswith("common_perf_print:")
                       and "eval time =" in event["msg"]]
            receipt = {"lane": args.lane, "scope": args.scope, "backend": "local-llama.cpp-vulkan",
                       "placement_verified": True, "seconds": round(time.monotonic()-start, 3),
                       "sampled_tokens": completed.sampled_tokens, "completion_verified": True,
                       "physical_device_id": completed.device_id, "remaining_tokens": completed.remaining_tokens,
                       "timings": timings, "cloud_requests_by_this_runner": 0,
                       "chat_token_savings": "not measured"}
            print(json.dumps(receipt), file=sys.stderr)
            sys.stdout.write(completed.output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print("Local inference stopped: " + str(error), file=sys.stderr)
        sys.exit(1)
