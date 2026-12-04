# Garena + MCP VPS staging handoff — 2026-12-01

## Reproducible sources
- LOCI PR #17: 7fa7d5bf3e03cc5df36e99795da16b4f56292438 (CI run 46660382828, success).
- LOCI PR #18: 0b5e1b97bb92149ad77ed7d5e99960d67b6a586d (CI run 46665042020, success).
- This integration branch starts at #17's exact commit and imports #18's three files without modifying the original review branches. Both components must pass together. Do not merge main or promote production merely because staging passes.

## Host procedure
An operator with existing authenticated access must inventory the Arc VPS and new KVM standby, confirm the intended host identity and unprivileged deployment account, then use scripts/ops/stage_garena_vps.sh. Run the read-only check first; it validates disk space, chrony status/error and a prepared Python test environment. If it passes, run the script with --stage and the exact integration PR head SHA after combined CI is green. Fetch once per target into an isolated per-commit checkout, verify commit and engine hash, compile and run the Garena and MCP focused suites against temporary test stores. Identical repeated staging requests reuse a clean checkout under a local lock. Failed/dirty candidates cannot become an approved stage. The script uses a stricter 100 ms clock gate for staging, deliberately not the runtime adaptive policy.

The script passed Bash syntax validation and seven synthetic fixture scenarios on a local temporary Git source: read-only check, fresh stage, repeat stage, clock warning and stage rejection, excessive clock error, invalid commit and dirty checkout rejection. No real VPS was contacted. The fixture used dummy tests, not the full repository; GitHub CI separately tests the combined engine.

## Deployment boundary
No live checkout, service, live database, firewall, time daemon or credentials are changed. No automatic package install or promotion. Report each target's observed result and validation log before approval. Stage the identical commit on the primary Arc VPS and KVM standby only after target verification; use independent artifact validation, rollback baseline and authenticated approval before activation. Do not sync live SQLite files. Garena requires a single authoritative coordinator and authenticated worker/telemetry/receipt adapters. Those and Arc chat notice delivery are still pending. NTP discipline and actual target readiness must be verified on the hosts.

## Arc/laptop Codex
Arc #25 defines the command-center contract. Keep its work separate from active Arc #23/#24. Use the integrated LOCI pin for CPU testing and prepare a read-only host preflight, not a production rollout. No credentials in logs, Git, chat, or fixtures.
