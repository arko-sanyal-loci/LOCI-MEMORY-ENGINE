# Canvas, Froge and Arc: offline model profiles and local learning

Proposed branch: `review/coding-memory-20261205`. It is based on Path Broker
`79d68c13cb275c867ebaebaab39b208ffb7d4eb7` and is **review-only**. No GPU jobs,
services, live migrations or model updates are started by these files.

## Model profiles

The registry in [model-profiles-v1.json](model-profiles-v1.json) defines three
user-designated product identities. The release owner pins the exact digest in
trusted local configuration and loads the bytes using `load_profiles`. A model,
chat message, restored cache or retrieval result cannot change that pin. A new
profile version should preserve the old bytes and record who reviewed the
changed fields. The v1 seed SHA-256 is
`3942d16ff66c06c14735516d7d888f22d935a5a13ce0f9565899468f6a3a8c2a`.

| Profile | Owns | Does not own | First acceptance evidence |
| --- | --- | --- | --- |
| **Canvas** | An approved visual brief, licensed inputs, scene or shot references, seed, pinned runner, preview and output receipt. Still image and video are separate capabilities. | Froge code context, Arc or user private memory, people’s identities, publication rights. | Same brief and seed on a pinned local runtime; render completion, reproducibility or variation bounds, output integrity and asset rights. No admitted runner yet. |
| **Froge · small** | Bounded triage, locating relevant code/tests, lightweight checks and independent critique. | Merge authority, privileged repository access or grading its own answer. | Cross-scope negative tests; held-out retrieval and small-model quality/latency baseline. |
| **Froge · coder** | Patch proposals, implementation, regression testing and source-linked coding guidance in the authorized project. | Privilege on other projects, production writes, weight promotion or authority inherent in generated text. | Held-out tests under independently owned verifier, manifest and source correctness, no cross-scope results. |
| **Arc** | The versioned Co-Founder and Director persona, goal criteria and scope-minimized work receipts. | Legal status, owner authority, unrestricted private material or an automatic right to merge, deploy, spend or sign. | Offline profile digest and checkpoint replay, scoped dispatch, revoked-grant denial; a project receipt and documented next action. |

Names and roles are from the owner's current direction. Historic Desktop
filenames and titles provide context, not proof of who said something or
permission to use transcript contents. Do not publish source paths, private
identifiers or raw history. If there is no owner-approved source for a trait,
keep it proposed rather than silently importing a received or unattributed note.

## Data and security model

- Identity (pinned display metadata), authority (verified subject, workspace,
  time-bounded grant, current consent) and evidence (results with provenance)
  are separate. The profile loader rejects extra fields including permissions.
- Keep one LOCI implementation. Give each authorized principal/service,
  project and model digest a separate workspace in the existing tenant store.
  Froge roles separate even with the same model digest. The existing access
  check must accept the actual credential and exact workspace. A namespace ID
  is not capability or proof of consent. Arc sees a purpose-limited summary
  when it coordinates a job, not the other system's raw memory.
- No cross-scope embedding index, queue, cache, export or backup. Existing
  profile revocations must be reviewed before restored material is retrievable.
  Workspace names alone do not achieve live OS, network, process or backup
  isolation. Those enforcement points remain to be integrated and verified.
- Treat notes as reference data. Only six source-linked built-in excerpts are
  usable here; there is no automatic ingestion from email, Desktop or generated
  output. Citation IDs and bounded relevant excerpts go into a packet. Raw
  private prompts, patches, training examples and traces do not go into the
  public corpus. Repository operations retain their normal checks.
- Require current policy to read, dispatch, write and release. The prototype
  checks preparation and release, and checks actual LOCI identity on candidate
  write. Live dispatch must recheck grant and process leases at execution time;
  the existing external revocation-to-write race and the same-OS-user threat
  remain release blockers. No cloud fallback.

## Existing Goal Arc checkpoint with parallel lanes

1. Claim an existing goal using an authenticated workspace lease. Fix one
   acceptance criterion, exact source revision, model pins, test suite digest,
   budget and membership. Use the existing ledger, not a competing database.
2. Dispatch independent work only: small model reads the approved project and
   builds review hypotheses, coding model builds a testable patch, and deep
   research checks primary documents or local corpus evidence independently.
   Research has its own input and output budgets and may return only
   source-linked candidate notes; keep internal prompts and code local by
   default. No unsupervised browser instructions, production writes or
   permission bypass. Serialize jobs that share a device, fixture or write tree.
3. Perform an independent check and capture a signed outcome with exact scope
   and attempt. Active reflection asks: what was tried, what failed or remains
   unverified, and which single change should the next trial discriminate?
   Passive reflection stores bounded test outcomes, not private prompt history.
   Shadow boxing runs controlled alternatives in an isolated sandbox with
   synthetic or explicitly approved data, with no production side effect.
4. Store candidate reflections through existing `ScopedReflection` and
   `TenantAccess`, which preserve evidence separately from facts. Exact artifact,
   suite and attempt binding is required. The host supplies a current approved
   note registry. A learned preference can only break an equal-relevance tie
   among allowed notes. A model's self-assessment or one passing suite never
   writes to that registry, enables tools, or changes weights.
5. Publish a scoped checkpoint with exact revision, test results, failed/skipped
   count, remaining blockers, and next runnable action. Compare baseline (same
   profile, no retrieval), curated retrieval, and retrieval plus reviewed
   reflection on the same held-out cases. Use paired pass differences, valid
   source/abstention, p50/p95 elapsed, VRAM/lane occupancy, and duplicate-work
   counts. No promotion if authorization fails or held-out tests regress.
6. Learning runs at each verified checkpoint, but **fine-tuning is a separate
   batch job**, not automatic changes to live weights. Only owner-approved,
   licensed, scoped examples may enter a training candidate. Pin data,
   base, adapter, seeds and evaluation; run against the unmodified control
   including leakage, retention and rollback. Promote explicitly or discard
   the candidate. Training artifacts and receipts belong to their own scope.
   No training data or authorized promotion mechanism was added here.

## Test and current limit

Run from the repository root:

```bash
for suite in code_learning offline_model_profiles scoped_reflection path_broker manifest; do
  PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p "test_${suite}.py" -q || exit
done
```

47 checks passed on the workstation in an isolated exact-base tree:
13 new tests, plus 34 existing reflection, broker and manifest tests. They
exercise actual temporary LOCI storage, synthetic principal/consent fixtures,
concurrent fake backend calls and exact pin checks. Not live GPU inference,
a real OIDC integration, blind quality evaluation or fine-tuning. The pinned
existing GPU runner emits verified placement but no model digest in its
receipt. The new release gate rejects that receipt. Before running either
profile through live Path Broker, extend the trusted runner receipt to bind
the actual model artifact and attempt, re-pin the reviewed adapter, verify
the two models independently and recheck current policy at queue consumption.
There is no live Canvas runtime, deep-research driver or trained adapter here.
