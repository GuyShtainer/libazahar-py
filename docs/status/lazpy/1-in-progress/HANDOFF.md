<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 19:28 (main loop). 1.18.0 (82c8325a) passed every check and is being published; until that ends 1.17.0 is the latest and main on GitHub is 12b28957.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5600: background job b6a1yfqhf, chain.sh, now in final.sh: draft, 18 files, public as latest, main (logs runs/p56/rel/final.run and round2.run) | Mac, GitHub | main | it prints "chain rc" |
| laz-6000: background job bkmuvq96b, Mac checks of 60-c with 1.18.0 joined (16052776), runs/p60/j/go.sh; waits for the Mac lock (another project has it since 19:23) | Mac | main | runs/p60/j/live-a.log and live-b.log have a last line |
| laz-5600: the second measuring program for the consoles, runs/p56/measure2/BRIEF.md | Mac | a67147c656771a666 | runs/p56/measure2/report.md exists |

## Next steps, in order
1. laz-5600: read the end of final.run. Guy's yes (card of 17:18, in runs/p56/rel/word-publish) covers the tag v1.18.0, the release public as latest with 18 files, and the push of main. Cut off while publishing: look at the release page, the tag and main first, never start again blindly.
2. When it is public, from rel56: `bash ../../../runs/p56/rel/after-public.sh`, then the published texts as for 1.17.0 (`push.sh p3`, which also deletes release-1.18.0 on GitHub; Guy allowed that once the release is public), then the progress page and laz-5600 to done but for the measuring program.
3. laz-6000: read runs/p60/j/*.log (Windows and Linux are through; 60-c is at 16052776, version 15, ABI 18). Then freeze lazpy.15, set its pins and release it as 1.18.0 was; publishing it needs Guy's own yes (a card). It already holds laz-5700 part 2, laz-5800, laz-500 and the worker's leak fix.
4. laz-5600, consoles: Guy 19:26 "3dss are on", but this Mac was on a phone hotspot (172.20.10.x) and none answered. Check `ifconfig en0`, then n3ds_status. When they answer and the program is ready: tell the 3DS-MCP session, ask Guy in a card before installing it, live view first, results to runs/p56/measured2/.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
7. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The Mac back on the Wi-Fi the consoles use, consoles awake (asked in the chat 2026-12-31 19:28). Holds back only step 4.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current; the command for him to run is in the chat. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/; a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
