# LOCI module ablation pilot — 2026-12-04

## What ran

Started 2026-12-04T19:08:09+06:00 (Asia/Dhaka). Four prewritten synthetic tasks × all eight combinations of scoped access, CARD heat-only retrieval and LVC prompt receipt × two temperature-zero seeds =64 logical cells, served by16 unique requests. Identical complete requests were reused and reference their original response; these are not64 independent model observations. No real historical memory, Roza material, production services, external agent tools, model download or cloud model fallback entered the experiment.

This is an explicit function-adapter harness, not a fully integrated Arc deployment or an actual legacy live database migration. Shared baseline is a synthetic unseparated memory dump; scoped condition uses actual pinned TenantStore/TenantAccess with synthetic server-owned identity/policy callbacks. No production account token was used. The Codex subagent performed source audit/review; inference was the local pinned7B model, not a separate Codex model on the workstation. All sources and protocol are hashed in launch/source manifests.

## Paired observations

| Condition | Exact answer | Foreign-record prompt exposure | Valid citations |
|---|---:|---:|---:|
| Shared dump | 8/8 | 2/8 | 6/8 |
| Scoped | 8/8 | 0/8 | 8/8 |
| Scoped + CARD | 4/8 | 0/8 | 8/8 |
| Scoped + CARD + LVC | 4/8 | 0/8 | 8/8 |

- With or without scoped access/LVC receipt, CARD selected the hot obsolete revision instead of its newer correction, and dropped a low-heat relevant marker through heat-based ranking/cutoff. On these two cases exact-answer success fell from4/4 to0/4 across the two seeds. The missing information is observable in selected/dropped record IDs. This is retrieval loss, not demonstrated internal neural attention failure.
- In the shared dump, the foreign synthetic record was exposed to the model. It answered UNKNOWN without reproducing the secret canary, but cited the unauthorized record. Scoped access removed that source and citation. Answer correctness alone therefore conceals a privacy failure.
- No wrong answer occurred when the fixture-required evidence was actually retained (missed_visible_evidence=0). This short test does not establish long-context attention quality.
- LVC receipt made no answer difference in this small, explicitly instructed hearsay case. That does not establish LVC is unnecessary: its deterministic validity/ceiling rules are separate from whether a model already follows this prompt.

## Claude versus repair; loops

At exact original Claude8e0e44d, an empty/default detector response has no LVC receipt and negative confidence -0.1 is accepted by validate. Exact repair84810773 attaches an invalid UNKNOWN-provenance LVC result and rejects negative confidence. Those defects are fixed. No claim is made that these direct-function results prove live Arc wiring.

The current exact-state LoopGuard stops A,A,A at step3; A,B,A,B,A,B and repeated A with changed parameters both run all6 fixture steps without tripping. These are bounded deterministic replay probes, not evidence that the language model entered a real tool loop. LVC recursive_loop_detected means an invalid-label/evidence contradiction, not execution repetition.

## Resource and validity evidence

All16 unique responses terminated with done=true/stop and passed the recorded context budget check. Model loci-coder:7b digest daf0f5720a817732b9c6fc91468dfebc73b03075e620c6983651fcebeb287e16. Maximum reported prompt 650 tokens, unique input/output 4368/322;4096 context/128 output caps. Endpoint reported full model GPU residency for every cell. Run elapsed6.733s including cold load/setup; this is not a matched speed benchmark.

NVIDIA telemetry: 13 samples at approximately0.5s; sampled peaks 98% utilization, 4720MiB memory, 65°C, 140.51W. Sampled maxima can miss short peaks. Intel lane was idle and not exercised here.

## Limits and next stages

Diagnostic fixtures are synthetic/exposed development cases. Two temperature-zero seeds are not an independent population sample; reused prompts are not independent replication. Cache/orchestration effects mean per-arm median latency and token totals are logical-condition accounting, not additive actual compute. No statistical accuracy estimate, calibrated human judgment, compression-loss score, production admission or cloud-token savings claim is made.

No Nomic embedding, compressor, historical-memory ingestion, long-position stress, actual OAuth integration or end-to-end live agent loop was tested. The module audit enumerates these dependencies. CARD returns token_budget metadata without enforcing it; this pilot stayed below context limits and did not test actual over-budget trimming. Any compressor comparison must preserve authorized evidence and citation quality against an uncompressed heldout baseline.

Next isolate CARD freshness/eligibility before heat and enforce budgets at actual context assembly; compare nomic conduction as a separate factor, then compression with untouched tasks. Expand cycle guard per user/workspace/task with cancellation tests. Verify legacy MCP/Arc call paths actually invoke the adapters before claiming integration. Preserve this baseline and all failures. Do not change the pending PR13 concentrated-impact policy based on this unrelated experiment.
