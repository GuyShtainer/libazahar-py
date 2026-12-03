<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-03 07:12 (session 3ds-toolkit-a2; night mode since 01:05, Guy: no questions)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-911 (main): 911.1 merged 04:14; 911.2's Mac half passed 04:15 (v1.0.0 and new v1.4.0 fixtures load); a waiter (restarted 07:12, load stayed 47 overnight) reruns the state-boot test alone once the Mac's load is under 10
  (runs/p9/909b/quiet-stateboot.sh, result in quiet-stateboot.txt).
- laz-909 (main): Mac G on the release core done 04:01, 545 passed, 1 failed (state boot, load; A/B alike); the PC
  dev DLL passes fix9's live tests and the old-state fixture (04:09); 909 item Evidence. Next needs P1. The old lazpy.2 dylib is kept at runs/p9/core-lazpy2/.
- laz-906 (main): fixed by patch 0013 on both PC dev DLLs (0.07 and 0.03 handles per load). Open: 909b's attested
  DLL, the strict xfail (Mac descriptor variant passed 04:17). Booked 0.53 h, far from the 4 h checkpoint.
- laz-900 (main): phase 9 runs (plan docs/plans/phase-9.md rev 1). On main: 902-908 done; 909's review (SHIP WITH
  CHANGES) and legal read fixed by fix9 (merged afe0801); core/ frozen at afe0801 (909 item Evidence).
- laz-845 (main): N6 and N4 on main via rel9; the item closes when the next release's host-bin run passes.

## Next steps, in order
1. Done 04:09: the PC check. The state-boot test gets one rerun alone when the Mac is quiet (load under ~10).
2. P1 waits for Guy's history answer below. Option 1 is ready: `runs/p9/p1-rewrite.sh WORDS OUT` (WORDS: a
   replace-text file outside the repo, the word to "other"; dry run PASS, apply steps in its header); push check
   parts 2 and 6 passed on 7e140ba (909 Evidence), rerun on the pushed commit. After it: the push check (runners.md), `git push origin p9`, one core-win64.yml release dispatch; then PC G on the
   attested DLL with the strict leak xfail removed; S4's PC half (old states on lazpy.3).
3. 911 per plan section 6: 911.1 done 04:14; the rest (911.2's PC half on, 911.3-911.8) after P1. 912 only on Guy's word.
4. The PC STAMP full redeploy (deploy_py.py + deploy_win.py) waits for a quiet PC; tell Gen3D and 3DP first.
5. Morning note for Guy: /tmp/p9-apply.rcXt is a leftover unpack (its removal was blocked); ClearCache can take it.

## Waiting on Guy (only what blocks a step above)
- (night) P1 is blocked on this: the private project name is in 4 local commits (6eb43e0, b23ef78, cd16c7c, 91b1357's brief; all
  removed) and already in pushed history (from a551d5f on) and origin/main's runners.md heading; main's files are
  clean since 03:09. Options: rewrite the commits from 6eb43e0 on, locally (recommended: no force push; Evidence
  hashes after it need a map); rewrite all of main (force push, cleans the public history); push as is.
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
