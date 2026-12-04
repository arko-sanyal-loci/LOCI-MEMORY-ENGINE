"""Synthetic correctness outcomes, never private profiles or authorization."""
from dataclasses import asdict, replace
import math

import pytest

from loci_engine.heat import evidence_accumulation
from loci_engine.tau_gate import (
    ConfidenceTracker, OutcomeBinding, VerifiedOutcome, outcome_trajectory,
)


BINDING = OutcomeBinding("synthetic-agent", "synthetic-workspace", "port-lookup",
                         "self_agent", "fixture-v1")


def outcome(i, correct=True, at=0, **kwargs):
    defaults = dict(observation_id=f"fixture-{i}", binding=BINDING,
                    observed_at=at, correct=correct, verified=True,
                    verification_ref=f"test-receipt-{i}")
    return VerifiedOutcome(**(defaults | kwargs))


def chart(rows=(), **kwargs):
    defaults = dict(times=[0], tau=10)
    return outcome_trajectory(BINDING, rows, **(defaults | kwargs))


def test_no_outcome_is_unknown_prior_with_model_uncertainty():
    point = chart()[0]
    assert point.confidence == .5
    assert point.uncertainty_standard_deviation == pytest.approx(math.sqrt(1/12))
    assert not point.estimated and not point.calibrated
    assert point.observed_count == point.effective_evidence == 0
    assert point.binding == BINDING
    assert point.at == 0


def test_source_agreement_does_not_become_verified_correctness():
    with pytest.raises(ValueError, match="verified"):
        outcome(1, verified=False, verification_ref="agreement-only")
    with pytest.raises(ValueError, match="verified"):
        outcome(1, correct="all sources agree")
    with pytest.raises(ValueError, match="reference"):
        outcome(1, verification_ref="")


def test_direct_hyperbolic_evidence_and_beta_pseudocounts():
    rows = [outcome(1, at=0, relevance=.5, weight=2),
            outcome(2, correct=False, at=10)]
    point = chart(rows, times=[20], tau=10)[0]
    positive = evidence_accumulation([(0, .5, 2)], now=20, tau=10)
    negative = evidence_accumulation([(10, 1, 1)], now=20, tau=10)
    assert point.positive_evidence == positive
    assert point.negative_evidence == negative
    assert point.effective_evidence == positive + negative
    assert point.confidence == pytest.approx((1+positive)/(2+positive+negative))
    assert point.estimated and point.observed_count == 2


def test_trajectory_can_rise_fall_and_recover_without_character_label():
    rows = [outcome(1, at=1), outcome(2, correct=False, at=2), outcome(3, at=3)]
    points = chart(rows, times=[0, 1, 2, 3], tau=10)
    a, b, c, d = [p.confidence for p in points]
    assert a < b and c < b and d > c
    assert [p.observed_count for p in points] == [0, 1, 2, 3]
    assert [p.future_excluded_count for p in points] == [3, 2, 1, 0]
    assert all(0 < p.confidence < 1 for p in points)
    assert not any("character" in name or "permission" in name for name in asdict(points[-1]))


def test_aging_evidence_returns_toward_prior_not_zero():
    points = chart([outcome(1)], times=[0, 10, 1000], tau=10)
    assert .5 < points[2].confidence < points[1].confidence < points[0].confidence
    assert all(p.positive_evidence > 0 for p in points)


def test_future_data_excluded_and_order_does_not_change_points():
    rows = [outcome(1, at=100), outcome(2, correct=False, at=0)]
    points = chart(rows, times=[0, 10], tau=10)
    assert points == chart(list(reversed(rows)), times=[0, 10], tau=10)
    assert all(p.observed_count == 1 and p.future_excluded_count == 1 for p in points)
    assert all(p.positive_evidence == 0 for p in points)


def test_future_only_data_is_not_an_estimate():
    point = chart([outcome(1, at=1)])[0]
    assert point.confidence == .5 and not point.estimated
    assert point.future_excluded_count == 1 and point.observed_count == 0


@pytest.mark.parametrize("field,value", [("principal", "other"), ("workspace", "other"),
                                        ("task", "other"), ("subject_kind", "user_claim"),
                                        ("revision", "v2")])
def test_exact_grouping_rejects_cross_owner_task_revision_mixing(field, value):
    with pytest.raises(ValueError, match="binding"):
        chart([outcome(1, binding=replace(BINDING, **{field: value}))])


def test_duplicate_observations_rejected_even_if_future():
    row = outcome(1, at=10)
    with pytest.raises(ValueError, match="duplicate"):
        chart([row, row])


@pytest.mark.parametrize("field", ["observed_at", "relevance", "weight"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), True, "0.5"])
def test_invalid_numeric_observation_is_rejected(field, value):
    with pytest.raises(ValueError):
        outcome(1, **{field: value})


@pytest.mark.parametrize("field,value", [("relevance", -.1), ("relevance", 1.1),
                                       ("weight", -1), ("verified", 1)])
def test_outcome_ranges_and_real_boolean_verified_flag(field, value):
    with pytest.raises(ValueError):
        outcome(1, **{field: value})


@pytest.mark.parametrize("parameter", ["tau", "prior_positive", "prior_negative"])
@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf"), True, "1"])
def test_prior_and_decay_parameters_require_positive_finite_numbers(parameter, value):
    with pytest.raises(ValueError):
        chart(**{parameter: value})


@pytest.mark.parametrize("times", [[1, 0], [1, 1], [float("nan")], [float("inf")], [True]])
def test_chart_time_contract(times):
    with pytest.raises(ValueError):
        chart(times=times)


def test_zero_weight_is_not_invented_correctness():
    point = chart([outcome(1, weight=0)])[0]
    assert not point.estimated and point.observed_count == 1
    assert point.confidence == .5 and point.effective_evidence == 0


def test_extreme_priors_and_evidence_never_produce_confidence_endpoints():
    prior = chart(prior_positive=1e308, prior_negative=1e308)[0]
    assert prior.confidence == .5 and math.isfinite(prior.uncertainty_standard_deviation)
    for correct in (True, False):
        point = chart([outcome(1, correct=correct, weight=1e308)])[0]
        assert 0 < point.confidence < 1
        assert point.float_endpoint_adjusted is correct
        assert 0 < point.uncertainty_standard_deviation < 1e-307
    asymmetric = chart(prior_positive=5e-324, prior_negative=1e308)[0]
    assert 0 < asymmetric.confidence < 1 and asymmetric.float_endpoint_adjusted


def test_aggregate_overflow_is_rejected_not_clipped_or_nan():
    with pytest.raises(ValueError, match="aggregate"):
        chart([outcome(1, weight=1e308), outcome(2, weight=1e308)])
    with pytest.raises(ValueError, match="aggregate"):
        chart([outcome(1, weight=1e308), outcome(2, correct=False, weight=1e308)])


def test_unrepresentable_elapsed_time_is_rejected():
    with pytest.raises(ValueError, match="elapsed"):
        chart([outcome(1, at=-1e308)], times=[1e308])


def test_explicit_underflow_flag_keeps_prior_unknown():
    point = chart([outcome(1, relevance=5e-324, weight=5e-324)])[0]
    assert point.confidence == .5 and not point.estimated
    assert point.underflowed_evidence_count == 1


def test_pure_function_has_no_authorization_or_consent_side_effect():
    # Revocation is an external admission/retrieval policy, never a numerical
    # confidence adjustment. An explicitly caller-filtered empty pool is unknown;
    # computing a point cannot grant an access operation or update a policy.
    rows = [outcome(1)]
    before = asdict(rows[0])
    point = chart(rows)[0]
    assert chart()[0].confidence == .5
    assert asdict(rows[0]) == before
    assert set(asdict(point)).isdisjoint({"grant", "allowed", "consent", "revoked", "profile"})


def test_existing_source_agreement_tracker_behavior_unchanged():
    tracker = ConfidenceTracker()
    assert tracker.get("fixture") == .5
    assert tracker.record("fixture", True) == pytest.approx(.55)
    assert tracker.record("fixture", False) == pytest.approx(.495)
