"""
loci_engine/tau_gate.py
=======================
Dynamic τ abstention gate (Guidance pillar).

Problem it solves
-----------------
A fixed z-score threshold (``Z_TAU``) for "is the fast-path answer good
enough, or should we escalate / abstain?" assumes every query produces the
same shape of activation distribution. It does not. A query against a
dense, on-topic session yields a sharp peak (the top hit means something);
an off-topic or adversarial query yields a flat field where every score is
noise. A fixed gate either over-abstains on the first or hallucinates on the
second.

Source
------
Design session recorded in Dropbox, ``Arc Guidance/Claude Artifacts/Part 2/
forge query.txt`` (2026-09-07). Three options were specified there; this
module implements all three and the combination that session chose:

  1. ``shape_tau``      distribution shape (flatness penalty, gap bonus).
                        Works on the first query, needs no history.
  2. ``confidence_tau`` per-entity confidence history (rolling accuracy of
                        the fast path against deep recall).
  3. ``QUERY_TYPE_TAU`` query-type base τ, here chosen from **temporal-graph
                        era labels** rather than keywords alone, per the
                        "temporal graph labeling mixed with query type
                        classifier" synthesis in the same session.

Combination (``dynamic_tau``): the query type sets the base, era coherence
and entity confidence multiply it, and the distribution shape adds its
correction. A query with **no temporal anchor** (no top hit belongs to a
known era) is treated as out-of-context and gets ``TAU_OOC = 3.5``
regardless of confidence, which is what makes adversarial queries abstain.

What is NOT from the source
---------------------------
The session's widget that gave the exact formal combination was not saved
(the transcript shows only "Rendering widget"). The multiplicative
composition below follows the prose ("they compose multiplicatively";
"HOT-era entity ... τ pushed down to ~0.87 (1.25 × 0.7 × coherence)") and
is reproduced by ``tests/test_tau_gate.py``. Treat the coefficients as a
starting point to tune against the MRR targets, not as measured values.

MRR targets (from the same session)
-----------------------------------
  SLP MRR / full-engine MRR  >= 0.90   (lossless escalation claim)
  absolute MRR               >= 0.50   (practical usefulness)
  adversarial MRR            >= 0.70   (abstention: expected=[] scores 1.0
                                        when the engine abstains)
Baseline then: SLP 0.18, full 0.26, adversarial 0.05.
``evaluate_mrr()`` scores a run against these.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, Mapping, Optional, Sequence

from loci_engine.heat import TIER_HOT_BOUNDARY, TIER_MILD_BOUNDARY

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_TAU: float = 1.75
TAU_OOC: float = 3.5          # no temporal anchor → abstain unless overwhelming
TAU_MIN: float = 0.5
TAU_MAX: float = 4.0
MIN_SCORES_FOR_SHAPE: int = 8  # fewer hits than this → always escalate

QUERY_TYPE_TAU: Dict[str, float] = {
    "lookup": 1.25,       # "what port does X use?" — precise, relax the gate
    "descriptive": 1.75,  # "what is X?"
    "ambiguous": 2.25,    # very short / vague
    "adversarial": 3.0,   # out-of-scope signals ("who is the CEO of ...")
}

# Era temperature → multiplier on τ. A HOT era is coherent, current context.
ERA_COHERENCE: Dict[str, float] = {"hot": 0.85, "mild": 1.0, "cold": 1.25}

MRR_TARGETS: Dict[str, float] = {
    "slp_over_full": 0.90,
    "absolute": 0.50,
    "adversarial": 0.70,
}


# ---------------------------------------------------------------------------
# Option 1 — distribution shape
# ---------------------------------------------------------------------------

def shape_tau(scores: Sequence[float], base_tau: float = BASE_TAU) -> float:
    """τ from the shape of the score distribution (option 1).

    ``scores`` are similarity scores, highest first (order is enforced).
    Flat distributions (low std) raise τ by up to 1.5; a clear winner
    (large gap between #1 and #2) lowers it by up to 0.25. With fewer than
    ``MIN_SCORES_FOR_SHAPE`` scores there is not enough evidence to judge
    shape, so the gate returns a τ no z-score can pass (always escalate).
    """
    if len(scores) < MIN_SCORES_FOR_SHAPE:
        return 999.0
    sims = sorted(scores, reverse=True)
    mean = sum(sims) / len(sims)
    std = math.sqrt(sum((x - mean) ** 2 for x in sims) / len(sims)) or 1e-6
    gap = sims[0] - sims[1]
    flatness_penalty = max(0.0, (0.05 - std) / 0.05) * 1.5
    gap_bonus = min(0.5, gap / 0.05) * 0.5
    return base_tau + flatness_penalty - gap_bonus


def top_z_score(scores: Sequence[float]) -> float:
    """z-score of the best hit within its own result set."""
    if len(scores) < 2:
        return 0.0
    sims = sorted(scores, reverse=True)
    mean = sum(sims) / len(sims)
    std = math.sqrt(sum((x - mean) ** 2 for x in sims) / len(sims))
    return (sims[0] - mean) / std if std > 0 else 0.0


# ---------------------------------------------------------------------------
# Option 2 — per-entity confidence history
# ---------------------------------------------------------------------------

@dataclass
class ConfidenceTracker:
    """Rolling accuracy of the fast path, per entity.

    Call ``record(entity, correct)`` after every escalation: ``correct`` is
    whether the fast-path (preview) answer for that entity also appeared in
    the deep-recall result. Confidence starts at ``prior`` (0.5) and moves
    as an exponential moving average with weight ``alpha``; ~20 queries
    stabilise it, matching the source's estimate.
    """

    prior: float = 0.5
    alpha: float = 0.1
    _conf: Dict[str, float] = field(default_factory=dict)

    def get(self, entity: str) -> float:
        return self._conf.get(entity, self.prior)

    def record(self, entity: str, correct: bool) -> float:
        cur = self.get(entity)
        new = (1 - self.alpha) * cur + self.alpha * (1.0 if correct else 0.0)
        self._conf[entity] = new
        return new


def confidence_multiplier(confidences: Sequence[float]) -> float:
    """Map mean top-k confidence to a τ multiplier in [~0.6, 2.0].

    conf=1.0 → 1.0× base would leave reliable entities at base τ, which is
    what the source's option 2 formula does (``base * (2 - conf)``). The
    synthesis step pushes reliable HOT-era entities *below* base, so the
    multiplier here is ``1.4 - 0.8·conf`` (conf 0.875 → 0.70, the "0.7"
    in the source's worked example; conf 0 → 1.4; conf 1 → 0.6).
    """
    if not confidences:
        return 1.0
    top = list(confidences)[:5]
    avg = sum(top) / len(top)
    return 1.4 - 0.8 * max(0.0, min(1.0, avg))


def confidence_tau(confidences: Sequence[float], base_tau: float = BASE_TAU) -> float:
    """Option 2 on its own, exactly as specified: ``base · (2 − mean_conf)``."""
    if not confidences:
        return base_tau
    top = list(confidences)[:5]
    return base_tau * (2.0 - sum(top) / len(top))


# ---------------------------------------------------------------------------
# Option 3 — query type, informed by temporal-graph era labels
# ---------------------------------------------------------------------------

_LOOKUP_PREFIXES = ("what port", "what is the", "where is", "which port", "what version")
_ADVERSARIAL_WORDS = ("who", "when", "why", "how many", "revenue", "ceo")


def classify_query_type(query: str) -> str:
    """Keyword query-type classifier (the source's option 3 heuristic)."""
    q = query.lower().strip()
    if any(q.startswith(p) for p in _LOOKUP_PREFIXES):
        return "lookup"
    if len(q.split()) <= 2:
        return "ambiguous"
    if any(w in q for w in _ADVERSARIAL_WORDS):
        return "adversarial"
    return "descriptive"


def era_temperature(heat: float) -> str:
    """hot / mild / cold label for an era's mean heat (heat.py boundaries)."""
    if heat >= TIER_HOT_BOUNDARY:
        return "hot"
    if heat >= TIER_MILD_BOUNDARY:
        return "mild"
    return "cold"


def era_vote(hit_eras: Sequence[Optional[str]]) -> tuple[Optional[str], float]:
    """Majority era among the top hits and the share that voted for it.

    ``hit_eras`` is the era label (e.g. a session id or "2026-Q3") of each
    top hit, ``None`` when a hit has no era. Returns ``(None, 0.0)`` when no
    hit has an era — the query has no temporal anchor.
    """
    labelled = [e for e in hit_eras if e]
    if not labelled:
        return None, 0.0
    counts: Dict[str, int] = {}
    for e in labelled:
        counts[e] = counts.get(e, 0) + 1
    era, n = max(counts.items(), key=lambda kv: (kv[1], kv[0]))
    return era, n / len(hit_eras)


# ---------------------------------------------------------------------------
# Combination
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GateDecision:
    tau: float
    z: float
    passed: bool              # True → trust the fast path; False → escalate/abstain
    query_type: str
    era: Optional[str]
    era_temperature: Optional[str]
    reason: str

    def as_dict(self) -> dict:
        return {
            "tau": round(self.tau, 4), "z": round(self.z, 4), "passed": self.passed,
            "query_type": self.query_type, "era": self.era,
            "era_temperature": self.era_temperature, "reason": self.reason,
        }


def dynamic_tau(
    query: str,
    scores: Sequence[float],
    *,
    hit_eras: Optional[Sequence[Optional[str]]] = None,
    era_heat: Optional[Mapping[str, float]] = None,
    confidences: Optional[Sequence[float]] = None,
) -> GateDecision:
    """Decide whether the top hit for ``query`` is trustworthy.

    Parameters
    ----------
    query       : the user's query text.
    scores      : similarity scores of the candidate hits (any order).
    hit_eras    : era label per hit, aligned with ``scores`` sorted
                  descending. ``None`` disables the temporal anchor check
                  (callers without era data get options 1+2+3 only).
    era_heat    : mean heat per era label (e.g. from ``StorageEngine``).
    confidences : fast-path confidence of each top hit's entity.
    """
    qtype = classify_query_type(query)
    z = top_z_score(scores)

    era = temp = None
    if hit_eras is not None:
        era, share = era_vote(hit_eras)
        if era is None:
            return GateDecision(TAU_OOC, z, z >= TAU_OOC, qtype, None, None,
                                "no temporal anchor (out of context)")
        temp = era_temperature((era_heat or {}).get(era, TIER_MILD_BOUNDARY))
        coherence = ERA_COHERENCE[temp] * (1.0 + 0.5 * (1.0 - share))
    else:
        coherence = 1.0

    base = QUERY_TYPE_TAU[qtype]
    conf_mult = confidence_multiplier(confidences or [])
    shape_adj = shape_tau(scores, base_tau=0.0) if len(scores) >= MIN_SCORES_FOR_SHAPE else None
    if shape_adj is None:
        return GateDecision(999.0, z, False, qtype, era, temp,
                            f"fewer than {MIN_SCORES_FOR_SHAPE} hits: escalate")

    tau = max(TAU_MIN, min(TAU_MAX, base * conf_mult * coherence + shape_adj))
    return GateDecision(tau, z, z >= tau, qtype, era, temp,
                        "z >= tau" if z >= tau else "z < tau")


# ---------------------------------------------------------------------------
# MRR evaluation against the targets
# ---------------------------------------------------------------------------

def reciprocal_rank(ranked_ids: Sequence[str], expected: Iterable[str]) -> float:
    """1/rank of the first expected id. Empty ``expected`` is an adversarial
    query: abstaining (empty ``ranked_ids``) scores 1.0, answering scores 0."""
    expected = set(expected)
    if not expected:
        return 1.0 if not ranked_ids else 0.0
    for i, rid in enumerate(ranked_ids, start=1):
        if rid in expected:
            return 1.0 / i
    return 0.0


def evaluate_mrr(
    fast_path: Sequence[tuple[Sequence[str], Sequence[str]]],
    full_engine: Sequence[tuple[Sequence[str], Sequence[str]]],
) -> dict:
    """Score two runs over the same benchmark against ``MRR_TARGETS``.

    Each run is a list of ``(ranked_ids, expected_ids)`` per query; queries
    with empty ``expected_ids`` form the adversarial subset.
    """
    def mrr(rows, adversarial: bool) -> float:
        sel = [reciprocal_rank(r, e) for r, e in rows if (not e) == adversarial]
        return sum(sel) / len(sel) if sel else float("nan")

    slp, full = mrr(fast_path, False), mrr(full_engine, False)
    adv = mrr(fast_path, True)
    ratio = slp / full if full and not math.isnan(full) else float("nan")
    return {
        "slp_mrr": slp, "full_mrr": full, "slp_over_full": ratio, "adversarial_mrr": adv,
        "meets": {
            "slp_over_full": ratio >= MRR_TARGETS["slp_over_full"],
            "absolute": slp >= MRR_TARGETS["absolute"],
            "adversarial": adv >= MRR_TARGETS["adversarial"],
        },
    }


# ---------------------------------------------------------------------------
# Opt-in, task-bound verified-outcome trajectory (not source agreement)
# ---------------------------------------------------------------------------


def _outcome_number(value: float, name: str, *, positive: bool = False) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number")
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(number) or (positive and number <= 0):
        raise ValueError(f"{name} must be {'positive and ' if positive else ''}finite")
    return number


def _outcome_label(value: str, name: str) -> None:
    if (type(value) is not str or not value.strip() or len(value) > 512
            or any(ord(c) < 32 for c in value)):
        raise ValueError(f"{name} must be an explicit bounded reference")


@dataclass(frozen=True)
class OutcomeBinding:
    """Exact caller-owned group; labels confer no identity or permission.

    ``self_agent`` evaluates an agent's task outputs; ``user_claim`` evaluates
    one user's task-specific claim. Neither describes a whole person's worth.
    A revision starts a separate group; no automatic pooling across revisions.
    """

    principal: str
    workspace: str
    task: str
    subject_kind: str
    revision: str

    def __post_init__(self) -> None:
        for name in ("principal", "workspace", "task", "revision"):
            _outcome_label(getattr(self, name), name)
        if self.subject_kind not in ("self_agent", "user_claim"):
            raise ValueError("subject_kind must be self_agent or user_claim")


@dataclass(frozen=True)
class VerifiedOutcome:
    """Externally checked correct/incorrect outcome, supplied by a trusted caller.

    The explicit flag/reference are required metadata, not cryptographic proof
    that a check occurred. Source agreement or a model's assertion is not an
    outcome verifier. Relevance and weight must not be derived from memory heat.
    """

    observation_id: str
    binding: OutcomeBinding
    observed_at: float
    correct: bool
    verified: bool
    verification_ref: str
    relevance: float = 1.0
    weight: float = 1.0

    def __post_init__(self) -> None:
        _outcome_label(self.observation_id, "observation_id")
        _outcome_label(self.verification_ref, "verification_ref")
        if type(self.binding) is not OutcomeBinding:
            raise ValueError("exact outcome binding required")
        if type(self.correct) is not bool or self.verified is not True:
            raise ValueError("explicit externally verified boolean outcome required")
        _outcome_number(self.observed_at, "observed_at")
        relevance = _outcome_number(self.relevance, "relevance")
        weight = _outcome_number(self.weight, "weight")
        if not 0 <= relevance <= 1 or weight < 0:
            raise ValueError("relevance must be within [0,1] and weight nonnegative")


@dataclass(frozen=True)
class OutcomeTrajectoryPoint:
    binding: OutcomeBinding
    at: float
    confidence: float
    uncertainty_standard_deviation: float
    positive_evidence: float
    negative_evidence: float
    effective_evidence: float
    observed_count: int
    future_excluded_count: int
    underflowed_evidence_count: int
    estimated: bool
    float_endpoint_adjusted: bool
    calibrated: bool = False


def _outcome_sum(values: Sequence[float]) -> float:
    try:
        total = math.fsum(values)
    except OverflowError as exc:
        raise ValueError("aggregate outcome evidence exceeds finite range") from exc
    if not math.isfinite(total):
        raise ValueError("aggregate outcome evidence exceeds finite range")
    return total


def outcome_trajectory(
    binding: OutcomeBinding,
    observations: Sequence[VerifiedOutcome],
    *,
    times: Sequence[float],
    tau: float,
    prior_positive: float = 1.0,
    prior_negative: float = 1.0,
) -> tuple[OutcomeTrajectoryPoint, ...]:
    """Pure hyperbolically decayed Beta-model trajectory; opt-in, uncalibrated.

    For each time t, reuse heat.evidence_accumulation for externally verified
    correct and incorrect evidence separately. C=(prior_positive+E_positive)/
    (prior_positive+prior_negative+E_positive+E_negative). Positive priors keep
    C mathematically inside (0,1); a nextafter adjustment preserves that property
    when extreme finite floating-point ratios round to an endpoint. The point
    reports this representational adjustment. It is not a policy confidence cap.

    Times/tau use the same caller-selected units. Future outcomes are excluded
    at each chart time. Duplicate IDs or any mixed binding are rejected, even
    for future rows. Unknown/no effective outcomes stays at the prior (default
    0.5) with estimated=False. Uncertainty is a Beta-model standard deviation,
    not a calibrated error rate or certified interval: independence, evidence
    weights and decay need held-out validation. Evidence-sum/elapsed-time
    overflow is rejected explicitly rather than silently clipped.

    This function does not read a database, infer identity, check consent or
    revocation, grant access, choose a memory tier or enable a faster workflow.
    Trusted callers must check current authorization before admitting evidence
    or returning a point. Keep this distinct from ConfidenceTracker's existing
    source-agreement EMA, and from LVC's zero-valued invalidity marker.
    """
    from loci_engine.heat import evidence_accumulation

    if type(binding) is not OutcomeBinding:
        raise ValueError("exact outcome binding required")
    tau = _outcome_number(tau, "tau", positive=True)
    prior_positive = _outcome_number(prior_positive, "prior_positive", positive=True)
    prior_negative = _outcome_number(prior_negative, "prior_negative", positive=True)
    rows = tuple(observations)
    seen = set()
    for row in rows:
        if type(row) is not VerifiedOutcome or row.binding != binding:
            raise ValueError("all outcomes must have the exact requested binding")
        if row.observation_id in seen:
            raise ValueError("duplicate observation_id")
        seen.add(row.observation_id)
    chart_times = tuple(_outcome_number(t, "chart time") for t in times)
    if any(b <= a for a, b in zip(chart_times, chart_times[1:])):
        raise ValueError("chart times must be strictly increasing")
    points = []
    for at in chart_times:
        positive, negative = [], []
        count = underflowed = 0
        for row in rows:
            if row.observed_at > at:
                continue
            count += 1
            elapsed = at - row.observed_at
            if not math.isfinite(elapsed) or not math.isfinite(elapsed / tau):
                raise ValueError("outcome elapsed time or decay ratio exceeds finite range")
            contribution = evidence_accumulation(
                [(row.observed_at, row.relevance, row.weight)], now=at, tau=tau)
            if not math.isfinite(contribution) or contribution < 0:
                raise ValueError("invalid decayed outcome evidence")
            if contribution == 0 and row.relevance > 0 and row.weight > 0:
                underflowed += 1
            (positive if row.correct else negative).append(contribution)
        pos, neg = _outcome_sum(positive), _outcome_sum(negative)
        effective = _outcome_sum((pos, neg))
        # Scaling avoids overflow of the positive Beta pseudocount sums.
        scale = max(prior_positive, prior_negative, pos, neg)
        alpha = prior_positive / scale + pos / scale
        beta = prior_negative / scale + neg / scale
        probability = alpha / (alpha + beta)
        complement = beta / (alpha + beta)
        adjusted = probability <= 0 or probability >= 1
        confidence = max(math.nextafter(0.0, 1.0),
                         min(math.nextafter(1.0, 0.0), probability))
        # 1/(total+1), evaluated without forming an overflowing total.
        if scale >= 1:
            inverse_total_plus_one = (1.0 / scale) / (alpha + beta + 1.0 / scale)
        else:
            inverse_total_plus_one = 1.0 / (1.0 + scale * (alpha + beta))
        uncertainty = (math.sqrt(probability) * math.sqrt(complement)
                       * math.sqrt(inverse_total_plus_one))
        points.append(OutcomeTrajectoryPoint(
            binding, at, confidence, uncertainty, pos, neg, effective, count,
            len(rows) - count, underflowed, effective > 0, adjusted))
    return tuple(points)


@dataclass(frozen=True)
class OutcomeForecastPoint:
    """Model uncertainty, not an empirically calibrated prediction interval."""

    binding: OutcomeBinding
    origin: float
    horizon: float
    at: float
    forecast_mean: float
    model_standard_deviation: float
    outcome_standard_deviation: float
    envelope_lower: float
    envelope_upper: float
    envelope_sd_multiplier: float
    retained_history_weight: float
    horizon_evidence_support: Optional[float]
    leave_one_out_influence: float
    observed_count: int
    excluded_future_count: int
    estimated: bool
    float_support_adjusted: bool
    origin_float_endpoint_adjusted: bool
    origin_underflowed_evidence_count: int
    leave_one_out_float_endpoint_adjusted: bool
    leave_one_out_underflow_detected: bool
    calibrated: bool = False


def outcome_forecast(
    binding: OutcomeBinding,
    observations: Sequence[VerifiedOutcome],
    *,
    origin: float,
    horizons: Sequence[float],
    evidence_tau: float,
    forecast_tau: float,
    prior_positive: float = 1.0,
    prior_negative: float = 1.0,
    envelope_sd_multiplier: float = 2.0,
) -> tuple[OutcomeForecastPoint, ...]:
    """Freeze the origin; widen uncertainty and discount future evidence support.

    This is an opt-in, uncalibrated uncertainty model, not a learned behavioral
    trend or an authorization/workflow gate. Future outcomes never enter the
    origin posterior or its sensitivity check. Unknown support stays None.

    Let mu0,vB be the origin Beta-model mean/variance and e the maximum change
    in mu0 when one included observation is omitted. No row is removed from
    the actual origin posterior. The convention e-as-contamination-weight is
    a disclosed sensitivity heuristic, not an estimated real outlier rate.
    A mean-preserving mixture of the Beta posterior with Bernoulli(mu0) gives
    v0=(1-e)*vB+e*mu0*(1-mu0). At horizon h use w=tau/(tau+h) and mix that
    distribution with Bernoulli(0.5), representing an unknown future regime:
      mu_h=w*mu0+(1-w)*0.5
      V_h=w*v0+(1-w)*0.25+w*(1-w)*(mu0-0.5)**2.
    V_h is nondecreasing because v0<=mu0*(1-mu0). The separate support index
    is w*E/(prior_positive+prior_negative+E)*(1-e), nonincreasing with h.
    Floating-point saturation can give equal adjacent values; adjustment is
    disclosed, not represented as extra precision. Unrepresentable retention
    underflow or time overflow rejects rather than asserting a zero belief.

    The displayed +/-k model-SD envelope has NO nominal coverage guarantee.
    Future Bernoulli outcome variance is reported separately from uncertainty
    about its latent correctness rate. Forecast timescale, sensitivity heuristic,
    independence/weighting and interval coverage need rolling-origin backtests.
    There is no inference about a whole person, consciousness or a moral label.
    """
    origin = _outcome_number(origin, "origin")
    evidence_tau = _outcome_number(evidence_tau, "evidence_tau", positive=True)
    forecast_tau = _outcome_number(forecast_tau, "forecast_tau", positive=True)
    multiplier = _outcome_number(envelope_sd_multiplier, "envelope multiplier", positive=True)
    rows = tuple(observations)
    if len(rows) > 512:
        raise ValueError("forecast sensitivity requires a bounded reviewed window of at most512 outcomes")
    steps = tuple(_outcome_number(h, "forecast horizon") for h in horizons)
    if any(h < 0 for h in steps) or any(b <= a for a,b in zip(steps,steps[1:])):
        raise ValueError("nonnegative strictly increasing horizons required")
    # Validate every binding/receipt/duplicate even if it belongs to the future.
    base = outcome_trajectory(binding, rows, times=[origin], tau=evidence_tau,
                              prior_positive=prior_positive, prior_negative=prior_negative)[0]
    known = tuple(r for r in rows if r.observed_at <= origin)
    mu0 = base.confidence
    influence = 0.0
    loo_adjusted = loo_underflow = False
    for i in range(len(known)):
        omitted = outcome_trajectory(binding, known[:i]+known[i+1:], times=[origin],
                                     tau=evidence_tau, prior_positive=prior_positive,
                                     prior_negative=prior_negative)[0]
        influence = max(influence, abs(mu0-omitted.confidence))
        loo_adjusted = loo_adjusted or omitted.float_endpoint_adjusted
        loo_underflow = loo_underflow or omitted.underflowed_evidence_count>0
    # The mean-preserving contamination mixture has valid bounded moments.
    mean_bound = mu0*(1.0-mu0)
    v_beta = min(mean_bound, base.uncertainty_standard_deviation**2)
    v0 = (1.0-influence)*v_beta + influence*mean_bound
    scale = max(float(prior_positive),float(prior_negative),base.effective_evidence)
    strength = (base.effective_evidence/scale) / (
        float(prior_positive)/scale+float(prior_negative)/scale+base.effective_evidence/scale)
    points = []
    for horizon in steps:
        at = origin+horizon
        if not math.isfinite(at) or (horizon>0 and at<=origin):
            raise ValueError("forecast time cannot be represented; use appropriate units")
        if horizon <= forecast_tau:
            retention = 1.0/(1.0+horizon/forecast_tau)
        else:
            ratio = forecast_tau/horizon
            retention = ratio/(1.0+ratio)
        if retention <= 0:
            raise ValueError("forecast retention underflow; use appropriate horizon units")
        unknown = 1.0-retention
        mean = retention*mu0 + unknown*.5
        variance = (retention*v0 + unknown*.25
                    + retention*unknown*(mu0-.5)**2)
        sd = math.sqrt(max(0.0,variance))
        radius = multiplier*sd
        if not math.isfinite(radius):
            raise ValueError("forecast envelope exceeds finite range")
        support, adjusted = None, False
        if base.estimated:
            support = retention*strength*(1.0-influence)
            adjusted = support<=0 or support>=1
            support = max(math.nextafter(0.0,1.0),min(math.nextafter(1.0,0.0),support))
        points.append(OutcomeForecastPoint(
            binding,origin,horizon,at,mean,sd,math.sqrt(mean*(1.0-mean)),
            max(0.0,mean-radius),min(1.0,mean+radius),multiplier,retention,support,
            influence,len(known),len(rows)-len(known),base.estimated,adjusted,
            base.float_endpoint_adjusted,base.underflowed_evidence_count,
            loo_adjusted,loo_underflow))
    return tuple(points)


__all__ = [
    "BASE_TAU", "TAU_OOC", "QUERY_TYPE_TAU", "MRR_TARGETS", "ConfidenceTracker",
    "GateDecision", "classify_query_type", "confidence_multiplier", "confidence_tau",
    "dynamic_tau", "era_temperature", "era_vote", "evaluate_mrr", "reciprocal_rank",
    "shape_tau", "top_z_score", "OutcomeBinding", "VerifiedOutcome",
    "OutcomeTrajectoryPoint", "outcome_trajectory", "OutcomeForecastPoint", "outcome_forecast",
]
