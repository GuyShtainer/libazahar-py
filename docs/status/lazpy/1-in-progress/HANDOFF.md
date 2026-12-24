<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 23:09 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: listing the host builds on the PC, a slow disk search | the PC, background task butl8qcb6 | main | its output file has the list |

Finished, read, not merged: `p21` 8d08995c into main after its live rows. `p25` is at 66d9af24, `p26` 53c370cf (made from `p25` b12c0f92, holds lanes T, S and D).

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Under the Mac lock, in worktree p21, with LAZ_CORE = runs/p19/cxi/core (the released core): test_p21_live.py, test_p20_live.py, test_p22_live.py. Then merge `p21` into main.
2. Beside it: a sonnet agent builds the core review's fixes, brief `docs/briefs/p25-fixes.md` (worktree p25-fix from `p25`). After its merge: a second Mac dev build (runs/p25/join/build.sh, with the
   patches copied to runs/p25/devcore-mac/core/patches), a host built from `p25` in its own build/ folder, boot the test app; then the PC dev build (copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ first; PC lock).
3. The joined suite once on main, Mac and PC. PC model: runs/p20/pcgate/ (new name in gate.sh, guard.ps1, cenv.sh; add capstone; live files of phases 20 to 23; apps from build/ plus testapp-files from
   runs/p23/d). The host in D:/lazpy/p8/p19/host was built 20:11, BEFORE the picture fix 50d6cd17 (21:02): use a newer host or build one there first.
4. Merge `p25` into `p26`. Step P3 after phase 21 is on main: record from `changed()`, not by sampling in `before_part`; `back()` sets old control values after the load, because the host sends the latest ones
   again; steps and texture watch have no getter; no early return while a cut is pending. Then docs, the fault run; lane I last. Phase 26 lane C1 needs phases 21 and 25 (P2) in `p26`.
5. Phase 24: lane D's second half (STATUS.md, USING.md, rewind paragraph, two faults; docs/briefs/p24-lanes.md). A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
   Then the history rewrite (plan, step 2): commit 986afbdd (docs/reviews/p20-s0-report.md line 2) holds a private word and a home path, not on GitHub. Rehearse first, tell Guy before it runs, no lane writing.
   No push before it.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600); briefs docs/briefs/p25-fixes.md, p24-lanes.md, p26-lanes.md; plans docs/plans/phase-24.md, phase-25.md, phase-26.md
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
