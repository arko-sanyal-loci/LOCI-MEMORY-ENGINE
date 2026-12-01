# Approval-gated focused sessions

Opt-in module built against LOCI main 22cda00781a540acaa3003bbb9076208b4cd7e53.
The module imports the existing LOCI heat decay. No live routes or migrations.

- One summary candidate per source and revision. Only signed approvals that bind
  destination, workspace, project, reviewer, exact payload digest, and expiry may
  promote. Publishing is transactional; query and receipt paths cannot see
  pending candidates. An identical retry leaves the original durable receipt.
- Use a dedicated non-root service account and SQLite file per destination and
  workspace. The service must supply authenticated scope from its own bindings,
  never from model content, and own all SQLite access. Separate the stage and
  review/publish operation privileges. The HMAC key belongs only to the human
  review workflow and trusted verifier, not Arc, the public API, Git, or logs.
  Use a distinct key per deployment. This module is not a replacement for OS
  isolation, authorization middleware, or source/summary review.
- Rank candidates with topic overlap and the existing hyperbolic decay based on
  original observation time. Timeline sorts chronologically; recent mode weights
  recency; new requests have no durable effect. Selection is lexical, bounded
  to 512 latest candidates, and not a semantic recall benchmark. An incomplete
  candidate scan is explicitly flagged. Treat unsupported relevance as unknown.
- Before enabling automatic **post-approval** delivery: use a disposable target,
  verify the workspace ACL and trusted reviewer identity, test across actual
  process/service boundaries, replay after a lost receipt, verify the live
  database revision, and test backup/rollback. Do not connect this prototype
  to legacy writers or treat its pending storage as trusted search input.
- Cloud pilot: first use Google-managed read-only Resource Manager MCP with
  a scoped identity for one project inventory read. No Cloud Run service is
  required for that. A separate eligible Compute Engine free-tier e2-micro
  can test synthetic CPU-only flows, not GPU inference or production data.
  Review billing, disk, region, external IP and egress before provisioning.

Verification: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_focused_sessions.py' -v`.
