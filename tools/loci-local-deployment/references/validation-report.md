# Local validation — 2026-12-04

This is dated evidence, not production approval. Original desktop checkouts remain unchanged. Review fixes are isolated and have not been merged.

## Latest readiness decision

This section supersedes older progress counts below; earlier entries remain historical evidence.

- PR20 review contains 60 offline runtime tests, 17 evaluator/staging tests and 17 tenant-storage tests, all passing locally. GitHub CI now explicitly runs the runtime and evaluator suites on Python 3.11/3.12; storage checkpoint `0555c8a6` passed both workflow runs. These suites do not authenticate application users or establish model quality.
- Arc profile tests were corrected in isolated draft PR30 using synthetic fixtures. CI passed on Python 3.11/3.12 at `f29dfa381d877f24bfe7cc2a0077c76d9e3709b2`. It is not merged; the older main failure remains historical baseline evidence.
- Qwen3-Coder 30B Q4_K_M passed complete download/hash checks and Intel full 49/49-layer offload at context 4096. This establishes bounded load feasibility, not production readiness.
- Initial eight-case development: candidate 8/8 versus baseline 7/8. Repository-themed development: candidate 6/8 versus baseline 8/8. Baseline repository held-out: **5/8, including a critical revoked-consent false approval**. Production admission for these task classes failed. Preserve failures without tuning the held-out set. See `../evaluation/candidate-results.md` for exact errors, versions and timings.
- Authenticated tenant routing, live migration, per-operation personal grants, compression accuracy and broad workload/context/failure validation remain incomplete. No default production profiles are enabled. Successful tests of the storage substrate do not establish end-to-end isolation.
- Updated helper code is staged in the review repository. Do not assume an older installed skill copy matches it; compare pinned source/config versions before use and stage upgrades without overwriting installed files.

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


## Structured CLI completion checkpoint — 2026-12-04

The previous raw prompt path could return an unfinished stub. Explicit Qwen ChatML framing now uses119 UTF-8 overhead bytes within the reserved128. A plain timing-counter guard was rejected during development: verbose formatting differed, and a128-token cap can report127 evaluated tokens. Plain generated text cannot establish a trusted stop event.

The b12969 helper now requests structured JSONL, disables context shifting, verifies exact backend EOG events and token-budget progression, matches the locally pinned physical PCI address and full layer placement, and separates generated text from transport markers. Missing/ambiguous/malformed/spoofed protocol evidence fails closed. The route wrapper requires this completion receipt. Sources are linked in `scripts/cli_events.py`.

The60-test skill suite passes. New owner-only workstation staging, preserving installed helpers/configuration, passed four live calls: one128-token request and one8-token request on each discrete lane. Both128 calls terminated with23 sampled tokens including EOG,105 remaining, and verified full placement. Intel measured2.136s helper wall time and43.21 decode tokens/s; NVIDIA1.941s and86.50 tokens/s. Both8-token calls refused capped output and emitted zero stdout. These are paired development probes, not representative quality estimates.

Both completed responses still used Markdown fences despite the explicit no-Markdown instruction. Raw Python AST validation therefore failed. Code inside the fences matched the requested clamp function, but no automatic fence stripping or quality promotion occurred. Production routing profiles remain disabled pending strict output contracts and representative held-out evaluation. No model weights, live databases, running services or production profiles were changed by this checkpoint.
