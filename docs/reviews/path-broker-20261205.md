# Path Broker: local scheduling and grounded-idea pilot
Review candidate, not a live routing change. The existing engine broker is unchanged.
The prototype keeps the design goal of an embedded broker with independent work
lanes, without treating the Intel and NVIDIA cards as one VRAM pool or warming
ambient memory. It invokes a pinned, offline Vulkan runner; there is no HTTP
endpoint, paid provider, auto-retry or fallback in this path.

## Dispatch and failure
* A bounded queue serializes work on each named physical lane, with parallelism
  only for independent jobs on the two lanes. The existing runner holds a
  host-local per-device advisory lock. Direct GPU clients that ignore that lock
  are not controlled by this scheduler; there is no multi-host lock here.
* Queued work can be cancelled. Cancelling a running future does not release
  its worker. Missing or unverified completion quarantines the lane inside the
  current broker. This is not a durable lease; reconcile the actual process
  externally before restarting. Dependencies are accepted only by the owning
  caller’s verification callback for the exact original future.
* Speculative scheduling of independent jobs is not speculative token decoding.
  No speculative decoder is enabled. A policy predicate is ready for benchmark
  evidence on the exact target, draft, backend and fixture. It requires at
  least 20 paired outputs, exact output parity, verified device fit, a measured
  lower bound of at least 5% median gain, and no p95 regression. These are
  provisional review thresholds, not measurements or approval. The pinned
  current runner has no activated compatible draft path. Do not compare only
  decode tok/s, skip verification, or infer gains from two active devices.
* Module import does not start any service. This candidate is not wired into
  production chat, queues, memory, or an existing Ollama endpoint.

## Evidence
Host-local pilot used the same pinned Qwen2.5-Coder-7B-Instruct Q4_K_M,
128-token broker cap (96 requested per trial), same device per paired case,
counterbalanced arm order on each card, temperature 0, seed 42. Each arm had 4
invented task examples. No personal materials or human participants were used.
The two conditions were a direct classification prompt and the same prompt
with an explicit evidence challenge. This is not independent review and is
not an end-to-end validation of the research framework.

First run: 8/8 local backend completions; 0/8 strict JSON, 0/8 parsed with the
initial parser. A diagnostic captured an exact terminal marker after fenced
JSON. The single rerun kept all eight prompts and hardware assignments
unchanged. A narrow parser change accepts only the exact terminal marker and
a complete JSON fence; either still fails the raw strict JSON check. Failures
from both runs were kept.

Second run:
* 8/8 full device-placement receipts. No same-lane runner intervals overlapped;
  7 cross-lane runner-interval pairs did. This is host-runner timing, not
  synchronized device-kernel tracing or proof about other applications.
* Both arms judged 2/4 verdicts correctly. Direct matched 1/4 decisive source
  sets; challenge matched 0/4. Both arms were 0/4 strict JSON; all 8 parsed with
  transport-envelope normalization. Finding a falsifier field does not show
  that the falsifier is actually useful.
* Do not promote this model, claim an adversarial benefit, or infer an optimum
  weight or speculative speedup from these results. Next, test the same intact
  cases with one pinned chat-template/structured-output-capable candidate,
  make scoring blind to the arm, and then run a fresh held-out set.
* Full live runs used the broker module SHA-256
  `7f5ecbd8c57b61ea74ffee10f1113dad4a539ef0f1c1050ac547ce45e60eeedd`.
  Subsequent source-only hardening added closed-state checking and exact receipt
  validation. Six control test methods with seven subtests and lint passed on
  the updated module. Live reports below are not attributed to those later edits.

## Reproduce
Run `python -m pytest -q tests/test_path_broker.py`.
On the verified host only, with the owner-installed pinned runner, run
`python -IB research/path_broker/benchmark.py`.
The benchmark expects no active competing out-of-broker GPU workloads and does
not install models. Review receipts privately before sharing.
