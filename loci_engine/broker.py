"""
loci_engine/broker.py
---------------------
The LOCI Job Broker — embedded inside loci_engine, not a separate process.

WHY THIS EXISTS
---------------
When the broker runs as a separate Python file or process, the model and
the broker inevitably diverge: someone calls the model directly, the broker
loses track of the slot, VRAM budgets overflow, and coordination errors
compound. The fix is to make the broker an integral module of the memory
engine so there is only one object, one slot table, and one VRAM budget.

WHAT IT DOES
------------
1. Parallel Ollama slots — submits jobs to Ollama's /api/generate and
   manages a fixed pool of concurrent slots. Ollama's num_parallel must
   be set to match (see INSTALL below); the broker enforces the same limit
   on its side so the two never disagree.

2. Blueprint-driven speculative dispatch — given a dependency map, the
   broker finds steps with no pending dependencies and launches them on
   spare slots before the current step finishes. If the plan changes, it
   cancels the speculative work cleanly.

3. VRAM-budget awareness — the broker tracks approximate VRAM usage per
   slot (model weight share + KV cache estimate) and refuses to launch new
   slots that would exceed the budget. Defaults are conservative and
   configurable.

4. Eager LOCI memory staging — before a step starts generating, the broker
   calls recall on the memory engine to stage memories into the hot tier,
   so there is no stall when generation needs them. This is the pipelining
   loop we discussed: while step N generates, step N+1's memories are
   already warming.

5. Clean cancellation — speculative jobs can be cancelled before Ollama
   replies. After Ollama has started streaming, the broker discards the
   result rather than consuming it. The slot is released immediately.

6. Complexity-aware routing — before dispatch, the broker grades each job's
   contract with ComplexityGrader (grade 1-10). The grade drives:
     - which model tier to use (small/medium/large/max)
     - how many parallel slots to allow for that job class
     - the KV cache budget per slot (1-8 GB depending on tier)
   The ±1 clustering observation (chunks of the same step_type land at
   nearly the same grade) lets the broker predict the grade for known
   step_types without calling the LLM grader every time.

INSTALL
-------
Ollama must have num_parallel > 1. Set it before starting Ollama:

    OLLAMA_NUM_PARALLEL=4 ollama serve

Or add to /etc/systemd/system/ollama.service:
    Environment="OLLAMA_NUM_PARALLEL=4"

Then restart:
    systemctl daemon-reload && systemctl restart ollama

Recommended for 48 GB VRAM + a 14B model at Q4 (~9 GB):
    OLLAMA_NUM_PARALLEL=4   # 4 × (9 GB model + ~2 GB KV) ≈ 44 GB

USAGE
-----
    from loci_engine.broker import Broker, Job, Blueprint

    broker = Broker(
        ollama_host   = "http://127.0.0.1:11434",
        model         = "qwen2.5-coder:14b",
        max_slots     = 4,
        vram_gb_total = 48.0,
        loci_engine   = loci,          # optional — enables memory staging
    )

    # Submit a job
    jid = broker.submit(Job(
        step_type = "auth",
        prompt    = "...",
        context   = broker.stage_memories("auth"),
    ))

    # Block for result
    result = broker.result(jid)

    # Speculative dispatch from a blueprint
    broker.speculative_dispatch(blueprint, current_step_id="schema")

    # Cancel a speculative job
    broker.cancel(jid)

    # Shutdown
    broker.shutdown()
"""

from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Optional

try:
    import requests  # type: ignore
except ImportError as e:
    raise ImportError(
        "requests is required for the LOCI broker. "
        "pip install requests --break-system-packages"
    ) from e

from complexity import ComplexityGrader


# ── Enums and constants ───────────────────────────────────────────────────────

class JobStatus(Enum):
    PENDING     = auto()   # queued, not yet dispatched to Ollama
    RUNNING     = auto()   # Ollama call in flight
    DONE        = auto()   # completed, result available
    CANCELLED   = auto()   # cancelled before or during Ollama call
    FAILED      = auto()   # Ollama returned an error


# Conservative VRAM estimates. Override via Broker constructor.
# A 14B model at Q4 uses ~9 GB; KV cache at 32k context ≈ 2 GB.
# Adjust for your model and context length.
DEFAULT_MODEL_VRAM_GB: float = 9.0     # weight share per model (not per slot)
DEFAULT_KV_CACHE_GB: float  = 2.0     # KV cache per active slot
DEFAULT_STAGING_GB: float   = 0.5     # LOCI hot-tier staging buffer per slot

# Model tier → Ollama model name overrides.
# If a job grades into "medium" or above, the broker switches the model.
# Set to None (or leave the entry out) to keep the default model for that tier.
TIER_MODEL_MAP: dict[str, Optional[str]] = {
    "small"  : None,       # use the Broker's default model
    "medium" : None,       # e.g. "qwen2.5-coder:32b"
    "large"  : None,       # e.g. "qwen2.5-coder:72b"
    "max"    : None,       # e.g. a hosted API endpoint (future)
}


# ── Data classes ──────────────────────────────────────────────────────────────

@dataclass
class Job:
    """
    A unit of work for the broker.

    Attributes
    ----------
    step_type   : CARD category label, e.g. "auth", "schema", "api_route"
    prompt      : the full prompt to send to Ollama
    context     : injected LOCI memory block (from stage_memories); prepended
                  to the prompt before dispatch
    goal_id     : optional parent goal id for GCSD heat retention
    speculative : True if this job was launched speculatively by the blueprint
    contract    : human-readable description of what the step must produce;
                  used by ComplexityGrader to grade the job before dispatch
    timeout     : seconds to wait for Ollama to respond (default 120)
    callback    : optional callable(job_id, result_text) called on completion
    """
    step_type   : str
    prompt      : str
    context     : str   = ""
    goal_id     : Optional[str] = None
    speculative : bool  = False
    contract    : str   = ""   # used for complexity grading
    timeout     : int   = 120
    callback    : Optional[Callable[[str, str], None]] = None

    # Set by broker on submission
    id          : str   = field(default_factory=lambda: str(uuid.uuid4()))

    # Set by broker after grading
    complexity_grade : Optional[int]  = field(default=None, repr=False)
    model_tier       : Optional[str]  = field(default=None, repr=False)


@dataclass
class Blueprint:
    """
    Dependency map for speculative dispatch.

    steps : dict[step_id, StepSpec]
    """

    @dataclass
    class StepSpec:
        step_type  : str
        contract   : str             # what the step must produce
        depends_on : list[str]       # step_ids that must complete first

    steps: dict[str, "Blueprint.StepSpec"] = field(default_factory=dict)

    def ready_steps(self, completed: set[str]) -> list[str]:
        """
        Return step_ids whose dependencies are all in `completed`.
        """
        return [
            sid for sid, spec in self.steps.items()
            if sid not in completed
            and all(dep in completed for dep in spec.depends_on)
        ]


# ── Internal slot record ──────────────────────────────────────────────────────

@dataclass
class _Slot:
    job_id     : str
    status     : JobStatus
    future     : Optional[Future]
    cancel_evt : threading.Event  = field(default_factory=threading.Event)
    result     : Optional[str]    = None
    error      : Optional[str]    = None
    started_at : float            = field(default_factory=time.time)
    ended_at   : Optional[float]  = None
    grade      : Optional[int]    = None   # complexity grade (1-10)
    model_tier : Optional[str]    = None   # small / medium / large / max
    kv_budget  : float            = DEFAULT_KV_CACHE_GB


# ── Broker ────────────────────────────────────────────────────────────────────

class Broker:
    """
    Embedded LOCI job broker.

    Parameters
    ----------
    ollama_host    : Ollama server URL
    model          : model name as known to Ollama (e.g. "qwen2.5-coder:14b")
    max_slots      : maximum parallel Ollama slots (match OLLAMA_NUM_PARALLEL)
    vram_gb_total  : total VRAM in GB on the target device
    model_vram_gb  : VRAM occupied by model weights (shared, counted once)
    kv_cache_gb    : VRAM per active slot for KV cache (overridden per-job
                     by ComplexityGrader.kv_cache_gb(grade))
    staging_gb     : VRAM reserved per slot for LOCI hot-tier staging
    loci_engine    : optional LociCore / LociEngine instance for memory staging
    ollama_timeout : HTTP timeout for Ollama calls in seconds
    tier_models    : optional dict[tier, model_name] to override TIER_MODEL_MAP
    """

    def __init__(
        self,
        ollama_host   : str   = "http://127.0.0.1:11434",
        model         : str   = "llama3.2",
        max_slots     : int   = 4,
        vram_gb_total : float = 48.0,
        model_vram_gb : float = DEFAULT_MODEL_VRAM_GB,
        kv_cache_gb   : float = DEFAULT_KV_CACHE_GB,
        staging_gb    : float = DEFAULT_STAGING_GB,
        loci_engine   = None,
        ollama_timeout: int   = 120,
        tier_models   : Optional[dict[str, Optional[str]]] = None,
    ) -> None:
        self.host          = ollama_host.rstrip("/")
        self.model         = model
        self.max_slots     = max_slots
        self.vram_total    = vram_gb_total
        self.model_vram    = model_vram_gb
        self.kv_per_slot   = kv_cache_gb
        self.staging_per_slot = staging_gb
        self.loci          = loci_engine
        self.timeout       = ollama_timeout
        self.tier_models   = {**TIER_MODEL_MAP, **(tier_models or {})}

        self._lock         = threading.Lock()
        self._slots        : dict[str, _Slot] = {}   # job_id → _Slot
        self._executor     = ThreadPoolExecutor(max_workers=max_slots)
        self._completed    : set[str] = set()         # step_ids done (for blueprint)
        self._shutdown     = False

        # ComplexityGrader — shared, thread-safe (pure reads after init)
        self._grader       = ComplexityGrader()

        # Warm Ollama (keep model loaded)
        self._ping()

    # ── Complexity routing ────────────────────────────────────────────────────

    def _grade_job(self, job: Job) -> tuple[int, str, float]:
        """
        Grade a job's complexity and return (grade, tier, kv_budget_gb).

        Uses predict_or_grade: fast-path when history for step_type exists
        (Arko's ±1 observation), otherwise grades the contract text.
        """
        if job.contract:
            grade = self._grader.predict_or_grade(job.contract, job.step_type)
        elif job.step_type and self._grader.predict(job.step_type) is not None:
            grade = int(round(self._grader.predict(job.step_type)))
        else:
            grade = 3   # conservative default: medium-low

        tier     = ComplexityGrader.model_tier(grade)
        kv_gb    = ComplexityGrader.kv_cache_gb(grade)
        return grade, tier, kv_gb

    def _model_for_tier(self, tier: str) -> str:
        """
        Return the Ollama model name for the given tier, falling back to
        the default model if no override is configured.
        """
        override = self.tier_models.get(tier)
        return override if override else self.model

    def _max_parallel_for_grade(self, grade: int) -> int:
        """
        How many concurrent slots should this grade class be allowed?
        Uses ComplexityGrader.max_parallel() clamped to self.max_slots.
        """
        return min(ComplexityGrader.max_parallel(grade), self.max_slots)

    # ── VRAM budget ───────────────────────────────────────────────────────────

    def _vram_used(self) -> float:
        """
        Approximate VRAM in use: model weights (once) + per-slot budgets.
        Each slot tracks its own kv_budget so higher-grade slots cost more.
        """
        with self._lock:
            slot_cost = sum(
                s.kv_budget + self.staging_per_slot
                for s in self._slots.values()
                if s.status == JobStatus.RUNNING
            )
        return self.model_vram + slot_cost

    def _has_spare_slot(self, next_kv_gb: float = DEFAULT_KV_CACHE_GB) -> bool:
        with self._lock:
            running = sum(
                1 for s in self._slots.values()
                if s.status in (JobStatus.RUNNING, JobStatus.PENDING)
            )
        if running >= self.max_slots:
            return False
        projected = self._vram_used() + next_kv_gb + self.staging_per_slot
        return projected <= self.vram_total

    # ── Memory staging ────────────────────────────────────────────────────────

    def stage_memories(self, step_type: str, top_k: int = 5) -> str:
        """
        Pull LOCI memories for step_type into the hot tier and return a
        formatted context block to prepend to the prompt.

        Returns an empty string if no loci_engine was provided.
        """
        if self.loci is None:
            return ""
        try:
            # Try unified_core recall first (canonical repo), fall back to basic recall
            if hasattr(self.loci, "recall"):
                results = self.loci.recall(step_type)
                if isinstance(results, list):
                    lines = [f"  - {r}" if isinstance(r, str) else f"  - {r}" for r in results[:top_k]]
                elif isinstance(results, str):
                    lines = [f"  - {results}"]
                else:
                    lines = []
            else:
                lines = []

            if not lines:
                return ""
            header = f"[LOCI memories for step '{step_type}']\n"
            return header + "\n".join(lines) + "\n\n"
        except Exception:
            return ""

    # ── Core: submit ──────────────────────────────────────────────────────────

    def submit(self, job: Job) -> str:
        """
        Submit a job. Returns the job_id.

        Before dispatch the broker:
          1. Grades the job's complexity (or predicts from step_type history).
          2. Selects the model tier and KV cache budget for that grade.
          3. Waits for a VRAM-aware free slot sized for this grade.
          4. Stages LOCI memories if not already provided.

        Does NOT block until the job is done — use result(job_id) for that.
        """
        if self._shutdown:
            raise RuntimeError("Broker is shut down.")

        # ── 1. Grade complexity and pick model tier ───────────────────────────
        grade, tier, kv_gb = self._grade_job(job)
        job.complexity_grade = grade
        job.model_tier       = tier
        model_name           = self._model_for_tier(tier)

        # ── 2. Stage memories if not already provided ─────────────────────────
        if not job.context and self.loci:
            job.context = self.stage_memories(job.step_type)

        # ── 3. Build full prompt ──────────────────────────────────────────────
        full_prompt = (job.context + job.prompt).strip()

        # ── 4. Wait for a free slot sized for this grade ──────────────────────
        backoff = 0.05
        while not self._has_spare_slot(next_kv_gb=kv_gb):
            if self._shutdown:
                raise RuntimeError("Broker shut down while waiting for slot.")
            time.sleep(backoff)
            backoff = min(backoff * 1.5, 2.0)

        cancel_evt = threading.Event()
        slot = _Slot(
            job_id     = job.id,
            status     = JobStatus.PENDING,
            future     = None,
            cancel_evt = cancel_evt,
            grade      = grade,
            model_tier = tier,
            kv_budget  = kv_gb,
        )
        with self._lock:
            self._slots[job.id] = slot

        # ── 5. Dispatch to thread pool ────────────────────────────────────────
        future = self._executor.submit(
            self._run_job,
            job.id,
            full_prompt,
            model_name,
            cancel_evt,
            job.timeout,
            job.callback,
        )
        with self._lock:
            self._slots[job.id].future = future
            self._slots[job.id].status = JobStatus.RUNNING

        return job.id

    # ── Core: result ──────────────────────────────────────────────────────────

    def result(self, job_id: str, timeout: Optional[float] = None) -> Optional[str]:
        """
        Block until job_id is done and return its result text.
        Returns None if the job was cancelled or failed.
        Raises KeyError if job_id is unknown.
        Raises TimeoutError if timeout is set and exceeded.
        """
        deadline = time.time() + timeout if timeout else None
        while True:
            with self._lock:
                slot = self._slots.get(job_id)
            if slot is None:
                raise KeyError(f"Unknown job_id: {job_id}")
            if slot.status in (JobStatus.DONE, JobStatus.CANCELLED, JobStatus.FAILED):
                return slot.result
            if deadline and time.time() > deadline:
                raise TimeoutError(f"result() timed out for job {job_id}")
            time.sleep(0.05)

    # ── Core: cancel ──────────────────────────────────────────────────────────

    def cancel(self, job_id: str) -> bool:
        """
        Cancel a job. If it hasn't started yet, it's removed from the queue.
        If it's already running, the cancel event is set and the result
        is discarded when Ollama replies. Returns True if cancellation was
        registered, False if the job was already done.
        """
        with self._lock:
            slot = self._slots.get(job_id)
        if slot is None:
            return False
        if slot.status in (JobStatus.DONE, JobStatus.CANCELLED, JobStatus.FAILED):
            return False
        slot.cancel_evt.set()
        with self._lock:
            slot.status = JobStatus.CANCELLED
            slot.ended_at = time.time()
        return True

    # ── Speculative dispatch ──────────────────────────────────────────────────

    def speculative_dispatch(
        self,
        blueprint  : Blueprint,
        current_step_id: str,
        prompt_fn  : Callable[[str, str], str],
    ) -> list[str]:
        """
        Look at the blueprint, find steps that are ready to run (all deps done),
        and dispatch them speculatively on spare VRAM slots.

        Complexity-aware: each candidate step is graded before launch; if the
        grade's KV budget would exceed remaining VRAM, that step is skipped
        rather than queued (the slot would stall waiting for memory that never
        arrives).

        Parameters
        ----------
        blueprint       : Blueprint dependency map
        current_step_id : the step currently running (marked as in-progress)
        prompt_fn       : callable(step_id, contract) → prompt string.
                          Called by the broker to build the prompt for each
                          speculative step. The caller supplies this so the
                          broker stays model-agnostic.

        Returns
        -------
        List of job_ids for the speculative jobs dispatched.
        """
        ready = blueprint.ready_steps(self._completed)
        # Don't re-dispatch the current step or already-running steps
        with self._lock:
            running_step_types = {
                s.job_id for s in self._slots.values()
                if s.status in (JobStatus.RUNNING, JobStatus.PENDING)
            }
        dispatched = []
        for step_id in ready:
            if step_id == current_step_id:
                continue
            if step_id in running_step_types:
                continue
            spec = blueprint.steps[step_id]

            # Grade before checking VRAM — avoids launching a 8-GB-KV job
            # on a tier that only has 1 GB free.
            grade, tier, kv_gb = self._grade_job(Job(
                step_type = spec.step_type,
                prompt    = "",
                contract  = spec.contract,
            ))
            if not self._has_spare_slot(next_kv_gb=kv_gb):
                break   # no room — stop, don't overflow VRAM

            prompt = prompt_fn(step_id, spec.contract)
            jid = self.submit(Job(
                step_type   = spec.step_type,
                prompt      = prompt,
                contract    = spec.contract,
                speculative = True,
            ))
            dispatched.append(jid)
        return dispatched

    def mark_complete(self, step_id: str) -> None:
        """
        Mark a blueprint step as completed so the broker can dispatch
        its dependents speculatively.
        """
        self._completed.add(step_id)

    # ── Status ────────────────────────────────────────────────────────────────

    def stats(self) -> dict:
        with self._lock:
            slots = list(self._slots.values())
        grade_dist = self._grader.distribution()
        return {
            "total_submitted"  : len(slots),
            "running"          : sum(1 for s in slots if s.status == JobStatus.RUNNING),
            "pending"          : sum(1 for s in slots if s.status == JobStatus.PENDING),
            "done"             : sum(1 for s in slots if s.status == JobStatus.DONE),
            "cancelled"        : sum(1 for s in slots if s.status == JobStatus.CANCELLED),
            "failed"           : sum(1 for s in slots if s.status == JobStatus.FAILED),
            "vram_used_gb"     : round(self._vram_used(), 2),
            "vram_free_gb"     : round(self.vram_total - self._vram_used(), 2),
            "max_slots"        : self.max_slots,
            "completed_steps"  : len(self._completed),
            "complexity_gradient": self._grader.gradient(),
            "grade_distribution" : grade_dist,
        }

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def shutdown(self, wait: bool = True) -> None:
        """
        Cancel all pending/speculative jobs and shut down the thread pool.
        """
        self._shutdown = True
        with self._lock:
            pending = [
                jid for jid, s in self._slots.items()
                if s.status in (JobStatus.PENDING, JobStatus.RUNNING)
                and s.speculative  # cancel speculative only; leave real jobs
            ]
        for jid in pending:
            self.cancel(jid)
        self._executor.shutdown(wait=wait)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _ping(self) -> None:
        """
        Keep model loaded in Ollama by sending a zero-token request.
        Fail silently — Ollama may not be running yet.
        """
        try:
            requests.post(
                f"{self.host}/api/generate",
                json={"model": self.model, "prompt": "", "stream": False, "keep_alive": "10m"},
                timeout=5,
            )
        except Exception:
            pass

    def _run_job(
        self,
        job_id    : str,
        prompt    : str,
        model_name: str,
        cancel_evt: threading.Event,
        timeout   : int,
        callback  : Optional[Callable[[str, str], None]],
    ) -> None:
        """
        Worker function — runs in thread pool.
        Calls Ollama with the complexity-routed model, watches cancel_evt,
        writes result back to slot.
        """
        with self._lock:
            if job_id not in self._slots:
                return
            slot = self._slots[job_id]

        try:
            resp = requests.post(
                f"{self.host}/api/generate",
                json={
                    "model"      : model_name,   # complexity-routed
                    "prompt"     : prompt,
                    "stream"     : False,
                    "keep_alive" : "10m",
                },
                timeout=timeout,
            )
            resp.raise_for_status()

            # Check cancel BEFORE writing result
            if cancel_evt.is_set():
                with self._lock:
                    slot.status   = JobStatus.CANCELLED
                    slot.ended_at = time.time()
                return

            text = resp.json().get("response", "")
            with self._lock:
                slot.result   = text
                slot.status   = JobStatus.DONE
                slot.ended_at = time.time()

            if callback:
                try:
                    callback(job_id, text)
                except Exception:
                    pass   # callbacks never crash the broker

        except requests.exceptions.RequestException as exc:
            with self._lock:
                slot.status   = JobStatus.FAILED
                slot.error    = str(exc)
                slot.ended_at = time.time()
