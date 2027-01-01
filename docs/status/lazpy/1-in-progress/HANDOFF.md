<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 18:17 (main loop). 1.21.0 is public since 2027-01-01 18:15 (tag and main at ac05598a); its closing steps run. Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int, on the cleaned history), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6300: the public 1.21.0 is checked and installed from GitHub on the Mac and the PC (after-public.sh, gh-install.sh) | .claude/worktrees/rel63; runs/p63/rel/after-public.run, gh-install.run | main | both end with rc 0 |
| laz-6200, lane REL: the release kit and branch of 1.22.0 (brief runs/p64/briefs/REL.md) | branch release-1.22.0, .claude/worktrees/rel64; runs/p64/rel/REPORT.md | ac44ca60f928a78f6 | it hands back |
| laz-6700, lane K2: the next core (lazpy.17): counts of card work, the warning for a thread that gets no time, a wait for the picture (brief runs/p67/briefs/K2.md) | branch 67-k2 from 3771ae6a, .claude/worktrees/67-k2; report runs/p67/K2/report-K2.md | a8921432a6b5a23f1 | it hands back |

## Next steps, in order
1. laz-6300, close 1.21.0: when both installs are good, `python3 -I published.py '- <installs line>'` in rel63 (corrects STATUS.md), commit, `push.sh p3` (texts to main, deletes the release branch, Guy's standing "Always yes"). Then move laz-6300 and the release part of laz-6100 to done.
2. laz-6700 (plan docs/plans/phase-67.md): lane K is done (67-k, tip 3771ae6a, report runs/p67/K/report-K.md). When lane K2 hands back, one opus review of both lanes together. 67-k and 67-k2 join nothing before 1.22.0 is cut: they carry ABI 20 for lazpy.17.
3. laz-6200, release 1.22.0 (lazpy.16, ABI 19): 64-x and 67-l are joined into 63-int since 18:16 (b2d15113). When lane REL hands back (runs/p64/rel/REPORT.md holds the order of commands), merge the last text commit of public main into rel64 and ask Guy by card before any push or publish: his yes named 1.21.0.
4. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Rules, calls and limits: runs/p56/measured2/RULES.md and item 5600.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project was 26.88 GB at 00:20, the limit is 30. Ended, merged and to be cleared through ClearCache: worktrees 61-k2, 63-w, 64-k, 64-l, rel61; runs/p63/sim (252 MB). If more room is needed, the old release folders of runs/p51, p53, p54 (1.8 GB) are first compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: one request to GitHub Support and his word on nine old Actions runs (runs/p54/audit-2.md section 5; runs/p63/audit-1.md, S2).

## Pointers
- Items: 5600, 6100, 6200, 6300, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md; phase 67: docs/plans/phase-67.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check). They name only commits of the branches in use. Branches 54-int, 64-w, 61-k, 61-r, 61-s, 61-w and 61-w2 stay local and are never pushed.
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
