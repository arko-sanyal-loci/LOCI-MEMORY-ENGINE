"""Synthetic forecasts: no private memory, permissions or personality scoring."""
from dataclasses import replace
import pytest
from loci_engine.tau_gate import OutcomeBinding,VerifiedOutcome,outcome_forecast,outcome_trajectory

KEY=OutcomeBinding('synthetic-agent','workspace','lookup','self_agent','v1')
def rows(pattern):
 return [VerifiedOutcome(str(i),KEY,i,bool(x),True,'receipt-'+str(i)) for i,x in enumerate(pattern)]
def forecast(pattern,**kw):
 defaults=dict(origin=20,horizons=[0,1,4,16,64],evidence_tau=100,forecast_tau=8)
 return outcome_forecast(KEY,rows(pattern),**(defaults|kw))

@pytest.mark.parametrize('pattern',[[1]*15,[0]*15,[0,1]*8,[1]*8+[0]*4,[0]*8+[1]*4])
def test_horizon_support_declines_and_model_uncertainty_widens(pattern):
 points=forecast(pattern)
 assert all(0<p.forecast_mean<1 and 0<p.horizon_evidence_support<1 for p in points)
 assert all(b.horizon_evidence_support<a.horizon_evidence_support for a,b in zip(points,points[1:]))
 assert all(b.model_standard_deviation>=a.model_standard_deviation for a,b in zip(points,points[1:]))
 assert all(b.envelope_upper-b.envelope_lower>=a.envelope_upper-a.envelope_lower for a,b in zip(points,points[1:]))
 assert not any(p.calibrated for p in points)

def test_mean_direction_separate_from_forecast_support():
 high,low=forecast([1]*12),forecast([0]*12)
 assert high[-1].forecast_mean<high[0].forecast_mean
 assert low[-1].forecast_mean>low[0].forecast_mean
 assert high[-1].horizon_evidence_support<high[0].horizon_evidence_support
 assert low[-1].horizon_evidence_support<low[0].horizon_evidence_support

def test_one_contradictory_outcome_changes_mean_and_increases_influence():
 stable=forecast([1]*12);shock=forecast([1]*11+[0])
 assert shock[0].leave_one_out_influence>stable[0].leave_one_out_influence
 assert shock[0].model_standard_deviation>stable[0].model_standard_deviation
 assert shock[0].forecast_mean<stable[0].forecast_mean
 assert shock[0].horizon_evidence_support<stable[0].horizon_evidence_support

def test_future_observations_never_leak_into_forecast():
 known=rows([1]*8);future=replace(known[0],observation_id='future',observed_at=100,correct=False)
 a=outcome_forecast(KEY,known,origin=10,horizons=[0,200],evidence_tau=10,forecast_tau=10)
 b=outcome_forecast(KEY,known+[future],origin=10,horizons=[0,200],evidence_tau=10,forecast_tau=10)
 assert [p.forecast_mean for p in a]==[p.forecast_mean for p in b]
 assert [p.model_standard_deviation for p in a]==[p.model_standard_deviation for p in b]
 assert b[-1].excluded_future_count==1

def test_no_outcomes_keeps_unestimated_support_unknown():
 for p in forecast([]):
  assert p.forecast_mean==.5 and p.horizon_evidence_support is None and not p.estimated

def test_retain_all_outcomes_in_origin_posterior():
 r=rows([1]*8+[0]*3)
 base=outcome_trajectory(KEY,r,times=[20],tau=100)[0]
 f=forecast([1]*8+[0]*3)[0]
 assert f.forecast_mean==base.confidence and f.observed_count==11

@pytest.mark.parametrize('change',[{'horizons':[-1]},{'horizons':[1,1]},{'horizons':[2,1]},{'horizons':[float('inf')]},{'origin':float('nan')},{'forecast_tau':0},{'evidence_tau':0},{'envelope_sd_multiplier':0},{'forecast_tau':True}])
def test_invalid_configuration_rejected(change):
 with pytest.raises(ValueError):forecast([1,0],**change)

def test_scope_and_duplicate_receipts_rejected_even_in_future():
 r=rows([1,0]);foreign=replace(r[0],binding=replace(KEY,principal='other'),observed_at=100)
 with pytest.raises(ValueError):outcome_forecast(KEY,r+[foreign],origin=20,horizons=[1],evidence_tau=1,forecast_tau=1)
 with pytest.raises(ValueError):outcome_forecast(KEY,r+[r[0]],origin=20,horizons=[1],evidence_tau=1,forecast_tau=1)

def test_bounded_diagnostic_rejects_instead_of_silently_dropping_history():
 with pytest.raises(ValueError,match='bounded reviewed window'):forecast([1]*513)

def test_underflow_and_unrepresentable_times_rejected():
 with pytest.raises(ValueError,match='underflow'):forecast([1],forecast_tau=5e-324,horizons=[1e308])
 with pytest.raises(ValueError,match='represented'):forecast([1],origin=1e308,horizons=[1])

def test_symmetric_mean_variance_and_nonnegative_mixture_variance():
 high,low=forecast([1]*8),forecast([0]*8)
 for a,b in zip(high,low):
  assert a.forecast_mean+b.forecast_mean==pytest.approx(1)
  assert a.model_standard_deviation==pytest.approx(b.model_standard_deviation)
  assert 0<=a.model_standard_deviation<=.5


def test_origin_endpoint_adjustment_is_preserved_in_forecast_receipt():
 r=[replace(rows([1])[0],weight=1e308)]
 base=outcome_trajectory(KEY,r,times=[20],tau=100)[0]
 assert base.float_endpoint_adjusted
 f=outcome_forecast(KEY,r,origin=20,horizons=[0,1],evidence_tau=100,forecast_tau=8)
 assert all(p.origin_float_endpoint_adjusted for p in f)
 assert all(0<p.forecast_mean<1 for p in f)


def test_origin_underflow_diagnostic_is_preserved():
 r=[replace(rows([1])[0],weight=5e-324,relevance=5e-324)]
 f=outcome_forecast(KEY,r,origin=20,horizons=[0,1],evidence_tau=100,forecast_tau=8)
 assert all(p.origin_underflowed_evidence_count==1 for p in f)
 assert all(p.horizon_evidence_support is None for p in f)
