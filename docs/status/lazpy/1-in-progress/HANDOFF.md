<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 23:54 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: the core with its fault switches on, then the 8 core faults | Mac lock p25-fault; runs/p25/faultbuild.sh, log runs/p25/faultbuild.log | main | "good core unchanged" in the log; then wake a8a36912c05899864 for the faults |
| laz-2500: the live results into the user guide (sonnet) | worktree p25, brief docs/briefs/p25-marks.md | a2810e0bb0f4975c3 | its report /tmp/libazahar-py-p25-marks-report.md |
| laz-2500: first Windows dev build of the new core, ABI 12 host, one boot (sonnet; waits on its own job on the PC) | the PC under its lock, C:/lazpy/w/p25; Mac folder runs/p25/pcdev | ab9c65d68794a70f5 | its report /tmp/libazahar-py-p25-pcdev-report.md |
| laz-2700: the one revision of the 1.8.0 release plan, and docs/briefs/p27-lanes.md (opus) | `main`, both files uncommitted | a76136f09736532ba | its report /tmp/libazahar-py-p27-rev1-report.md |
| laz-2600: lane C3, live `textures`, `depth`, `stems` (sonnet) | worktree p26-c2 from c6a7b419, docs/briefs/p26-lanes.md "C3" | ab1b4548f1a96232c | its report /tmp/libazahar-py-p26-c3-report.md |

Branch tips: `p25` 80c8fe32 (live tests in), `p26` 5fbb500d (`p25`, step 9, C2 whole); `p25-i` is merged, its worktree stays for the fault runs; p26-c2 stands on c6a7b419 for lane C3. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Phase 26: when lane C3 is back, read its diff and merge it into `p26`. Then V (the new core passed its live rows, so nothing else blocks it), docs, PC runs, as-built review.
2. Phase 25: the 8 core faults, the guide lane, the PC build report. Then lane N of phase 27 before the release builds and gates. Both as-built reviews are done, no blocker.
3. Phase 27: when the revision is back, commit it and start the lanes it marks as ready. Lane N (licence lines in the patches) comes before any release build of the core: a changed patch voids a built core.
4. Phase 24: the history clean-up is rehearsed (item 2400, runs/p24/rewrite.sh). Before the real run: tell Guy, no lane writing on `main`, docs/plans/phase-24.md step 2. After it nothing is merged between `main`, `p25` and `p26` until those are rewritten with the same script and base. No push before it.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
5. Clean-up through the ClearCache skill: finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md; reviews docs/reviews/p27-review.md, docs/reviews/p25-i-report.md
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
