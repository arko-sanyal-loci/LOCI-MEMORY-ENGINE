# Contributing to LOCI-MEMORY-ENGINE

This is the canonical LOCI engine repository. Start with the [push workflow](docs/PUSH_WORKFLOW.md), then use the [visual guide](docs/PUSH_GUIDE.md) when working from a laptop.

Before a push, follow the [organization and naming conventions](docs/ORGANIZATION_CONVENTIONS.md) and the [dependency checklist](docs/DEPENDENCY_CHECKLIST.md). Include a concise entry under `Unreleased` in [CHANGELOG.md](CHANGELOG.md) for any user-visible change. A documentation-only or test-only change may say `No user-visible change` in the pull request instead.

Use `<area>/<short-description>` for a working branch, open a pull request to `main`, and wait for CI. The pull request template records the checks, documentation, dependency review, and notification details. See the push workflow for the exception process when an urgent direct push to `main` is necessary.
