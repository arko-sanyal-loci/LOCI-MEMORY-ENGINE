# Deployment runbook

## Dependency graph

1. Linux drivers/device access → Vulkan backend and pinned GGUF artifacts → explicitly selected local inference lane.
2. Supported Python environment → LOCI core, SQLite/FTS5, optional sqlite-vec and embedding service → scoped retrieval.
3. Arc HTTP/streaming runtime → authenticated server-owned agent/project/locus permissions → LOCI snapshot/recall → attested local generation backend.
4. UI/agent tooling → bounded requests and evidence receipts. Never allow a client-provided model/provider or memory path to bypass the server's policy.

The local CLI helper implements step 1. It does not install the abstract Arc PR #24 backend adapter, supply an Ollama embedding endpoint, or promote user archives into live memory.

## Version and environment gates

- Read repository status and instructions. Save full SHAs and review diffs in isolated copies.
- LOCI advertises Python >=3.10; its observed CI matrix uses 3.11/3.12. The validated workstation review environment is Python 3.12.16. System Python 3.14 lacked ensurepip and development headers; do not alter system Python to work around that incidentally.
- LOCI development tests require scipy as well as numpy/pytest/pyflakes. The reviewed fix adds `scipy>=1.11,<2` to the dev extra.
- Arc control-center imports psutil. The reviewed requirements fix adds `psutil>=5.9,<8`.
- MCP extra is bounded to `mcp>=1.2,<2`; bridge needs FastAPI/Pydantic; documentation generation uses `reportlab==4.4.9`. Keep optional dependencies out of a minimal runtime unless the deployed component imports them.
- `pip check` or `uv pip check` must pass. Save actual resolved versions and installation logs. Version constraints are not a vulnerability scan; check current advisories separately before a release.

## Test matrix

| Area | Required evidence |
|---|---|
| LOCI core | pytest; heat bounds; storage lineage; sanitization; governance/goodwill; session continuity; synthetic persistence and node-sync tests |
| Retrieval | fixed calibration/held-out split; unchanged fixture queries; fresh stores; actual embeddings separately from lexical proxies; abstention and multi-document coverage |
| Arc | unit/integration suite; missing/wrong/reused credentials; wrong project/locus; no cache or paid fallback for private requests; timeout/cancellation; provider identity and staged lease validation |
| Streaming | independent streaming checks; do not infer streaming support from staged non-streaming REST success |
| GPU | enumerate physical devices; verify selected device and every layer; pinned model/runtime hashes; independent lane locks; simultaneous lanes; bounded requests; negative artifact/device/input tests |
| Failure recovery | unavailable backend rejects without fallback; synthetic database restart/reopen; restore validation; service restart/rollback if a live service is actually being deployed |
| Packaging | naming, imports, declared dependencies, lint, engine manifest, docs parity, license/attribution, private-file exclusion |

Set LOCI_DB_PATH, LOCI_GLASSBOX_PATH, LOCI_AGENT_REGISTRY and LOCI_FEEDBACK_PATH to separate new test-state paths. Keep test environments independent. Do not reuse actual credentials or attach live SQLite/WAL files.

## GPU and endpoint naming

Use `intel` and `nvidia` as helper lane names, mapped to observed device labels. The hardware currently includes integrated Intel graphics as well as discrete Intel Battlemage and RTX 5060 Ti. Runtime enumeration order can change.

The engine's existing `intel_arc_b580_pro` key, B70/Battlemage prose, hard-coded DRM node assignments, `pending` compute metadata, and SYCL claims are not consistent proof of the installed Vulkan runtime. Preserve public compatibility names and validate actual devices; do not blindly rewrite callers or pool advertised memory totals.

The repository's `LOCI_NVIDIA_ENDPOINT` and `LOCI_ARC_ENDPOINT` settings refer to specific HTTP services. Neither a model file nor a passing CLI command establishes that those services or the embedding endpoint are listening.

## Archive and session recovery

Deduplicate by verified content hashes, retain distinct versions and provenance, and retain originals. A session ID catalog is not its transcript. Keep missing-reader, truncated, excluded, and complete statuses distinct. Use supported readers, paginate until completed, honor rate limits, and never fabricate inaccessible text. Do not remove intentional private/gift exclusions to increase a coverage count.

## Promotion record

Record: requested scope, operator, source SHAs, patches, dependency constraints, model/backend hashes, test results and skips, live service health, authenticated scope tests, rollback artifact, unresolved risks, and measured local generation receipts. No automatic public publish, VPS sync, branch merge or memory import follows from this skill installation.
