<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 18:16 (main loop). 1.17.0 is public and closed; main on GitHub is 12b28957. 1.18.0 is in its second round of checks at 82c8325a (a test-only fix after GitHub's Linux run failed on f02b5c28); Guy said yes (card, 17:18) to publish when all pass. He left at about 17:28 and the Mac may go offline. FIRST on return: step 1.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5600: legal re-check of the difference f02b5c28 to 82c8325a (addendum in runs/p56/audit-2.md) | rel56 | a0771706306677d81 | the report is written |
| laz-5600: job b6a1yfqhf, chain.sh: GitHub's tests, both fresh installs, audit.ok, then publishing (log runs/p56/rel/round2.run) | Mac, PC, GitHub | main | it prints "chain rc" |
| laz-6000: lazpy.15 on Linux (setup, core, tests), detached on the PC since 17:46 (D:/lazpy/p8/p60x-lin/detached.out, D:/lazpy/p60x/log/lin-*.log) | PC | main | DETACHED-RC is in the file |

## Next steps, in order
1. laz-5600, publish 1.18.0 (82c8325a, worktree rel56; Guy's yes is in runs/p56/rel/word-publish): when the audit says SHIPPABLE for 82c8325a and e8b390ca..., `cp pre.ok audit.ok` in runs/p56/rel (chain.sh waits an hour for it after the tests). If the job was cut off before publishing: read D:/lazpy/p8/p56-clone/detached.out on the PC, then start `bash runs/p56/rel/chain.sh` again; if in the middle of publishing, look at the release page and the tag first. Then after-public.sh and the published texts as for 1.17.0 (`push.sh p3` also deletes release-1.18.0, which Guy allowed once it is public), and the progress page.
2. laz-6000: read the detached job's result, (`hot` total is settled: equal on both), 60-x is in 60-c; next join 1.18.0 with 82c8325a.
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
