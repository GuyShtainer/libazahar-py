<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 10:44 (main loop). 1.19.0 is public; main on GitHub is eccd3d9d. 1.20.0 (laz-6100) passed every gate and waits for Guy's yes to publish. 1.21.0 (laz-6300 and the worn pad) is tested and follows it; the next core (laz-6200) is tested and follows that. Guy's night flag is from 01:50: night rules (ask nothing) until his good morning. About 02:25 he approved the next features in advance (laz-6300).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6100: 1.20.0 at 2edbfde0, ready to publish; nothing is running | .claude/worktrees/rel61, branch release-1.20.0-2 | main | Guy answers the first question under "Waiting on Guy" |

## Next steps, in order
1. laz-6100, release 1.20.0, all from runs/p61/rel (order: REPORT.md section 4). The branch is release-1.20.0-2; never publish an older commit (runs/p61/audit-1.md, B1).
   - pre.ok, audit.ok, install.ok and ci.ok all hold 2edbfde0 (10:02). Publish only through release-all.sh (publish.sh does not check ci.ok). It was refused once by auto mode at 10:03, before anything ran: run it only after Guy says yes here.
   - After his yes: `release-all.sh`, `after-public.sh`, `gh-install.sh`, `published.py '- <installs line>'`. `push.sh p3` also deletes the branch on GitHub: only with Guy's yes.
   - A gate that fails stops the release; its old results are in runs/p61/rel/ (the old state folder).
2. laz-6300 with laz-6100 (the worn pad): release 1.21.0 from 54-int, after 1.20.0 is public. Every test is done. Draft notes: runs/p63/rel/v1.21.0.md (one TODO(result) line is open). 54-int and 61-w2 have the same history to tidy as an older commit did: run `runs/p61/rel/clean-run.sh <branch>` before the first push. Do not shift lines in runs/p63/phase-63.md, the briefs cite them.
3. laz-6200: built, reviewed and tested (whole suite 0 failed), branch 64-w, tip e7ad1a11. **It does not go into 54-int before 1.21.0 is cut**: it brings ABI 19 and lazpy.16 into a tree that ships lazpy.15. The cores to ship: runs/p64/K2/cores (not runs/p64/K/cores). What its release must change: runs/p64/W/report-W.md, "Open".
4. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app on n2 is done: then ask for measure2, one question at a time, n2 first. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project was 26.88 GB at 00:20, the limit is 30. If more room is needed: the old release folders of runs/p51, p53, p54 (1.8 GB) must first be compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it. Ended, merged and to be cleared through ClearCache: worktrees 61-k2, 63-w, and 64-k and 64-l (joined in 64-w); runs/p63/sim (252 MB).
7. laz-6700 (not started): what real consoles showed and the emulator did not. Needs a plan and one opus review first; numbers in runs/p67/gaps.md. It can be planned while 1.20.0 waits.

## Waiting on Guy (only what blocks a step above)
- **Publish 1.20.0?** Every gate passed; auto mode refused the command. His yes lets `release-all.sh` push the tag v1.20.0, make the release public as the latest with its 18 files, and push main. Holds back steps 1 to 3.
- (night) The history was tidied before the release.
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- (night) Blocks nothing: progress page not republished since 2027-01-01 02:59. At 03:30 and 04:32 the publish was refused: each one needs its own approval, which only he can give. docs/progress.html is current. Do not try again before his good morning.
- The history was tidied before the release.

## Pointers
- Items: 5600, 6100, 6200, 6300 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
