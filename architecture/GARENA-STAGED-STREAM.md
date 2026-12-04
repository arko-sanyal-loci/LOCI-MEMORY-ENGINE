# Garena coordination layer — staged streaming and backpressure
2026-12-01 · isolated service prototype

## Root cause and placement
The standalone loci-coordination-bus repository has been consolidated into the canonical engine. Extend coordination_bus/ here. The existing bus authenticates project operations and supports verified replay with a global row cursor. Node synchronization, however, can maintain independent in-process state and generate a local delta without a peer receipt. LOCI PR #17 repairs MCP dispatch; this branch handles update sequencing and staging, not the node transport or heat algorithm.

## Single authoritative writer and staged sequence
Arc command center → authenticated director → registered target → Garena permit → worker stage chunk → receipt → independent review → apply permit → apply receipt → acknowledgement → next update for that target.

Garena uses the same durable local SQLite file as SecureEventBus. Independent process connections acquire BEGIN IMMEDIATE before selecting and granting work. Target-to-worker assignments persist and conflicting assignments are rejected. A unique project/target/request key deduplicates submissions; mismatched metadata is rejected. One in-flight fenced permit per target; unrelated targets can proceed concurrently. This prevents duplicate claims within one authoritative database. Do not share a SQLite file over Dropbox, NFS or between VPSs; a remote deployment must expose one authenticated coordinator and use client RPC, not independent replica writers.

Stage writes must go only to an isolated staging area. Chunk permits specify offset and maximum bytes. Each chunk must return a matching receipt before the next permit; the last chunk reports the artifact digest. The service records the worker's attestation, not independent byte verification. Before approving apply, the trusted worker/adapter must verify the artifact signature, full content hash, schema, SQLite integrity and foreign keys, Glassbox chain and rollback baseline. Approval binds target and digest, expires, and requires a configured independent reviewer. A matching apply receipt is distinct from an acknowledgement. A failed digest or uncertain receipt quarantines the head; later updates to that target cannot bypass it. No automatic retry of ambiguous writes, no automatic promotion. Manual reconciliation/recovery API is a remaining requirement.

## Timing and adaptive load
Proposed initial policy, not production-calibrated:
- Use a current, authenticated, target-specific sample of normalized CPU, memory, I/O pressure and GPU pressure when applicable. Missing/stale/invalid telemetry pauses new permits (maximum age 15 s).
- Use the maximum pressure to protect the most constrained resource. Below 60%: normal. At 60–85%: reduce chunk budget and increase inter-permit interval. At or above 85%: pause new permits. A declared compute-intensity grade (1–3) reduces budget and increases interval.
- Normal budget: 1 MiB / intensity; interval 0.1 s × intensity. Under pressure, budget is scaled by max(0.125, 1-pressure), and interval becomes 0.5 s × intensity / that fraction. These are dispatch limits, not measured network throughput.
- Clock error = absolute estimated offset + uncertainty. Above 100 ms: throttle; above 500 ms, or no verified synchronization: pause. Require disciplined UTC on coordinator and target, with trusted NTP/chrony sources. Real target timestamps and duration metrics must be supplied by authenticated telemetry. Coordinator wall-clock receipts are separate from source event time; use causal IDs for ordering and monotonic timers in workers. No live clocks are configured by this patch.
- Re-evaluate between bounded chunks; a running application cannot be preempted by this library. Integrate cooperative CPU/GPU workload limits and persistent pacing across node jobs if required. Unknown or missed receipts fence the target.

## Streaming user notices
The notice table records a global monotonically increasing cursor and transactional queued, waiting, resumed, staging, throttled, staged, approved, applying, applied, quarantined and acknowledged events. The requester can replay after a cursor, even after reconnect. Repeated identical wait reasons are suppressed; state changes are still recorded. Status includes the original source timestamp and separate queued, staged, applied and acknowledgement receipt timestamps. Null means unknown. Never display applied as acknowledged or a stage permit as delivered.

Arc should attach this stream to the existing chat with a server-bound requester identity and a durable background receipt. Implement authenticated SSE or WebSocket delivery on top of cursor replay, with heartbeat, reconnect, backpressure and per-user notification filtering. Render reasons such as compute_saturated, clock_skew, approval_required, reconciliation_required and worker_receipt_pending. Do not poll from the UI directly against the database.

## Integration boundaries and tests
- Existing project/capability authorization is reused. Garena is an internal Python service, not a public tool. Raw caller-supplied actor, target-worker assignment, telemetry, receipt, or review claims must never be trusted; authenticated adapters must bind them server-side. The policy registry is still host-configured.
- Connect LOCI GovernanceGate / approved principles through its existing review path, initially observation-only as in LOCI #16; do not invent consent or modify thresholds. Keep this independent of mandatory replication authorization.
- Coordinate LOCI #17 (sync contract), Arc #23 (agent workflow), #24 (scoped runtime) and #25 (command-center dispatch). No overlapping UI or transport changes in this branch.
- CPU-only tests: concurrent claims, restart/pending receipts, FIFO and independent targets, chunk sizing and pressure, telemetry/clock errors, notice scope/replay/deduplication, approval integrity and expiry, quarantine, timestamps, invalid receipts. Run full canonical CI. Live VPS, transport, signed receipts, clock configuration, notification delivery and physical resource measurements are not implemented here.
