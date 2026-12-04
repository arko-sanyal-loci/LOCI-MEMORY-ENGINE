# Synthetic LOCI module ablation pilot

Read [RESULTS.md](RESULTS.md) before interpreting scores. This is a small development diagnostic, not certified human-behavior scoring or a production release. [MODULE-AUDIT.md](MODULE-AUDIT.md) records source connections and gaps. Full eight-condition cell summaries, synthetic outputs, request-reuse origins, residency receipts and deterministic controls are retained in `results/`; `resource-summary.json` counts only unique inference calls.

The public package intentionally excludes a shared real memory database and historical/private user content. `sources/` is recovered from pinned public Git objects rather than maintaining competing live module versions. The synthetic fixtures are not a substitute for verified, consented historical migration.

To inspect deterministic controls and tests (Python3.10+):

```bash
python3 prepare_sources.py --repo /path/to/LOCI-MEMORY-ENGINE --fetch
python3 study.py probe
python3 -m unittest -q test_study.py
```

`--fetch` downloads only the pinned repository commits; omit it if those objects already exist. No model weights are downloaded.

An explicitly launched GPU run requires the exact existing local model and digest in `study.py`, an idle NVIDIA Ollama endpoint at127.0.0.1:11434, and a fresh output directory. It is review-only, has no production tools, and stops without retries if runtime/completion checks fail. Do not run multiple workers on the same lane or relabel a rerun as the recorded baseline.

```bash
python3 study.py run /absolute/path/to/new-results
```

This direct command records endpoint residency but does not launch the separate `nvidia-smi` sampler used in the recorded run. The original monitor was managed outside this script and its sampled output is included as `gpu-telemetry.jsonl`. Results represent only the NVIDIA lane; nomic embeddings, Intel inference, compression, live OAuth and historical data were not exercised. Temperature-zero seeds and reused identical responses are not independent statistical replication. `make_report.py` requires matplotlib and renders the included figure from results/telemetry.
