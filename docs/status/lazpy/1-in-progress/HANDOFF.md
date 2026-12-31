<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 13:43 (main loop). Guy wrote "Continue libazahar-py" at 13:40, so work goes on. 1.17.0 is ready and still held: auto mode blocked the publish command, so his answer on a card decides it.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5400: fresh installs of 1.17.0 at f46ddc01, Mac and PC (runs/p54/rel/installs.run); they publish nothing | Mac + PC | main | both lines of install.ok name f46ddc01 |
| laz-6000: lazpy.15 on Windows and Linux (runs/p60/briefs/X.md, report runs/p60/report-x64.md); waits for the installs to leave the PC | 60-x | a368ea1583e8f8933 | the report is written |
| laz-5600: 1.17.0 joined into the 1.18.0 branch, tests on the Mac (runs/p55/briefs/R.md, report runs/p55/report-r.md) | rel56 | ad79212d644e4e884 | the report is written |

## Next steps, in order
1. laz-5400, publish 1.17.0. In runs/p54/rel: rename word-publish.held and audit.ok.held back without `.held` (audit.ok must equal pre.ok, f46ddc01), then `chain.sh` in the background: it reads the two GitHub runs (both green, read 13:41), installs on the Mac and the PC (PC 35 to 50 minutes) and final.sh publishes. Any new commit or staging voids the legal audit (runs/p54/audit-2.md).
2. laz-5400, after it is public: after-public.sh, gh-install.sh, published.py, main, 54-int.
3. laz-5600, release 1.18.0 = branch 57-l1 (5ce47e82, core lazpy.12, without drawing times); plan docs/plans/phase-56.md. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), a full legal audit that also covers the public branch core-lazpy12-rc. Watch for the Windows boot crash (vk_stream_buffer.cpp:262), not reproduced so far.
4. laz-6000, lazpy.15 on the PC: brief runs/p60/briefs/X.md, scripts runs/p60/x (s/build.sh, s/lin.sh, s/t.sh), worktree 60-x at 1b9dbaca. The Windows build goes on in D:/lazpy/p60x/w/build-dev-p60x with ninja; nothing of lazpy.15 is tested on the PC yet. Also there: test_p53_live_w2 once more. Then 60-x into 60-c.
5. The release after 1.18.0 = branch 60-c (1b9dbaca, version 15, ABI 18), green on the Mac (runs/p60/report-f.md). It already holds laz-5700 part 2, laz-5800 (58-k), laz-500 (58-g, 60-b) and the worker's leak fix, so 57-j and 58-k need no fix of their own.
6. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
7. laz-5300: ask the console project whether its own run passes on 1.16.0; that result is the exit gate.
8. Clean-up through ClearCache, own project only: finished worktrees of 53, 56, 57, 58 and 60 whose tips are in a release branch or 60-c; rel53 after 1.17.0's scripts no longer need it.

## Waiting on Guy (only what blocks a step above)
- His yes on the card to lift the hold and publish 1.17.0 (step 1). Auto mode refused it on 2026-12-31, because the hold came from his stop at 08:13.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 6.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5400, 5600, 5700, 5800, 6000, 500, 4300 and 5300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p54/rel/; a fault in a release: docs/plans/phase-27.md section 8.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
