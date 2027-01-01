<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 16:22 (main loop). 1.20.0 is public and closed; main on GitHub is 769e562c. 1.21.0 is pushed as the branch release-1.21.0 and in its checks. Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int since 16:22, on the cleaned history), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6300: release 1.21.0: GitHub's tests, the staged builds, the 1.20.0 state on the PC | branch release-1.21.0, .claude/worktrees/rel63; runs/p63/rel/*.run | main | the next script of runs/p63/rel/REPORT.md section 5 is due |
| laz-6700: the plan is revised after its review (brief runs/p67/briefs/R.md) | runs/p67/phase-67.md and the lane briefs runs/p67/briefs/L.md, K.md | a92160165f6d58c74 | it hands back |

## Next steps, in order
1. laz-6300, release 1.21.0 (with the worn pad of laz-6100). Guy's yes of 2027-01-01 about 16:05: push the branch, and publish once every check has passed (GitHub's tests, both fresh installs, the legal check).
   - Done: merge of origin/main, check.sh clean, his yes in word-push and word-publish, push p1, ci-start. Next: build-mac.sh, gates-mac.sh, then the order in runs/p63/rel/REPORT.md section 5.
   - Stage after the last text commit. The notes' TODO(result) line is filled only from real results.
   - Legal audit: brief runs/p63/briefs/AUDIT.md. After publishing: the installs from GitHub, the closing texts on main, then the release branch is deleted (Guy's standing "Always yes").
2. Branch 64-w (lazpy.16) still sits on the uncleaned history: replay its own commits onto 63-int (parent filter as in runs/p63/rel/clean) before lane L starts or anything joins. 54-int stays local and is never pushed.
3. laz-6700: when the plan is revised, start lane L (sonnet, base = the replayed 64-w of step 2: new pictures per screen, the fixed sentence, guide text; joins the lazpy.16 release). Lane K (card counts and the thread warning, lazpy.17) starts after lazpy.16 is released.
4. laz-6200: built, reviewed and tested (whole suite 0 failed), branch 64-w, tip e7ad1a11. It joins the integration branch only after 1.21.0 is cut: it brings ABI 19 and lazpy.16 into a tree that ships lazpy.15. The cores to ship: runs/p64/K2/cores (not runs/p64/K/cores). What its release must change: runs/p64/W/report-W.md, "Open".
5. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Calls: n3ds_manifest_accept, then n3ds_title_install (the first install asks once more). Per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd). Phase 67 wants six more groups of rows, which need a new build of the app (section 8 of its plan).
6. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
7. laz-500: the project was 26.88 GB at 00:20, the limit is 30. Ended, merged and to be cleared through ClearCache: worktrees 61-k2, 63-w, 64-k, 64-l, rel61; runs/p63/sim (252 MB). If more room is needed, the old release folders of runs/p51, p53, p54 (1.8 GB) are first compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 5.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 6.
- Blocks nothing: one request to GitHub and his word on seven old Actions runs (runs/p54/audit-2.md section 5).

## Pointers
- Items: 5600, 6100, 6200, 6300, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
