<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 20:14 (main loop). 1.18.0 is public and closed: main on GitHub is 6c23f17e, its release branch there is deleted. 1.19.0: branch release-1.19.0 (worktree .claude/worktrees/rel60), version commit b6dbde88; nothing of it is pushed.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6000: the Mac release build of 1.19.0, then its full Mac test set (build-mac.sh, gates-mac.sh; they take the Mac lock themselves) | Mac | main | runs/p60/rel/gates-mac.run says == done BAD=0, or build-mac.run shows an error |
| laz-5600: the second measuring program, runs/p56/measure2/app: its trial runs on the emulator (run_emu.sh, takes the Mac lock itself) | Mac | a67147c656771a666 | runs/p56/measure2/report.md exists |

## Next steps, in order
1. laz-6000, the release, in the order of 1.18.0 (scripts in runs/p60/rel; bump is done, check.sh BAD=0): when the Mac build and tests are green, push.sh p1, GitHub's files, stage, pins, pre, installs, legal check. gates-mac.sh runs the live files left out of the side run, and test_s3_states_cross_lazpy6_and_lazpy7, which needs LAZ_CORE_OLD6. Fill the TODO(result) marks (3 lines and the state line in docs/release-notes/v1.19.0.md, one in STATUS.md) from the logs. If only B7 is red (a time ratio, limit 1.02), run it alone. Before publishing check three claims of the notes: "Eighteen files", the "same bytes as v1.0.0" list, "a lazpy.12 state loads on Windows" (runs/p60/report-x64.md line 17). Publishing needs Guy's own yes, in a card.
2. laz-5600, consoles: Guy 19:26 "3dss are on", but this Mac was on a phone hotspot (172.20.10.x); n1, n2 and o1 gave no ping, last at 19:42. Check `ifconfig en0`, then n3ds_status. When they answer and the program is ready: tell the 3DS-MCP session, ask Guy in a card before installing it, live view first, results to runs/p56/measured2/.
3. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
4. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
5. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The Mac back on the Wi-Fi the consoles use, consoles awake (asked in the chat 2026-12-31 19:28). Holds back only step 2.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval, and he has not given it since. docs/progress.html is current; the command for him to run is in the chat. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 3.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0, being made; the notes and the STATUS section are drafted there); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
