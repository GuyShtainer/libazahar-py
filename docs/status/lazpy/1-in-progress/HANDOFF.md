<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 23:16 (main loop; v1.16.0 is public since 22:43, main is pushed at eafdb20d). Guy is here; the Mac and the PC are free for work; a user project's session wants the PC for about 20 minutes when our three PC jobs leave a gap: write to it then.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: 1.16.0 is public, main pushed at eafdb20d with the test fix; GitHub's live Windows run 52840302622 must pass. Then main into 54-int (conflicts in item 5500 and here: keep 54-int's), close the item | GitHub | main | the item's last line is done |
| laz-5700: the opus re-check of part 2 says NOT GO (runs/p57/recheck-part2.md): R1 and R4 in the core, R2 and R3 in Python. The brief of the last fix round is written, runs/p57/briefs/F3.md, for a sonnet agent (a0d81ea795e963d6c knows the code) once one of the three PC jobs ends. Then an opus re-check, freeze lazpy.13, x64 on the PC: `LAZ_VARIANT=p57k tools/pc/devcore-win64.sh`, B1 to B5, the review tests, L2's rows | branch 57-j, Mac | main | runs/p57/report-f3.md is written |
| laz-4300: the audit is clean, the upload is granted (TestPyPI, then PyPI), GitHub's two environments exist, main with pypi.yml is pushed. Waits for Guy's accounts; then the runs with ref v1.16.0 | GitHub | main | both uploads are checked |
| laz-5800: trial of the faster drawing count: GO with a cap of 171 triangles and 8 vertices at once, 58-v at bad4c2ab, runs/p58/report-v.md. On the PC now: timing on the final code, then R1 to R5 on a core, then delete D:/lazpy/p8/p58-v and WSL /tmp/lazpy-p58v | PC | a4cba39065f4a24e3 | the report has the new timing |
| laz-6000 lane A: both screens into the caller's buffer and a loop at real speed, 60-a at 3fcc244d from 57-l1, A1 to A5 green on Windows and Linux. On the PC now: the fast suite, then deleting its two PC folders | PC, D:/lazpy/p8/p60-a | abb89213e2cbed8d2 | runs/p60/report-a.md is whole; then a look at the change by main; it joins after 1.18.0, with 58-g |
| laz-6000 trial T: time per function: scene in 60-t (dad0056e), runs/p60/t/0078-draft.patch. On the PC now: host, draft and faults builds, steps 0 to 6; brief runs/p60/briefs/T.md | PC, branch 60-t | a8557fcb7c50c7b92 | runs/p60/report-t.md is written |

## Next steps, in order
1. laz-5500: the row above; worktree rel53 goes once runs/p53/rel/vars.sh is no longer needed. runs/p53/devcore-k1 and -k2 are being cleared.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 0614ea5e) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), the Windows boot crash is not reproduced (see laz-5600). K (patch 0074, lazpy.13) is done on arm64: 57-k at 92ab9d23, runs/p57/report-k.md; L2 is done: 57-l2 at 977fe4e7, runs/p57/report-l2.md; joined as 57-j, row above, with ABI 16 in test_raw_state.py:44 and test_memory.py:185, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB).
5. laz-4300: the accounts, then TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Each upload is compared member by member with runs/p43/v1.16.0/src/dist.
6. laz-6000: four features Guy chose (rows above); part 1 can be built on the PC.
7. laz-500: branch 58-g (09e7916b, texture changes per frame in `speed`) is done, read by main and green on Windows and Linux; it joins with 60-a after 1.18.0. Its guide text names 1.18.0 as the older version. Mac: fast suite not run yet. Branch 60-b on top of it: a waiting Emulator says so (main does it; the last note of the item), and a 1.16.0 copy for the PC once it is public.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4); holds back only pip install.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
