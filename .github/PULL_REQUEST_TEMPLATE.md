## Change

What changed, why, and what user-visible behavior differs?

## Push readiness

- [ ] The branch follows `<area>/<short-description>` and targets `main`.
- [ ] Relevant tests pass; results and any limitations are listed below.
- [ ] `git diff --check` passes.
- [ ] `manifest.sha256` was regenerated if `loci_engine/` changed.
- [ ] `CHANGELOG.md` has an `Unreleased` entry, or this is documentation/test only with no user-visible change.
- [ ] Setup, user guide, and decision records are updated where behavior or architecture changed.
- [ ] The dependency checklist was completed if packages, actions, or build tools changed; otherwise no dependency impact.
- [ ] No secrets, private data, or unsupported claims were added.
- [ ] Authorship and provenance are accurately credited.

## Verification

Commands, results, and any untested environment:

## After merge

Verify the remote `main` SHA and CI result. Send the push summary using `docs/PUSH_EMAIL_TEMPLATE.md` to the confirmed recipients.
