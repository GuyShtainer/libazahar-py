<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 17:34 (main loop). 1.20.0 is public and closed. 1.21.0 is staged at ac05598a and passed everything except GitHub's Linux live tests, which run now. Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int, on the cleaned history), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6300: GitHub's Linux tests on ac05598a (run 53154718829, only the job core-live is left); ci-gate.sh then writes ci.ok | branch release-1.21.0, .claude/worktrees/rel63; runs/p63/rel/ci-gate.run | main | the run is green; red is read first and nothing is published |
| laz-6700, lane K: new pictures per screen, compared in the host, ABI 20. Mac part done and committed (tip 3771ae6a), its PC part is open in the report | branch 67-k, .claude/worktrees/67-k; report runs/p67/K/report-K.md | ac19fb0ca3ff53faa | it hands back |

## Next steps, in order
1. laz-6300, release 1.21.0 (with the worn pad of laz-6100). Guy's yes of 2027-01-01 about 16:05: publish once every check has passed; any failure: nothing is published. pre.ok, install.ok (Mac and PC) and audit.ok are written for ac05598a.
   - When ci.ok names ac05598a: `bash runs/p63/rel/release-all.sh` from rel63 (draft, compare, public, main).
   - Any further commit first: restage.sh, installs.sh, push.sh p2, ci-gate.sh and the audit again. To stop the PC install: runs/p63/rel/stop-pc.sh.
   - After it is public: `after-public.sh`, `gh-install.sh`, `python3 -I published.py '- <installs line>'` (also corrects STATUS.md's "in preparation"), commit, `push.sh p3` (deletes the release branch, Guy's standing "Always yes"). Then close laz-6300 and laz-6100 in the records.
2. laz-6700 (plan docs/plans/phase-67.md): when lane K hands back, start lane K2 on its last commit (sonnet, brief runs/p67/briefs/K2.md: card counts, the thread warning, a wait for the picture; builds cores). Then one opus review of both. 67-k joins nothing before 1.22.0 is cut: it carries ABI 20 for lazpy.17.
3. laz-6200, lazpy.16 with ABI 19: once 1.21.0 is public, join branch 64-x (tip 00653782) and then 67-l (tip 3b45a77b) into 63-int, then release 1.22.0. Cores to ship: runs/p64/K2/cores (not runs/p64/K/cores). What its release must change: runs/p64/W/report-W.md, "Open"; also STATUS.md line 41 still says "not console time". Before its push: search new tests for a path looked up in a printed message (`str(path)` against a repr fails on Windows only).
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
