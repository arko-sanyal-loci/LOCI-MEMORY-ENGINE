# Single candidate feasibility: Qwen3-Coder 30B

Checked 2026-12-04. This is an explicitly bounded comparison candidate, not a conclusion that larger models are necessary or better. Existing v1/v2 fixtures and evaluation records remain unchanged. The small scope-rule failure alone does not justify broad promotion; representative repository coding tasks are still required.

## Candidate and provenance

The official `qwen3-coder:30b` tag is Q4_K_M, Apache-2.0, about 30.5B total parameters with approximately 3.3B active. The coding/tool focus makes it a closer task match than choosing solely by weight size. The official model card states that it is non-thinking, so it is not a substitute for a separately evaluated reasoning model. [Ollama tag](https://ollama.com/library/qwen3-coder:30b), [Qwen model card](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct).

Fresh registry metadata, rechecked before staging:

- Manifest SHA256: `06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca`.
- Model blob SHA256: `1194192cf2a187eb02722edcc3f77b11d21f537048ce04b67ccf8ba78863006a`.
- Model blob: **18,556,688,736 bytes**, approximately **17.28 GiB**. All three layers total 18,556,700,222 bytes.
- License blob SHA256: `d18a5cc71b84bc4af394a31116bd3932b42241de70c77d2b76d69a314ec8aa12`.

Source: [official registry manifest](https://registry.ollama.ai/v2/library/qwen3-coder/manifests/30b). Registry tags can move; post-download verification must match these complete hashes.

## Resource snapshot and compatibility limits

Both local services reported Ollama **0.40.20**. At feasibility inspection the discrete Intel adapter reported **32,656 MiB total / 25,158 MiB free**, with the existing 7B resident. Available host RAM was approximately **22.33 GiB**, disk free approximately **397 GiB**. Before the download stage, Intel's model residency list was empty and disk still had 426,552,332,288 free bytes. No separate evaluation/CLI or candidate-pull job was observed; resident service processes are not proof that another caller cannot submit work later.

The configured model catalogs contained only the existing coder and embeddings; the inspected Hugging Face cache contained the 7B coder, and the largest existing Ollama blob was approximately 4.68GB. No duplicate 30B candidate was found in those stores.

At a bounded **4096 context / 512 output / one Intel request**, weight size suggests capacity headroom, but peak model/KV/runtime memory, host staging pressure, full Vulkan offload and speed are **unmeasured**. VRAM across vendors is not pooled. Ollama v0.40.20 includes [Qwen3-Coder rendering](https://github.com/ollama/ollama/blob/v0.40.20/model/renderers/qwen3coder.go) and [parsing](https://github.com/ollama/ollama/blob/v0.40.20/model/parsers/qwen3coder.go); this is frontend compatibility evidence, not a successful local Q4 Vulkan load test. [GPU guidance](https://docs.ollama.com/gpu).

## Existing 7B template audit

Both `/api/show` responses expose the same Qwen2.5 ChatML system/user framing and open assistant generation prefix; parameters are context 4096 and temperature 0, with no stored system override. Template SHA256: `d5495a1e5db0611132a97e46a65dbb64a642a499421228b9c8b93229097fa9a4`.

Compared with the [official tokenizer configuration](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/tokenizer_config.json), the no-tools branch is textually identical. One tools-only instruction example has doubled literal JSON braces in the imported template. That difference needs review before tool calling, but our evaluations send no tools. No missing-ChatML configuration defect was identified. This inspection does not establish byte-for-byte rendering by every runtime API path.

## Download-only staging boundary

`stage_candidate.py` is a one-request worker with a shared lock, owner-only persistent progress/status/result files, direct loopback API transport, registry hash preflight, disk check and post-download full layer hashing. It never loads a model, runs quality tests, changes a service configuration or enables production profiles. A mismatch or transfer failure stops without an automatic retry. The old coder and NVIDIA execution remain untouched. Recheck current status and resources before any later bounded load; do not infer download completion from this report.
