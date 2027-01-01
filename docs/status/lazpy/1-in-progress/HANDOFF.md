<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 16:53 (main loop). 1.20.0 is public and closed. 1.21.0 is staged at ac05598a, on GitHub as the branch release-1.21.0, and in its final checks. Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int, on the cleaned history), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6300: GitHub's Linux and Windows tests on ac05598a (ci-gate.sh, writes ci.ok) | branch release-1.21.0, .claude/worktrees/rel63; runs/p63/rel/ci-gate.run | main | both are green; a red one is read first |
| laz-6300: fresh installs of 1.21.0 on the Mac and the PC (installs.sh, writes install.ok; the Mac part waits for the Mac lock) | runs/p63/rel/installs.run, clone-mac.run, clone-pc.run | main | both lines are in install.ok; to stop the PC part: runs/p63/rel/stop-pc.sh |
| laz-6300: legal audit of 1.21.0 (brief runs/p63/briefs/AUDIT.md) | runs/p63/audit-1.md, runs/p63/rel/audit.ok | a25117d784ccd28f9 | it hands back; audit.ok must name ac05598a |
| laz-6700, lane K: new pictures per screen, compared in the host, ABI 20 (brief runs/p67/briefs/K.md) | branch 67-k from 3b45a77b, .claude/worktrees/67-k; report runs/p67/K/report-K.md | ac19fb0ca3ff53faa | it hands back |

## Next steps, in order
1. laz-6300, release 1.21.0 (with the worn pad of laz-6100). Guy's yes of 2027-01-01 about 16:05: publish once every check has passed (GitHub's tests, both fresh installs, the legal check); any failure: nothing is published. Order in runs/p63/rel/REPORT.md section 5.
   - Done: Mac builds and tests green, result lines, the Windows test correction (ac05598a, the last commit), restage, push p2.
   - Next, when install.ok, ci.ok and audit.ok all name ac05598a: `release-all.sh`. Any further commit: restage.sh, then installs, push p2, ci-gate and the audit again.
   - After it is public: `after-public.sh`, `gh-install.sh`, `published.py`, commit, `push.sh p3` (deletes the release branch, Guy's standing "Always yes").
2. laz-6700 (plan docs/plans/phase-67.md): when lane K hands back, start lane K2 on its last commit (sonnet, brief runs/p67/briefs/K2.md: card counts, the thread warning, a wait for the picture; builds cores). Then one opus review of both. 67-k joins nothing before 1.22.0 is cut: it carries ABI 20 for lazpy.17.
3. laz-6200, lazpy.16 with ABI 19: once 1.21.0 is public, join branch 64-x (tip 00653782) and then 67-l (tip 3b45a77b) into 63-int, then release 1.22.0. Cores to ship: runs/p64/K2/cores (not runs/p64/K/cores). What its release must change: runs/p64/W/report-W.md, "Open"; also STATUS.md line 41 still says "not console time".
4. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Rules, calls and limits: runs/p56/measured2/RULES.md and item 5600.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project was 26.88 GB at 00:20, the limit is 30. Ended, merged and to be cleared through ClearCache: worktrees 61-k2, 63-w, 64-k, 64-l, rel61; runs/p63/sim (252 MB). If more room is needed, the old release folders of runs/p51, p53, p54 (1.8 GB) are first compared with the GitHub releases ("Round 2" of runs/p60/report-clean.md). The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: one request to GitHub Support and his word on seven old Actions runs (runs/p54/audit-2.md section 5).

## Pointers
- Items: 5600, 6100, 6200, 6300, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md; phase 67: docs/plans/phase-67.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check). Branches 54-int, 64-w, 61-k, 61-r, 61-s, 61-w stay local and are never pushed.
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
