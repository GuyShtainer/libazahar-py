<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 00:15 (main loop). 1.19.0 is public as the latest release (18 files, 2026-12-31 23:44, tag at b6f7d920) and closed; main on GitHub is eccd3d9d, both Windows runs on it pass. Installed from GitHub on the Mac and the PC: passed.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6100: lane K, the stick path (part 1a), by runs/p61/briefs/K.md | .claude/worktrees/61-k | aa515654fffcb0e1e | its report is there, branch 61-k committed |
| laz-6100: step 0 of the smoothness number, by runs/p61/briefs/S0.md; needs runs/p60/rel/gh-mac/repo | Mac, runs/p61/s0 | a5fa243646af28baa | runs/p61/s0/report-s0.md is there |
| laz-500: clean-up, second round: old core build trees and the worktrees 57-j, 60-x, 53-l2; report runs/p60/report-clean.md | Mac | a59978d0715c8a4cd | "Round 2" is in the report |

## Next steps, in order
1. laz-500: read "Round 2" of runs/p60/report-clean.md; take the removed paths off docs/storage/in-use.tsv. The project was 35.80 GB at 00:03, the limit is 30.
2. laz-6100: read runs/p61/s0/report-s0.md by the stop rule (docs/plans/phase-61.md section 6): it decides whether part 2 is built. Check lane K's report and tests, merge 61-k into 54-int. Then the second release: 1b pad profile, 1c console recordings (briefs still to be written).
3. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app test app on n2 is done: then ask for measure2, one question at a time, n2 first. The window was open at 23:15 without Guy near and closed again at 23:22; nothing was accepted. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Old release folders under runs/p51, p53 and p54 (about 6 GB): decide by the list in that report what can go. The branch 58-v alone holds tests/host/pixels/v_*: keep it.
6. For the next release: runs/p60/sim.sh (a clone with only what GitHub's live Windows machine has, 40 s) becomes a gate before the version commit; its test file list and paths are 1.19.0's.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 3.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 6100, 500 and 4300 beside this file; 5700, 5800 and 6000 are closed (5-done); the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
