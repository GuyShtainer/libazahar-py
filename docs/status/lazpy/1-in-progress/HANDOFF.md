<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 01:26 (main loop). 1.19.0 is public and closed; main on GitHub is eccd3d9d. Phase 61 (laz-6100, release 1.20.0): every part is merged here (stick path fee41f88, matcher 0f6fdcb2, release tools be585fdf, smoothness in Python, live and the command line 9fe9680f). The review says GO AFTER FIXES (1 blocker, 9 shoulds); the fixes are done on 61-w at d402ccae, not merged; the second look says NO GO (a jerk of part of the box still passes), its cure is being built. The tests without the emulator have run on the joined code (they ran in lane W, which held all parts). Guy is here; the Mac and the PC are free for work.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6100: the cure after the NO GO in runs/p61/review-b1.md: rows where most tiles are lost are a cut; own cuts named; wording; two tests | .claude/worktrees/61-w | main | the tests that reach _smooth.py are green, committed on 61-w |

## Next steps, in order
1. laz-6100: when the cure is in and one more look at it says GO, merge 61-w (its diff is read, report runs/p61/f/report-f.md) and clear the worktree; correct the small box line in runs/p61/rel/v1.20.0.md ("1 in 180" is wrong) and name the answers changed by the fixes. The live and recording tests on the emulator run once, in runs/p61/rel/gates-mac.sh, not before.
2. laz-6100: after the fixes, the unpublished commits 117ed8a9..b182a493 of 54-int are rewritten before any push with `bash runs/p61/rel/clean-history.sh <54-int worktree> 54-int` (tried on a copy: 154 commits kept, tip unchanged, word gone; old tip in refs/backup); runs/p61/sim.sh; then release 1.20.0 with runs/p61/rel, order in its REPORT.md: core lazpy.15, host and ABI 18 as in 1.19.0, live protocol 18. The parts `CHECK-W` in the release notes are filled from runs/p61/w/report-w.md and the joined run.
3. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app test app on n2 is done: then ask for measure2, one question at a time, n2 first. The window was open at 23:15 without Guy near and closed again at 23:22; nothing was accepted. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. laz-6100, second release: 1b pad profile, 1c console recordings (lanes K2, W2; docs/plans/phase-61.md sections 5.2, 5.3, 7).
6. laz-6200 (not started, needs a core change): a fault or a count for 64-bit atomics at an address that does not divide by 8; plan it for the release after 1.20.0.
7. laz-500: the project was 26.88 GB at 00:20, the limit is 30. If more room is needed: the old release folders of runs/p51, p53, p54 (1.8 GB) must first be compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 3.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.
- Progress page not republished since 2026-12-31 18:25: the publish was refused for want of his approval. docs/progress.html is current. Blocks nothing.

## Pointers
- Items: 5600, 6100 and 500 beside this file; 4300 is in 3-waiting-on-guy; 5700, 5800 and 6000 are closed (5-done); the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
