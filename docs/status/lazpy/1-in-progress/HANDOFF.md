<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 22:11 (main loop). 1.18.0 is public and closed (main on GitHub is 6c23f17e). 1.19.0 is not published: branch release-1.19.0 (worktree .claude/worktrees/rel60) at 4f98ac33 locally, 2a127a2d on GitHub; two of its checks were red (step 1).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6000: the tests and skip lists behind the red PC install and the red Linux run are being repaired | Mac, rel60 | main | the PC install and GitHub's Linux run are green |

## Next steps, in order
1. laz-6000, one commit in rel60: (a) the skip "no arm-none-eabi-gdb" goes into debug_with_gdb in tests/python/test_p57_gdb_live.py, because test_p57_review_live.py uses it without the fixture (2 failures on each system); (b) by-design skips get lines in tests/data/allowed-skips/w7.txt and linuxlive.txt: a core with fault switches (test_p56_e_pixels, test_p58_k_budget), LAZ_OLD_CORE (test_p58_l_same, test_p57_core_live), LAZ_P60_BASE, LAZ_P60_OLD, LAZ_P60_PREHOT (test_p60_core_live, test_p60_hot_live), MallocScribble (test_state_set_live), and on Linux also no GDB (test_p57_gdb_live, test_p57_review_live). Not allowed on the PC: "needs LAZ_CORE" and no GDB. (c) runs/p60/rel/clone-pc.sh, part "two": run test_p60_core_live, test_p60_hot_live, test_p60_public_live with LAZ_CORE set to the installed DLL, and the GDB tests with DEVKITARM; two-join.py takes exactly two cases today and must take these. Full lists: D:/lazpy/p60/clone/skips.log on the PC, runs/p60/rel/linux-2a127a2d.log.
2. laz-6000: stage.sh runs/release/v1.19.0, pre.sh, installs.sh; the legal check of the new commit (it passed 4f98ac33, runs/p60/audit-1.md); audit.ok gets the line of pre.ok. Do not run chain.sh after installs.sh, it installs again.
3. laz-6000, publishing: Guy said yes in a card at 21:26 to 22:10, "Publish when passed", and "Delete it" for the branch release-1.19.0 on GitHub once 1.19.0 is public. All checks must be green for the final commit first. Then word-publish, push.sh p2, final.sh (GitHub's tests, both installs, legal check, publish; never publish.sh alone), then push.sh main and p3 as for 1.18.0. Main goes only after publishing: README line 31 already calls 1.19.0 published.
4. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). At 20:43 neither was free: someone plays on n2, and o1 hangs on a black screen since 20:22 and needs a hand on its POWER button. The session using them writes here when one is free, one at a time. Then, per console: manifest accepted (see Waiting on Guy), live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (which file on which console; never -mvd on an Old). All builds share one title id, so copy the results off before the next install. runs/p56/measured2/measure2.toml is valid and copied to the manifest folder of both consoles, still pending.
5. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
6. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
7. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The measuring app's manifest, accepted by him at the guard window for n2 and for o1, with unattended mode off. Ask when a console is free, with checked steps. Holds back only step 4.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 5.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
