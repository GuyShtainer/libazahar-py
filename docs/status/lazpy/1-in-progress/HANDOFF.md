<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 17:22 (main loop). 1.17.0 is public and closed; main on GitHub is 12b28957. 1.18.0 (f02b5c28) is staged, its legal audit is SHIPPABLE; Guy said yes (card, 17:18) to publish when all pass. He left at about 17:28 and the Mac may be offline: the tests run on the PC alone. FIRST on return: step 1.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5600: 1.18.0's fresh install and suite, detached on the PC since 17:20 (D:/lazpy/p8/p56-det/detached.out); GitHub runs test-windows 52988294268 and test-linux 52988431228 | PC, GitHub | main | `bash runs/p56/rel/collect-pc.sh` prints both lines written |
| laz-5600: job b9icw2ytv waits for the PC result and GitHub, then publishes through final.sh (logs runs/p56/rel/collect.run, final.run) | Mac, needs the session and the net | main | it prints "final rc" or "STOP" |
| laz-6000: max-4 on Windows and all Linux rows of lazpy.15, detached on the PC, waits for the PC lock (D:/lazpy/p8/p60x-det/detached.out, D:/lazpy/p60x/log/det-*.log; report runs/p60/report-x64.md) | PC | main | DETACHED-RC is in the file |

## Next steps, in order
1. laz-5600, publish 1.18.0 (f02b5c28, worktree rel56; Guy's yes is in runs/p56/rel/word-publish; audit.ok is written): read runs/p56/rel/final.run. If the job was cut off before publishing: `bash runs/p56/rel/collect-pc.sh`, then `bash runs/p56/rel/final.sh`; if in the middle of it, look at the release page and the tag first. Then after-public.sh and the published texts as for 1.17.0 (`push.sh p3` also deletes release-1.18.0, which Guy allowed once it is public), and the progress page.
2. laz-6000: read the detached job's result, find why `hot` total differs between Windows and the Mac, then 60-x (3ed3a965) into 60-c.
3. The release after 1.18.0 = branch 60-c (1b9dbaca, version 15, ABI 18), green on the Mac (runs/p60/report-f.md). It already holds laz-5700 part 2, laz-5800 (58-k), laz-500 (58-g, 60-b) and the worker's leak fix, so 57-j and 58-k need no fix of their own.
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Clean-up through ClearCache, own project only: 29.68 GB of the 30 allowed at 16:27 (runs/p55/report-clean.md). rel53, 57-u and 60-a are gone; so is the old build and test output of 54-int. Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
6. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p54/rel/; a fault in a release: docs/plans/phase-27.md section 8.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
