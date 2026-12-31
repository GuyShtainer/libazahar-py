<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 00:03 (main loop). 1.19.0 is public as the latest release (18 files, 2026-12-31 23:44, tag at b6f7d920); main on GitHub is eccd3d9d; the branch release-1.19.0 is deleted there. Installed from GitHub on the Mac and the PC: passed.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6000: GitHub's live Windows test of main eccd3d9d (run 53044716881; read its RESULT line, not the green mark) | GitHub, watched from the Mac | main | the run has ended and is read into runs/p60/rel/live2.log |
| laz-6100: the revision of the plan by its review; writes runs/p61/phase-61.md, briefs/K.md and briefs/S0.md | read-only | a82f9a9db760d54df | the two briefs are there |
| laz-500: clean-up of 57-l1, 58-k and 60-f, report runs/p60/report-clean.md | Mac | a59978d0715c8a4cd | the report is there |

## Next steps, in order
1. laz-6000: if the live run is green, move the item to 5-done with its Evidence. If red, repair the tests on main; the release stays. Never publish.sh again.
2. laz-6100: copy the revised plan to docs/plans/phase-61.md, send lane K (sonnet, own worktree) and step 0 on their briefs; part 2 is built only if step 0 allows it.
3. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app test app on n2 is done: then ask for measure2, one question at a time, n2 first. The window was open at 23:15 without Guy near and closed again at 23:22; nothing was accepted. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Clean-up through ClearCache, own project only, by a cheap agent (29.68 GB of the 30 allowed at 16:27; what is left and why: runs/p55/report-clean.md). 1.18.0 and 1.19.0 are public, so 57-l1, 58-k and 60-f (all in main on GitHub, checked 23:58) can go. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
6. For the next release: runs/p60/sim.sh (a clone with only what GitHub's live Windows machine has, 40 s) becomes a gate before the version commit; its test file list and paths are 1.19.0's.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 3.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 6000, 500 and 4300 beside this file; 5700 and 5800 are closed (5-done); the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
