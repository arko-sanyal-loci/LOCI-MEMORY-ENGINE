# Read-only mathematical review — horizon uncertainty proposal

2026-12-04. Reviewed the proposed pure model, not an implemented or empirically calibrated forecaster. No code changes, real memories, inference or service operations.

## Mathematical validity

Let the origin posterior over latent task-correctness propensity be Beta(a,b), with mean m in(0,1), variance v_B=m(1-m)/(a+b+1), and nonnegative effective outcome evidence E. All admitted observations must be externally verified, exactly bound and timestamped at or before a fixed origin. Forecast horizons must never rebuild this origin posterior using subsequently observed outcomes.

Define d as the maximum absolute leave-one-observation-out change in origin mean, with d=0 for no effective observations. Using epsilon=d is a declared sensitivity heuristic. The proposed origin mixture `(1-epsilon)*Beta + epsilon*Bernoulli(m)` preserves mean m and has variance:

`v0=(1-epsilon)*v_B + epsilon*m*(1-m)`.

For epsilon in[0,1], this gives `v_B <= v0 <= m*(1-m)`. It is a coherent distribution over latent propensity, including endpoint atoms, not a statement that the agent is certain about anyone.

For positive finite forecast timescale T and horizon h>=0, let w=T/(T+h). The future mixture `w*P0 + (1-w)*Bernoulli(0.5)` has:

`m_h=0.5+w*(m-0.5)`

`V_h=w*v0+(1-w)*0.25+w*(1-w)*(m-0.5)^2`.

These follow the law of total variance, including the between-component mean term. Write delta=m-0.5. Then:

`V_h=0.25 + w*(v0-0.25+delta^2) - w^2*delta^2`.

`dV/dw = v0-0.25+delta^2-2*w*delta^2 <= 0`, because `v0 <= 0.25-delta^2`. Since w decreases with h, **variance is nondecreasing with horizon**, reaching0.25 as h tends to infinity. Do not omit the between-mean term; that would not be the variance of the stated mixture.

For a future binary correctness outcome Y, marginal predictive variance is separately `m_h*(1-m_h)`. The epistemic mixture variance must not be added to that value again. Their difference is `w*(m*(1-m)-v0) >= 0`, representing the remaining expected conditional Bernoulli variance.

## Essential terminology corrections

- **Central correctness probability does not always fall with horizon.** If m>0.5, m_h falls; if m<0.5, it rises toward0.5; if m=0.5, it stays0.5. What decreases is `abs(m_h-0.5)` and the amount of retained origin support. This distinction is necessary to satisfy the user's desire for declining forecast confidence without misdescribing a probability of correctness.
- Use **horizon evidence support index** for `S_h=w * E/(prior_strength+E) * (1-epsilon)`. It is an uncalibrated diagnostic in[0,1], **not** a forecast success probability, p-value, certainty or confidence level. Unknown support should be `None`, not0 (which could be read as proved failure). Mathematically it strictly decreases for increasing horizons when E>0 and epsilon<1; otherwise it may remain0/unknown.
- `sqrt(V_h)` is **model-implied propensity uncertainty**, and a clipped `m_h ± 2*sqrt(V_h)` is a **sensitivity envelope**, not a95% interval. This distribution can be multimodal and has endpoint atoms. An actual mixture quantile interval could be computed, but its nominal credibility would still be conditional on this unvalidated model, not empirical coverage.
- Default unknown center0.5 is a symmetric ignorance convention. It is not established random-guess accuracy for arbitrary tasks. Non-symmetric custom origin priors remain prior-informed when no outcomes exist; they should not be relabeled evidence-derived. A different distant-horizon target needs a separate derivation: replacing0.5 arbitrarily can break the monotone-variance guarantee.

## Leave-one-out sensitivity is not an outlier detector

Keeping every verified outcome in the main posterior is correct. The maximum leave-one-out shift records sensitivity to one admitted observation. It does not determine whether that observation is erroneous, malicious, atypical-but-valid, costly, or caused by a real regime change. Epsilon=d is not an estimated contamination fraction; mapping those units directly is a modeling convention, not a learned reliability parameter.

For one admitted contribution c and total posterior mass A=a+b at the origin, the absolute shift is `c*(1-m)/(A-c)` for a correct observation and `c*m/(A-c)` for an incorrect one. Positive pseudocounts ensure A-c>0. This provides an independent check on a direct leave-one-out implementation and avoids an O(n^2) full recomputation when numerically safe.

Limitations include masking by several correlated outliers, repeated outcomes under distinct IDs, poor verifier quality, subjective weights, severe rare failures not represented by a binary label, and a systematic shift affecting many observations. Small leave-one-out influence after many samples is not proof the system handles outliers. Describe the mechanism as **single-observation influence sensitivity**. Grouped influence/stress tests may be needed later, but should not be silently substituted or tuned on the final evaluation set.

## Numerical requirements

- Validate finite origin/horizons/timescales, nonnegative horizon, positive T, exact binding and externally verified origin outcomes. Future data must remain excluded at every horizon. Duplicate/mixed bindings must not become hidden evidence through leave-one-out paths.
- Compute retention with scaled arithmetic rather than forming an overflowing T+h. Preserve finite posterior computations already used by the outcome helper. Positive priors guarantee open central means mathematically; disclose representational nextafter adjustments rather than inventing a policy floor.
- Strict monotonicity cannot be guaranteed for arbitrary finite floating-point inputs: adjacent horizons can round to the same float, retention can underflow, and a leave-one-out difference can round to1. Report nonincreasing represented support, plus numerical adjustment/underflow flags or reject unrepresentable ranges. Do not call a constant rounded sequence a mathematical counterexample.
- Enforce/verify the variance bound `0<=v0<=m*(1-m)` up to declared floating-point tolerance. Only correct tiny representational drift with a disclosed guard; do not clip substantive model errors to pass the monotonicity test.
- The sensitivity envelope may legitimately reach0 or1, while the central mean remains open. Do not format the envelope's endpoint as an absolute judgment or confidence guarantee. Use a clear distinction between outcome observations, inferred propensity, support and uncertainty.

## Validation before operational use

Keep evidence-decay tau and forecast-horizon timescale T distinct; their units and meanings differ. T controls how rapidly knowledge is discounted and cannot be chosen merely to make a chart decline attractively. Select or compare T using rolling-origin training/validation, then freeze it for a later chronological test. Do not use future labels or the same held-out outcomes to choose T, epsilon mapping, grouping, priors or plotting rules.

Synthetic backtests should cover stable high and low correctness, sparse/no evidence, alternating outcomes, rare valid failures, high-weight influential outcomes, duplicated-correlated episodes, abrupt regime changes, long gaps and recovery. At each origin compute once from the permitted prefix; compare forecasts to later externally verified task outcomes. Include persistence, prior-only and empirical base-rate baselines. Report per-horizon Brier/log loss and reliability with sample counts/group dependence; do not infer coverage of a latent-propensity envelope from whether a single binary outcome lies inside it. Latent-curve coverage is only measurable where a synthetic generator supplies that latent curve or enough independent repeated outcomes support a separate estimate.

No horizon formula can establish that all future events become predictably worse, or forecast a person's life trajectory. It expresses a conservative loss-of-origin-information assumption. No support/confidence result grants access, changes consent, suppresses immutable history or enables an automatic fast path. Any later acceleration needs separate task-specific held-out quality admission while authorization remains deterministic.

## Recommendation

The formulas are coherent as an **opt-in conservative sensitivity model** if the interpretation above is retained. The monotone variance proof is valid; the monotone support statement needs numerical qualifications; central probability should be described as shrinking toward an explicit unknown convention. Do not call this calibrated forecasting, validated outlier robustness or a universal declining probability of success. Preserve actual observed rising/falling/recovery trajectories separately from horizon forecasts.
