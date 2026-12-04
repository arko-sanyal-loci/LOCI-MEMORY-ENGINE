# Local routing checkpoint

Experimental admission planning and pure dispatch validation. No production profiles or runtime dispatcher are enabled by this checkpoint. Hardware attestations must come from independently trusted runtime evidence; API residency alone does not prove physical GPU identity. CLI GGUF hashes and Ollama manifest digests are different identities.

Run: `python3 -m unittest discover -s tools/local-routing/tests -v`.

## Progress

- Complete: typed complexity/budget/privacy admission policy and pure response/residency validation.
- Local evidence: full development skill suite42 tests; this portable subset has25 tests. Workstation LOCI suite298 tests passed against live Ollama before disconnection.
- Remaining: live orchestration tests, measured profile admission, timeout cleanup integration and broader workload evaluation.
- Deferred: corpus compression until quality evaluation; Arc/site work until GPU readiness.

Host-specific helper/configuration, private records, credentials and raw operational logs are deliberately absent. This branch is a progress checkpoint, not a deployment or merge approval.

## Checkpoint practice

Commit and push coherent tested milestones while work is active; record commit URLs and outstanding gates. Verify remote branch SHA after each push. Never force-push shared history or automatically merge. A network failure must not be reported as a successful checkpoint.

## Connectivity findings

Observed reverse-tunnel failures include stream reset, banner timeout and absent listener. Workstation SSH and localhost authentication previously worked. An interactive SSH forwarding session restored access temporarily. An internet outage was reported. These observations do not yet establish a single root cause for every earlier failure; correlate timestamps with client/transport logs before changing configuration.
