# MCP synchronization contract recovery — 2026-12-01

Baseline: main at 22cda00781a540acaa3003bbb9076208b4cd7e53. Historical reconcile is already contained in main.

## Findings and scope
The primary tools/call branch returns an error before the duplicate legacy dispatch. sync_force has no reachable handler; sync_node_status invokes a mutating poll. Two independently initialized daemons can diverge. This change consolidates dispatch and makes status a read-only fingerprint plus counters. Legacy sync_status and sync_peers remain supported. Force generates a local delta, not proof of transmission or acknowledgment.

This is a contract-only patch. Do not deploy or enable remote synchronization. Existing LoopGuard remains in place. No changes to heat policy, consent, ethics thresholds or transport. Governance shadow integration is a separate review, dependent on PR #16.

## Validation
Isolated CPU helper suite: 18 passed (mock daemon only). The adapter and tests are staged. Full package, actual RPC integration, CI, and laptop checks remain required. Use isolated temporary databases and ledgers, compare main and candidate at pinned commits with matching synthetic inputs. Record compilation, lint, pytest, sealed TRS verification, CPU timings and raw failures. Never use real private memory or credentials in fixtures.

## Follow-up handoff
1. Observe-only ethics patch: compare against PR #16, restore missing tests; do not enable enforcement or invent consent.
2. Unified ethics/learning/store patch: port missing regression cases only, including elapsed heat decay and original versus restoration timestamps. Use separate worktrees.
3. Arc PRs #19 and #24: trace authenticated scoped adapter and local EngineSync. Do not claim live VPS replication. Verify generated/queued/sent/received/applied/acknowledged separately.

Historical sources: Dropbox /loci-patches/loci-memory-engine-reconcile.patch and November 8 workstation handoff; canonical node_sync_daemon.py, thermal_gradient.py, and mcp_server.py.
