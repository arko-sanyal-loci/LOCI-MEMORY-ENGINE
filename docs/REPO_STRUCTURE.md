# Billo Tech repository structure

_Original inventory: 2026-11-18. Current-state check: 2026-12-04 against engine main `00af56e`. Account: `arko-sanyal-loci` (a GitHub **user** account)._

The inventory and branch proposals below retain their original audit date; they are not a
fresh claim about every repository or remote branch. The canonical engine is now
[`arko-sanyal-loci/Loci-MemoryEngine`](https://github.com/arko-sanyal-loci/Loci-MemoryEngine).
Section 5 records the current tracked-tree and license checks.

Items marked **(owner)** concern settings or publication outside this PR. No repository
archival, branch deletion, transfer or profile publication is performed here. Before further
cleanup, account for unique commits, active sessions and deployed consumers; retain originals
and useful history. Historical recommendations are not an execution authorization.

## 1. Original repository inventory — 2026-11-18

| Repository | Type | Default branch | State | Verdict |
|---|---|---|---|---|
| `LOCI-MEMORY-ENGINE` | source | `main` | Active. Engine, coordination bus, agents workspace. README was a two-line stub. | **Keep: canonical engine.** README rewritten. |
| `arc` | source | `main` | Active. Arc runtime (FastAPI, GPU offload, chat UI). Good README. | **Keep: canonical runtime.** Footer links updated to canonical repos. |
| `loci-card-papers` | fork of `arko-sanyal/loci-card-papers` | `master` | Active. Nine published papers. README linked to the old `arko-sanyal` account. | **Keep: canonical papers.** Links fixed. |
| `loci-memory-engine-1` | fork of `arko-sanyal/loci-memory-engine` | `main` | README already redirects to `LOCI-MEMORY-ENGINE`. RAG pipeline ported. | **Archive (owner).** |
| `loci-coordination-bus` | fork of `arko-sanyal/loci-coordination-bus` | `master` | README already redirects. Code merged into `LOCI-MEMORY-ENGINE/coordination_bus/`. | **Archive (owner).** |
| `LOCI-Coordinate-BUS` | source | `master` | README already redirects. Stale predecessor of the bus. | **Archive (owner).** |
| `LOCI-Card` | source | `master` | README already redirects. Byte-identical duplicate of the papers. | **Archive (owner).** |
| `LOCI-CARD-PAPER` | source | `master` | README already redirects. Byte-identical duplicate of the papers. | **Archive (owner).** |
| `docs` | fork of `github/docs` | `main` | Untouched GitHub Docs fork. Not LOCI. | **Delete or archive (owner).** Pure clutter. |

Archiving is preferred over deleting for the five LOCI duplicates: it keeps their history and
redirect READMEs readable while making them read-only and hiding them from the active list.

## 2. Target layout

Proposed roles for three primary repositories, not a count of current active repositories:

```
arko-sanyal-loci (Billo Tech)
├── Loci-MemoryEngine   engine, coordination bus, Glassbox ledger, agents workspace
├── Arc                 local AI runtime and LOCI co-author (consumes the engine)
└── loci-card-papers     published research (LOCI, CARD)
```

Plus, once created, the profile repository:

```
└── arko-sanyal-loci     profile README shown at github.com/arko-sanyal-loci
```

Because `arko-sanyal-loci` is a user account, the profile README lives in a repository named
exactly `arko-sanyal-loci` (an organization would use a `.github` repository instead). The ready
content is in [`docs/profile/README.md`](profile/README.md).

### Optional: a verified Billo Tech GitHub organization

First establish whether Billo Tech already has a GitHub organization, its exact slug,
and the controlling accounts. `billo-tech` is only an example name; ownership and
availability have not been verified here. If a later organization transfer is chosen,
review repository permissions, integrations, clones, badges and hard-coded URLs
before making that change. No organization creation or repository transfer is part
of this PR.

## 3. Naming conventions

- Use canonical names in new links: `Loci-MemoryEngine` and `Arc`. The old
  `LOCI-MEMORY-ENGINE` / `loci-memory-engine` alias contains an extra hyphen;
  this is more than a casing difference. Redirects currently work, but new links
  should use the canonical repository rather than propose another rename.
- Feature branches may use `<area>/<short-description>`, including current
  `codex/*` and `research/*` work. Preserve branch history until its unique work,
  pull request and active consumers are accounted for; cleanup is a separate task.
- `loci-card-papers` uses `master`; switching its default to `main` would match the other two.
  **(owner, optional)**

## 4. Historical branch-cleanup proposals — 2026-11-18

This is the old proposal, not a current stale-branch list. Newer `codex/*`, research and
other session branches may contain active or unmerged work. No branch is deleted by this PR.

| Branch | Original notes | Original proposed action |
|---|---|---|
| `main` | Canonical. | Keep. |
| `reconcile` | Pending merge into `main` (open question about the cold storage substrate). | Decide and merge or close; do not delete until resolved. |
| `arc/hybrid-inference-design` | Design work for Arc. | Merge into `arc` or `main` if still wanted, then delete. |
| `claude/gallant-cerf-ga088c` | Old agent session branch. | Review, then delete. |
| `cursor/learning-loop-cycle-3012` | Old agent session branch. | Review, then delete. |

The original audit also noted a `reconcile` CI trigger. Recheck the actual current workflow
and consumers before changing any trigger or branch.

## 5. Current tracked-tree and license status — 2026-12-04

At reviewed main `00af56e`:

- The tracked root has no `000N-*.patch` files, and the previously identified
  `*.stale-vulkan-*.bak` files are absent from the reviewed tree. Historical blobs
  and local/ignored archives are separate from the current tracked layout.
- Operational source scripts are under `scripts/ops/`. This check does not validate
  installed systemd units, cron jobs or workstation/VPS paths; verify those consumers
  before rollout. A source move is not proof of a healthy deployed service.
- [`LICENSE.md`](../LICENSE.md) contains MIT terms, a third-party Ptyxis AGPL-3.0
  research-component qualification, and a patent notice. It is not a placeholder.
  Read that file for the actual component terms rather than applying a blanket
  license assumption to every research artifact.
- [PR #11](https://github.com/arko-sanyal-loci/Loci-MemoryEngine/pull/11) is an open,
  unmerged draft proposing a licensing change. It does not replace main's current
  terms. No licensing decision or license-file change is made in this PR.

## 6. Checklist

- [x] Canonical engine README
- [x] Billo Tech logo (`brand/`)
- [x] Papers README links point at canonical repos
- [x] Arc README links point at canonical repos
- [x] Profile README drafted (`docs/profile/README.md`)
- [x] Profile README image/project URLs use canonical `Loci-MemoryEngine`
- [x] Current license documented — MIT terms with research qualifications (`LICENSE.md`); PR #11 remains pending
- [x] Tracked root cleanup checked; operational source scripts live in `scripts/ops/`; deployed consumers remain a separate check
- [ ] **(owner)** Create the `arko-sanyal-loci/arko-sanyal-loci` repository for the profile README
- [ ] Review current redirect repositories, unique history and active consumers before deciding archival; no repository deletion or archival is performed here
- [ ] Re-inventory branches and reconcile unique work, current PRs and active sessions before any cleanup; historical names above are not deletion instructions
