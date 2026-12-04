# Nomic relevance and separate outcome trajectories — 2026-12-04

## Measured local embedding run

Pinned `nomic-embed-text:v1.5`, SHA256 `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`, measured768dimensions. Intel Ollama11435, Vulkan BMGG31; runtime log reports13/13layers offloaded and endpoint reports335743549bytes model/GPU residency. Two batches:16 synthetic eligible documents and8 queries; document/query prefixes per [Nomic model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5). No real private historical memory, cross-user embedding, download or cloud fallback. Protocol/source hashes recorded before generation; no retries. Batch walltimes0.556557s/0.055750s; total0.654734s including small fitting/evaluation. These are short embedding calls, not a general throughput benchmark; Intel hardware utilization was not sampled.

Four training queries produce64 labelled query/document pairs. The fixed monotone logistic fit uses only those labels; four frozen heldout queries evaluated once. Heldout direct-answer MRR=1.000000; NDCG@3=0.947544. Direct-answer record ranks first4/4. Tiny synthetic English data; not an accuracy estimate for real personal histories, multilingual queries, contradictory sources or production admission.

## Arithmetic and what it means

`s(q,m) = dot(q,m)/(norm(q)*norm(m))`, using the correct task-prefixed768D vectors.

`R(s) = 1/(1+exp(-(a*s+b)))`; measured development fit `a=0.965962970`, `b=-3.129822871`. This monotone transform leaves cosine ranking unchanged. The coefficient file is an experimental artifact; it is not automatically installed as a production threshold or a truth probability. Heldout binary-relevance Brier=0.057217997, versus constant-prevalence baseline0.058593750. This modest diagnostic scale fit does not certify calibration; a generic0.5cutoff would be inappropriate. Ranking and threshold calibration are separate tests.

Heat is the relevance/value-guided staging/activation signal; correctness confidence is not heat. The repaired CARD no longer compares heat against a misleading min_confidence field. It resolves current same-entity versions, uses explicit lexical or actual cosine query relevance before staging heat, and rejects incomplete vector pools rather than mix lexical and cosine scales. Confidence metadata is not used to erase cold records. Canonical `heat.py` remains the authority for hyperbolic evidence decay and VRAM/RAM/cold-NVMe tier labels; no new physical paging/allocator or LVMA tier was introduced.

A deterministic integration check reuses the measured heldout vectors with the repaired CARD, deliberately making the answering documents cold and distractors hot: directly answering source remains first4/4. This checks selection only, not a new model answer run or independent heldout replication. A post-hoc adversarial heat sensitivity comparison with the original CARD picks a direct answer first0/4 versus4/4 after repair under this deliberately cold-answer/hot-distractor setup. These exposed-label sensitivity fixtures are not independent heldout validation. Byte context guards are explicitly labelled and not certified token counts; actual model-token enforcement needs the exact tokenizer callback and consumers must use returned context_text.

## Confidence is a separate time trajectory

The opt-in helper in existing `tau_gate.py` uses separate exact principal/workspace/task/subjectkind/revision groups for `self_agent` and `user_claim`. Only externally verified correct/incorrect outcomes enter it; source agreement or a model's assertion is insufficient. The helper validates receipt metadata but does not authenticate its real-world truth. No outcome means an unestimated prior, not invented certainty.

`E+(t), E-(t) = sum(relevance_i * weight_i / (1 + (t - observed_time_i)/tau))` separately for verified correct/incorrect events.

`C(t) = (a0 + E+(t)) / (a0 + b0 + E+(t) + E-(t))`, with positive priors `a0=b0=1`. This is strictly between0and1 mathematically for finite observations. Stable arithmetic plus disclosed representational endpoint handling preserve that numerical convention. Beta-model standard deviation is returned, not a calibrated error guarantee. The graph examples are synthetic, not measurements of Arko/Roza or claims about consciousness/self-awareness.

Unknown source provenance, invalid judgments and revoked permission remain separate states; an invalidity marker of0 is not a belief-confidence estimate. No whole-person score or moral label is computed. Existing source-agreement ConfidenceTracker remains unchanged and explicitly distinct. No persistent profile, new competing database, automated workflow-speed admission, consent shortcut or access grant is created. Faster workflow still requires task-specific heldout quality/runtime evidence and fresh authorization.

## Migration and remaining limits

Legacy `rag/embeddings.py` currently sends unprefixed texts. Its existing index cannot silently mix with the new query/document-prefixed scheme. Canonical per-user model/prefix/dimension versioning and verified re-embedding/cutover remain pending; no live index was changed. Current `SessionIngester` gains query-aware lexical preselection before its bounded candidate limit, retaining existing namespace/actor filters. Those labels are not user authentication, and lexical preselection still cannot guarantee finding paraphrase-only matches beyond the candidate limit. The result explicitly marks candidate-pool incompleteness; actual scoped vector-store integration remains required before deployment.

The user used “LVMA”; current repository code names cold NVMe storage. No unverified new tier mapping or synonym was configured. Existing PR13 severe-impact policy choice remains unchanged and unrelated to these relevance/confidence fixes.
