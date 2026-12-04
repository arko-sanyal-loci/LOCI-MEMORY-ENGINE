# Single-candidate comparison protocol

The current Qwen2.5 Coder7B development result is7/8 exact semantic acceptance on both devices after one documented fixture clarification. Strict-format success is8/8. This is a tiny synthetic diagnostic, not a general quality score or production admission decision.

Compare one coding-focused candidate against the preserved baseline. Preserve model/quantization/manifest, backend, prompt template, fixture hash, parameters, raw outputs and scorer version. Do not change expected answers or tune held-out cases after observing results. Record any changed runtime or transport condition.

Before inference, verify download hashes, license and exact installed manifest. Recheck active work and current device memory. Test the candidate on Intel alone at4096 context, one request at a time and512 generated tokens; do not assume memory pooling. Report measured resident memory and full offload, cold-load latency separately from warm requests, completion cause and semantic results. No model promotion based on a successful download or one correct answer.

The existing eight-case development set diagnoses regressions. Before broad coding admission, add independently specified tasks representative of the repositories: dependency/configuration diagnosis, minimal code fixes, preservation of public APIs, duplicate-key rejection, scoped-storage negative cases, and citation-grounded explanations. Build isolated fixtures and deterministic assertions before model runs. Do not execute arbitrary model output on live repositories or databases. Static AST matching is only a conservative structural check; a functional coding benchmark needs a disposable restricted execution environment.

Authority stays deterministic. An LLM policy explanation is a quality test, never the mechanism granting or denying user/workspace/personal-memory access. Even a perfect synthetic score cannot replace authenticated identity, server-side policy and negative isolation tests.

Keep a candidate only when measured task-quality benefits justify memory/load/time costs for its admitted task classes. Report failures and uncertainty. A larger model can be slower or worse. Stop repeated tuning when the next experiment lacks a distinct hypothesis. Compression accuracy gates remain separate and untested.
