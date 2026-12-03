<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-03 02:19 (session 3ds-toolkit-a2; night mode since 01:05, Guy: no questions)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-906 leak9 part 2 (agent a67bfd3793ff7fdca, sonnet, box 2.5 h from 01:57): renderer A/B, the PC semaphore
  stack log on the dev DLL, then patch 0013 (number reserved). Part 1 (5a2d0c1, unmerged): 2.10 handles per load on
  v1.3.0, all Semaphore. On the PC dev DLL judge Semaphores only (it adds a dev-only Event leak). The 4 h checkpoint
  for Guy counts 906's booked hours (0.10 so far); at night it goes into Waiting on Guy as a (night) question.
- laz-900 (main): phase 9 runs (plan docs/plans/phase-9.md rev 1). Merged on main at 02:18: design (902), probe
  app (905), extras (907), release tooling (910, with audit-fu's N6+N4), core patches (903: 0012, 0014, 0015,
  lazpy.3). Fast tests on merged main: "416 passed, 11 skipped, 92 deselected"; the 4 items are in 5-done.
- laz-908 (main): part 1 done (lane wincore9 67df3d1, unmerged; tools/pc/devcore-win64.sh): PC dev DLL
  D:\lazpy\p9\908\build-dev\azahar_lazpy_dev.dll + core-dev.map, on 0000-0011.
- laz-845 (main): N6 and N4 now on main via rel9; the item closes when the next release's host-bin run passes.

## Next steps, in order
1. Done 02:2x: the merge commit, 4 items to 5-done, hours rows (core9 02:00-02:18
   0.31; main 01:53-02:20). Main is merged from extras9, probe9, rel9, core9; delete nothing.
2. Dispatch 908 part 2 (sonnet): apply 0012, 0014, 0015 + lazpy.3 to the PC dev tree D:\lazpy\p9\908 (incremental,
   PC lock; leak9 works on its own copy D:\lazpy\p9\906\tree). Gives host9 its PC DLL.
3. Dispatch 904 host9 (sonnet, worktree from main): ABI 6 host side, exact table flag, CStick, stop_on_fault,
   RunResult.fault, exit watch row, NeedsLazpyCore, host/pins.h accepting lazpy.3 (core9 needed LAZ_ANY_CORE=1),
   USING 4/7/10a/12a; fake-worker tests; live tests on the Mac dev core
   (runs/p9/devcore-mac/build-core/build/bin/Release/azahar_libretro.dylib) with the probe app (runs/p9/905/);
   Mac G first, PC G after 908 part 2. Plan section 5 row 904 is the gate. Split into two parts if over ~100 calls.
4. When 906 has its fix: merge leak9 and wincore9, then 909 (opus as-built review of the whole p9 diff, patches
   first; finding to give it: a savestate byte flip mid-file loads silently, no checksum, pre-existing; ip-legal
   reads the new patch headers), freeze core/, 909b release cores (P1 push of p9 only, after the push check).
5. Before P1: rewrite commits 6eb43e0 (plan rev 0) and b23ef78 (review) to drop a private project name (local,
   unpushed; origin/main is 7c03fb0), after all lanes are merged; then the push check with the needles on stdin.
6. 910-911 staging v1.4.0 per plan section 6; 912 only on Guy's word.
7. The PC STAMP full redeploy (deploy_py.py + deploy_win.py) waits for a quiet PC; tell Gen3D and 3DP first.

## Waiting on Guy (only what blocks a step above)
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: P1 and P2 on branch p9 are granted (expected-green, after the push check); main, tags and publishing need
  his word. After a red CI run he is asked again before the next push.
- actionlint on the PC: the classifier denied the install earlier (diffutils got installed by 908a's pacman run).
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: `docs/plans/phase-9.md` rev 1 (section 4 lanes and pushes, 5 steps, 6 staging); review
  `docs/reviews/phase-9-plan-review.md`; design `docs/research/p9-design.md`, shapes `docs/research/p9-api.md`.
- Lane reports: /tmp/libazahar-py-<lane>-report.md. Briefs from docs/briefs/TEMPLATE.md. Worktrees .claude/worktrees/.
- Mac dev core tree: runs/p9/devcore-mac (own dl/, core/, tools/ copies; build with LAZ_ROOT, LAZ_CORE_PIN,
  LAZ_CORE_PATCHES set to it and LAZ_CORE_LTO=OFF, under tools/maclock.sh).
- PC commands: `docs/map/runners.md`; leak rerun: lane leak9's pc-leak906.sh (args: PC lane dir, baseline, DLL).
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
- Lean startup: before = 32.0k at startup, about 48k oriented; the next fresh session runs
  `python3 -I ~/.claude/skills/shift/ctxmeasure.py ~/VSCodeProjects/3ds-toolkit` and records before -> after.
