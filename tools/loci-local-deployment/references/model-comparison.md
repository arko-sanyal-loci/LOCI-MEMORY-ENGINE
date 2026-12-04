# Single-candidate comparison protocol

The current Qwen2.5 Coder 7B development result is 7/8 exact semantic acceptance on both devices after one documented fixture clarification. Strict-format success is 8/8. This is a tiny synthetic diagnostic, not a general quality score or production admission decision.

Compare one coding-focused candidate against the preserved baseline. Preserve model/quantization/manifest, backend, prompt template, fixture hash, parameters, raw outputs and scorer version. Do not change expected answers or tune held-out cases after observing results. Record any changed runtime or transport condition.

Before inference, verify download hashes, license and exact installed manifest. Recheck active work and current device memory. Test the candidate on Intel alone at 4096 context, one request at a time and 512 generated tokens; do not assume memory pooling. Report measured resident memory and full offload, cold-load latency separately from warm requests, completion cause and semantic results. No model promotion based on a successful download or one correct answer.

The existing eight-case development set diagnoses regressions. Before broad coding admission, add independently specified tasks representative of the repositories: dependency/configuration diagnosis, minimal code fixes, preservation of public APIs, duplicate-key rejection, scoped-storage negative cases, and citation-grounded explanations. Build isolated fixtures and deterministic assertions before model runs. Do not execute arbitrary model output on live repositories or databases. Static AST matching is only a conservative structural check; a functional coding benchmark needs a disposable restricted execution environment.

Authority stays deterministic. An LLM policy explanation is a quality test, never the mechanism granting or denying user/workspace/personal-memory access. Even a perfect synthetic score cannot replace authenticated identity, server-side policy and negative isolation tests.

Keep a candidate only when measured task-quality benefits justify memory/load/time costs for its admitted task classes. Report failures and uncertainty. A larger model can be slower or worse. Stop repeated tuning when the next experiment lacks a distinct hypothesis. Compression accuracy gates remain separate and untested.

## First-load decision and evidence

After the download worker reports completed, require matching manifest and every layer hash, preserved baseline tags, Apache-2.0 license and expected architecture/quantization. Save that receipt before loading. A completed transfer alone is insufficient.

Immediately before load, snapshot both service states, Intel and NVIDIA residency, host available memory, Intel discrete-device free memory and known evaluation jobs. Do not evict another user's workload or restart services to make room. Recheck if a competing job appears. Catalog availability and an empty residency list do not prove the request queue is idle.

Use one Intel-only synthetic request, context 4096, output at most 512, temperature 0, with no retries or cloud fallback. Record wall time and Ollama load duration separately, response completion cause, prompt/output token counts, model identity, reported total/VRAM residency, and service-log physical device/full-layer placement. Do not equate `/api/ps` with physical GPU attestation. If a request times out, inspect for continuing server inference before attempting anything else; a disconnected client does not prove server work stopped.

A load failure, partial offload, wrong device or unverified completion stops advancement. Preserve logs and the working baseline. A successful load allows the fixed development comparison, not production promotion. Held-out runs remain unopened until the development and representative-task criteria are satisfied.
