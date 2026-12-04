# Opt-in task-outcome trajectory

This pure helper in `loci_engine.tau_gate` is separate from the existing `ConfidenceTracker` source-agreement exponential moving average. Existing tracker behavior, dynamic-tau behavior, LVC invalidity markers and permission semantics are unchanged. No database or application path is wired to this helper.

## Input contract

Trusted callers provide `OutcomeBinding(principal, workspace, task, subject_kind, revision)`; subject kind is exactly `self_agent` or `user_claim`. Each `VerifiedOutcome` carries that exact binding, unique observation ID, observed time, actual boolean correct/incorrect outcome, explicit `verified=True`, external verification reference, relevance in[0,1] and nonnegative weight. Source agreement, a model saying it is correct, heat, personality, whole-person judgments and task success guesses are not correctness verification. This helper validates explicit metadata, not the truth or cryptographic authenticity of an external receipt.

Any mixed principal/workspace/task/subject/revision or duplicate ID is rejected, including a future observation. Chart times are finite, strictly increasing, and use the same units as a positive finite tau. A new revision is a different group; caller code must not merge its history automatically. Finite input validation excludes booleans masquerading as numerical evidence.

## Mathematics

For chart time t, future outcomes are excluded. Each included externally verified correct outcome contributes to E+; each incorrect outcome contributes to E-. Both reuse `heat.evidence_accumulation`:

`E(t) = Σ relevance_i * weight_i / (1 + (t - observed_at_i)/tau)`.

With strictly positive finite pseudocounts a0,b0:

`a=a0+E+`, `b=b0+E-`, `C=a/(a+b)`.

Default a0=b0=1 gives prior0.5. No effective evidence leaves the prior unchanged and `estimated=False`. Zero-weight/relevance observations do not invent correctness; observed count and effective evidence are reported separately. Each point includes time, exact binding, positive/negative/effective evidence, observed count, future exclusions, standard deviation, underflow count and `calibrated=False`.

Uncertainty is the standard deviation of the weighted Beta model, `sqrt(C*(1-C)/(a+b+1))`, evaluated using separately scaled positive/negative ratios to avoid intermediate overflow/underflow. It is not a calibrated error rate, exact credible interval or assurance that independent trials were observed. Fractional weights and temporal decay are modeling choices requiring held-out calibration and sensitivity tests. Correlated/repeated outcomes are not automatically independent merely because IDs differ.

Positive priors guarantee a mathematically open interval for finite evidence. Stable scaling avoids overflow of posterior pseudocounts. If the final float ratio rounds to0 or1, only `math.nextafter` moves it to the nearest interior float and `float_endpoint_adjusted=True` discloses that representation guard. There is no arbitrary confidence floor/ceiling. Evidence aggregate or elapsed-time/decay-ratio overflow raises `ValueError` rather than silently clipping or returning infinity; decayed evidence underflow is counted explicitly. Chart formatters should not display rounded100% as absolute certainty.

## Authorization and workflow boundary

The helper reads no files or databases and makes no network/model calls. Binding labels confer no identity, consent, permission, administrator power or access. Trusted callers must enforce current authorization and revocation before admitting evidence and returning chart points. Revocation excludes retrieval through that policy; it does not numerically erase outcomes or rewrite immutable originals. This helper does not grant a fast path or assign hardware tiers. Any faster workflow must independently pass task-specific held-out quality checks; confidence can never bypass authorization.

Synthetic validation:62 trajectory tests passed; includes rising/falling/recovery, decay toward prior, future exclusion, exact binding, duplicate rejection, invalid numeric/verification inputs, zero effective evidence, extreme priors/evidence, explicit overflow and unchanged old tracker behavior. No real private memories or production data were used. Root must regenerate the engine manifest and run combined candidate checks before publishing.
