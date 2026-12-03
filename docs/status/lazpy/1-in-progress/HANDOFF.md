<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-03 10:34 (session 3ds-toolkit-a2; Guy is back, night mode off)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-912 (main): v1.4.0 PUBLISHED 10:14 (tag at 24c47b2, 14 files, digests checked). PC no-compiler clone from GitHub
  passed (559). Both live CI runs had 17 setup errors (probe app / lazpy.2 core missing on runners); the fix
  (LAZ_OPTIONAL_INPUTS) is committed, its push waits for Guy. Then: dispatch macos-live host: release and
  test-windows-live again; README/STATUS/notes "not yet run" -> results (page notes too); CI.md and
  examples/ci/macos.yml to v1.4.0; tell Gen3D, 3DP, 3DS-MCP before any PC STAMP redeploy. `brew unpin openssl@3` was
  refused by the permission check (Guy runs it, or it stays pinned).
- laz-911 (main): staged and audited. Audit (opus) SHIPPABLE; its S1/S2/N1 are fixed (254098b, 188acba, 60943a3, 07f5df9);
  restaged from 07f5df9: runs/release/v1.4.0 (14 files, SHA256SUMS sha256 8f76beac...). Trial pre-push on 188acba
  (runs/p9/911/pre2.sh, needles on stdin): 21 PASS, only the 37 accepted history hits. 3DP's trial job passed (911.6).
  911.8 reported to Guy 10:04. Left: the Mac quiet rerun (runs/p9/911/quiet.sh, background, waits for load < 10) and,
  on Guy's word for 912: restage, `sh runs/p9/911/pre2.sh runs/p9/911/pre3` on the final HEAD, tag that commit.
- laz-909 (main): 909b nearly done. PC G on the attested DLL passed 08:47 (561 passed, no leak xfail; 909 Evidence);
  Mac G 04:01 545 passed, 1 failed (state boot 4.9 s vs 2.5 s under load 58; A/B alike). Left: one quiet rerun of
  test_state_boot alone (runs/p9/909b/ab-stateboot.sh pattern) when the Mac load is under ~10; then 909 to done.
- laz-900 (main): phase 9 runs (plan docs/plans/phase-9.md rev 1). 902-908 and 906 done; core/ frozen at 81854d9.
  main = p9 = f702d3e on GitHub (history rewritten 08:03, Guy's word; tests green on both).

## Next steps, in order
1. 912, on Guy's word only: restage; `sh runs/p9/911/pre2.sh runs/p9/911/pre3` (needles on stdin) on the final HEAD;
   tag v1.4.0 on that commit; push main and the tag; publish the page from runs/release/v1.4.0 (plan section 6); then
   CI.md and examples/ci/macos.yml move to v1.4.0, and the published-release runs (macos-live host: release) follow.
2. The quiet state-boot rerun (step above). The old lazpy.2 dylib stays at runs/p9/core-lazpy2/.
3. The PC STAMP full redeploy (deploy_py.py + deploy_win.py) waits for a quiet PC; tell Gen3D and 3DP first.
4. /tmp/p9-apply.rcXt is a leftover unpack (its removal was blocked); ClearCache can take it.
5. Old clones: 3DP and 3DS-MCP were told of the rewrite 08:2x (3DP passes it to Gen3D).

## Waiting on Guy (only what blocks a step above)
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- The push of the CI fix (both live runs on the published release red on missing test inputs): asked 10:34.
- Pushes: P2 on branch p9 is granted (after the push check); main, tags and publishing need his word. After a red
  CI run he is asked again before the next push (asked 08:4x for the skip fix: "Push main and p9", done).
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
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
