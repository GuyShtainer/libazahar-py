<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 02:38 (main loop). 1.19.0 is public; main on GitHub is eccd3d9d. Release 1.20.0 (laz-6100) is on its last checks: the branch release-1.20.0 on GitHub is at an older commit, the checkout .claude/worktrees/rel61 four commits further (an older commit, its texts are final; not pushed); no tag and no release yet. Guy sleeps since 01:50: night rules (ask nothing) until his good morning.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6100: the staged files of an older commit are checked again (pre-3.run), then installed fresh on the Mac and the PC, with the full suite on the PC | runs/p61/rel/installs.run, clone-mac.run, clone-pc.run | main | install.ok holds a mac and a pc line, or a script says STOP |
| laz-6100: GitHub's Linux test 53057167003 of an older commit (the Windows test 53057176346 passed) | GitHub, branch release-1.20.0 | main | it completed |
| laz-6100, second release: lane W2, the pad wired in, `stick`, protocol 19 (brief runs/p61/briefs/W2.md) | .claude/worktrees/61-k2, branch 61-w2 on top of lane K2 (f659c4f9, done, not merged) | a193ae7283bf2a473 | runs/p61/w2/report-w2.md is written |
| laz-6300: roadmap 7 and the plan of phase 63 are revised after the review (runs/p63/review-63.md), and the lane briefs V, PX and W written | runs/p63 | aa6244eedc4684dfe | it hands back; then lanes V and PX start in .claude/worktrees/63-v and 63-p (made, empty) |

## Next steps, in order
1. laz-6100, release 1.20.0, all from runs/p61/rel (order: REPORT.md section 4, steps 0 to 6 done, 7 runs):
   - The notes and STATUS.md already say that the installs and GitHub's tests passed. If one of them fails, correct those lines first: a new commit needs `stage.sh runs/release/v1.20.0`, `pre.sh` and `installs.sh` again.
   - Write word-publish only when the gates passed: Guy's standing word covers push and publish then, at night too (memory move-forward-is-not-push.md; quote it there). `push.sh p2`, `ci-gate.sh`.
   - The agent release-legal-audit on the final commit (writes audit.ok with the "HEAD digest" line), then `release-all.sh`, then order 11.
   - `push.sh p3` also deletes the branch release-1.20.0 on GitHub: that needs his own yes, so by night push the texts and keep the branch.
   - If the automatic check refuses a step, leave it for the morning, do step 2, and repeat that call once at the end.
2. laz-6100, second release: when lane W2 hands back, read its report and `git diff 54-int...61-w2`, one opus as-built review of K2 and W2 together, then merge. Nothing of it goes into release-1.20.0.
3. laz-6300, approved by Guy in advance ("i approve right away"): after the review an opus revision (runs/p63/phase-63.md, roadmap-7.md, then into docs/plans/), then build it without asking: lanes V and P at once, lane W once the pad release is out (it shares 9 files with 61-w2). The two opus jobs (this review, the as-built review of step 2) and the legal check go one after another.
   laz-6200 (not started, a candidate there, needs a core change): a fault or a count for 64-bit atomics at an address that does not divide by 8; plan it for the release after 1.20.0.
4. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 works again (at the HOME Menu). Start only after that session writes that Guy is at the Mac and its own app test app on n2 is done: then ask for measure2, one question at a time, n2 first. The window was open at 23:15 without Guy near and closed again at 23:22; nothing was accepted. The tool calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project was 26.88 GB at 00:20, the limit is 30. If more room is needed: the old release folders of runs/p51, p53, p54 (1.8 GB) must first be compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- (night) Delete the branch release-1.20.0 on GitHub once 1.20.0 is public? Its commits stay in main and in the tag. Holds back only the end of step 1.
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- The history was tidied before the release.

## Pointers
- Items: 5600, 6100 and 500 beside this file; 4300 is in 3-waiting-on-guy; 5700, 5800 and 6000 are closed (5-done); the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
