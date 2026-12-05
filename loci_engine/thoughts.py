"""
loci_engine/thoughts.py
-----------------------
Paper 03: A Separate, Fast-Decaying Memory Spectrum for a System's Own Thoughts,
          with Reflection-Gated Crystallization.

The key invariant this module enforces:

    A thought the model wrote can NEVER promote itself to ground truth.
    Only an externally-produced outcome (a test pass, a measured result)
    can call crystallize() and move a lesson into permanent fact memory.

Heat law (Paper 03):
    h(t) = h₀ · e^(−λ · Δt_hours)         — base exponential decay
    On each access:  h ← h + (1 − h) · K_REF   — reinforcement (bounded in (0,1))
    Half-life: ln(2) / λ ≈ 4 hours by default.

Tiers (aligned with existing loci_engine/heat.py convention):
    HOT   h ≥ 0.70   — lesson is fresh, circuit breaker active
    MILD  h ≥ 0.30   — lesson cooling, still surfaced
    COLD  h < 0.30   — lesson stale, suppressed from recall

Crystallization:
    When a test passes for a step_type that has HOT/MILD thoughts,
    call crystallize(thought_id, test_outcome, test_evidence).
    This marks the thought as crystallized=True and writes the lesson
    into the caller-supplied LociEngine store as a versioned fact.
    Crystallized thoughts are excluded from future decay and recall.
"""

from __future__ import annotations

import math
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional


# ── Heat constants ────────────────────────────────────────────────────────────

HALF_LIFE_HOURS: float = 4.0                      # Paper 03: ~4-hour half-life
LAMBDA: float = math.log(2) / HALF_LIFE_HOURS     # ≈ 0.173 per hour
K_REF: float = 0.10                               # reinforcement per access
H0: float = 0.90                                  # starting heat for a new thought

HOT_THRESHOLD: float = 0.70
MILD_THRESHOLD: float = 0.30


# ── Data classes ──────────────────────────────────────────────────────────────

@dataclass
class Thought:
    """
    A single reflection record — an agent's own reasoning trace about one step.

    Fields
    ------
    id              : unique uuid4 string
    step_type       : coarse label for the build step, e.g. "auth", "schema", "api_route"
    goal_id         : optional link to the parent goal in the LOCI goal store
    what_did        : answer to Q1 — what the model actually did (grounded in output)
    how_better      : answer to Q2 — how it could have been better
    lesson          : answer to Q3 — the one change to make next time (stored as a fact on crystallization)
    surprise        : float in [0,1] — how unexpected the test outcome was (Paper 02 signal)
                      0 = perfectly predicted, 1 = complete surprise
                      High surprise → higher initial heat → lesson more likely to surface
    heat            : current heat score in (0,1)
    lambda_         : per-hour decay rate (defaults to LAMBDA constant)
    refs            : number of times this thought has been accessed
    created_at      : unix timestamp of creation
    last_decayed_at : unix timestamp of the last decay computation
    crystallized    : True once an external outcome has confirmed this lesson
    crystallized_at : unix timestamp of crystallization
    crystallized_fact_id : id of the qsymprev fact written on crystallization
    test_outcome    : "pass" | "fail" | "partial" — the outcome that triggered crystallization
    test_evidence   : the raw test output snippet that confirmed it (kept short)
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    step_type: str = ""
    goal_id: Optional[str] = None

    # Three questions
    what_did: str = ""
    how_better: str = ""
    lesson: str = ""

    # Paper 02 surprise signal
    surprise: float = 0.5

    # Heat
    heat: float = H0
    lambda_: float = LAMBDA
    refs: int = 0
    created_at: float = field(default_factory=time.time)
    last_decayed_at: float = field(default_factory=time.time)

    # Crystallization
    crystallized: bool = False
    crystallized_at: Optional[float] = None
    crystallized_fact_id: Optional[str] = None
    test_outcome: Optional[str] = None
    test_evidence: Optional[str] = None

    # ── Heat helpers ──────────────────────────────────────────────────────────

    def tier(self) -> str:
        """HOT | MILD | COLD — based on current (not decayed) heat."""
        if self.heat >= HOT_THRESHOLD:
            return "HOT"
        if self.heat >= MILD_THRESHOLD:
            return "MILD"
        return "COLD"

    def decay(self, now: Optional[float] = None) -> "Thought":
        """
        Apply time-elapsed exponential decay in-place.
        Returns self for chaining.
        Does nothing if the thought is already crystallized.
        """
        if self.crystallized:
            return self
        now = now or time.time()
        delta_hours = (now - self.last_decayed_at) / 3600.0
        if delta_hours <= 0:
            return self
        self.heat = self.heat * math.exp(-self.lambda_ * delta_hours)
        # Keep heat strictly positive (open interval)
        self.heat = max(self.heat, 1e-9)
        self.last_decayed_at = now
        return self

    def reinforce(self) -> "Thought":
        """
        Bump heat on access — bounded reinforcement so heat never reaches 1.
        Returns self for chaining.
        """
        if self.crystallized:
            return self
        self.heat = self.heat + (1.0 - self.heat) * K_REF
        self.refs += 1
        return self


# ── In-memory thought store ───────────────────────────────────────────────────

class ThoughtSpectrum:
    """
    In-process store for a single agent's thought traces.

    Thread safety: not provided. Single-agent, single-thread use assumed.
    For multi-agent coordination, use the loci-coordination-bus.

    Usage
    -----
    ts = ThoughtSpectrum()
    t  = ts.store(step_type="auth", what_did="...", how_better="...",
                  lesson="...", surprise=0.7)
    lessons = ts.recall_lessons("auth")
    ts.crystallize(t.id, engine, test_outcome="pass", test_evidence="All 12 tests passed.")
    """

    def __init__(self) -> None:
        self._thoughts: dict[str, Thought] = {}

    # ── Write ─────────────────────────────────────────────────────────────────

    def store(
        self,
        step_type: str,
        what_did: str,
        how_better: str,
        lesson: str,
        surprise: float = 0.5,
        goal_id: Optional[str] = None,
    ) -> Thought:
        """
        Store a new reflection.

        Initial heat is scaled by surprise: a highly surprising outcome
        starts hotter so the lesson surfaces more aggressively next time.
        h₀ = H0 * (1 + surprise) / 2 — bounded in (H0/2, H0).
        """
        h0 = H0 * (1.0 + surprise) / 2.0
        h0 = min(h0, 1.0 - 1e-9)   # keep open below 1

        t = Thought(
            step_type=step_type,
            goal_id=goal_id,
            what_did=what_did,
            how_better=how_better,
            lesson=lesson,
            surprise=surprise,
            heat=h0,
        )
        self._thoughts[t.id] = t
        return t

    # ── Circuit breaker check ─────────────────────────────────────────────────

    def has_hot_lesson(self, step_type: str) -> bool:
        """
        Returns True if there is already a HOT thought for this step_type.
        Used by the build agent as a circuit breaker: if True, skip re-reflection.
        The lesson is fresh enough — running reflection again wastes tokens.
        """
        self._decay_all()
        return any(
            t.step_type == step_type and t.tier() == "HOT" and not t.crystallized
            for t in self._thoughts.values()
        )

    # ── Recall ────────────────────────────────────────────────────────────────

    def recall_lessons(self, step_type: str, top_k: int = 3) -> list[Thought]:
        """
        Return up to top_k HOT or MILD (non-crystallized) thoughts for step_type,
        sorted by heat descending. Reinforces each returned thought.
        """
        self._decay_all()
        candidates = [
            t for t in self._thoughts.values()
            if t.step_type == step_type
            and not t.crystallized
            and t.tier() in ("HOT", "MILD")
        ]
        candidates.sort(key=lambda t: t.heat, reverse=True)
        for t in candidates[:top_k]:
            t.reinforce()
        return candidates[:top_k]

    def all_lessons(self, step_type: Optional[str] = None) -> list[Thought]:
        """
        Return all non-crystallized thoughts, optionally filtered by step_type.
        Does NOT reinforce (read-only view).
        """
        self._decay_all()
        out = [t for t in self._thoughts.values() if not t.crystallized]
        if step_type:
            out = [t for t in out if t.step_type == step_type]
        out.sort(key=lambda t: t.heat, reverse=True)
        return out

    # ── Crystallization ───────────────────────────────────────────────────────

    def crystallize(
        self,
        thought_id: str,
        engine,                  # LociEngine — passed in to avoid circular import
        test_outcome: str,       # "pass" | "fail" | "partial"
        test_evidence: str,      # the raw test output that confirms the lesson
        source_trust: float = 0.9,
    ) -> Optional[str]:
        """
        Promote a thought's lesson to permanent fact memory.

        INVARIANT: This is the ONLY path by which a model's own reasoning
        becomes ground truth. The caller MUST supply an external test_outcome
        and test_evidence — the model itself never calls this on its own output.

        Parameters
        ----------
        thought_id    : id of the Thought to crystallize
        engine        : LociEngine instance (from loci_engine/__init__.py)
        test_outcome  : "pass" | "fail" | "partial"
        test_evidence : short snippet of the actual test output (max ~500 chars)
        source_trust  : trust weight passed to engine.add_fact (default high — measured outcome)

        Returns
        -------
        The fact_id written to the engine's qsymprev store, or None if the thought
        was not found, already crystallized, or the test did not pass.
        """
        t = self._thoughts.get(thought_id)
        if t is None:
            return None
        if t.crystallized:
            return t.crystallized_fact_id
        if test_outcome not in ("pass", "partial"):
            # Only confirmed outcomes crystallize. A failing test does not make
            # the lesson permanent — it stays in the thought spectrum and decays.
            return None

        # Decay first so the stored heat is current
        t.decay()

        # Write to permanent fact store
        entity_name = f"lesson:{t.step_type}"
        engine.remember(entity_name, gist=f"[lesson] {t.lesson[:120]}")
        result = engine.add_fact(
            entity_name,
            attribute="lesson",
            value=t.lesson,
            unit=None,
            source=f"crystallized_from_thought:{t.id}",
        )
        fact_id = result.get("fact_id") if isinstance(result, dict) else None

        # Mark crystallized
        t.crystallized = True
        t.crystallized_at = time.time()
        t.crystallized_fact_id = fact_id
        t.test_outcome = test_outcome
        t.test_evidence = test_evidence[:500]   # keep it short

        return fact_id

    # ── Maintenance ───────────────────────────────────────────────────────────

    def _decay_all(self) -> None:
        """Apply time-elapsed decay to every live thought. Called before any read."""
        now = time.time()
        for t in self._thoughts.values():
            t.decay(now)

    def prune_cold(self) -> int:
        """
        Remove COLD, non-crystallized thoughts from the store.
        Returns the number pruned.
        Call this periodically (e.g. once per session) to keep the store lean.
        """
        self._decay_all()
        cold_ids = [
            tid for tid, t in self._thoughts.items()
            if not t.crystallized and t.tier() == "COLD"
        ]
        for tid in cold_ids:
            del self._thoughts[tid]
        return len(cold_ids)

    def stats(self) -> dict:
        """Quick summary for logging."""
        self._decay_all()
        live = [t for t in self._thoughts.values() if not t.crystallized]
        return {
            "total": len(self._thoughts),
            "live": len(live),
            "crystallized": len(self._thoughts) - len(live),
            "hot": sum(1 for t in live if t.tier() == "HOT"),
            "mild": sum(1 for t in live if t.tier() == "MILD"),
            "cold": sum(1 for t in live if t.tier() == "COLD"),
        }
