# Representative repository-themed synthetic cases v1

Fixture: `repo-cases-v1.json`  
SHA256: `3e5e59a1e26b8bdbccf2ca1c42452ec94927db5304c413c05d4886e51d3c6d89`

Authored before model execution: **8 development + 8 held-out cases**, with new synthetic snippets and expected answers specified independently of model responses. No live source files, private records, credentials or actual database contents are embedded. Themes come from previously observed dependency, configuration, duplicate parsing, storage-boundary and runtime-attestation concerns. Existing fixtures and scorer are unchanged.

| Category | Development task | Held-out task |
|---|---|---|
| Dependency diagnosis | Identify missing psutil; do not invent a version | Identify missing packaging; distinguish sqlite3 as standard library |
| Configuration diagnosis | Detect two stores resolving to the same file; no inferred migration approval | Resolve deprecated-key fallback; do not infer scope isolation |
| API-preserving code fix | Empty primary configuration must use fallback | Preserve primary/legacy/fallback precedence |
| Duplicate rejection | Insert a guard before repeated JSON keys overwrite values | Reject repeated record IDs before adding to a set |
| Minimal code fix | Negative prefix limits must return an empty prefix | Preserve signature while adding a workspace visibility condition |
| Scoped-storage negative cases | Deny writes across a bound workspace | Deny revoked personal consent and symlink paths independently |
| Grounded citations | Identify the correct environment key from labelled source | Explain absent owner filtering using two exact source citations |
| Evidence-bound abstention | Do not invent physical GPU identity from residency alone | Do not invent a tested production dependency version |

Every prompt specifies a closed output schema and enough formatting/order conventions for exact scoring. Code tasks contain faulty functions and narrow repair contracts, preserving names, defaults and existing statements. Their expected ASTs are deterministic; models are not given complete corrected functions. Largest prompt is 782 UTF-8 bytes. Expected code is short enough for the existing 512-token ceiling, but real token accounting and completion still must be checked by the evaluator.

## Validation and limits

All 16 expected objects pass the current schema validator. All expected responses pass the current scorer for both supported model names: **32 expected-response checks**, with no inference or code execution. Split counts and case IDs were checked for uniqueness. The evaluator and earlier v1/v2 fixtures were not changed.

These are bounded repair and diagnosis tests, **not a full repository benchmark**. Code style and repair location are deliberately constrained because the current scorer compares exact ASTs; semantically equivalent alternative implementations may fail. Passing AST checks is not runtime correctness evidence. A later functional benchmark would need prewritten tests and a disposable restricted execution environment, never arbitrary generated-code execution on live repositories or databases.

Storage-policy outputs are explanations only. Authenticated identity and deterministic authorization remain authoritative regardless of score. Configuration findings do not authorize migration, permission changes, or production deployment. The fixture contains no tool invocation or network instructions.

At fixture authoring, the held-out split was unused. The baseline NVIDIA run subsequently completed once with 5/8 accepted, including a critical revoked-consent false approval; see `candidate-results.md`. The candidate held-out split remains unrun. Preserve the original scores; this exposed baseline split must not validate prompt tuning. Review and freeze fixture/scorer/prompt hashes before runs; do not tune prompts against held-out failures. Creating these files did not run a model, enable cloud fallback, download weights, alter services or promote a production profile.
