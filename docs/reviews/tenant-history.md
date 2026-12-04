# Opt-in tenant history

This isolated change adds immutable revisions to the existing opt-in TenantStore substrate. It does not connect existing LOCI/RAG entrypoints, create another live database, migrate live stores, authenticate users, or authorize embeddings/export.

New stores append a revision on every put; get returns the latest value. put now returns a revision ID. Omitted expected_parent preserves serialized last-writer behavior; None means create-only and a supplied revision ID means compare-and-append. BEGIN IMMEDIATE keeps parent comparison, revision insertion and latest projection in one transaction. history returns oldest-first revisions and requires the same fresh personal consent as get/put. Revocation takes effect on the next call; in-flight responses cannot be recalled.

An existing bound v1 entries table is refused until explicit migrate(). Migration validates legacy values, retains an immutable legacy_entries_snapshot, hashes the canonical sorted snapshot into imported revision provenance, and imports initial revisions atomically. Restarting migration after success is a no-op; failure rolls back schema and records together. This migrates only this KV schema, not StorageEngine or VectorStore. Previously overwritten versions cannot be recovered. No default owner mapping or third production store is introduced.

History UPDATE/DELETE is rejected and BEFORE INSERT rejects duplicate revision keys, including INSERT OR REPLACE with recursive_triggers disabled. The legacy snapshot also rejects inserts. Latest is a mutable rebuildable projection; it is not historical authority. Snapshot/content digests identify bytes, not external authentication or notarization. Equal-value puts still create distinct revisions; migration idempotency does not imply network-request retry idempotency.

Same OS UID/root can change files, drop/replace triggers or forge new SQL rows; this is API/SQLite guard enforcement, not physically non-deletable storage. The existing identity adapter remains a required trusted boundary. Revision IDs are not bearer credentials. History pagination and durable retention/backups remain future work; this minimal API currently returns all revisions for one bounded record ID.

Validation uses disposable SQLite databases only: preservation, explicit migration, rollback/restart/idempotency, forbidden SQL including REPLACE with recursion off, stale concurrent writers, two-user/scope isolation and fresh-consent history denial. No generated code execution, model calls or production deployment.

## Checkpoint evidence

Recorded at 2026-12-04T08:57:55.349731+00:00. Parent: `36fda5fae6224541bc89799f7755bc2e408dd1da`, LOCI PR #21. Implementation: `loci_engine/tenant_storage.py`; regression coverage: `tests/test_tenant_history.py` and `tests/test_tenant_storage.py`.

Independent review validation: Python 3.12 full pytest suite: **353 passed, 8 skipped, 8 subtests passed**. Eight skipped cases require Ollama unavailable to this Cloud test environment. Targeted tenant suite: **25 passed**. Earlier stdlib run including manifest: **27 passed**. Synthetic temporary databases only. Recorded timestamps identify revision insertion/import time, not an inferred historical event time. Application provenance currently labels the trusted API; rich original source/session references remain an adapter/migration requirement.
