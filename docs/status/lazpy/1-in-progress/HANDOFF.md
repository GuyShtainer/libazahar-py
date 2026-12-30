<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 22:48 (main loop; v1.16.0 is public since 22:43, cores lazpy.10). Guy is here; the Mac and the PC are free for work; a user project's session has the PC for a build and one or two runs and writes when done.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: 1.16.0 is public (22:43). after-public.sh runs. Left, in order, in the item's last line: gh-install.sh when a user project's session gives the PC back, published.py on main, push main, the PC copy, the messages. Then "PC is free again" to a4cba39065f4a24e3, a8557fcb7c50c7b92 and abb89213e2cbed8d2 | GitHub, PC | main | the item's last line is done |
| laz-5700: fix round of part 2 on branch 57-j (last seen 7934101a): 7 blockers of runs/p57/review-part2.md (brief runs/p57/briefs/F2.md); its live batch runs/p57/57-j/run.sh has run since about 22:38. Then an opus re-check by aebc63c2b6b2872f1, freeze lazpy.13, x64 runs on the PC | Mac | a0d81ea795e963d6c | runs/p57/report-f2.md is written |
| laz-4300: legal audit of the pip package built from v1.16.0 | Mac | a18cd2b081031f125 | runs/p43/audit-1.16.0.md is written |
| laz-5800: trial of the faster drawing count HANDED BACK 20:18: GO with a cap of 171 triangles and 8 vertices at once, 58-v at bad4c2ab; report runs/p58/report-v.md. For a free PC: timing on the final code, then R1 to R5 on a core, then delete D:/lazpy/p8/p58-v and WSL /tmp/lazpy-p58v | branch 58-v | a4cba39065f4a24e3 | "PC is free again" |
| laz-6000 lane A: both screens into the caller's buffer and a loop at real speed, branch 60-a from 57-l1 (0614ea5e), brief runs/p60/briefs/A.md with the review's changes at its end HANDED BACK 20:17: A1 to A5 green on Windows and Linux, 60-a at 3fcc244d; waits for the PC: the fast suite (Windows parts 1 to 4, Linux all) and deleting its two PC folders. | PC, D:/lazpy/p8/p60-a | abb89213e2cbed8d2 | runs/p60/report-a.md is whole; then a look at the change by main; it joins after 1.18.0, with 58-g |
| laz-6000 trial T: time per function, PARKED until the PC is free: base core built, scene in 60-t (dad0056e), runs/p60/t/0078-draft.patch not yet compiled; then host, draft and faults builds, steps 0 to 6, report-t.md; brief runs/p60/briefs/T.md | branch 60-t | a8557fcb7c50c7b92 | "PC is free again" |

## Next steps, in order
1. laz-5500: the row above; worktrees rel53 and 53-guide can go now (1.16.0 is public). The project is at 29.4 of its 30 GB: clear before any new build.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 0614ea5e) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), the Windows boot crash is not reproduced (see laz-5600). K (patch 0074, lazpy.13) is done on arm64: 57-k at 92ab9d23, runs/p57/report-k.md; L2 is done: 57-l2 at 977fe4e7, runs/p57/report-l2.md; joined as 57-j, row above, with ABI 16 in test_raw_state.py:44 and test_memory.py:185, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB).
5. laz-4300: the 1.16.0 package is built (runs/p43/v1.16.0/src/dist) and pypi.yml on main accepts it (9134a04f, not pushed); the audit's verdict, then the accounts, TestPyPI, PyPI.
6. laz-6000: four features Guy chose (rows above); part 1 can be built on the PC.
7. laz-500: branch 58-g (09e7916b, texture changes per frame in `speed`) is done, read by main and green on Windows and Linux; it joins with 60-a after 1.18.0. Its guide text names 1.18.0 as the older version. Mac: fast suite not run yet. Branch 60-b on top of it: a waiting Emulator says so (main does it; the last note of the item), and a 1.16.0 copy for the PC once it is public.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install; Guy: "After 1.16.0 is out", the legal audit first. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
