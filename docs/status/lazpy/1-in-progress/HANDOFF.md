<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 23:43 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: whole suite, code of `main` fc16d45b, released core | the Mac under its lock, background task bdbcqxsyj, output runs/p24/mac.log and mac.xml | main | the task ends |
| laz-2500: second Mac dev build of the new core with the review's fixes, waits for the Mac lock | background task bw4caawcm, runs/p25/join/build2.log | main | the log says build rc=0 |
| laz-2600: lane C2 part 2, rewind in live sessions: `start --rewind`, verb `back` (sonnet) | worktree p26-c2 from `p26` d65a8f90, docs/briefs/p26-lanes.md "C2" part 2 | ad11dd0494ff9690a | its report |
| laz-2500: first Windows dev build of the new core, ABI 12 host, one boot (sonnet) | the PC under its lock, C:/lazpy/w/p25; Mac folder runs/p25/pcdev; code of `p25` fdea356f | ab9c65d68794a70f5 | its report |
| laz-2700: review of the plan of release 1.8.0 (opus) | read-only, docs/briefs/p27-review.md; writes docs/reviews/p27-review.md on `main`, uncommitted | a70b699dcf3290333 | its report |
| laz-2400: rerun of the three microphone tests with a fresh helper, after the suite | background task b6ep8skje | main | the task ends |

Branch tips: `p25` 4d479379 (review fixes, version tests on ABI 12), `p25-i` 5cf67580 (live tests and `p25`, not merged), `p26` f7a64266 (`p25`, step 9 and C2 part 1 in). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Three tests of tests/python/test_p12_mic_host.py failed in the Mac suite, probably because build/mic-gate is older than the host library; task b6ep8skje rebuilds it and reruns them. Phase 26: when lane C2 part 2 is back, read its diff, merge it into `p26`, run the four live and recipe test files once, then C3, V, docs, PC runs, as-built review (briefs: docs/briefs/p26-lanes.md).
2. The PC run is green (item 2400). When the Mac suite ends: test_p22_live.py with capstone (runs/p22/venv), fix what is red, write both results into the open items of phases 21 to 24 and at `<!-- step 7: suite results -->` in docs/release-notes/v1.7.0.md; the Windows sentences to
   update are listed in docs/reviews/p24-d2-report.md.
3. After the dev build: the ABI 12 host is built in worktree p25, build/. Boot the test app with the new core. The PC dev build runs beside it (agent ab9c65d68794a70f5); it also copies the PC's lazpy.5 core to runs/p25/core-lazpy5/.
4. Phase 25: lane I part one is done (`p25-i`, docs/reviews/p25-i-report.md); when the core build ends, wake agent a8a36912c05899864 for part two. Its branch already holds the review's fixes. Then the fault run (Mac lock), release builds, live results into the docs at the `<!-- p25 live: L -->` marks.
5. Phase 24: a Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. Then the history rewrite (plan, step 2): commit 986afbdd (docs/reviews/p20-s0-report.md line 2) holds a
   private word and a home path, not on GitHub. Rehearse first, tell Guy before it runs, no lane writing. No push before it.
6. Phase 27 (release 1.8.0): when the review is back, send it to the planner a76136f09736532ba for the one revision of docs/plans/phase-27.md; then its lanes T1, T2, D, N, S (named in the plan).
7. Clean-up through the ClearCache skill: finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md, phase-25.md, phase-26.md; core review docs/reviews/p25-core-review.md
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
