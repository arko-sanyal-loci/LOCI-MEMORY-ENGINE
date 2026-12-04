# Independent read-only review — relevance and outcome trajectory

2026-12-04. Reviewed current retrieval working tree based on `e5ebb29d15e4379e0c7d43f7766f69278606a199`, synthetic Nomic protocol/code/results/receipts, and opt-in outcome trajectory. No new inference, source/result edits, production data access or service changes. Root reports473passed/8Ollama-skipped/8subtests before the final small retrieval regressions and117 targeted passes afterward; this review did not independently rerun that full suite.

## Findings resolved during review

Latest code resolves revisions before query/heat ranking; ranks lexical or cosine relevance before staging heat; retains cold relevant evidence without a heat-as-confidence cutoff; keeps explicit partition metadata in entity deduplication; and returns whole bounded context facts. The initially observed top-K-before-budget and blank-entity collapse are fixed: pure probes now retain a fitting K+1 record after oversized items and preserve unrelated rows with blank entity IDs. Latest semantic mode rejects missing candidate vectors instead of mixing lexical and cosine scales in one ranking.

Default budget now explicitly means a UTF8 byte guard of four times the legacy token cap, with `token_budget_enforced=False`. An injected counter bounds the returned `context_text` under its reported token units. This avoids the earlier byte-equals-token claim. No actual model tokenizer is tested here; the callback's correctness is a trusted integration dependency, and the bound does not include a caller's additional question/system/tool wrapper. Consumers selecting raw rows instead of using `context_text` can bypass the guard.

## Remaining scope and integration limitations

- Storage query preselection ranks lexical overlap before heat while preserving the existing namespace/source_actor SQL filters. This fixes cold keyword evidence starvation but is not a semantic index: paraphrase-only relevant rows can still be omitted before CARD. `candidate_pool_may_be_incomplete=True` is necessary and should remain visible.
- Namespace/actor filters, row owner labels and entity partition keys do not authenticate an end user or establish current consent. Legacy optional shared-pool access is unchanged. Do not describe this patch as live Google identity/tenant integration or a completed canonical database migration.
- Latest-version resolution depends on explicit entity and timestamp metadata already supplied. Storage's active-fact supersession is separate; this patch does not infer entities/revisions from arbitrary session text or hydrate every structured legacy representation automatically. Semantic mode also requires supplied compatible vectors; legacy `embedding_ref` alone is not a hydrated embedding.
- Existing module-level SessionIngester comments still describe heat-descending routing and source actors seeing “own context” or an omitted-filter shared pool. The updated method doc is more precise. Treat those older module comments as architecture history, not proof of authenticated user isolation or the current ranking contract.
- Positive cosine is a ranking signal, not sufficient factual support or a relevance probability. Irrelevant embeddings may have positive cosine. No-answer/low-relevance thresholds, duplicate conflicting IDs and resource behavior on large source tables need broader validation. SQL ranking invokes a Python lexical function over eligible rows; bounded output is not an indexed-query performance guarantee.

## Nomic experiment: what the receipts support

Launch hashes match protocol/run/frozen arithmetic module. Results contain24 finite768-dimensional vectors:16 synthetic documents and8 synthetic queries, produced in two batches on the configured Intel Ollama endpoint with the pinned digest. Both receipts report full model VRAM residency. Prefixes are explicitly `search_document: ` and `search_query: `. These are observed local embedding receipts, not a generation/behavioral-quality test.

Four development queries give64 document pairs; four held-out queries give another64 dependent pairs in the same16-document synthetic English corpus. Held-out MRR1.0 and NDCG@3≈0.94754 demonstrate this corpus's ordering only. Independently verified that the fitted monotone map changes no cosine ordering.

The fitted scale is weak: held-out Brier0.057218 versus the constant training-prior baseline0.058594 (positive rate1/16). Actual held-out mapped scores lie around0.06138–0.08625. Thus the map mostly represents a sparse-label prior and is not validated correctness confidence or deployment-ready probability. Sixty-four pairs are not64 independent queries; four held-out queries provide no broad reliability guarantee. Do not promote the attractive ranking numbers as a personal-confidence or token-compression validation. The latest module adds numeric guards/lexical/prefix helpers after the frozen experiment; its recorded metrics belong to the frozen source copy, not a new model run.

Existing unprefixed880-chunk corpus embeddings must not be silently mixed with this prefixed scheme. Preserve digest, dimensions, task prefix/version, normalization and per-record provenance in the canonical index. A future authorized migration needs an isolated shadow build from eligible canonical originals, source/count/hash correspondence, consent isolation, cutover verification and retirement of old writers; the formatter neither performs nor authorizes that migration. Avoid another competing live database.

## Outcome trajectory review

The opt-in helper preserves the existing source-agreement EMA, uses explicitly externally verified task outcomes and exact principal/workspace/task/subject-kind/revision grouping, rejects duplicate/mixed bindings, excludes future outcomes at each chart time, and computes separate decayed positive/negative evidence with positive Beta priors. Unknown evidence stays prior/unestimated. Scaling and disclosed nextafter endpoint adjustments keep finite returned confidence strictly between0and1; representational adjustment is not a policy cap. Aggregate/time overflow rejects explicitly, and model uncertainty is labeled uncalibrated. Earlier independent trajectory+existing-tau checks passed75 tests.

A verified flag/reference is an admission contract with a trusted caller, not proof that an external check really occurred. Correlated outcomes, subjective relevance/weights and decay require held-out calibration. Revocation and authorization remain external policies; no chart value, confidence increase, relevance score or hardware staging decision may grant access or automatically enable a faster workflow. LVC's0-valued invalidity marker remains distinct from this correctness trajectory.

## Conclusion

This is a reviewable deterministic retrieval correction plus bounded synthetic relevance evidence, not completed live recall, calibrated judgment, index migration, all-repository integration or production admission. Preserve the original failed pilot, pin the final source tree, regenerate its manifest and complete combined checks. New held-out generation tests should evaluate candidate inclusion, prompt inclusion, current-source correctness and permission failures separately; no further repeated inference on exposed fixtures is needed to establish the diagnosed selector defects.
