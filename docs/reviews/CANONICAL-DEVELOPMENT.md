# Canonical development and release map

Recorded: 2026-12-04. This document describes development ownership, not a deployment receipt.

## Authoritative sources
- Engine: arko-sanyal-loci/LOCI-MEMORY-ENGINE; main is the released source lineage.
- Runtime and chat: arko-sanyal-loci/arc.
- Current engine integration candidate: PR #21. Exact tested checkpoint: 77a0c0201a0780fc7c19a5f272df0e9ca6278880; parent 36fda5fae6224541bc89799f7755bc2e408dd1da. Full suite 353 passed, 8 skipped, 8 subtests. GitHub PR CI run47302205791 succeeded.
- Multiple local checkout directories are development copies, not separate authorities or permission to run competing database writers. Record their HEAD, remote and dirty diff before retiring them. Preserve unique changes and private stores outside public Git.

## Pull request reconciliation
| PR | Disposition |
|---|---|
| #21 | Single combined candidate for sync, Garena staging, opt-in tenant history and local deployment tools |
| #19, #20 | Integrated into #21; review future changes against their pinned integration parents |
| #17 | Included through #19; do not reapply |
| #18 | All three changed files matched #19; do not reapply patch independently |
| #16 | Functional files already match main; historical manifest difference does not justify replay |
| #10, #12 | #12 stacks on #10. Journal REPLACE bypass and absent authenticated ownership require repair before integration |
| #13 | Ethics grading semantics need resolution; do not force tests to fit a preferred interpretation |
| #11 | Licensing decision remains separate |

Superseded means represented in the candidate; it does not mean merged into main. Retain branch history until the final merge and verification.

## Security component boundaries
ethics.py, ethical_core.py and governance.py are not interchangeable merely because their names overlap. Compare callers, policies and tests before retiring any implementation. Authentication, permission grants, ethics observations, immutable memory history and agent coordination have distinct responsibilities. One canonical entrypoint must invoke the necessary checks; a model/persona score must never replace identity or consent. Old archived patches and platform installers are reference material, not automatically active runtime code.

## Release sequence
1. Pin and review the combined tree, CI and dependency lock behavior.
2. Reconcile outstanding security/authentication adapters, account/workspace consent and retrieval/cache/export isolation.
3. Test canonical-store migration with snapshots, restore, counts/digests and only one writer.
4. Satisfy local-model quality admission; existing factual and consent failures remain blockers.
5. Stage a pinned build, health checks and rollback. Promote only the verified configuration; never infer deployed state from a Git push.
6. After main merge, mark integrated source PRs closed/superseded and retain references. Retire duplicate checkouts only after unique dirty work and data are accounted for.

No live migration, service rollout or private-data publication is performed by this documentation checkpoint.
