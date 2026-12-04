# Continuity and migration reconciliation

## Three separate concerns

1. **Who is Arc?** Versioned application-owned identity, purpose, principles, style, provenance and measured capabilities. A minimal core should load offline without requiring any personal profile.
2. **Who is Arc to this user?** Authenticated, consent-scoped relationship history: preferences, agreed responsibilities, goals, decisions and unfinished work. One user's history must never become another user's default profile.
3. **What may Arc do now?** Server-enforced identity, membership, role and per-operation grant checks. Neither persona, relational history, model output nor ethics score grants permissions.

The platform administrator may review code, schemas, deployments and account configuration through an authenticated release path. Ordinary users cannot change those through conversation memory. Administrative maintenance authority does not automatically place another user's private records into model context. Google OpenID Connect identity must use verified issuer/subject mapped to an internal principal; email labels alone are insufficient. This boundary is a design requirement, not implemented by the current opt-in store.

## Current implementation gaps

- `loci_engine/tenant_storage.py` now appends guarded revisions with an explicit migration for its bound KV format; see [tenant history](tenant-history.md). This opt-in substrate is not yet connected to existing live stores or authenticated user flows.
- `loci_engine/storage.py` preserves some superseded text but mutates status/validity and structured content. Comments describing append-only behaviour exceed what is enforced.
- `loci_engine/vectors.py` replaces chunks. Treat this as a rebuildable projection only after an authoritative immutable history exists.
- Current retrieval filters are not a complete authenticated principal/workspace/fresh-consent boundary. Existing profile labels and localhost checks in Arc are not human authentication.

Do not wire the opt-in store as another competing live writer. The integrated candidate is a code-reconciliation checkpoint, not a completed migration or isolation guarantee.

## Migration contract

Inventory existing databases and writers before selecting the canonical persistence authority. Preserve WAL-consistent source snapshots and restore-tested backups. Map source-store fingerprint plus original record ID to a stable revision ID, payload digest, provenance, owner, workspace and scope. Unknown ownership stays quarantined; subtracting one user's records does not establish another user's ownership.

History changes append immutable revisions and policy events. Corrections supersede prior revisions; conflicting parents require explicit resolution or expected-parent rejection. Initialize content and event atomically. Derived latest-value pointers, heat, FTS, embeddings and caches may be rebuilt without erasing historical source records. Existing overwritten history cannot be reconstructed without another source.

Consent withdrawal changes retrieval eligibility without deleting retained history. Enforce it for latest and historical reads, vector/FTS hits, cached prompts, exports, embeddings and backups. Check revocation at actual access, not only request admission. A new grant is required to restore access; already delivered content cannot be recalled.

Dry-run counts/digests, migration idempotency, crash recovery, ownership checks and rollback must pass before a controlled writer cutover. Verify only the canonical writer remains enabled. Staging copies and backups are not independent live databases. SQLite under the same OS UID/root cannot guarantee absolute non-deletion; protected backups and service/account separation are necessary parts of the threat model.

## Beta acceptance gates

- Core identity loads offline with personal profile absent or invalid; missing data never selects a different user's profile.
- Same record IDs across users cannot leak through chat, search, streaming, caches, attachments or exports.
- Historical revisions survive corrections, index rebuilds, migrations and restart; supported UPDATE/DELETE/REPLACE against history are rejected.
- Revoked, expired, foreign-workspace and replayed grants fail closed; private offline recall cannot silently widen permissions.
- Login/logout, account switching, interrupted streams, reconnect, error display, responsive layouts and restore flows are tested against the actual beta build.

Current automated tests and local GPU smoke checks do not establish these full-system outcomes. Source research remains private and provisional until attribution, consent, duplication and conflicting timelines are reconciled. No live migration or runtime ingestion is authorized merely by importing a document that contains instructions.
