# Trusted adapter foundation, not live authentication

TenantAccess wraps the existing opt-in TenantStore only. No new policy database, identity provider, JWT parser, HTTP endpoint, live routing or migration is introduced. The existing bridge's self-registration tokens, profile names/emails and numeric governance consent are not reused as authentication.

Deployment must inject two trusted server-owned callbacks: a verifier returning an issuer/opaque-subject session after actual provider signature/audience/session-revocation validation, and a fresh authoritative lookup mapping that exact issuer+subject to a canonical internal principal, requested workspace membership and exact scope/operation grants. The callback objects themselves cannot be supplied by clients. Every get/put/history re-verifies and re-reads policy, then checks expiry after callbacks complete. Unavailable/malformed policy denies access. No administrator-role shortcut or client-selected owner exists. A personal grant must attest explicit current consent for that exact operation; this module cannot infer or acquire consent.

The foundation stores no grants and implements no grant-creation UI. The deployment's policy service must provide durable, revocable grants and membership; production session verification remains unimplemented here. Revocation is checked at admission; an external policy change racing an admitted storage call is not atomically cancelled. Same-UID/root code can bypass these classes. Typed dataclasses are callback contracts, not cryptographic credentials.

Only existing bound storage operations are wrapped. A put permission is not automatic permission to scan/import desktop JSON, assign ambiguous authorship, ingest a user's private records, embed/export data, or migrate existing stores. Those workflows need independently scoped approval and provenance/ownership checks. Unknown ownership remains quarantined outside retrieval. No live ingestion should infer principal from profile labels or email text found in a document.

Tests use disposable stores and synthetic verifiers/policies: subject/issuer mismatch, workspace/member failure, malformed/expired session, wrong principal/scope/operation grants, explicit revocation, administrator lacking personal grant, unavailable policy, expiry during lookup, cross-principal isolation and fresh history access. These validate deterministic enforcement, not an external identity provider integration.

## Validation checkpoint

Recorded 2026-12-04T09:18:27.102162+00:00. Parent8324e9d93b9de33d2cb2322f39bb22a56e4c1b2d, LOCI PR21. Independent full pytest:359 passed,8 skipped,8 subtests; targeted adapter/storage/history31 passed. Skips require unavailable Cloud Ollama endpoint. New adapter adds no dependencies. No live wiring or account configuration changed. Source ownership attribution supplied by the user is distinct from server-verified authentication.
