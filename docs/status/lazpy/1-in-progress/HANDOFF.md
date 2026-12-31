<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 22:23 (main loop). 1.18.0 is public and closed (main on GitHub is 6c23f17e). 1.19.0 is not published: branch release-1.19.0 (worktree .claude/worktrees/rel60) is at b6f7d920 here and on GitHub, 18 files staged (digest 2899770d...); its checks run now (step 1).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6000: fresh installs of b6f7d920, installs.sh (runs/p60/rel/installs.run; the PC part goes on without the Mac and takes about 32 min) | PC and Mac | main | install.ok has its mac and pc lines |
| laz-6000: short legal check of b6f7d920 (runs/p60/audit-3.md) | Mac, read only | aac3c42031df0dbba | its report is there; then audit.ok gets the line of pre.ok |
| laz-6000: final.sh waits for GitHub's test-windows and test-linux and for both installs, then publishes 1.19.0 (runs/p60/rel/final.run) | Mac, rel60 | main | 1.19.0 is public, or one check is red |

## Next steps, in order
1. laz-6000: a red check stops everything and nothing is published. A repair is a new commit in rel60, then stage.sh runs/release/v1.19.0, pre.sh, installs.sh, a short legal re-check, audit.ok = the line of pre.ok, push.sh p2, final.sh. Never chain.sh after installs.sh, never publish.sh alone.
2. laz-6000, once 1.19.0 is public (Guy's yes in the card of 21:26: "Publish when passed"; "Delete it" for the branch release-1.19.0): final.sh pushes main; then the "published" texts in rel60 and push.sh p3 as for 1.18.0, which also deletes that branch on GitHub.
3. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). n2 can be had: write to the session using the consoles, it frees the lock; o1 is still frozen on a black screen and needs a hand on its POWER button. First Guy's yes at the guard window (see Waiting on Guy). One window serves both sessions: tell the other one before it opens, so that its app test app is asked in the same sitting; that session opens it only once o1 is free. Then, per console: live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session and name the app in front. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (n2: -mvd then -nosvc; o1: plain then -nosvc, never -mvd).
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
6. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 3.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
