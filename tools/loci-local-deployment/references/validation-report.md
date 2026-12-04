# Local validation — 2026-12-04

This is dated evidence, not production approval. Original desktop checkouts remain unchanged. Review fixes are isolated and have not been merged.

## Repository checks

LOCI main review: 290 passed, 8 skipped before Ollama became available. Missing scipy development dependency and lint/public compatibility import fixes staged. Main manifest and documentation parity checks passed. Live RAG rerun against the installed coder and embedding models passed64 tests in9.76s, including the previously skipped endpoint-dependent checks. Full-suite rerun passed298 tests and8 subtests in3.73s, with no skips.

LOCI PR13 review: 286 passed, 8 skipped, one remaining semantic failure (concentrated-harm grade expected >4, observed3). Do not loosen this policy assertion. Arc PR24:141 passed with psutil dependency correction staged. Arc main has a profile-count expectation failure. These versions remain gated.

Laptop LOCI is four commits behind canonical workstation main; originals were not merged or reset.

## Local inference

The pinned CLI helper uses separate Intel BMG G31 Vulkan and NVIDIA RTX5060Ti lanes, not pooled VRAM. Three small Qwen2.5Coder7B repeat samples previously measured median43.29 and86.80 decode tokens/sec respectively. These are narrow synthetic results, not general workload guarantees. Six helper tests and14 routing-policy tests pass. Corrupt-artifact and busy-lane negatives were also checked.

Ollama0.40.20 now runs in two user services, bound to loopback. Cloud features are disabled. Existing Qwen coder GGUF shards were merged and imported as loci-coder:7b; nomic-embed-text:v1.5 was downloaded. Both endpoints return768-dimensional embeddings and generate text. Logs identify the correct discrete GPUs and full13/13 embedding and29/29 coder layer offload. API residency also reports full model VRAM placement; this does not guarantee future requests cannot fall back, so dispatch still needs runtime enforcement.

Three concurrent per-lane probes (arithmetic, JSON extraction, elementary deduction) passed semantic checks on both lanes. JSON output included Markdown fences despite the request for JSON only; strict-format compliance is not established. An earlier clamp response contained correct code but extra prose and reached the128-token limit. Do not mark instruction fidelity complete.

NVIDIA first cold generation took37.67s, versus Intel4.93s; later warm probes were substantially faster. Warm extraction wall latency was0.30s NVIDIA and0.62s Intel, with25 generated tokens. Warm reasoning was0.046s and0.117s respectively. Three tiny tasks are insufficient for production routing calibration or an optimality claim.

## Outstanding gates

Representative coding/retrieval/reasoning evaluation; larger-context and concurrency pressure; timeout/restart/unavailable-backend behavior; active dispatch attestation; validated complexity profiles; larger-model comparisons if justified; installation of this skill with correct owner-local artifacts; compression/recall quality benchmarks. No cloud chat token savings have been measured.

The research corpus must preserve original source records. Heat-aware compression remains experimental until held-out grounded accuracy and retrieval/citation checks meet the requested tolerance. Website and Arc launch work remains behind GPU readiness.

## Additional retrieval checks

Six synthetic question/document pairs covering hosting, TLS, databases, GPU memory, commerce and semantic retrieval achieved recall@1=1.0 and MRR=1.0 on both discrete lanes. This is a tiny, intentionally distinct corpus, not an estimate of real archive accuracy. Embeddings were checked for finite values and768 dimensions.

The SSH reverse tunnel disconnected during the structured-JSON probe. Its result is unconfirmed and must be read from the existing workstation evidence before rerunning. The subsequent larger-context probe did not connect. The skill is installed owner-only on the workstation and its20 tests passed there. Active dispatch enforcement and representative workload validation remain outstanding.

Connectivity restored using an interactive SSH session with reverse forwarding. Both Ollama services remained active. A concurrent 2,654-input-token marker-recall probe returned all three requested markers correctly on both lanes, with valid bare JSON and normal stop: NVIDIA2.48s wall and Intel3.92s wall,39 output tokens each. This verifies one synthetic longer-context case, not general long-context or compression accuracy.

Sequential user-service restart checks passed for both Intel and NVIDIA: each returned Ollama0.40.20 health and a correct42 completion after restart. No established client connections were observed before restarting. This tests service restart only, not reboot, suspend or logout survival.
