# LOCI open PR snapshot — 2026-12-04

Read-only snapshot. All drafts; no merges or closures.

| PR | Title | Base | Head |
|---|---|---|---|
| #20 | Stage per-user SQLite isolation and local GPU routing tools | main | `0555c8a69b25f752d48d67750ecf325c9f8fa637` |
| #19 | Billo Relay | LOCI integration and VPS staging checks | main | `78785895f20b5eb9fce6136c526b68b2cf546489` |
| #18 | Stage Garena coordination: ordered chunk permits, load backpressure and user notices | main | `0b5e1b97bb92149ad77ed7d5e99960d67b6a586d` |
| #17 | Fix MCP sync dispatch and legacy compatibility | main | `7fa7d5bf3e03cc5df36e99795da16b4f56292438` |
| #16 | Wire ethics observations into LOCI governance | main | `a95d104c6cee60e634e126faa580a1e993e1c425` |
| #13 | Add EthosSymPrev application guidance and reinforcement | main | `c6ac851ba74dc225e5d92589817cc48caeeced22` |
| #12 | Add consent-gated direct conversation stream adapter | codex/rag-appendix-journal-2026-11-21 | `907e00f420d45f15af3b84400f450dcde2f6f3af` |
| #11 | Add AGPL-3.0 license and commercial licensing terms | main | `cc755ab110e822fb386259789c1c8d83b79bc604` |
| #10 | Add consent-gated RAG appendix journal | main | `6dc6cbbb3eb0ae9b7c10f6257304f452389b33b9` |

PR12 is stacked on the PR10 branch. PR19 remote head differs from repair candidate f9daa96; verify ancestry/tree and exact CI before integration. PR20 does not establish end-to-end tenant isolation. PR13 has a specification/test conflict awaiting clarification. Other overlap claims need tree comparisons.

## Verified ancestry and content comparisons

- PR12 head907e00f is exactly one commit ahead of PR10 head6dc6cbb, zero behind; adds docs/DIRECT-STREAM-ADAPTER.md, rag/stream_adapter.py and tests/test_stream_adapter.py. Stream adapter checks journal consent but supplies no authenticated human/workspace boundary.
- PR19 head78785895 contains PR17 head7fa7d5bf as an ancestor (six ahead, zero behind). Reapplying PR17 to that head is redundant.
- PR18 and PR19 histories diverge (PR19 twelve ahead, five behind relative to PR18). Complete tree metadata comparison found identical blobs for architecture/GARENA-STAGED-STREAM.md, coordination_bus/garena.py and tests/coordination_bus/test_garena.py. Thus these Garena implementation/docs/tests are already identical despite divergent history; do not blindly reapply them. This is not proof that all PR18 changes are included.
- PR16 and main histories diverge (main four ahead, one behind); ancestry alone cannot resolve supersession. Three-dot comparisons describe changes from a merge base, not exact tip equality.

No PR closed, merged, rebased or marked superseded from these partial checks.

## PR16 exact-tip resolution

Enumerated all four PR16 changed files, then compared complete Git tree metadata at PR16 a95d104c6cee60e634e126faa580a1e993e1c425 and main 0ba44beb4664ca149d6cd5cd94a8d580791f4f3b (neither tree truncated). loci_engine/ethics.py, loci_engine/governance.py and tests/test_ethics_fusion.py have identical blob SHAs. Only manifest.sha256 differs: PR16 afbce8ee39183bfcacefed0a39f924da9a958055e0a74b8a2c23aeb4fd91cc9c versus main 62d7236b6baec540c7c2b51ac8b9d93ce734e08e4d32146daca47a13a2a16097. These are aggregate digest contents, not a missing implementation patch.

Conclusion: PR16's functional changes are already present at inspected main. Do not reapply its implementation or replace the current manifest with the old aggregate digest. This supersedes the earlier ancestry-only uncertainty above. PR remains open for maintainer disposition; no closure or merge performed.

## PR18 complete changed-file resolution

GitHub lists exactly three changed files in PR18; all three are the Garena implementation, architecture document and test file already compared. Their blobs are identical in PR19 at the inspected heads. This resolves the earlier partial-coverage caveat: all PR18 changed-file content is represented identically in PR19. Histories still diverge, so prefer the integrated PR19 candidate rather than reapplying PR18. No merge or closure performed.
