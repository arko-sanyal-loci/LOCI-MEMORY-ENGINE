# Pinned local Nomic relevance diagnostic

[RESULTS.md](RESULTS.md) separates measured relevance ranking, provisional score fitting, memory heat and verified-outcome confidence trajectories. [REVIEW.md](REVIEW.md) is an independent Codex code/result review. All examples, texts and vectors are synthetic; no real user records are included.

The recorded embedding run used the existing pinned local `nomic-embed-text:v1.5` on Intel/Vulkan at127.0.0.1:11435. Protocol freezes model digest, prefixes, document/query labels, train/heldout split and optimizer before embedding. `results/launch.json` hashes the actual runner/protocol/math snapshot. `semantic_relevance.py` here is the **frozen experiment math snapshot**, not a second live engine implementation; production-candidate helpers are in `loci_engine/semantic_relevance.py`.

`run.py` makes at most two embedding batches from synthetic inputs, requires an idle endpoint and existing exact digest, and refuses an existing results directory. Do not rerun it in this published result directory or retune on the exposed heldout labels. No weights are downloaded and no live index/profile is changed. Copy/freeze a new protocol and output location for a separately approved experiment.

The score fitter reads train query labels only. Heldout retrieval labels are used once for evaluation; they are not a representative real-history benchmark. The monotone logistic map does not improve ordering and is not correctness confidence or a production admission threshold.

To regenerate the chart using the candidate's pure trajectory helper (requires matplotlib):

```bash
python3 plot_results.py --engine-root /path/to/LOCI-MEMORY-ENGINE/loci_engine
```

`results/card-integration-check.json` reuses measured vectors with the repaired CARD, making answering records cold and distractors hot; it is a deterministic integration check, not additional independent embedding/model observations. `results/synthetic-trajectory-examples.json` is illustrative, not a chart of any real person. Byte-context limits are explicitly marked as byte guards; actual token enforcement needs a tested model tokenizer callback.
