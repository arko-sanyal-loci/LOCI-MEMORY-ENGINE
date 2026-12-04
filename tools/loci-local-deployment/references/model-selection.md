# Local model selection and complexity policy

Research checked 2026-12-04. Recommendations below are staged experiments, not a claim that any untested model is best on this workstation.

## What has actually been measured

The existing pinned Qwen2.5-Coder-7B-Instruct Q4_K_M GGUF completed a tiny clamp-function task on both discrete GPUs with full 29/29 layer placement. Three paired runs produced roughly 43 tokens/s on Intel G31 and 87 tokens/s on NVIDIA RTX 5060 Ti; each generated only 42 tokens. Eight assertions passed per result. These establish execution and narrow correctness, not general reasoning quality, production latency, Ollama throughput, or measured ChatGPT token savings. Recheck these properties after importing the artifact into Ollama.

Treat the NVIDIA 16GB and Intel approximately 32GB as **separate devices**. Model download size is not peak resident memory: context/KV, runtime, projector, concurrency and driver allocations also consume memory. Do not sum the devices into a presumed 48GB pool. Ollama documents RTX 5060 Ti support, CUDA device selection and Vulkan device selection; select the Intel discrete adapter by verified device identity, not the integrated GPU's ordinal. [Official GPU guidance](https://docs.ollama.com/gpu).

## Shortlist

| Role | Exact Ollama tag / existing artifact | Published download size | License and rationale |
|---|---|---|---|
| Immediate coding baseline | `qwen2.5-coder:7b` or locally imported, digest-pinned existing Q4_K_M | 4.7GB registry variant | Apache-2.0; only existing GGUF has local execution evidence. Registry and imported artifacts are not assumed identical. [Registry](https://ollama.com/library/qwen2.5-coder), [license](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/LICENSE) |
| LOCI embeddings | `nomic-embed-text:v1.5` | 274MB | Apache-2.0; embedding-only. Preserve LOCI's expected model/dimensions; confirm installed tag digest. [Registry](https://ollama.com/library/nomic-embed-text), [model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) |
| Fast triage / short structured summaries | `qwen3.5:4b` | 3.3GB llama.cpp variant; MLX variant differs | Apache-2.0; candidate for low-complexity work with thinking disabled. Not yet validated locally. [Official tag](https://ollama.com/library/qwen3.5:4b) |
| Optional balanced comparison | `qwen3.5:9b-q4_K_M` | 6.6GB | Apache-2.0; compare with the coding baseline before adding resident models. [Official quantized tag](https://ollama.com/library/qwen3.5:9b-q4_K_M) |
| Optional complex coding on Intel | `qwen3-coder:30b` | 19GB | Apache-2.0; code-focused capacity candidate. Benchmark memory/latency before admission. [Registry](https://ollama.com/library/qwen3-coder:30b), [license](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct/blob/main/LICENSE) |
| Optional bounded reasoning on Intel | `qwen3.6:35b` | 23GB llama.cpp Q4_K_M variant | Apache-2.0; thinking/tools candidate. Its apparent capacity fit is an inference, not measured fit or speed. [Official tag](https://ollama.com/library/qwen3.6:35b) |

Tags can move; record the complete manifest/artifact digest, quantization, backend version and chat template after each selected download. Never select an MLX build for these Linux CUDA/Vulkan lanes. Start with embeddings and the existing coder, then evaluate one fast candidate; do not download every larger candidate.

## Complexity gradient

Use explicit caller classification, not an unbounded model judging its own difficulty:

- Level 0: deterministic parsing, hashes, sorting and deduplication use ordinary code. Embeddings use their separate model/API; no generative reasoning.
- Level 1: bounded classification, extraction, small summaries and isolated code tasks use a validated fast profile, thinking off, initially 4K context and at most 512 output tokens.
- Level 2: multi-file coding or evidence synthesis use a validated balanced profile, initially 8K context and 1024 output tokens. Require cited input evidence and runnable checks where appropriate.
- Level 3: complex diagnosis/planning uses an explicitly admitted larger profile, initially at most 16K context and 2048 total generated tokens, including thinking. If no validated profile exists, queue/report the block rather than escalating silently.

These are initial operator budgets, not vendor maxima or performance promises. `scripts/route_policy.py` is a pure admission planner: its immutable profiles include exact tag/digest, physical lane, measured memory requirement at the context ceiling, capability/privacy allowlists and minimum admitted timeout. It emits one bounded plan, zero retries. A busy or insufficient preferred device refuses; explicit replanning is required. No endpoint or model installation occurs. There is deliberately no default catalog falsely marking candidates as validated.

The dispatch layer must independently verify the artifact and device, enforce deadlines and generation limits, and prevent cloud routing. Use `OLLAMA_NO_CLOUD=1` with local-only endpoints as documented in [Ollama FAQ](https://docs.ollama.com/faq). Privacy labels are admission constraints, not a network isolation guarantee from this pure planner.

## Promotion evidence

For each artifact/backend/device tuple: measure cold/warm latency, prompt and decode throughput, peak VRAM and actual offload at 2K/4K/8K bounded contexts; test concurrent lanes without oversubscription. Use representative LOCI repository fixes with hidden assertions, JSON validity, citation-grounded retrieval, and failure/refusal cases. Compare task completion and wall time, not tokens/s alone. Record at least median and tail timings over repeated runs. Keep current coder until a candidate improves task quality within the chosen latency/memory budget.

For embeddings, validate finite, stable vector dimensions and held-out retrieval before promotion. Ollama's registry advertises a 2K embedding context; start with smaller chunks, verify truncation behavior, and preserve document/query preprocessing. Changing embedding family or preprocessing requires a separately built index and retrieval comparison, not silently reusing old vectors. Token savings can only be reported after counting work actually handled locally and the cloud usage baseline.
