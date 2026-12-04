# Public work-repository Cloud setup

A reusable dependency setup helper for an explicit allowlist of public work repositories owned by `arko-sanyal-loci`. Twelve entries were confirmed public through unauthenticated GitHub repository metadata on 2026-12-04. Anything outside the allowlist is refused, including `--only` overrides. Generic private/personal/backup name guards prevent accidental expansion into protected categories. Public visibility can change; this historical verification is not a perpetual visibility guarantee.

Run from a shell terminal, using your downloaded script location:

```bash
bash install-cloud-repos.sh                 # plan only
bash install-cloud-repos.sh --apply         # install dependencies in isolated snapshots
bash install-cloud-repos.sh --apply --only loci-coordination-bus
```

For a Cloud setup-script field, paste the entire `cloud-environment-setup.sh`; this variant applies by default. Review the plan and allowlist first. Requirements: Python3.12+, Git and uv; Node projects also need npm. The script can install a run-local Node26/npm11 toolchain when required. Use `--root` for the checkout parent and `--state` for a private run-storage directory. It does not create or publish a saved Cloud environment.

Existing branches, uncommitted edits, environments, databases and services are preserved. Missing allowed repositories are cloned; committed HEAD is archived into a new owner-private snapshot. Dependency installation happens there, never in the original checkout. The script does not pull/reset/merge/push, migrate memory, download model weights, enable services or deploy applications. Run reports, dependency resolutions and logs are retained under the configured state directory. Successful setups may be reused for unchanged commit/installer/Python selection. Failed setups remain inspectable; a subsequent explicit run can retry them. Root projects without supported manifests are marked source-ready, not fully built.

Frozen uv/npm locks are used where present; otherwise dependency resolution can change. Build hooks execute normally and may access the network: a snapshot is not an operating-system sandbox. Existing environment variables and configured Git authentication remain available to child processes; review the base environment and repository build code accordingly. Do not place secrets in logs or publish private run reports. The script's paths and file checks do not provide protection from a malicious process with the same OS account.

Validation of this public variant: both Bash scripts pass syntax checks; disposable local Git fixtures pass dirty-work/database/environment preservation, committed-source isolation, continuation after a failed repository, unknown/protected-name refusal, symlink refusal, and owner-only artifacts. These tests perform no real dependency installations or model calls. They do not establish that every allowed repository currently builds or runs. No historical private inventory, machine-specific reports or installation receipts are included.
