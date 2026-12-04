# Remaining readiness gates

Evidence is scoped to the exact model, quantization, backend, driver, context and device. A passing arithmetic probe does not establish coding or research quality.

## Local runtime

- Confirm pinned artifacts and discrete-device placement on every admitted job; reject unverified or partial placement.
- Enforce context, output and wall-time budgets; terminate the entire child process group on timeout and verify no orphan inference remains.
- Reject unavailable/busy devices without fallback; parallel lanes must not corrupt receipts or leak scope.
- Record cold and warm timings separately, with repeated samples and prompt/output counts. Include workload correctness; never optimize throughput by silently shortening answers.
- Model admission requires task-specific evidence and measured memory headroom, not nominal summed GPU memory.
- Services have passed restart checks; logout/reboot/suspend remain untested. Do not reboot a shared workstation merely to test without coordinating active work.

## Task quality

Use distinct development and held-out cases for coding, extraction, grounded question answering, and multi-step reasoning. Include negative/abstention cases and realistic context lengths. Verify citations against preserved source text. Strict JSON syntax and a correct answer are separate checks.

Current synthetic results are smoke evidence only. Choose representative cases from authorized work material after scope checks; never use excluded private records. Preserve evaluation cases, expected results, actual outputs, versions and raw metrics so changes remain comparable.

## Compression

Compare identical queries and corpus versions with compression disabled versus enabled. Report baseline/compressed grounded accuracy, relative loss=(baseline-compressed)/baseline, absolute percentage-point change, retrieval recall, citation fidelity, coverage and uncertainty. A zero baseline cannot yield a meaningful relative score. Do not select compression ratios on the held-out set.

Target <=8% relative accuracy loss, reject >10%; any critical-fact or permission regression fails regardless of averages. Small samples or broad uncertainty do not establish the threshold. Keep originals and reversible compressed versions; fallback to source text when evidence is insufficient. Heat selects retention/retrieval priorities only within relevance, provenance, freshness and authorization constraints.

## Promotion

The CLI helper, HTTP services, planner, dispatch checks, and Arc integration are separate artifacts. Tests of one do not promote the others. Website and Arc launch work starts only after documented local GPU readiness, as requested. Record unresolved gates explicitly rather than marking the entire system optimal.
