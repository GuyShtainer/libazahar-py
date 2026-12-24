<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 23:15 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: whole suite on `main` fc16d45b, released core | the Mac, background task bdbcqxsyj, output runs/p24/mac.log and mac.xml | main | the task ends |
| laz-2400: host build and joined tests of `main` fc16d45b | the PC under its lock, background task bwiwlo4x9, output runs/p24/pc.out | main | the task ends |
| laz-2500: second Mac dev build of the new core with the fixes, waits for the Mac lock | background task bw4caawcm, runs/p25/join/build2.log | main | the task ends with build rc=0 |
| laz-2500: step P3, rewind repeats the controls (sonnet) | worktree p25-p3, docs/briefs/p25-p3.md | aed9fb01b687fd1c5 | its report, as the brief says |
| laz-2600: lane C1, settings and flags in live sessions (sonnet) | worktree p26-c1, docs/briefs/p26-lanes.md section C1 | a0e5160655be8939b | its report, as the brief says |

Branch tips: `p25` e826ebd2 (holds `main` and the core fixes), `p26` f284d874 (holds `p25`). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Read both joined runs, fix what is red, write the result into items 2100, 2200, 2300 and 2400 where they are open, and at `<!-- step 7: suite results -->` in docs/release-notes/v1.7.0.md.
2. Core fixes are in `p25`. Copy the patches to runs/p25/devcore-mac/core/patches, second Mac dev build with runs/p25/join/build.sh (about 8 min, Mac lock), a host (ABI 12) from `p25` in its
   own build/ folder, boot the test app. Then the PC dev build: copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there first; PC lock.
3. Merge P3 into `p25`, then `p25` into `p26`; merge C1 into `p26`. Then phase 25: docs, the fault run, lane I last (test_p25_live.py L1 to L5, test_state_cores_live.py L6), release builds, as-built review.
4. Phase 26 after C1: main's step 9 (recipe in docs/reviews/p26-d-report.md), C2 as two agents in sequence, C3, V, docs, PC runs, as-built review.
5. Phase 24: lane D (`p24-d2` 6655b261, read, docs/reviews/p24-d2-report.md) goes into `main`; update its Windows sentences with the PC run. A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. Then the history rewrite (plan, step 2): commit 986afbdd
   (docs/reviews/p20-s0-report.md line 2) holds a private word and a home path, not on GitHub. Rehearse first, tell Guy before it runs, no lane writing. No push before it.
6. Clean-up through the ClearCache skill: finished phase folders on the PC and runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600); plans docs/plans/phase-24.md, phase-25.md, phase-26.md; core review docs/reviews/p25-core-review.md
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
