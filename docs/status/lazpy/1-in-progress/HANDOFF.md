<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 03:21 (main loop). 1.19.0 is public; main on GitHub is eccd3d9d. 1.20.0 (laz-6100) is held: an older commit passed every install but not the legal audit; its cleaned history is ready in a scratch copy and not pushed. Guy sleeps since 01:50: night rules (ask nothing) until his good morning. About 02:25 he approved the next features in advance (laz-6300).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6100, second release: fixes after the review (brief runs/p61/briefs/F2.md) | .claude/worktrees/61-k2, branch 61-w2 | a559b4609b071e85f | runs/p61/w2/report-f2.md is written and it hands back |
| laz-6200: the plan of phase 64 is revised, briefs K, L, W are written (brief runs/p64/briefs/V.md) | writes below runs/p64 | adb97563daaa107f8 | plan and briefs are written |

## Next steps, in order
1. laz-6300 (docs/plans/phase-63.md): V (5cdcc778) and PX (27488465) are merged; their reports runs/p63/V/report-V.md (section 6) and runs/p63/PX/report-PX.md hold the guide's text for lane W, which also exports ScreenIs and VarPlace from libazahar. Their worktrees and branches are cleared. The briefs cite the plan by line: do not shift lines in runs/p63/phase-63.md.
2. laz-6100, second release: W2 has ended (report runs/p61/w2/report-w2.md). Branch 61-w2, tip 5444ed1c, holds K2, W2, the Wireless refusal and 54-int joined; 90 touched tests passed there. The review says GO AFTER FIXES with one blocker (runs/p61/review-pad.md): the fixes run. Then a short opus re-check of the fixes, because there was a blocker, `sh runs/p61/joined.sh` in the background (docs, the not-slow suite, the live tests it reaches; waits for the Mac lock), and the merge into 54-int. Nothing of it goes into 1.20.0.
3. laz-6300, lane W (brief runs/p63/briefs/W.md: wiring, live commands, guide, protocol 20; worktree 63-w, still to be made): starts when step 2 is merged, because it shares 9 files with 61-w2.
4. laz-6200 (phase 64): reviewed (runs/p64/review-64.md), the revision runs. Then: copy the plan to docs/plans/phase-64.md, start lanes K (core, host, test app) and L (library files) from 54-int with the briefs in runs/p64/briefs; W waits for the join of phase 63.
5. laz-6100, release 1.20.0, all from runs/p61/rel (order of steps: REPORT.md section 4):
   - **The history was tidied before the release. The cure: runs/p61/rel/clean-copy-release-1.20.0, tip 60bd6805, same code and files, clean-scan 0.
   - The command refused by the automatic check at 02:55 did this: put the old state files of runs/p61/rel and runs/release/v1.20.0 into runs/p61/rel/ (the old state folder), BRANCH=release-1.20.0-2 in vars.sh, a clean-scan gate in push.sh, a new word-push, rel61 on the new branch at 599c72cb (Version 1.20.0), `push.sh p1`. Do all other work first, then repeat that one call once as the last of the turn; do not do it another way.
   - Then: `ci-start.sh`, `after-push.sh`, the three text commits again (3843e4b5, 61d59e38, 60bd6805), `pre.sh`, `push.sh p2`, `installs.sh`, `ci-gate.sh`, a new audit, word-publish, `release-all.sh`, `after-public.sh`, `gh-install.sh`, `published.py '- <installs line>'`. `push.sh p3` also deletes the branch on GitHub: only with Guy's yes.
   - 54-int and 61-w2 have the same history to tidy: `clean-run.sh <branch>` when their lanes have ended, before any push.
6. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app on n2 is done: then ask for measure2, one question at a time, n2 first. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
7. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
8. laz-500: the project was 26.88 GB at 00:20, the limit is 30. If more room is needed: the old release folders of runs/p51, p53, p54 (1.8 GB) must first be compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- (night) 1.20.0: push its cleaned history as the new branch release-1.20.0-2 on GitHub and go on with the release from there? Nothing is forced or deleted. Holds back step 5.
- (night) The history was tidied before the release.
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 6.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 7.
- The history was tidied before the release.

## Pointers
- Items: 5600, 6100, 6200, 6300 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
