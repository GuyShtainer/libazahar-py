<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 00:52 (main loop). 1.19.0 is public and closed; main on GitHub is eccd3d9d. Phase 61 (laz-6100, release 1.20.0) is being built: the stick path (fee41f88) and the smoothness matcher (0f6fdcb2) are merged here; two lanes run. Guy is here; the Mac and the PC are free for work.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6100: lane W, smoothness in `emu.smooth`, `live smooth` and the command line, the guide, the tests on the real core; brief runs/p61/briefs/W.md. Steps 1 to 5 committed, on steps 6, 7 and the gate | .claude/worktrees/61-w (2dce56c1 at 00:52) | aaccef3aa5bf6b867 | runs/p61/w/report-w.md is complete, branch 61-w committed |
| laz-6100: lane REL, the release scripts of 1.20.0, dry runs only; brief runs/p61/briefs/REL.md | .claude/worktrees/61-r (b23f420d at 00:52), runs/p61/rel | aac65d9212ef221bf | runs/p61/rel/REPORT.md is there, branch 61-r committed |

## Next steps, in order
1. laz-6100: check lane W's report against its brief (five red proofs, gate lines, T7 to T10; own cuts and gaps do not count in `check`), merge 61-w into 54-int, clear its worktree.
2. laz-6100: the tests by the tree once on the joined code; one as-built review (opus) by runs/p61/briefs/R.md (written); fixes; merge 61-r after reading its change to tools/mkrelease.sh (no check may be weaker); runs/p61/sim.sh; then release 1.20.0 with runs/p61/rel, order in its REPORT.md: core lazpy.15, host and ABI 18 as in 1.19.0, live protocol 18. The part `CHECK-W` in the release notes needs lane W's facts.
3. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app test app on n2 is done: then ask for measure2, one question at a time, n2 first. The window was open at 23:15 without Guy near and closed again at 23:22; nothing was accepted. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. laz-6100, second release: 1b pad profile, 1c console recordings (lanes K2, W2; docs/plans/phase-61.md sections 5.2, 5.3, 7).
6. laz-500: the project was 26.88 GB at 00:20, the limit is 30. If more room is needed: the old release folders of runs/p51, p53, p54 (1.8 GB) must first be compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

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
