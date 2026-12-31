<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 19:52 (main loop). 1.18.0 (82c8325a) is public and the latest since 19:41; its last two checks run. The branch for 1.19.0 is made (release-1.19.0, worktree .claude/worktrees/rel60, tip 95a12ad5); nothing of it is pushed.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5600: GitHub's Windows live test of the published files, run 53010389398; background job b1usmdq61 waits for it and writes the result (the Linux check is green; an earlier "FAIL live" line in after.run came from a wait that ended too early) | GitHub | main | runs/p56/rel/after.run says live: RESULT PASS, or live.log shows a failure |
| laz-5600: background job bb1tom84k, gh-install.sh: the install from GitHub; the PC part passed (gh-pc.run, PC-RC 0), the Mac part waits for the Mac lock until about 20:13 | Mac | main | runs/p56/rel/gh-install.run has its last line |
| laz-6000: background job bkmuvq96b, runs/p60/j/go.sh: Mac checks of 60-c with 1.18.0 joined (16052776); has the Mac lock, fast set at 75 % with no failure at 19:52 | Mac | main | runs/p60/j/live-a.log and live-b.log have a last line |
| laz-5600: the second measuring program, runs/p56/measure2/app; it is built, its trial on the emulator waits for the Mac lock | Mac | a67147c656771a666 | runs/p56/measure2/report.md exists |

## Next steps, in order
1. laz-5600: when after.run and gh-install.run are green, from rel56: `python3 -I ../../../runs/p56/rel/published.py '- Checked on the release files: ...'` (it makes all the text edits; never by hand; model line: STATUS.md, New in 1.17.0), commit, `bash ../../../runs/p56/rel/push.sh p3`. That also deletes release-1.18.0 on GitHub, which Guy allowed once the release is public. If the Mac part gave up on the lock, run gh-install.sh again.
2. Then the progress page, and laz-5600 to done but for the measuring program.
3. laz-6000: read runs/p60/j/*.log. If only B7 in live-b is red (a time ratio, limit 1.02, run beside another stream), run it alone. Then in rel60: merge release-1.18.0 once step 1 is committed there; finish the scripts in runs/p60/rel by the last note of item 6000; `bash ../../../runs/p60/rel/check.sh`; fill the TODO(result) marks of v1.19.0.md and status-section.md; freeze lazpy.15, set the pins, release as 1.18.0 was. Publishing it needs Guy's own yes (a card).
4. laz-5600, consoles: Guy 19:26 "3dss are on", but this Mac was on a phone hotspot (172.20.10.x); n1, n2 and o1 gave no ping, last at 19:42. Check `ifconfig en0`, then n3ds_status. When they answer and the program is ready: tell the 3DS-MCP session, ask Guy in a card before installing it, live view first, results to runs/p56/measured2/.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
7. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The Mac back on the Wi-Fi the consoles use, consoles awake (asked in the chat 2026-12-31 19:28). Holds back only step 4.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval, and he has not given it since. docs/progress.html is current; the command for him to run is in the chat. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0, being made; the notes and the STATUS section are drafted there); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
