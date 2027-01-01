<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 19:34 (main loop). 1.21.0 is public and closed (main at a12ca598). Guy is awake and answering.
This file, in worktree .claude/worktrees/54-int (branch 63-int), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6200: the Mac core of 1.22.0 is built again at af412d66 (since 19:33) | .claude/worktrees/rel64; runs/p64/rel/build-mac.run | main | it ends |
| laz-6500: the opus review of the plan (brief runs/p65/briefs/R.md) | read-only; writes runs/p65/review-plan.md | a2b380ec5dc03bd05 | it hands back |

## Next steps, in order
1. laz-6200, release 1.22.0 (lazpy.16, ABI 19): branch release-1.22.0, tip af412d66, .claude/worktrees/rel64. Guy's yes to push and to publish when every check passes: runs/p64/rel/word-push, word-publish. Order of commands: runs/p64/rel/REPORT.md. Now: `bash build-mac.sh` at af412d66; the core's sha256 must again be 7de43f9466f1... (then the gates of 19:05 stand; else run gates-mac.sh again); end-to-end check 8 and tests/python/test_p11_golden.py green; `sh check.sh` (only the result line may be open); `bash push.sh p1`, `bash ci-start.sh`, `after-push.sh` in the background. Read pcgate.py (it passed on the Mac) and the core part of clone-pc.sh before the PC run.
2. laz-6500: after the review of runs/p65/phase-65.md, the revision to docs/plans/phase-65.md, then it is built without asking (Guy's word in the item).
3. laz-6700 (plan docs/plans/phase-67.md): reviewed and corrected at 6fd3407f. It joins 63-int only after 1.22.0 is cut: it carries ABI 20 for lazpy.17. Then release 1.23.0, with a new card to Guy for its push.
4. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Rules, calls and limits: runs/p56/measured2/RULES.md and item 5600.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. laz-500: the project is 22.7 GB, the limit 30. Next to clear: worktrees rel63, 67-l, 64-x, 67-k and runs/p63/rel's clones and payloads, once 1.22.0 is in its checks. The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 4.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: two small questions about GitHub, in runs/p54/audit-2.md section 5 and runs/p63/audit-1.md, S2.
- The live progress page shows 2027-01-01 17:34. Guy said yes in a card, but the publish tool still wants his own approval of the call (19:33). Blocks nothing.

## Pointers
- Items: 5600, 6200, 6500, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md; phase 67: docs/plans/phase-67.md. A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check). They name only commits of the branches in use. Branches 54-int, 64-w, 61-k, 61-r, 61-s, 61-w and 61-w2 stay local and are never pushed.
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
