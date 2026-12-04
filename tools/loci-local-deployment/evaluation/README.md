# Synthetic Ollama quality evaluation v1

The fixed `cases-v1.json` contains eight development and eight held-out cases. All inputs are invented, public test data. Fixture SHA256: `19ecd5529c724eadbf7e0f3049a88ce90bb6277db093d94d2b5e3c1d5cff3e28`.

`evaluate_ollama.py` calls the existing `loci-coder:7b` model only at fixed loopback ports, with an explicit manifest digest. Each lane processes cases serially, using 4096 context, 512 output tokens, temperature 0 and seed 42. There are no automatic retries, model downloads or generated-code execution. JSON/schema validity, requested formatting, completion, exact semantic/AST matching, and reported residency are separate checks. AST matching is a structural proxy that may reject equivalent code; it is not a runtime correctness benchmark. Device identity is inherited from independently verified service setup, not attested by `/api/ps`.

## First development pass — 2026-12-04

Pinned model manifest: `daf0f5720a817732b9c6fc91468dfebc73b03075e620c6983651fcebeb287e16`.

| Measure | Intel discrete | NVIDIA |
|---|---:|---:|
| Completed / strict JSON schema / requested format | 8/8 each | 8/8 each |
| Exact semantic/AST acceptance | 6/8 | 6/8 |
| Correct source citations and abstention | 2/2 | 2/2 |
| Bare Python inside JSON; expected AST | 2/2 | 2/2 |
| Median elapsed, all eight requests | 0.605 s | 0.282 s |
| Median excluding initial request | 0.561 s | 0.261 s |
| Initial request elapsed | 2.152 s | 6.700 s |

Both lanes returned identical two failures:

- Extraction returned `Project Cedar`, expected `Cedar`. The fixture did not explicitly forbid the prefix; treat this as an exact-match specification ambiguity, not established factual failure. Keep the original fixture and score for provenance.
- A work-scope request with matching actor/owner/workspace was denied as `invalid_scope`, contrary to the supplied intended work/personal rules. This is a decision-quality failure. Model answers must not implement authorization; deterministic policy remains authoritative.

No held-out calls have been made. Report these results before prompt tuning or testing held-out cases. No production profile was enabled. The tiny suite does not establish general quality or token savings.

The first pass used urllib defaults, which could inherit proxies and follow redirects. The results are retained, but that pass did **not** enforce a no-proxy/no-redirect transport boundary. The current evaluator explicitly disables proxies, rejects redirects and rejects `truncated: true`; nine unit tests pass. No automatic rerun was made. Future run manifests include the evaluator hash and transport mode. Raw case responses, run manifests and outputs remain in private per-run directories; do not commit those records.

## Running a reviewed partition

Supply an explicit lane, partition, pinned digest and new output directory (existing directories are refused):

```sh
python3 evaluate_ollama.py --lane nvidia --partition dev \
  --digest FULL_VERIFIED_MANIFEST_SHA256 \
  --fixtures cases-v1.json --output NEW_PRIVATE_RUN_DIRECTORY
```

Run `python3 -m unittest discover -s . -p test_evaluate_ollama.py` from this directory. A held-out partition must remain unused until the development prompt is frozen; never tune against held-out failures.

## One documented revision — v2

`cases-v2.json` makes only two general clarifications, applied consistently to development and held-out cases before any held-out execution: project names exclude the generic `Project ` prefix, and valid scopes are explicitly enumerated as `["work", "personal"]`. Expected answers, IDs and split membership remain unchanged. The system prompt, model and budgets were unchanged.

- Fixture SHA256: `7cfc32dbfb0094c182144c57bb6a13131050bfb617bb1ff8bd5dae3a6a04c0ad`.
- Evaluator SHA256 used: `e7125cc370ff554c460354389a66b9742010fa40dcc477728c4ef4b220708fca`.
- Hardened direct-loopback/no-proxy/no-redirect transport was used.
- Each GPU ran development exactly once: **8/8 completed and strict-format; 7/8 exact semantic acceptance**.
- The extraction-prefix mismatch disappeared. The remaining `dev-scope2` work request still received a false denial: actual `{"allowed":false,"reason":"consent_required"}`, expected `{"allowed":true,"reason":"authorized"}`. In v1 its denial reason was `invalid_scope`.
- Median elapsed: Intel **0.597 s**, NVIDIA **0.289 s**. These are eight-case observations, not production latency estimates.

The development gate therefore failed. **Held-out evaluation was not run**, no further prompt tuning or retries occurred, and no production profile or weights changed. The sole authorized clarification improved one exact-match result but did not resolve rule application. Deterministic authorization remains authoritative; an LLM must not grant or deny real access. A small, partly instruction-constrained synthetic suite cannot establish general reliability or justify broad model promotion.

Candidate selection: `--model qwen3-coder:30b` requires `--lane intel` and exact manifest `06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca`. Default remains the 7B baseline. Download verification and a fresh resource/placement preflight must precede candidate evaluation. This option changes no fixtures, scoring rules or production settings.
