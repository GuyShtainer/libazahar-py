<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 03:59 (main loop; NIGHT MODE since 2026-12-30 23:44: Guy sleeps, ask nothing). 1.17.0 is held: the legal audit refused private text in the records on its public branch. The Mac and the PC may be used; on the PC other projects take D:/lazpy/p8/pc.lock too, our runs in its Linux stay under 3 GB one at a time.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5400: release 1.17.0 goes on. The public branch is the clean one (fb305035, Guy's word 2026-12-31). GitHub's four builds (runs/p54/rel/ci.ids) and the Mac core (build-mac.out) run, then after-push.sh stages and checks (after-push.run). Old outputs: runs/p54/rel/old-938d7b28 | GitHub and Mac, rel54 | main | after-push.run says all done |
| laz-4300: the audit is clean, the upload is granted (TestPyPI, then PyPI), GitHub's two environments exist, main with pypi.yml is pushed. Waits for Guy's accounts; then the runs with ref v1.16.0 | GitHub | main | both uploads are checked |
| laz-6000: fixes after the as-built review (GO after changes, six findings); brief runs/p60/briefs/F.md | Mac, branch and worktree 60-f | a56f5255e107138c9 | runs/p60/report-f.md is written |
| laz-6000: is lazpy.15 slower than lazpy.14 with nothing used? Host time says nothing (old against itself 0.79 to 1.16); the worker's instructions are counted, runs/p60/b/test_g4i.py | Mac, branch 60-c | main | runs/p60/b/g4i/run.log has its result |

## Next steps, in order
2. laz-5400, after the row above: a re-check of runs/p54/audit.md on the clean branch and the new files (audit.ok), then word-publish.held back to word-publish, chain.sh (GitHub's tests, installs on Mac and PC, publish); then after-public.sh, gh-install.sh, published.py, main, 54-int, and the leak fix (5ce47e82, already in 57-l1, 60-a and 60-c) into 57-j and 58-k.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 0614ea5e) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), the Windows boot crash is not reproduced (see laz-5600). K (patch 0074, lazpy.13) is done on arm64: 57-k at 92ab9d23, runs/p57/report-k.md; L2 is done: 57-l2 at 977fe4e7, runs/p57/report-l2.md; joined as 57-j, row above, with ABI 16 in test_raw_state.py:44 and test_memory.py:185, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB). 0074 IS FROZEN as lazpy.13's patch: green on x64 too (runs/p57/report-x64-k.md; 57-j at 8f45b403 adds only a test clean-up fix). Next: 0080 joins 57-j and is merged into 58-k and 60-c; then on the PC B7 several times and test_p53_live_w2 once more (its teardown error is fixed, not yet seen green there; tree and venv in D:/lazpy/p57k).
5. laz-4300: the accounts, then TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Each upload is compared member by member with runs/p43/v1.16.0/src/dist.
6. laz-6000: plan runs/p60/phase-60.md. Everything is joined in 60-c (18c32dc5: version 15, 77 exports, ABI 18). Reviewed (runs/p60/review-asbuilt.md, no blocker); the fixes and the joined checks run, rows above. After them: 60-f into 60-c, then the Windows core, C6 on x64 and `test_max_4_allows_four_and_max_5_or_env_9_is_exit_2` on a quiet Windows PC.
7. laz-500: branch 58-g (09e7916b, texture changes per frame in `speed`) is done, read by main and green on Windows and Linux; it joins with 60-a after 1.18.0. Its guide text names 1.18.0 as the older version. Mac: fast suite not run yet. Branch 60-b on top of it: a waiting Emulator says so (done, 202bf2f3).
8. laz-5800: done on its branch, 58-k at ebb62eaa: cores for Mac, Windows and Linux, all decision rows pass (runs/p58/report-final.md). Left: merge 58-k (two test commits) into 60-c, then it ships with the release after 1.18.0.

## Waiting on Guy (only what blocks a step above)
- laz-5400: the old commits stay readable on GitHub for whoever knows their ids; only GitHub Support can remove them, and only Guy can ask (steps to give him). Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4); holds back only pip install.

## Pointers
- The last release: docs/status/lazpy/5-done/5500-release-1-16-0.md, plan docs/plans/phase-53.md, scripts runs/p53/rel/; worktree rel53 can go after 1.17.0's scripts are copied; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
