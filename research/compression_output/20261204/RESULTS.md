# Interrupted run — 5 December 2026, Asia/Dhaka

The precommitted worker/protocol hashes matched on the workstation before one
launch. Both lanes initially reported no resident models. Four request-start
messages and three completion messages were observed through SSH; the connection
then ended with exit255. A subsequent reverse-forward probe was refused. The user
reports a workstation restart or power-off. This does not yet identify its cause
or establish that GPU inference caused it.

| Scheduled call | Worker-reported runtime/schema checks | Frozen exact-field comparison |
|---|---|---|
| NVIDIA: backup policy | Passed | All compared fields matched |
| Intel: incident handoff | Passed | `cause` differed; other fields matched |
| NVIDIA: incident handoff | Passed | `cause` and `hypothesis_source` differed; other fields matched |
| Intel: backup policy | Start observed; completion unknown | Unknown |

These are provisional stdout observations, not recovered provider responses or
independently verified device telemetry. The worker is designed to fsync attempt
receipts and raw provider responses before follow-up checks, but their survival
and contents must be read back before finalizing this report. No overall acceptance
rate, token/latency comparison, accuracy-loss estimate or GPU curve is claimed.
Manual summary fidelity review has not occurred. No case was retried or replaced.

## Scoring limitation requiring raw-output review

Keep the frozen golds and original scores unchanged. The incident schema permits
`cause` as string or null, but its gold is null. The source says the cause is
unknown without explicitly requiring null as its only representation. A string
such as `unknown` could preserve meaning while failing exact matching; a named
asserted cause could be substantive invention. The unavailable response is needed
to distinguish those possibilities. The exact `hypothesis_source` comparator can
likewise reject a faithful qualifier or detect genuinely wrong attribution.

Record a separately labelled manual taxonomy after recovery; do not relax the
gold, repair answers, recompute a flattering headline score or rerun exposed cases.
This diagnostic does not establish compressed-versus-uncompressed recall loss,
the target8% relative-accuracy bound or production readiness.

## Recovery gate

No new inference should be scheduled while the reported host reset is unexplained.
Restore SSH only, inspect the existing worker/attempt/provider/result files and
their hashes, and review read-only uptime/boot history, previous kernel journals,
GPU/driver faults, OOM, thermal and shutdown evidence. Missing or inaccessible
logs do not prove absence of a fault. Normal temperatures after reboot do not
exclude a prior thermal event; an abruptly ending journal alone cannot prove PSU
failure or hard power loss.

The fourth call remains unknown until receipts are recovered, even if its
completion line never reached this client. Existing originals, failed outputs,
protocol hashes and the earlier unsuccessful dependency experiments are retained.
