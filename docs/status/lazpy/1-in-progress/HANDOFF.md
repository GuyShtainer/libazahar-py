<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 18:25 (main loop). 1.17.0 is the public release; main on GitHub is 12b28957. 1.18.0 is in its second round of checks at 82c8325a.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5600: background job b6a1yfqhf, chain.sh on 82c8325a: GitHub's tests, both fresh installs, then publishing (log runs/p56/rel/round2.run) | Mac, PC, GitHub | main | it prints "chain rc" |
| laz-5600: the PC's fresh install, detached (D:/lazpy/p8/p56-clone/detached.out); waits for the PC lock that the Linux job holds | PC | main | DETACHED-RC is in the file |
| laz-6000: Mac checks of 60-c with 1.18.0 joined (16052776), runs/p60/j/go.sh, logs beside it; waits for the Mac lock | Mac | main (job bkmuvq96b) | live-a and live-b have a last line |
| laz-5600: the second measuring program for the consoles, runs/p56/measure2/BRIEF.md | Mac | a67147c656771a666 | runs/p56/measure2/report.md exists |

## Next steps, in order
1. laz-5600, publish 1.18.0 (worktree rel56). Guy's yes: card of 17:18, "Publish when passed", in runs/p56/rel/word-publish; if any check fails nothing is published. pre.ok and audit.ok are written for 82c8325a and e8b390ca...; missing are install.ok and ci.ok for it, both written by the job. Cut off before publishing: read detached.out on the PC (`bash runs/p56/rel/collect-pc.sh p56-clone` writes install.ok, exit 9 = not finished), then `bash ../../../runs/p56/rel/chain.sh` from rel56. Cut off while publishing: look at the release page and the tag first.
2. After it is public: after-public.sh, then the published texts as for 1.17.0 (`push.sh p3` also deletes release-1.18.0 on GitHub, which Guy allowed once the release is public), then the progress page.
3. laz-6000: read runs/p60/j/*.log (Windows and Linux are through, 1.18.0 is joined into 60-c as 16052776, version 15, ABI 18). Then freeze lazpy.15, set its pins, and release it as 1.18.0 was; publishing needs Guy's yes for that version. It already holds laz-5700 part 2, laz-5800, laz-500 and the worker's leak fix.
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
6. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/; a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
