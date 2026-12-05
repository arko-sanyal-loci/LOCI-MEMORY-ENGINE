# Froge workstation evidence: baseline and format tuning

Review-only. Parent: Path Broker `79d68c13cb275c867ebaebaab39b208ffb7d4eb7`.
These receipts contain only synthetic case names, local-run timings and aggregate
scores. The same model SHA ran on both cards; this is not a small-versus-large model
comparison. See the [PDF](Arc-GPU-and-Reconciliation-Evidence.pdf) for the scoped
release review, tested claims, source revisions and receipt checksums.

| Measure | Baseline | Paired format holdout |
| --- | --- | --- |
| Verified physical GPU placement | 8/8 | 16/16 |
| Raw exact / valid output | 0/8 | 0/16 |
| Canonical correct (known terminal marker only) | No retrieval 2/4; curated 0/4 | Control 2/8; grammar 8/8 |

The matched holdout keeps prompts, weights, pipeline, and case/device pairing
fixed, and varies only the grammar flag. The grammar arm is not a ranking or
latency win claim. It narrows decoding to a supported set, while the runtime still
prints a known trailing marker. Cut away only that exact marker at the parser
boundary, never search arbitrary prose for a plausible label. Proposed
release behavior should reject unknown envelopes and keep the raw failure receipt.
This does not establish quality on tasks outside the four synthetic cases. No
weights changed; no live job acquired platform credentials or another profile's data.

## Reproduce locally

1. Use the same committed source and installed artifact pins shown in
   `gpu-receipts.jsonl`. With the installed local-deployment skill and exact
   conforming workstation, ensure no existing worker owns the devices.
2. Set `BASE` to the repo root and `SKILL` to the installed skill root. In an
   owner-only scratch directory, run the baseline with
   `PYTHONPATH="$BASE" python3 "$EVIDENCE/measure_gpu.py" "$SKILL" "$BASE"`.
   No raw answer text is kept in the public receipt.
3. In that scratch directory, copy the installed helper as `tune_runner.py`
   and apply `tune-runner.patch` to the copy of `run_local.py` (for example
   using `patch tune_runner.py < "$EVIDENCE/tune-runner.patch"`). Never patch the
   installed runner. Validate the resulting helper digest against the holdout
   header. Run `python3 "$EVIDENCE/tune_holdout.py" "$SCRATCH" "$SKILL/references/runtime-artifacts.json"`.
   The holdout stores synthetic prompts/error details locally; do not publish
   them unless reviewed and needed.
4. Pin backend/model digest, verified physical placement, exact attempt and
   no fallback in a trusted receipt before production release. This run verifies
   a separately pinned model artifact, not a runtime attestation field.

## Proposed excellence gate

Before promoting Froge from review-only, compare the exact same cases across
a representative, held-out real-code suite. Check pass rate through independent
tests, valid output schema, abstention on incomplete input, and exact source
citations. Target >=90% task pass and >=99% valid API envelopes across >=100
approved cases spanning real specialties; reject any critical permission or
data-leak regression. Record uncertainty and per-specialty failures, p50/p95
elapsed, peak VRAM under controlled conditions and absence of fallback. Require
no regression to the stronger approved baseline and verify larger contexts,
cancellation and scope revocation. Thresholds are proposed, not achieved.

Do not fine-tune for a shell/CLI response envelope. If verified semantic errors
persist after the runtime and data contract are correct, first build a licensed,
deduplicated and consented train/validation set separated by project and time
from the held-out set. Train a separate adapter, compare to the unchanged
base with the exact same harness, retain a rollback artifact, and seek
explicit promotion. No automatic training or promotion from live user jobs.
