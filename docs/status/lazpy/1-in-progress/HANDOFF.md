<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 23:20 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: whole suite, code of `main` fc16d45b, released core | the Mac under its lock, background task bdbcqxsyj, output runs/p24/mac.log and mac.xml | main | the task ends |
| laz-2400: host build and joined tests of `main` fc16d45b | the PC under its lock, background task bwiwlo4x9, output runs/p24/pc.out | main | the task ends |
| laz-2500: second Mac dev build of the new core with the review's fixes, waits for the Mac lock | background task bw4caawcm, runs/p25/join/build2.log | main | the log says build rc=0 |
| laz-2500: lane I part one, live tests written but not run (sonnet) | worktree p25-i, docs/briefs/p25-last.md section I | a8a36912c05899864 | its report; part two starts by a message once the new core is built |
| laz-2500: user docs of the new controls (sonnet) | worktree p25-docs, docs/briefs/p25-last.md section docs | a23389a5ffb347b16 | its report |
| laz-2500: as-built review of host and Python side (opus) | read-only on `p25`, docs/briefs/p25-last.md section review | a33233137efbf8b6c | its report |
| laz-2600: lane C1, settings and flags in live sessions (sonnet) | worktree p26-c1, docs/briefs/p26-lanes.md section C1 | a0e5160655be8939b | its report, as the brief says |

Branch tips: `p25` 13061689 (holds `main` with rewind, the core fixes and step P3), `p26` f284d874 (holds `p25` 95571a2e, so neither of the last two). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. When lane C1 is done: read and merge it into `p26`, then merge `p25` into `p26`.
2. Read both joined runs, fix what is red, write the result into the open items of phases 21 to 24 and at `<!-- step 7: suite results -->` in docs/release-notes/v1.7.0.md; the Windows sentences to
   update are listed in docs/reviews/p24-d2-report.md.
3. After the dev build: the ABI 12 host is built in worktree p25, build/. Boot the test app with the new core. Then the PC dev build: copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there first; PC lock.
4. Phase 25: act on the review; wake lane I for part two with the path of the new core (Mac lock); then the fault run, release builds, live results into the docs at the `<!-- p25 live: L -->` marks.
5. Phase 26 after C1: main's step 9 (recipe in docs/reviews/p26-d-report.md), C2 as two agents in sequence, C3, V, docs, PC runs, as-built review.
6. Phase 24: a Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. Then the history rewrite (plan, step 2): commit 986afbdd (docs/reviews/p20-s0-report.md line 2) holds a
   private word and a home path, not on GitHub. Rehearse first, tell Guy before it runs, no lane writing. No push before it.
7. Clean-up through the ClearCache skill: finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600); plans docs/plans/phase-24.md, phase-25.md, phase-26.md; core review docs/reviews/p25-core-review.md
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
