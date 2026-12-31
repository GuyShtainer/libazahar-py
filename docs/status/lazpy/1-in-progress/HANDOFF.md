<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 03:59 (main loop; NIGHT MODE since 2026-12-30 23:44: Guy sleeps, ask nothing). 1.17.0 is held: the legal audit refused private text in the records on its public branch. The Mac and the PC may be used; on the PC other projects take D:/lazpy/p8/pc.lock too, our runs in its Linux stay under 3 GB one at a time.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5700: patch 0080, a saved state holds only values the core set (3,859 places hold unset ones; this made B7 red once on Windows); brief runs/p57/briefs/U.md | Mac, branch 57-u on 57-j | a62bdf9099dd3dc0c | runs/p57/report-u.md is written |
| laz-5400: release 1.17.0, held. The clean branch is ready and tested on the Mac (runs/p54/clean/repo, fb305035, 127 commits; backup before.bundle). The PC trial install of the old HEAD ended with only the known failure, which the clean branch fixes. NOTHING is pushed until Guy answers (Waiting on Guy) | Mac | main | Guy has answered |
| laz-4300: the audit is clean, the upload is granted (TestPyPI, then PyPI), GitHub's two environments exist, main with pypi.yml is pushed. Waits for Guy's accounts; then the runs with ref v1.16.0 | GitHub | main | both uploads are checked |
| laz-6000 lane C, last part: time by function (patch 0078) again, counting inside the translated code, because the first form was 4.61 times slower on arm64 (limit 3.0); one try; brief runs/p60/briefs/H2.md | Mac, then PC, branch 60-c | a010fb9892ba60ce3 | runs/p60/report-h.md has the section Form b |
| laz-5800: the fixes of the as-built review (GO after changes, no blocker), G1 to G4 and T1 to T7 again; brief runs/p58/briefs/F.md | Mac, branch 58-k | ae5ad09ea42ea0f86 | runs/p58/report-f.md is written |

## Next steps, in order
2. laz-5400, after Guy's yes: put the clean branch in rel54 and on GitHub in place of the old one, core-win64, core-linux, host-bin and the Mac core again from it (runs/p54/rel, new p1), stage, pre.sh, chain.sh (word-publish.held back to word-publish), a re-check of runs/p54/audit.md, publish; then after-public.sh, gh-install.sh, published.py, main, 54-int, and the leak fix (5ce47e82, already in 57-l1 and 60-a) into 57-j, 58-g, 58-v, 60-b, 60-c and 60-t.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 0614ea5e) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), the Windows boot crash is not reproduced (see laz-5600). K (patch 0074, lazpy.13) is done on arm64: 57-k at 92ab9d23, runs/p57/report-k.md; L2 is done: 57-l2 at 977fe4e7, runs/p57/report-l2.md; joined as 57-j, row above, with ABI 16 in test_raw_state.py:44 and test_memory.py:185, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB). 0074 IS FROZEN as lazpy.13's patch: green on x64 too (runs/p57/report-x64-k.md; 57-j at 8f45b403 adds only a test clean-up fix). Next: 0080 joins 57-j and is merged into 58-k and 60-c; then on the PC B7 several times and test_p53_live_w2 once more (its teardown error is fixed, not yet seen green there; tree and venv in D:/lazpy/p57k).
5. laz-4300: the accounts, then TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Each upload is compared member by member with runs/p43/v1.16.0/src/dist.
6. laz-6000: plan runs/p60/phase-60.md. Lane A (screens into your buffer, real speed) is done and read by main: 60-a at 3fcc244d, joins with 58-g and 60-b after 1.18.0; then run `test_max_4_allows_four_and_max_5_or_env_9_is_exit_2` again on a quiet Windows PC (the memory guard refused it, 5.3 GB free of 5.6 needed). 0076, 0077 and 0079 are done (60-c at 9f7206b2, runs/p60/report-c.md; its interface is frozen); open there: Linux, the faults on Windows. After 0078: lane B (Python) from plan section 8.
7. laz-500: branch 58-g (09e7916b, texture changes per frame in `speed`) is done, read by main and green on Windows and Linux; it joins with 60-a after 1.18.0. Its guide text names 1.18.0 as the older version. Mac: fast suite not run yet. Branch 60-b on top of it: a waiting Emulator says so (done, 202bf2f3).
8. laz-5800: lane K part 1 is done and read by main (36cab073, runs/p58/report-k.md; the count costs 27 to 29 % of the old one, scenes 1.14 to 1.19 times slower, limit 1.25). Lane L is done (58-k at 9e9cff18, runs/p58/report-l.md). Reviewed (runs/p58/review-asbuilt.md); its fixes run. Then 0080 is merged in, R2 again on a quiet Mac, R1 and R3 once on the final core, R5, the PC cores (runs/p58/phase-58.md section 12).

## Waiting on Guy (only what blocks a step above)
- laz-5400: may the public branch release-1.17.0 be replaced by its clean version (forced push), and will he ask GitHub Support to remove the old commits? They hold private notes about a user project's ask (runs/p54/audit.md, B1), words only, not in main or any release. Recommended: yes to both. It holds back 1.17.0.
- NIGHT DECISION 2026-12-31 01:35: 1.17.0 is not published tonight; only the clean version is prepared, on the Mac.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4); holds back only pip install.

## Pointers
- The last release: docs/status/lazpy/5-done/5500-release-1-16-0.md, plan docs/plans/phase-53.md, scripts runs/p53/rel/; worktree rel53 can go after 1.17.0's scripts are copied; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
