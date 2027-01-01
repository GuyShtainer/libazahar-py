<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2027-01-01 20:29 (main loop). 1.21.0 is public and closed (main at a12ca598); 1.22.0 is in its last checks. Guy is awake and answering.

This file, in worktree .claude/worktrees/54-int (branch 63-int), is the current one; the copies elsewhere are older. Paths under runs/ are in the main folder. A lane that starts, ends or merges changes this file in the same step.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6200: release 1.22.0, last checks: GitHub's core-live job (run 53178747581; host and testapps passed) and the fresh install on the PC; chain.sh then publishes by itself (the owner's yes is in word-publish). Passed: Mac checks, Mac install, legal check (audit.ok) | .claude/worktrees/rel64 (branch release-1.22.0 at c01b0fa6, pushed); runs/p64/rel/chain.run, ci-gate.run, installs.run, clone-pc.run | main | chain.run ends with "final rc" or "STOP" |

## Next steps, in order
1. laz-6200: when chain.run says "final rc 0": from runs/p64/rel `bash after-public.sh`, `bash gh-install.sh`, then the closing texts (STATUS.md, docs/CI.md, the release notes) and `bash push.sh p3`, which also deletes the finished branch. At "STOP": read the named .run file, mend, restage.sh, push.sh p2, chain.sh again with a new audit. From the legal check (runs/p64/audit-1.md, no blocker): add the replaced 1.17.0 ids to runs/p64/rel/old-ids.txt.
2. laz-6700 (plan docs/plans/phase-67.md, branch 67-k2 at 6fd3407f): join 63-int once 1.22.0 is public (ABI 20, core lazpy.17). The saved-state test is green on it; the red runs had tested an old core (item 6700, last note).
3. laz-6500 (plan docs/plans/phase-65.md): then merge lanes B (branch 65-b, dabf29cf, which also holds the core_kind correction of the tests) and A (branch 65-a, ab448796, on top of 3408549f); reports runs/p65/B/report-B.md and runs/p65/A/report-A.md. Then lane C (command line, brief runs/p65/briefs/C.md, sonnet); what it must add for A is in item 6500. Keep runs/p67/K2/cores/release.dylib until C is done.
4. laz-6700, release 1.23.0: give tests/python/test_state_set_live.py a row in the release gates, regenerate NOTICES.md before the first staging, run the full gates, then a new card to Guy for its push.
5. laz-5600, consoles: Guy said yes on 2026-12-31 at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Start only after the session using the consoles writes that one is free and that Guy is at the Mac; one question at a time, n2 first. Rules, calls and limits: runs/p56/measured2/RULES.md and item 5600.
6. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
7. laz-500: the project's limit is 30 GB (22.7 GB at the last clean-up, before the new builds). Next to clear through ClearCache: worktrees rel63, 67-l, 64-x, 67-k; runs/p63/rel's clones and payloads; runs/p67/S/core and runs/p67/S/cores (the false alarm's rebuild); runs/p64/rel/before-notices once 1.22.0 is public. The branch 58-v alone holds tests/host/pixels/v_*: keep it.

## Waiting on Guy (only what blocks a step above)
- The measuring app measure2: his yes at the guard window for n2 and for o1. The guard is in unattended mode, which asks nothing, so that mode is off for the sitting. Give him checked steps (skill RealSteps). Holds back only step 5.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 6.
- Blocks nothing: two small questions about GitHub, in runs/p54/audit-2.md section 5 and runs/p63/audit-1.md, S2.
- The live progress page shows 2027-01-01 17:34. Guy said yes in a card, but the publish tool still wants his own approval of the call (19:33); he has the command. Blocks nothing.

## Pointers
- Items: 5600, 6200, 6500, 6700 and 500 beside this file; 4300 is in 3-waiting-on-guy; the four small core parts left out are in 4-not-started/2590.
- Order of the next features: docs/plans/roadmap-7.md (after 1.23.0: several consoles from the command line). A fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 63-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check). They name only commits of the branches in use. Branches 54-int, 64-w, 61-k, 61-r, 61-s, 61-w and 61-w2 stay local and are never pushed.
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
