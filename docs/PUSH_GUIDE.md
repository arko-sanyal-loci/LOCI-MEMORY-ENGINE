# LOCI push guide

This is the visual quick guide for a laptop push to the canonical Billo Tech engine repository. The full rules are in [PUSH_WORKFLOW.md](PUSH_WORKFLOW.md).

```mermaid
flowchart LR
    A[Sync main] --> B[Work on area/branch]
    B --> C[Change code, docs, changelog]
    C --> D[Check dependencies and tests]
    D --> E[Push branch and open PR]
    E --> F[CI and review]
    F --> G[Merge, verify SHA, email summary]
```

## On your laptop

1. Open `LOCI-MEMORY-ENGINE` and run `git fetch origin` followed by `git pull --ff-only origin main`.
2. Create a lower-case branch such as `ethics/validate-allocation`.
3. Make one coherent change. Update tests and documentation; add a user-visible changelog entry. If `loci_engine/` changed, run `bash scripts/ops/update_manifest.sh` and include `manifest.sha256`.
4. Check new or changed packages against `docs/DEPENDENCY_CHECKLIST.md`.
5. Run relevant tests and `git diff --check`. Build or check the PDF if this guide changed.
6. Commit, push your branch, and open a pull request to `main`.
7. Wait for CI and review. After merge, confirm the remote commit and send the push summary.

## Quick commands

```bash
git fetch origin
git pull --ff-only origin main
git switch -c ethics/short-description
python -m pytest -q
git diff --check
git push -u origin ethics/short-description
gh pr create --base main --fill
```

## What the green checks mean

GitHub Actions tests Python 3.11 and 3.12, checks source syntax and undefined names, verifies the sealed TRS research package, and checks that the PDF guide can be generated. Green checks mean those jobs passed for the pushed revision; they do not replace review of behavior, provenance, dependencies, or the changelog.

## If something fails

Fix the branch and push again. If the failure is in the environment or an optional service, record the exact failing step in the pull request. Do not call a push complete until the remote SHA and the relevant checks are verified.
