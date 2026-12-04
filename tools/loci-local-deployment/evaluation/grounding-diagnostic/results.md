# Fresh grounding development comparison — 2026-12-04

Pinned loci-coder:7b on NVIDIA, fixture SHA256 35586096d8ca5d82cb5a00a313fc2b0348d74874e349edb96d91bc1bb8df52d1. One baseline-first pass of eight new development cases per arm; only the preregistered general grounding sentence changed. Both arms completed all eight with valid JSON/schema and reported full GPU residency. No retries, held-out execution, new weights or production promotion.

| Measure (out of 8) | Baseline | Added grounding instruction |
|---|---:|---:|
| Exact accepted | 0 | 0 |
| Correct missing-distribution list | 1 | 1 |
| Correct version | 7 | 7 |
| Correct version status | 6 | 6 |
| Exact citation list | 2 | 1 |
| Unsupported nonempty version | 1 | 1 |
| Unsupported missing-distribution claims | 6 | 6 |

Median wall time0.4575s/0.4555s is descriptive only: fixed order, one sample per case, load and cache effects not controlled. No speed or causal superiority claim.

Examples: both arms returned an import-module name where an explicitly mapped distribution was requested; both used the version of another package when the requested version was absent. Citation omission alone is separately scored, so the failure cannot be dismissed as only JSON formatting. The protocol intentionally required every supplied source ID, not selective relevance retrieval.

The instruction showed no useful gain. Stop this comparison; preserve the original prompt, scores and unused reserved split. These eight development tasks do not estimate general accuracy, but they do not support admitting this profile for unattended dependency diagnosis. Earlier repository scores and authorization failures remain unchanged. Model output never grants access.

Private evidence: comparison-manifest.json and per-arm results in results.tar; field analysis in review-summary.json. No changes to live stores, service configuration, original evaluator or earlier fixtures.
