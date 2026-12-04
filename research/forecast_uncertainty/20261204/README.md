# Forecast uncertainty diagnostic

Read [RESULTS.md](RESULTS.md), [MATH-REVIEW.md](MATH-REVIEW.md) and [REVIEW.md](REVIEW.md) before interpreting the chart. All series are synthetic. Evidence support is not calibrated prediction probability; +/-2model-SD is not a95% prediction interval.

The actual helper is in `loci_engine/tau_gate.py`. `sources/` here is the immutable exact implementation snapshot used by this recorded experiment, checked against protocol hashes, not a separate live engine. Final protocolv2 adds source numeric-receipt disclosures without changing model formulas/labels/parameters; it reruns the same exposed diagnostics for provenance verification. The pre-receipt v1run is retained outside this public result package, and its protocol hash is linked by v2.

`evaluate.py` selects a timescale using training chronological origins, then evaluates the fixed test portion once for that source snapshot. Its discrete synthetic protocol uses integer horizons only. Do not infer behavior for a modified protocol with fractional indexes. Do not rerun into the recorded `results/` directory: the evaluator refuses existing target-record output. There is no network/model call, private input or real authorization service.

`plot_results.py` recreates the illustrative graph from the frozen pure helper and requires matplotlib. It writes the figure and synthetic plot-example JSON. Code and test results are pinned by the Git checkpoint and protocol source hashes.
