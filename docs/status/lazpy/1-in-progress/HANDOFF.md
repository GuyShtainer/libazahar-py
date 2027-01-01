<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 18:40 (main loop). 1.21.0 is public and closed (main at a12ca598, joined into 63-int). Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6200: the Mac core of 1.22.0 is built at 6cfbb19f, then the Mac gates run (local only, nothing pushed) | .claude/worktrees/rel64; runs/p64/rel/build-mac.run, gates-mac.run | main | both end; c1-words.txt and gates/gates.log hold the results |
| laz-6700, lane F: the corrections of the as-built review (brief runs/p67/briefs/F.md) | branch 67-k2 from 6b9f0a98, .claude/worktrees/67-k2; report runs/p67/F/report-F.md | ad54e05c72137f051 | it hands back |
| laz-6500: the plan of the sound check and free memory over time, opus (brief runs/p65/briefs/P.md) | reads .claude/worktrees/67-k2; writes runs/p65/phase-65.md | a71deec5678d13894 | it hands back |

## Next steps, in order
1. laz-6200, release 1.22.0 (lazpy.16, ABI 19): branch release-1.22.0, tip 6cfbb19f, .claude/worktrees/rel64, holds 63-int up to 8d358f36. Order of commands: runs/p64/rel/REPORT.md. check.sh: only the result line is open (written after the gates); the 13 old handoff lines were read and accepted. The branch must stay at 6cfbb19f until it is pushed, or the core is built again. Ask Guy by card before any push, GitHub run or publish: his yes named 1.21.0. Read pcgate.py and the core part of clone-pc.sh before their first run (unused since 1.19.0).
2. laz-6500: when the plan is there, one opus review, the revision, and it is built without asking (Guy's word in the item).
3. laz-6700 (plan docs/plans/phase-67.md): when lane F hands back, record it. 67-k2 joins 63-int only after 1.22.0 is cut: it carries ABI 20 for lazpy.17. With two stuck threads and a count that stops on an error proven by new tests, no second review is needed.
4. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Rules, calls and limits: runs/p56/measured2/RULES.md and item 5600.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project is 22.7 GB, the limit 30. Next to clear: worktrees rel63, 67-l, 64-x, 67-k and runs/p63/rel's clones and payloads, once 1.22.0 is in its checks. The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: two small questions about GitHub, in runs/p54/audit-2.md section 5 and runs/p63/audit-1.md, S2.
- The live progress page is not republished since 2027-01-01 17:34: the publish call at 18:38 wanted his approval. Blocks nothing.

## Pointers
- Items: 5600, 6200, 6500, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md; phase 67: docs/plans/phase-67.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check). They name only commits of the branches in use. Branches 54-int, 64-w, 61-k, 61-r, 61-s, 61-w and 61-w2 stay local and are never pushed.
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
