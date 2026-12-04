# Database isolation review — 2026-12-04

Code-only review; no live user database records inspected or migrated.

## PR reconciliation

Open LOCI PRs: #10 consent journal, #12 stream adapter stacked on #10, #13 application ethics guidance, #16 governance observations, #17 MCP sync, #18 coordination bus, #19 combined #17/#18 staging, #11 licensing. Do not merge #19 and independently reapply its source patches. Review candidate f9daa96 is separate from remote #19 head78785895; their test receipts are not interchangeable.

## Confirmed risks on inspected main

- rag/config.py chooses a process-global RAG_DB_PATH (or legacy alias/default). Both pipeline ingestion and queries open this same store. A single shared process is not automatically multi-user isolated.
- vectors.py upserts by chunk_id alone and retrieves dense/FTS results without user predicates. Same source/page/offset identifiers collide if different users share the file. Heat updates also occur in that file.
- storage.py and node_sync_daemon.py default to one LOCI_DB_PATH. Core lexical search is unscoped; namespace/source filters are optional; supersession updates by global ID. A namespace label is not an authorization boundary.
- Arc main loopback ledger access is network-local access, not authenticated user identity. Self-selected interaction profiles are explicitly not authenticated identities.
- Legacy mac-install vault scripts reference a shared locked-segment directory. This is not evidence of a per-user private vault, nor evidence that the current workstation uses it.

## Reconciliation boundary

Use distinct physical SQLite files for authenticated principal + workspace + work/personal scope, including corresponding FTS/vector/heat data and WAL/SHM sidecars. Keep consent and importance independent. Refuse missing identity, foreign owner bindings and unauthorized personal opens. Embedding similarity cannot establish ownership or consent. Separate databases protect against accidental routing errors; same-OS-user/root malicious access requires stronger OS/process/key boundaries.

The additive scoped storage API is implemented on this review branch with15 focused tests. It is opt-in and has not migrated any live database. Existing entrypoints remain single-user until explicitly wired through trusted authentication and tested. Do not advertise live isolation or migrate unknown records based on inferred ownership. Existing mixed stores require a read-only provenance inventory, explicit ownership mapping, verified backups and quarantining ambiguous records before migration. Never merge private vaults to resolve code conflicts.


## Next integration acceptance criteria

1. Resolve principal and workspace from a server-owned authenticated session before opening a store. Request-body profile names, embedding similarity, heat and OS username cannot grant access.
2. Wire ingest, dense/FTS search, heat updates, supersession and sync through the same scope resolver. Remove implicit shared-path fallback from these multi-user entrypoints; retain an explicitly single-user compatibility mode only where documented.
3. Test two principals with identical document/chunk IDs and distinguishable synthetic content. Neither lexical nor semantic retrieval, sync output, heat updates or tombstones may cross their database boundary. Repeat with two workspaces for one principal.
4. Test work/personal separation, missing identity, expired/revoked authentication and absent/revoked personal consent on every operation. Retained handles must not bypass a new consent decision.
5. Keep existing mixed stores read-only until provenance establishes explicit ownership. Inventory counts and hashes without exporting record text. Quarantine ambiguous ownership; do not infer a user from content or Nomic similarity.
6. Before an authorized migration, create consistent SQLite backups including committed WAL state, verify restore in an isolated directory, compare record/index counts and content hashes, and retain a reversible migration ledger. Never replace or delete the originals as part of a test.

These are acceptance criteria, not completed checks. Production separation remains unverified until the authenticated entrypoints and end-to-end negative tests pass.

## Authorization integration review after model evaluation

The local model held-out test produced a false approval for revoked personal consent. Authorization must remain deterministic; no model response can supply the trusted consent or identity arguments to `TenantStore`.

Inspection of current `loci_engine/mcp_server.py` and RAG Python sources found no authenticated principal adapter feeding this opt-in store. Caller-supplied `author_id`, profile labels, and numerical consent inputs used by ethics scoring are not authenticated storage permissions. Do not repurpose those values as a user identity or fresh personal-memory authorization. The confidence resolver in `unified_core.py` is not evidence of an authenticated request context.

Added negative regression tests prove that omitted, revoked and malformed consent (including a model-like approval dictionary) cannot overwrite an existing personal record; database bytes remain unchanged. A copied foreign-bound database rejects writes without changing either source or copy. All 17 tenant-store tests pass in isolated temporary directories. This establishes the substrate behavior only, not end-to-end application isolation. A literal True supplied by a trusted adapter still requires real authorization upstream; this module cannot authenticate its caller.

Next integration must bind identity from a trusted session/transport, resolve workspace membership server-side, recheck personal consent for every operation, and route all storage/retrieval/embedding/cache/export paths through that boundary. Legacy stores need explicit ownership classification and verified snapshots before any migration. No live database or application entrypoint was changed in this review.
