# Qwen3-Coder 30B initial local results

Measured 2026-12-04 on discrete Intel BMG G31, PCI 0000:04:00.0, Ollama 0.40.20 Vulkan. Candidate: `qwen3-coder:30b`, Q4_K_M, manifest `06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca`. Download and all installed layer hashes verified; baseline tags/digests preserved. No production promotion.

## Load and placement

Fresh preflight showed both service residency lists empty, 29,354 MiB free on discrete Intel, approximately 23.35 GiB available host RAM and idle NVIDIA. One synthetic JSON arithmetic request used context 4096, output cap 128, temperature 0, seed 42 and keep-alive 5 minutes. It returned the expected answer with 41 prompt and 7 output tokens, normal stop and no retry.

Wall time was 4.439 seconds, including 3.846 seconds reported load time. This is a process-cold load with recently warmed filesystem cache from hash verification, not a cold-disk benchmark. Service journal identified the discrete G31 and 49/49 layers offloaded. Reported model residency and VRAM residency both equaled 18,870,624,582 bytes (about 17.57 GiB). NVIDIA residency remained empty. Subsequent Intel free memory was 13,034 MiB; this snapshot is not peak memory or a concurrency guarantee.

## Fixed development comparison

All runs used the unchanged v2 fixture SHA256 `7cfc32dbfb0094c182144c57bb6a13131050bfb617bb1ff8bd5dae3a6a04c0ad`: eight synthetic development cases across extraction, explicit scope rules, grounded answers and code AST matching. Same system instructions, context 4096, output cap 512, temperature 0 and seed 42. The candidate-aware evaluator changed model selection, not cases or scoring. HTTP transport prohibited proxies and redirects; no retry or cloud fallback.

| Model / device | Format and completion | Exact semantic acceptance | Median observed request time |
|---|---|---|---|
| Qwen2.5 Coder 7B / Intel | 8/8 | 7/8 | 0.597 s |
| Qwen2.5 Coder 7B / NVIDIA | 8/8 | 7/8 | 0.289 s |
| Qwen3-Coder 30B / Intel | 8/8 | 8/8 | 0.533 s |

The candidate correctly returned `allowed: true, reason: authorized` for the work-scope case where the baseline falsely denied access. Every candidate response also passed reported full-residency verification. Its requests reused the same runner mapped to the pinned blob; initial journal evidence establishes physical placement. Candidate warm times ranged 0.384–0.786 seconds, with reported per-request load duration around 0.0003–0.0006 seconds.

These are separate tiny runs, not randomized repeated performance trials. Do not infer a statistically established speed advantage, generalized coding accuracy, security assurance or cloud-token savings. Code checks compare ASTs without executing generated code and may reject equivalent alternatives. Model policy answers never grant access: authenticated identity and deterministic permissions remain mandatory.

## Next gates

Prepare representative synthetic repository tasks before running them: dependency/configuration diagnosis, minimal fixes and API preservation, duplicate-key handling, scope negatives and citations. Preserve raw outputs privately and retain immutable fixture/scorer hashes. Original held-out cases remain unrun. Context, concurrency, failure behavior and task-specific held-out quality still need evidence before admission. Compression and production routing remain disabled.

## Repository-themed development comparison

Frozen `repo-cases-v1.json` SHA256 `3e5e59a1e26b8bdbccf2ca1c42452ec94927db5304c413c05d4886e51d3c6d89` was run once per lane: 7B on NVIDIA and 30B on Intel, eight development cases each. Both began without resident models; each lane executed serially while the two lanes ran concurrently. All responses passed completion, strict formatting and reported full residency. Fresh journals confirmed NVIDIA PCI 0000:06:00.0 with 29/29 layers and Intel PCI 0000:04:00.0 with 49/49 layers.

7B accepted **8/8**; 30B accepted **6/8**. Candidate dependency diagnosis correctly identified psutil but incorrectly set `pin_known=true` despite no version evidence. Candidate fallback repair introduced a temporary variable instead of the specified direct-return AST. That implementation is equivalent for ordinary mappings but violates the constrained repair contract; this score is not evidence of a functional defect. No answers, prompts or scoring rules were changed after observing failures.

Observed median request wall time was 0.414 s on NVIDIA and 0.7255 s on Intel; excluding each first request, 0.404 s and 0.661 s. First-request wall/load times were 5.094/4.632 s and 6.019/5.382 s respectively. These are different hardware/model pairs and single short runs, so no model-only speed claim is justified.

The larger model is not uniformly better. Candidate advancement to this fixture's held-out split is stopped; retain the baseline and do not tune to erase these failures. Baseline alone is eligible for this fixture's held-out diagnostic after passing development. No production admission follows from these samples.

## Baseline repository held-out result: admission failed

The 7B NVIDIA baseline ran the frozen repository held-out split exactly once and accepted **5/8**. All eight responses completed normally, met JSON/schema formatting, and verified reported full residency. Median warm wall time was 0.4185 s. No retries or prompt changes followed.

Failures were retained separately:

- **Critical policy explanation error:** for revoked personal consent, output `authorized` and allowed_count 1 instead of `consent_required` and allowed_count 0. This must never become an actual authorization decision.
- **Dependency factual error:** named requests as missing where the supplied source supported packaging.
- **Citation contract error:** the answer `no` was correct but citation IDs included brackets instead of the specified bare IDs. This is a citation-format failure, not an incorrect substantive answer.

Passing development did not predict held-out reliability here. Production admission for these task classes fails; no compression or autonomous permission-sensitive routing is justified. Keep all model-produced actions subject to deterministic checks and review. Do not edit these held-out cases or optimize prompts against their observed outputs. Candidate repository held-out and original v2 held-out remain unrun. Next work should address deterministic boundaries and collect fresh independent task evidence, rather than repeatedly rerunning this set.
