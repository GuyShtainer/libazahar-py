<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 20:21 (main loop; v1.15.0 is public, cores lazpy.9). Guy is here; the Mac is free for all work again since 18:39 (his card), the PC too.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10): HEAD b5d1d637 staged and pushed. chain2.sh (background) runs GitHub's tests and both installs, waits for audit.ok (main writes it after the auditor a5719ec8a0383089c says SHIPPABLE for these files), then publishes; ci-gate.run, installs.run, final.run in runs/p53/rel. The PC is held quiet: afterwards tell a user project's session, a4cba39065f4a24e3, a8557fcb7c50c7b92 and abb89213e2cbed8d2 "PC is free again" | GitHub, PC | main | v1.16.0 is public |
| laz-5700 lane K, running again since 20:17 on the Mac only: core patch 0074, from b1dad84a plus its uncommitted test edit, its B7 timing (off means off) was running again at 20:21; it wakes itself when that ends, so a "completed" notice without a report is not its end; brief runs/p57/briefs/K.md | branch 57-k | ac11e3b27ed2fdc6d | its report; then L2 |
| laz-5700 lane L2, running again since 20:18 on the Mac only: step and run back, GDB, from 8f1c3a27 plus its uncommitted _worker.py edit; core runs/p57/57-l2/lazpy13-frozen-interface.dylib; brief runs/p57/briefs/L2.md | branch 57-l2 | af8616c0e66dcd7f5 | its report; then joined with K |
| laz-5800: trial of the faster drawing count HANDED BACK 20:18: GO with a cap of 171 triangles and 8 vertices at once, 58-v at bad4c2ab; report runs/p58/report-v.md. For a free PC: timing on the final code, then R1 to R5 on a core, then delete D:/lazpy/p8/p58-v and WSL /tmp/lazpy-p58v | branch 58-v | a4cba39065f4a24e3 | "PC is free again" |
| laz-6000 lane A: both screens into the caller's buffer and a loop at real speed, branch 60-a from 57-l1 (0614ea5e), brief runs/p60/briefs/A.md with the review's changes at its end HANDED BACK 20:17: A1 to A5 green on Windows and Linux, 60-a at 3fcc244d; waits for the PC: the fast suite (Windows parts 1 to 4, Linux all) and deleting its two PC folders. | PC, D:/lazpy/p8/p60-a | abb89213e2cbed8d2 | runs/p60/report-a.md is whole; then a look at the change by main; it joins after 1.18.0, with 58-g |
| laz-6000 trial T: time per function, PARKED until the PC is free: base core built, scene in 60-t (dad0056e), runs/p60/t/0078-draft.patch not yet compiled; then host, draft and faults builds, steps 0 to 6, report-t.md; brief runs/p60/briefs/T.md | branch 60-t | a8557fcb7c50c7b92 | "PC is free again" |

## Next steps, in order
1. laz-5500: the row above, then after-public.sh; tell the console-side session. Guy's word is given for both the push and the publishing. Worktrees rel53 and 53-guide stay until it is public.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 0614ea5e) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), the Windows boot crash is not reproduced (see laz-5600). K (patch 0074, lazpy.13) and L2 are stopped and go on on the Mac, K first (rows above); then K and L2 are joined, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB).
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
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
