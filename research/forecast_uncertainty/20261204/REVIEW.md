# Independent final forecast review

2026-12-04. Read-only review of `outcome_forecast`, synthetic tests, frozen chronological protocol/evaluator and downloaded results. Original `MATH-REVIEW.md` is preserved. No inference, real memories, production data or service changes were used.

## Code correctness and pre-push finding

The implementation freezes the posterior and leave-one-out calculation at the origin. Later horizons use only that frozen posterior, not re-evaluated observations. Full input validation occurs through the existing trajectory helper, including future-row duplicate/binding checks; future outcome values do not enter the prediction. The explicit512-supplied-outcome bound prevents silently truncating history and bounds the quadratic leave-one-out calculation. It is a diagnostic window limit, not deletion or a lifetime memory cap. Horizon-count/resource bounds still belong to a trusted caller.

Retention uses a stable two-branch ratio rather than forming an overflowing tau+h. Nonrepresentable future times and retention underflow reject explicitly. The mixture equations include the between-mean term, and variance/support behavior matches the earlier mathematical review. Central probability moves toward0.5 rather than universally declining; no automatic authorization or fast path is introduced. Unknown support staysNone. The envelope's clipped endpoints are not confidence guarantees.

**Numerical disclosure gap found and corrected during review:** the initial study source (`tau_gate.py` hash `d22321d...`) exposed only `float_support_adjusted`, dropping the origin trajectory's endpoint/underflow metadata. A synthetic weight1e308 probe demonstrated the omission. Latest source now carries `origin_float_endpoint_adjusted`, `origin_underflowed_evidence_count`, `leave_one_out_float_endpoint_adjusted` and `leave_one_out_underflow_detected`. Inspected their propagation and two new origin endpoint/underflow regression tests. Root reports100 combined forecast/trajectory/tau tests passed after this metadata-only correction. No formula change was observed. The original diagnostic belongs to its frozen source; archive it non-destructively. A repeat with updated metadata hashes and identical cases is not an independent validation experiment.

The model uses a leave-one-observation-out maximum mean shift as a declared sensitivity-contamination heuristic. It retains all observations in the main posterior, but it does not detect whether an outlier is wrong, legitimate, correlated, severe or a regime change. Boolean outcomes and trusted verification references are an input contract, not proof of real external outcome verification.

## Chronological experiment integrity

Verified protocol hash against summary and both copied source hashes against the frozen protocol. There are72 distinct test rows from six synthetic series, origins63/71/79/87 and horizons1/4/8:24 rows per horizon. Targets match the protocol at origin+h; reported observed_count is origin+1; every result remains `calibrated=False`. Recomputed Brier/MSE aggregates match the summary.

Training selection considers only origins with all targets strictly before split56; thus the selected tau16 does not use test targets in the selection loop. Test origins can legitimately use earlier observed test-period outcomes as a rolling-origin prefix. The minimum origin/stride leave a gap around the split rather than leaking targets across it. Test outcomes only enter scoring after forecasting. In this fixed protocol horizons are integral; future evaluator protocols must validate that rather than silently applying `int(horizon)` to a fractional requested horizon.

The six manually specified periodic/regime patterns are synthetic diagnostics, not independent sampled subjects or unseen real-world processes. Seventy-two rows are dependent within series and adjacent origins. No uncertainty interval for the benchmark or claim of population generalization follows from those counts.

## Results and interpretation

| Horizon | n | Forecast Brier | Frozen-origin Brier | Mean support index | Mean model SD |
|---|---:|---:|---:|---:|---:|
|1|24|0.200242|0.202044|0.874534|0.160757|
|4|24|0.145187|0.135686|0.743354|0.261840|
|8|24|0.204345|0.209356|0.619462|0.325562|

This supports the intended decreasing support/increasing model uncertainty on these cases. It does **not** demonstrate universal forecast improvement: horizon4 is worse than holding the origin mean fixed. Keep that regression explicit, including per-pattern details when investigating it; an overall average can hide regime-specific failure. Brier on binary targets is proper scoring here, but it is not evidence that the uncertainty envelope has95% coverage or that the support index is a calibrated probability.

The diagnostic lacks a broad base-rate/persistence/model family comparison, real held-out task outcomes, reliability analysis and empirically validated timescale/contamination/independence assumptions. It can justify retaining an opt-in experimental model, not enabling an unattended fast path. Running it on CPU in0.103s is appropriate: no model/GPU work was needed, and no GPU-derived forecasting quality should be claimed.

## Tests and release boundary

Root reports501passed/8Ollama-skipped/8subtests, including23 forecast and62 trajectory tests; that full suite was not independently rerun by this reviewer. Source inspection confirms tests cover horizon direction, future exclusion, influence of one contradictory outcome, unknown support, scope/duplicate rejection,512-row bound, underflow/time errors and symmetry. Two additional numerical-origin propagation regressions are now present; root reports the combined100-test check passed. Additional independent checks should retain low-origin probability behavior, zero effective weight, prior-only states, strongly unequal priors and multi-outcome influence masking.

The disclosure gap is resolved in latest inspected source. Subject to recording final hash/manifest/combined checks, no additional ordinary-scale formula or future-leakage blocker was found. Keep the helper opt-in, uncalibrated and separate from observed trajectories, memory heat, user identity, permission checks, personal worth and live database migration. This review does not authorize deployment or certify a forecasting probability.
