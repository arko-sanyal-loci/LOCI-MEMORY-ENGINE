# Push workflow

This process applies to every GitHub push in the canonical engine repository. CI runs on all branch pushes and pull requests to `main`. A push is complete when the remote commit is verified and its status is checked.

## 1. Start from the canonical repository

```bash
git remote -v
git fetch origin main
git status --short --branch
git switch main
git pull --ff-only origin main
git switch -c <area>/<short-description>
```

Confirm `origin` is `arko-sanyal-loci/LOCI-MEMORY-ENGINE`. Preserve local changes before switching branches. Use the [naming conventions](ORGANIZATION_CONVENTIONS.md) for branch and file names.

## 2. Make a reviewable change

Keep code, tests, and documentation in one coherent change. Add a user-visible change to `CHANGELOG.md` under `Unreleased`. Use the [dependency checklist](DEPENDENCY_CHECKLIST.md) if packages, actions, system tools, or build tools change. Run the tests appropriate to the files changed. For the full CI equivalent:

```bash
python -m pip install -e '.[dev,mcp,bridge,docs]'
bash scripts/ops/update_manifest.sh  # required after any loci_engine/ change
python -m pytest -q
python scripts/build_push_guide_pdf.py --check
git diff --check
```

The manifest is the engine tree hash used by node sync; forgetting it fails `tests/test_manifest.py` and can cause a node to treat a valid checkout as divergent. The PDF check is needed when the visual guide or its generator changes. The sealed TRS verification remains in `.github/workflows/ci.yml`; run it locally when the research package changes. On a read-only home directory, set the four `LOCI_*_PATH`/`LOCI_AGENT_REGISTRY` test paths to writable temporary files, as CI does.

## 3. Push and review

```bash
git add <changed-files>
git commit -m "Describe the change in the imperative"
git push -u origin <area>/<short-description>
gh pr create --base main --fill
```

Use the pull request template. Wait for both Python CI jobs and the TRS verification. Review the diff, test evidence, dependency impact, and any uncertainty before merging. Prefer a reviewed pull request over a direct push to `main`.

## 4. Verify and notify

After merge or an authorized direct push, fetch `main` and compare its remote SHA with the intended commit. Check the GitHub Actions result; a successful `git push` alone does not prove that CI passed. Record the commit, changelog entry, test results, and PDF guide location in the push summary. Send the summary to the designated recipients using an approved mail account. The [email template](PUSH_EMAIL_TEMPLATE.md) keeps that message consistent. Never put credentials or private data in a public commit or email.

If repository settings allow it, require the CI checks and pull request review on `main`. These settings are administered in GitHub; the workflow files alone do not make checks mandatory.

## Urgent direct push to `main`

Use only when the owner explicitly authorizes that route and waiting for a pull request would leave a material problem unresolved. Run the same checks, explain the reason in the commit or follow-up issue, push to `main`, verify the remote SHA and CI, and send the same summary. If CI fails, prepare a corrective commit or revert with the owner; do not describe the push as complete.

## Laptop sync

On an existing clone, run `git fetch origin` and `git pull --ff-only origin main` after the merge. For a new laptop, clone `https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE.git`. The visual steps are in [PUSH_GUIDE.md](PUSH_GUIDE.md) and [PUSH_GUIDE.pdf](PUSH_GUIDE.pdf).
