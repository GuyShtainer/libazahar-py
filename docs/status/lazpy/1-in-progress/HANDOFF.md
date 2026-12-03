<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-03 03:10 (session 3ds-toolkit-a2; night mode since 01:05, Guy: no questions)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-909 fixes (agent a1d18bab99e9ac575, sonnet, started 03:11, lane fix9, brief docs/briefs/909-fix9.md):
  the review's S1-S6 and nits (docs/reviews/p9-as-built.md, SHIP WITH CHANGES, 0 blockers); S4's PC half in 909b/911.
- laz-909 legal (agent aab6512eb4da08267, ip-legal opus, started 03:11): reads the new patch headers 0012-0015
  and the 0000 notices.
- laz-906 (main): fixed by patch 0013 on both PC dev DLLs (0.07 and 0.03 handles per load). Open: 909b's attested
  DLL, the Mac descriptor variant, the strict xfail. Booked 0.53 h, far from the 4 h checkpoint.
- laz-900 (main): phase 9 runs (plan docs/plans/phase-9.md rev 1). On main: 902, 905, 907, 910, 903, 906's patch,
  908 (PC dev DLL D:\lazpy\p9\908\build-dev-r3, 0000-0015), 904 part A.
- laz-845 (main): N6 and N4 on main via rel9; the item closes when the next release's host-bin run passes.

## Next steps, in order
1. Done 03:09: 904 closed (Mac G and PC G match; LAZ_CORE_LAZPY1 split from LAZ_CORE_OLD on main). 909b carries:
   the state-boot bound rerun on a quiet Mac, the PC's missing clang pass, test-host 308011 vs 308012.
2. 909: when fix9 and ip-legal are back: merge fix9; freeze core/; 909b release cores (P1 push of p9 only, after the push check).
3. Before P1: the push check with the needles on stdin. The history question below decides whether the three local
   commits (6eb43e0, b23ef78, cd16c7c) are rewritten first; no answer by P1: leave history, logged as a NIGHT DECISION.
4. 910-911 staging v1.4.0 per plan section 6; 912 only on Guy's word.
5. The PC STAMP full redeploy (deploy_py.py + deploy_win.py) waits for a quiet PC; tell Gen3D and 3DP first.
6. Morning note for Guy: /tmp/p9-apply.rcXt is a leftover unpack (its removal was blocked); ClearCache can take it.

## Waiting on Guy (only what blocks a step above)
- (night) The private project name is already public: pushed commits (from a551d5f on) and origin/main's runners.md
  heading carry it; main's files are clean since 03:09. Options: leave history as it is (recommended: no force
  push, Evidence hashes stay valid); rewrite only the three local commits; rewrite all of main (force push).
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
