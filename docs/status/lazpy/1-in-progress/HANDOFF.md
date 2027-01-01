<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 20:16 (main loop). 1.21.0 is public and closed (main at a12ca598); 1.22.0 is in its last checks. Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6200: release 1.22.0, last checks: GitHub's tests, fresh installs on the Mac and the PC; chain.sh publishes by itself (the owner's yes is in word-publish) once all pass and audit.ok is there | .claude/worktrees/rel64 (branch release-1.22.0 at c01b0fa6, pushed); runs/p64/rel/chain.run, ci-gate.run, installs.run | main | chain.run ends with "final rc" or "STOP" |
| laz-6200: the legal check of 1.22.0 (brief runs/p64/briefs/AUDIT.md) | report runs/p64/audit-1.md; runs/p64/rel/audit.ok only when shippable | ae31d9d924809f1ee | it hands back |
| laz-6700: lazpy.17 built afresh from 67-k2, then the saved-state test on it (runs/p67/S/build.sh) | runs/p67/S/core, cores/fresh.dylib; logs build.log, fresh.log | main | it prints "test rc" |

## Next steps, in order
1. laz-6200: when chain.run says "final rc 0": from runs/p64/rel `bash after-public.sh`, `bash gh-install.sh`, then the closing texts (STATUS.md, docs/CI.md, the release notes) and `bash push.sh p3`, which also deletes the finished branch. At "STOP": read the named .run file, mend, restage.sh, push.sh p2, chain.sh again with a new audit.
2. laz-6500 (plan docs/plans/phase-65.md): lanes B (branch 65-b, 3a3c7def) and A (branch 65-a, ab448796, on top of 3408549f) are done, not joined; reports runs/p65/B/report-B.md and runs/p65/A/report-A.md. Lane C (command line, runs/p65/briefs/C.md, sonnet) starts after both are merged and phase 67 is joined; what it must add for A is in item 6500. Keep runs/p67/K2/cores/release.dylib until C is done.
3. laz-6700 (plan docs/plans/phase-67.md, branch 67-k2 at 6fd3407f): joins 63-int once 1.22.0 is public (ABI 20, lazpy.17). Before release 1.23.0: tests/python/test_state_set_live.py is red on BOTH lazpy.17 builds (release and fault, seen twice, runs/p67/S/run.log), so it is the new core, not one file. No later patch touches the files of patch 0080. The fresh build of 67-k2 runs now (row above). Green: that core is the trial core from now on, and K2's edits made in place are the cause. Still red: compare the built sources with patch 0080. Give the test a row in the release gates. Then a new card to Guy for its push.
4. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Rules, calls and limits: runs/p56/measured2/RULES.md and item 5600.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project is 22.7 GB, the limit 30. Next to clear: worktrees rel63, 67-l, 64-x, 67-k and runs/p63/rel's clones and payloads, once 1.22.0 is in its checks. The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: two small questions about GitHub, in runs/p54/audit-2.md section 5 and runs/p63/audit-1.md, S2.
- The live progress page shows 2027-01-01 17:34. Guy said yes in a card, but the publish tool still wants his own approval of the call (19:33). Blocks nothing.

## Pointers
- Items: 5600, 6200, 6500, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md; phase 67: docs/plans/phase-67.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check). They name only commits of the branches in use. Branches 54-int, 64-w, 61-k, 61-r, 61-s, 61-w and 61-w2 stay local and are never pushed.
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
