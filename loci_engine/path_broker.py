"""Review-only local model scheduler; no memory reads or cloud backend."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import threading
import time

LANES = ("nvidia", "intel")
RUNNER_SHA = "a5aaaf8d3c83b1ce0d70a51017d56e2b44f8af70ccfdfe8abf25d812875e4ea0"
CONFIG_SHA = "e1f2354ad5b89696e3a51325ea23031a1576451bdecf39b204b3cd284a8e5609"


class LaneUnavailable(RuntimeError):
    """The lane cannot safely take another job in this broker instance."""


class CompletionUncertain(RuntimeError):
    """No verified completion; do not retry or fall back automatically."""


@dataclass(frozen=True)
class Job:
    key: str
    prompt: str
    lane: str
    max_tokens: int = 96
    prerequisites: tuple = ()


@dataclass(frozen=True)
class Receipt:
    response: str
    backend: dict
    start_ns: int
    end_ns: int
    queue_ms: float


@dataclass(frozen=True)
class SpecEvidence:
    """Operator-reviewed paired results for an exact backend/target/draft/fixture."""
    target: str
    draft: str
    backend: str
    fixture: str
    samples: int
    output_parity: bool
    fit_verified: bool
    median_improvement_lower_bound: float
    p95_ratio: float


def eligible_speculation(evidence, *, target, draft, backend, fixture):
    """Policy only. This candidate never dispatches a speculative backend."""
    if not isinstance(evidence, SpecEvidence):
        return False
    expected = (target, draft, backend, fixture)
    if not all(isinstance(v, str) and v for v in expected):
        return False
    return (
        (evidence.target, evidence.draft, evidence.backend, evidence.fixture) == expected
        and type(evidence.samples) is int and evidence.samples >= 20
        and evidence.output_parity is True and evidence.fit_verified is True
        and all(type(v) in (int, float) and math.isfinite(v) for v in
                (evidence.median_improvement_lower_bound, evidence.p95_ratio))
        and .05 <= evidence.median_improvement_lower_bound < 1
        and 0 < evidence.p95_ratio <= 1
    )


class PathBroker:
    """One synchronous worker per physical lane, with a bounded admission queue."""

    def __init__(self, runner, *, max_pending=8):
        if type(max_pending) is not int or not 1 <= max_pending <= 32:
            raise ValueError("invalid queue size")
        self.runner = runner
        self._workers = {lane: ThreadPoolExecutor(max_workers=1) for lane in LANES}
        self._slots = threading.BoundedSemaphore(max_pending)
        self._lock = threading.Lock()
        self._quarantine = set()
        self._pending = set()
        self._accepted = set()
        self._seen = set()
        self._futures = {}
        self._closed = False

    def submit(self, job):
        if (not isinstance(job, Job) or job.lane not in LANES
            or not isinstance(job.key, str) or not 1 <= len(job.key) <= 96
            or not isinstance(job.prompt, str)
            or not 1 <= len(job.prompt.encode("utf-8")) <= 4096
            or type(job.max_tokens) is not int or not 1 <= job.max_tokens <= 128
            or type(job.prerequisites) is not tuple
            or not all(isinstance(key, str) for key in job.prerequisites)):
            raise ValueError("invalid bounded job")
        with self._lock:
            if (self._closed or job.lane in self._quarantine or job.key in self._seen
                or not set(job.prerequisites) <= self._accepted or len(self._seen) >= 4096):
                raise LaneUnavailable("quarantined lane, duplicate job, or unaccepted dependency")
            if not self._slots.acquire(blocking=False):
                raise LaneUnavailable("queue full; no fallback")
            self._seen.add(job.key)
            self._pending.add(job.key)
            try:
                future = self._workers[job.lane].submit(self._execute, job, time.monotonic_ns())
                self._futures[job.key] = future
            except RuntimeError:
                self._pending.discard(job.key)
                self._quarantine.add(job.lane)
                self._slots.release()
                raise
        future.add_done_callback(lambda _result: self._release(job.key))
        return future

    def _release(self, key):
        with self._lock:
            self._pending.discard(key)
            self._slots.release()

    def _execute(self, job, submitted):
        with self._lock:
            if job.lane in self._quarantine:
                raise LaneUnavailable("earlier job completion unverified")
        start = time.monotonic_ns()
        try:
            output, info = self.runner(job)
            if (not isinstance(output, str) or not output.strip() or not isinstance(info, dict)
                or info.get("lane") != job.lane or info.get("placement_verified") is not True
                or info.get("backend") != "local-llama.cpp-vulkan"
                or type(info.get("cloud_requests_by_this_runner")) is not int
                or info["cloud_requests_by_this_runner"] != 0):
                raise CompletionUncertain("unexpected local runner receipt")
        except Exception as error:
            with self._lock:
                self._quarantine.add(job.lane)
            raise CompletionUncertain("local completion unverified; lane quarantined") from error
        return Receipt(output, info, start, time.monotonic_ns(), (start-submitted)/1e6)

    def verified(self, key, future, verify):
        """A dependency is satisfied only by operator-owned verification, never mere completion."""
        # Bind the attestation to the original future before waiting.
        with self._lock:
            if self._futures.get(key) is not future:
                raise ValueError("unrecognized job receipt")
        receipt = future.result()
        if verify(receipt) is not True:
            return False
        with self._lock:
            self._accepted.add(key)
        return True

    def close(self):
        with self._lock:
            self._closed = True
        for worker in self._workers.values():
            worker.shutdown(wait=True, cancel_futures=True)


class PinnedRunner:
    """Bridge only to the installed, hash-checked offline Vulkan lane helper."""
    def __init__(self, skill_root):
        self.root = Path(skill_root)

    def __call__(self, job):
        helper = self.root / "scripts/run_local.py"
        config = self.root / "references/runtime-artifacts.json"
        if any(path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected
               for path, expected in ((helper, RUNNER_SHA), (config, CONFIG_SHA))):
            raise ValueError("runner/config changed; requires review")
        with tempfile.TemporaryDirectory(prefix="path-broker-prompt-") as name:
            path = Path(name) / "prompt.txt"
            path.write_text(job.prompt,encoding="utf-8")
            path.chmod(0o600)
            result = subprocess.run(
                [sys.executable, "-IB", str(helper), "--config", str(config), "--scope", "work",
                 "--lane", job.lane, "--prompt-file", str(path), "--max-tokens", str(job.max_tokens)],
                check=True, capture_output=True, text=True,
                env={"HOME": str(Path.home()), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
        receipts = [line for line in result.stderr.splitlines() if line.startswith("{")]
        if len(receipts) != 1:
            raise CompletionUncertain("expected one device receipt")
        return result.stdout, json.loads(receipts[0])
