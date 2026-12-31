<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 17:12 (main loop). 1.17.0 is public and closed; main on GitHub is 12b28957. 1.18.0 (f02b5c28) is staged and in its last checks; publishing waits for Guy (auto mode refused it).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5600: ci-gate.sh and installs.sh since 17:13 (logs ci-gate.run, installs.run in runs/p56/rel): GitHub tests, installs on the Mac and the PC; publish nothing | rel56 | main | both rc are printed |
| laz-5600: second legal audit of f02b5c28 and the 18 files (report runs/p56/audit-2.md); when SHIPPABLE copy pre.ok to audit.ok | rel56 | a0771706306677d81 | the report is written |
| laz-6000: lazpy.15 on Windows and Linux (runs/p60/briefs/X.md, report runs/p60/report-x64.md); Windows host tests pass, fast suite 2113 passed and 1 failed (test_the_shipped_pins_name_a_core), which it looks at | 60-x | a368ea1583e8f8933 | the report is written |

## Next steps, in order
1. laz-5600, release 1.18.0 = branch release-1.18.0 (6cab7a9e, version set, worktree rel56: 57-l1 with 1.17.0 joined, core lazpy.12, no drawing times), green on the Mac (runs/p55/report-r.md); plan docs/plans/phase-56.md. The list "after 1.17.0 is public" in runs/p56/report-rel.md: all done 16:08; with the scripts in runs/p56/rel, cores on GitHub, the whole suite on Windows and Linux, a full legal audit that also covers the public branch core-lazpy12-rc. Watch for the Windows boot crash (vk_stream_buffer.cpp:262), not reproduced so far. Order: Mac gates green (audit 1 said PUSHABLE for 6cab7a9e, runs/p56/audit-1.md), notes numbers, push of the branch, ci-start.sh, stage, pre, second audit, chain.sh.
2. laz-6000, lazpy.15 on the PC: brief runs/p60/briefs/X.md, scripts runs/p60/x (s/build.sh, s/lin.sh, s/t.sh), worktree 60-x at 1b9dbaca. The Windows build goes on in D:/lazpy/p60x/w/build-dev-p60x with ninja; nothing of lazpy.15 is tested on the PC yet. Also there: test_p53_live_w2 once more. Then 60-x into 60-c.
3. The release after 1.18.0 = branch 60-c (1b9dbaca, version 15, ABI 18), green on the Mac (runs/p60/report-f.md). It already holds laz-5700 part 2, laz-5800 (58-k), laz-500 (58-g, 60-b) and the worker's leak fix, so 57-j and 58-k need no fix of their own.
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Clean-up through ClearCache, own project only: 29.68 GB of the 30 allowed at 16:27 (runs/p55/report-clean.md). rel53, 57-u and 60-a are gone; so is the old build and test output of 54-int. Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
6. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- 1.18.0: his yes to publish it (asked on a card); auto mode refused the publishing command. Then final.sh in runs/p56/rel, once ci.ok, install.ok and audit.ok name f02b5c28.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.
- Blocks nothing: may the branch release-1.17.0 be deleted on GitHub (its commits are in main and the tag)? Ask it on 1.18.0's publish card.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p54/rel/; a fault in a release: docs/plans/phase-27.md section 8.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
