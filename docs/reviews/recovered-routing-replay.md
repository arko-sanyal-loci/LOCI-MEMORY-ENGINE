# Recovered routing replay: reproducible limitation

Recovered the original user-supplied Arc-Shadow-Learning-Replay.zip from its session attachment on 2026-12-04. Archive SHA256: `c320fda3fae834e20238f4d5b341220f45feac1b7424e3478ed33d4a05de74bd`. Inspected code, extracted only six named bounded files into a fresh private directory, reran all four tests and replay. Tests passed and replay JSON exactly matched archived results. No network, GPU inference, live state changes or promotion occurred.

The fixture has 72 calibration rows and 48 test rows made from 12 hand-authored scenario templates. These are not independent real-world observations. Verified category links improve the similar regime from 16/24 to 20/24; shifted accuracy remains 12/24 with modeled cost rising from 3840 to 4320 units (12.5%). These costs are fixture proxies, not measured tokens, time or money. Every policy misses all eight required shifted-regime deferrals.

## Why repeated tuning cannot solve this input representation

`pick` sees category and fixed calibration scores, not the regime or request-specific evidence. Facts, research, legal-research and image-debug each have four examples requiring one action and four requiring another while presenting the same category. Code and rendering each have eight examples requiring one action. Therefore any deterministic category-only policy can get at most:

`4 + 4 + 4 + 4 + 8 + 8 = 32` of the 48 cases correct.

The linked policy already obtains 20+12=32. This is a bound on this fixture and interface, not a general impossibility result for routing. Adding the hidden expected action or regime label as an input would leak test information; it would not validate a usable improvement.

Future evaluation needs independently authored cases containing observable request evidence, evidence sufficiency/freshness, uncertainty and admission conditions available at decision time. Test explicit defer behavior on genuinely insufficient evidence. Preserve this fixture unchanged as a regression and do not tune against its held-out labels.

## Relation to the current local planner

`route_policy.py` is a separate deterministic planner. It rejects missing validated profiles, unsupported complexity/privacy, token/deadline overflow and unavailable/busy/insufficient-memory hardware. There is no default active catalog, retry or automatic fallback. Its `validated` flag is a trusted deployer attestation, not a model-quality test or authentication mechanism. Caller admission must remain authoritative and cannot be inferred from the historical replay or successful GPU loading. Current model evaluation failures do not justify enabling production profiles.
