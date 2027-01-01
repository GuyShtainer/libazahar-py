<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 02:56 (main loop). 1.19.0 is public; main on GitHub is eccd3d9d. Release 1.20.0 (laz-6100) is held: an older commit (GitHub's branch release-1.20.0, worktree rel61) passed both installs but not the legal audit; its cleaned history is ready in a scratch copy and waits for Guy's yes to push it. Guy sleeps since 01:50: night rules (ask nothing) until his good morning. About 02:25 he approved the next features in advance (laz-6300).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6200: the plan of phase 64, the next core (brief runs/p64/briefs/P.md) | writes runs/p64/phase-64.md | a2deb797e1a3b5537 | the plan is written |
| laz-6100, second release: lane W2, the pad wired in, `stick`, protocol 19 (brief runs/p61/briefs/W2.md) | .claude/worktrees/61-k2, branch 61-w2 on top of lane K2 (f659c4f9, done, not merged) | a193ae7283bf2a473 | runs/p61/w2/report-w2.md is written and it hands back |
| laz-6300: lane V, variables by C name; step 0 against GDB first (brief runs/p63/briefs/V.md) | .claude/worktrees/63-v, branch 63-v | af166477f1d1340c9 | runs/p63/V/report-V.md (or its brief's name) is written, or the stop rule fires |
| laz-6300: lane PX, stored pictures and the pytest helper (brief runs/p63/briefs/PX.md) | .claude/worktrees/63-p, branch 63-p | ad20159c1df4a399f | its report is written |

## Next steps, in order
1. laz-6100, release 1.20.0, all from runs/p61/rel (order: REPORT.md section 4; steps up to `push.sh p2` are done, word-publish holds Guy's standing word):
   - **Do not publish an older commit.** The history was tidied before the release. The cure is ready: runs/p61/rel/clean-copy-release-1.20.0, tip 60bd6805, same files, clean-scan 0. With Guy's yes: put the old state files of runs/p61/rel aside, BRANCH=release-1.20.0-2 in vars.sh, a clean-scan gate in push.sh, rel61 on a new branch at 599c72cb (Version 1.20.0), `push.sh p1`, `ci-start.sh`, `after-push.sh`, the three text commits again, `pre.sh`, `push.sh p2`, `installs.sh`, `ci-gate.sh`, a new audit.
   - 54-int, 61-w2, 63-v and 63-p have the same history to tidy: `clean-run.sh <branch>` after their lanes end, before any push. Never force-push or delete the public branch without Guy.
   - With ci.ok, audit.ok and install.ok there: `release-all.sh` (tag, draft, public, main), then `after-public.sh`, `gh-install.sh`, `published.py '- <installs line>'`, commit.
   - `push.sh p3` also deletes the branch release-1.20.0 on GitHub: that needs his own yes, so by night push the texts only and keep the branch.
   - A red job: read it first. A new commit needs `stage.sh runs/release/v1.20.0`, `pre.sh` and `installs.sh` again, and the notes and STATUS.md already say that GitHub's tests passed.
   - The automatic check refused the first of these commands at 02:55. Do the other steps first, then repeat that call once as the last of the turn.
2. laz-6300 (docs/plans/phase-63.md, roadmap-7.md): read the reports of V and PX, join both branches into 54-int. Lane W (brief runs/p63/briefs/W.md: wiring, live commands, guide, protocol 20; worktree 63-w, still to be made) starts when V and PX are joined and the pad release is out, because it shares 9 files with 61-w2. The briefs cite the plan by line: do not shift lines in runs/p63/phase-63.md.
3. laz-6100, second release: when lane W2 hands back, read its report and `git diff 54-int...61-w2`, one opus as-built review of K2 and W2 together, then merge. Nothing of it goes into release-1.20.0.
4. laz-6200 (phase 64, a new core): when the plan is there, one opus review, a revision, then the lanes that may start before the pad release.
5. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app test app on n2 is done: then ask for measure2, one question at a time, n2 first. The window was open at 23:15 without Guy near and closed again at 23:22; nothing was accepted. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
6. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
7. laz-500: the project was 26.88 GB at 00:20, the limit is 30. If more room is needed: the old release folders of runs/p51, p53, p54 (1.8 GB) must first be compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- (night) 1.20.0: push its cleaned history as the new branch release-1.20.0-2 on GitHub and go on with the release from there? Nothing is forced or deleted. Holds back step 1.
- (night) Delete the branch release-1.20.0 on GitHub once 1.20.0 is public? Its commits stay in main and in the tag. Holds back only the end of step 1.
- (night) The history was tidied before the release.
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- The history was tidied before the release.
- Blocks nothing: the live progress page shows 02:00; the automatic check refused the publish at 02:46. The next /progress run publishes it again.

## Pointers
- Items: 5600, 6100 and 500 beside this file; 4300 is in 3-waiting-on-guy; 5700, 5800 and 6000 are closed (5-done); the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
