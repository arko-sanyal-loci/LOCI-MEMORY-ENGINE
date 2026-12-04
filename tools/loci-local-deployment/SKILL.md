---
name: loci-local-deployment
description: Validate and stage LOCI Memory Engine and Arc on the local workstation, reconcile pinned revisions and dependencies, run scoped regression tests, and offload bounded work to verified Intel or NVIDIA inference without cloud fallback. Use for local LOCI deployment readiness, GPU offload, or deployment troubleshooting.
---

# LOCI local deployment

Read `references/deployment-runbook.md` and `references/validation-report.md` before choosing a deployment stage. The report is dated evidence, not a continuing health claim. Recheck the relevant gates after any code, driver, model, or configuration change.

## Establish scope and preserve existing work

1. Confirm whether commands execute on the console, compute workstation, or Cloud. A desktop app location does not establish execution location. Use verified SSH host keys when needed; never disable host-key checks or reuse a restricted status key for a shell.
2. Read applicable `AGENTS.md`, the environment blueprint when present, and `~/.local/share/billo-arc/ARC-STARTUP.md`. Establish the owner's authenticated work or personal scope before memory operations. An OS username or selected profile alone is not memory authorization. Do not import excluded personal/gift or third-party records into work memory.
3. Check Git status and active processes. Preserve original files, live databases/WAL files, existing keys, models, and user edits. Make new review directories and isolated clones/worktrees. Do not reset original checkouts, silently merge PRs, or overwrite existing skills.
4. Pin canonical repository, full commit SHA, interpreter, installed dependency versions, model artifacts, and backend build. Keep local hardware/network details in owner-only local configuration. Do not publish raw session text, credentials, or environment dumps.

## Reconcile dependencies and names

- Canonical engine: `arko-sanyal-loci/LOCI-MEMORY-ENGINE`; package `loci-memory-engine`; import `loci_engine`. Arc is the separate runtime, not another engine distribution.
- Preserve repository casing and legacy API keys. Use lower-case kebab-case working branches, snake_case Python modules/functions, PascalCase classes, and UPPER_SNAKE_CASE constants/environment variables. Read the repository's own naming and dependency documents.
- Check ancestry with actual commit objects. Missing objects are not evidence of divergence. Fetch into the isolated review clone; never merge just because both branches are called `main`.
- Install in a clean environment matching the supported CI Python versions. Keep runtime, test, bridge, MCP, and documentation dependencies separate. Record the resolved constraints, run dependency consistency checks, and retain build failures as evidence.
- Avoid conflating OpenAI-compatible `/v1` generation with Ollama's embeddings API. A successful completion does not prove LOCI retrieval works.

## Prefer verified local computation for bounded work

Use `scripts/run_local.py` for explicitly scoped, permitted local text/code tasks. Its installed `references/runtime-artifacts.json` pins this workstation's model and runtime artifacts. Runtime configuration must explicitly set `prompt_format` to `qwen2.5-coder-chatml` and `device_ids` to the locally verified PCI address for each lane. Keep these host-specific values private. Missing fields fail closed; stage a new config rather than overwriting an installed one. The helper selects a physical GPU by label and verifies its configured PCI address, never assuming that `Vulkan0` is discrete Intel. It verifies every pinned artifact, locks one lane, enforces size/token/time bounds, requests offline operation, validates full GPU placement and a structured backend end-of-generation event, and refuses fallback. Completion evidence proves normal backend termination, not correctness or requested output-format compliance. The JSONL parser is pinned to llama.cpp b12969; other builds require protocol validation.

```sh
python3 ~/.codex/skills/loci-local-deployment/scripts/run_local.py \
  --scope work --lane nvidia --prompt-file /path/to/owner-controlled-prompt.txt \
  --max-tokens 128
```

Use `--lane intel` for the other discrete lane. The prompt must be a regular file owned by the executing user, not a symlink, and contain 1–4096 UTF-8 bytes. Select `personal` only within an explicitly authorized personal scope. Keep output as a draft until checked. This helper does not execute generated code, read a memory store, or change the cloud chat's model.

For small independent jobs, both lanes may run concurrently; a second job on a busy lane fails instead of silently changing providers. Revalidate output with deterministic checks where practical. Do not use the 135M smoke model as evidence of general coding quality. Do not download new weights or install system drivers merely because a smoke test fails; diagnose the specific unavailable dependency first.

Record backend receipts, sample counts, model/digest, prompt/output token counts when reported, latency and observed placement. Separate model decoding time from hashing/loading/end-to-end time. `cloud_requests_by_this_runner=0` applies only to this helper; never report an unmeasured ChatGPT token reduction or pooled GPU memory.

## Test before promotion

Run the matrix in the runbook: clean install, dependency consistency, unit/integration suites, lint, manifests, documentation, restart/recovery on synthetic stores, wrong/missing scope, revoked credentials, unavailable provider, cancellation/timeouts, concurrency, streaming/REST separately, and local device attestation. Use temporary LOCI state paths; never test by attaching live memory.

Run `python3 -m unittest discover -s tests -v` and `python3 -m unittest discover -s evaluation -v` from this skill directory after editing the helper or evaluator. Hardware integration must additionally cover correct device selection, full placement, corrupt-artifact rejection and busy-lane rejection. Unit mocks do not establish GPU readiness.

Record passed, failed, skipped, and untested checks. Do not hide failed tests by loosening assertions or changing ethical thresholds without a reviewed specification. A staged draft runtime is not production-ready solely because its synthetic tests pass.

## Deployment and rollback

Proceed only within existing user authorization and only after required gates pass. Prepare the exact versioned artifact, configuration, start/stop method, health criteria, backup/restore procedure and rollback before a live change. Local CLI offload, local HTTP service, memory access, VPS publication and GitHub merge are separate scopes.

For a local service, bind loopback, preserve server-owned credentials and project/locus authorization, disable implicit external fallback, validate model/device identity, and verify real generation plus restart/stop. Use a new service name/port after checking listeners. Do not replace another session's process. If a gate fails, keep the previous service and originals intact, report the specific blocker, and continue independent checks.

Do not deploy or merge the failing PRs listed in the current report until their failures are resolved. This does not block the independently verified local CLI helper.

## Ollama and complexity routing

Read `references/model-selection.md` before selecting models. The two owner-local user services are `loci-ollama-nvidia` and `loci-ollama-intel`. Their loopback ports are11434 and11435 respectively. Confirm current service state, model digest and actual discrete GPU placement; endpoint health alone is insufficient. User-service availability after logout/reboot must be tested separately.

`scripts/route_policy.py` is an admission planner, not a running dispatcher. Supply only measured, validated profiles. Do not invent throughput, peak VRAM or capability claims to activate a profile. Enforce the resulting scope, device/model identity, token/context/deadline bounds and output validation at dispatch; fail closed when they cannot be verified. No implicit cloud or alternate-lane fallback. Generation model `loci-coder:7b` and embedding model `nomic-embed-text:v1.5` passed initial endpoint checks; inspect the dated report for remaining limits.

## Durable research and recall

After GPU readiness, retain task-specific research and provenance from relevant primary guides, books, publishing materials, trusted sites, video transcripts and forums. Keep source quality and uncertainty explicit. Store only authorized material with work/personal scope separation. Preserve original sources, versions and claim-level citations; deduplicate without erasing provenance.

Treat heat-aware compression as experimental until held-out comparisons against uncompressed retrieval validate grounded accuracy, retrieval recall and citation fidelity. Target no more than8% relative accuracy loss; reject more than10%, critical-fact regressions or permission leakage. Record sample counts and uncertainty. Usage heat cannot override semantic relevance, source trust, freshness or access restrictions. Retain reversible versions and source fallback; never claim that a retrieval-only test proves answer-accuracy preservation.

Read `references/readiness-gates.md` before promotion. `scripts/route_local.py` orchestrates the pinned CLI helper using explicit validated profiles, scope and budgets. It ships no production profile defaults; it is not the Ollama dispatcher. CLI profile identities use GGUF hashes, while Ollama residency validation uses manifest hashes. Local orchestration tests do not prove live timeout cleanup or workload suitability; verify both on the workstation before activation.
