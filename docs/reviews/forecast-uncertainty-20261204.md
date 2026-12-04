# Forecast horizon uncertainty — 2026-12-04

## Contract and mathematics

The existing correctness trajectory estimates a task-specific outcome rate from verified past observations. The opt-in forecast helper freezes an origin and uses only observations available at that origin, including for leave-one-out sensitivity. It never consumes later outcomes while predicting them. Agent/user/workspace/task/revision bindings remain separate.

Three quantities are distinct:

- `forecast_mean`: the centre of a declared future uncertainty model, not a learned continuation of the historical slope.
- `model_standard_deviation`: dispersion of the modeled latent correctness rate, not the uncertainty of an individual future binary result.
- `horizon_evidence_support`: an **uncalibrated evidence-support index**, not the probability a prediction will be right. It declines with horizon independently of whether the correctness estimate is high, low, rising or falling.

At origin, let the positive-prior Beta estimate have mean `mu0` and variance `vB`. Compute `e=max|mu0-mu_without_one_observation|`. All observations remain in the actual posterior. Treating `e` as a contamination-mixture weight is an explicit sensitivity heuristic, not an estimated outlier rate or a classification of a person.

A mean-preserving mixture with endpoint mass gives `v0=(1-e)*vB+e*mu0*(1-mu0)`.

For horizon `h>=0` and positive timescale `T`, let `w=T/(T+h)`. The conservative future mixture uses a maximum-variance latent endpoint distribution centered at0.5:

```
mu(h) = w*mu0 + (1-w)*0.5
V(h)  = w*v0 + (1-w)*0.25 + w*(1-w)*(mu0-0.5)^2
S(h)  = w * E/(a0+b0+E) * (1-e)
```

`V(h)` is nondecreasing and `S(h)` is nonincreasing as the horizon grows. Proof: writing `a=(mu0-0.5)^2`, `dV/dw=v0-0.25+a-2*a*w<=0` because `v0<=mu0*(1-mu0)=0.25-a`, while `w` decreases with h. Numerical rounding may produce equal adjacent values; unrepresentable retention/time rejects, and origin/leave-one-out endpoint/underflow diagnostics are preserved.

The central estimate approaches0.5 from either direction. A previously low estimate rising toward unknown is **not evidence of actual improvement**. No past trend is extrapolated as certain. `S` is unknown/None without effective verified evidence. Central means remain numerically inside(0,1); envelope endpoints may reach0/1 because a possible outcome is different from absolute certainty.

The displayed +/-2model-SD envelope has **no95% coverage claim**. `outcome_standard_deviation=sqrt(mu*(1-mu))` separately reports predictive binary-outcome dispersion; model variance is not added twice. Unknown future regime, timescale, fractional evidence/independence and sensitivity convention require real chronological validation. This is an explicit candidate uncertainty policy, not a calibrated behavioral forecasting law or a whole-person judgment.

## Validation and chronological diagnostic

Full isolated Python3.12 suite: **503 passed,8 skipped,8 subtests passed**. The eight skips need Ollama unavailable to Cloud tests. Forecast/trajectory/existing-tau targeted tests: **100 passed**. New forecast regressions cover increasing horizons, high/low/contradictory histories, a single influential verified error, future leakage, identity/duplicate rejection, unknown prior,512-window rejection without truncating originals, numeric time/retention failures, and propagated numerical receipts. Changed-file lint/diff checks and regenerated engine manifest pass.

A frozen synthetic workstation-CPU experiment uses six96-outcome series, a chronological split at56, forecast horizons1/4/8 and rolling origins. Training-only comparison over timescales4/8/16/32 selected16. Test origins occur after the split; no target enters the origin inputs. There are24dependent diagnostic targets per horizon,72total—not72independent cases or actual user outcomes.

| Horizon | Mean support index | Mean model SD | Forecast Brier | Frozen-origin Brier |
|---|---:|---:|---:|---:|
|1|0.87453|0.16076|0.20024|0.20204|
|4|0.74335|0.26184|0.14519|0.13569|
|8|0.61946|0.32556|0.20435|0.20936|

The horizon4forecast genuinely regresses. It is not hidden or retuned away. Wider uncertainty/support decay follows the declared model; it does not establish universal prediction improvement, empirical interval coverage or admission to a faster workflow. Final metadata-receipt verification took approximately0.101seconds on workstation CPU. No inference/GPU work, weights/downloads, cloud-model fallback or real private memories were necessary. The original pre-receipt run is preserved locally/workstation; the final metadata-only rerun has identical labels, parameters, selected timescale and numerical metrics and is not independent validation.

## Sources and deployment limits

[Forecasting: Principles and Practice — distributional forecasts](https://otexts.com/fpp3/prediction-intervals.html) explains horizon-dependent forecast uncertainty and model-dependent intervals. [Chronological cross-validation](https://otexts.com/fpp3/tscv.html) motivates rolling forecast origins that exclude future observations. These sources do not certify this project's new mixture or sensitivity heuristic; its derivation and limitations are documented here and independently reviewed in MATH-REVIEW.md/REVIEW.md.

This helper does not grant permissions, select a hardware tier, erase history, infer identity, score a whole person or enable an automatic fast path. Trusted identity/consent must gate both evidence admission and profile display. No live database, model service, private profile or existing embedding index changed. Broader task-specific outlier/regime-shift calibration and coverage checks remain required before deployment.
