<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 04:15 NIGHT (session libazahar-py live-session; Mac cut merged, L0 running)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-1000 (main): phase 10 plan rev 1.1. Mac cut merged (laz-1002 done); the requester waits for the PC version.
- laz-1004 (agent abcafcebf6c3215d8, sonnet): recipe replay, brief docs/briefs/p10-L3.md, worktree .claude/worktrees/p10-recipe.
- laz-1005 (agent a004dcf4705061e09, sonnet): hardening + docs, brief docs/briefs/p10-L4.md, worktree .claude/worktrees/p10-harden.
- laz-1001 (agent aeabfc374cfb57a24, sonnet): PC detach probe, brief docs/briefs/p10-L0.md, output runs/p10/l0.
- laz-900 (main): paused. Phase 9 (plan docs/plans/phase-9.md rev 1); v1.4.0 PUBLISHED 10:14 (laz-912 done: tag at
  24c47b2, 14 files, digests checked; PC fresh clone from GitHub 559 passed; after the CI fix (6e9aaec, pushed on
  Guy's word) macos-live host: release 532 passed / 44 skipped and test-windows-live 78 passed, RESULT: PASS).
- laz-911 (main): paused. Staged, audited and published; left only the Mac quiet rerun (step 1 below).
- laz-909 (main): paused. Left: one quiet rerun of test_state_boot alone when the Mac load is under ~10 (step 1).
  PC G on the attested DLL passed (561); Mac G 545 passed, 1 failed (state boot 4.9 s vs 2.5 s under load 58).
- laz-500 (main): paused (phase 5 user asks; see its item).

## Next steps, in order
1. Quiet Mac rerun (background, under `sh tools/maclock.sh take p9`): test_state_boot alone
   (runs/p9/909b/ab-stateboot.sh pattern) and the Mac fresh clone (runs/p9/911/quiet.sh, waits for load < 10). Then
   909 and 911 to done; 900 to done with phase 9's close.
2. The release page's notes still say "Not yet run" for macOS; docs/release-notes/v1.4.0.md now has the results.
   `gh release edit v1.4.0 --notes-file docs/release-notes/v1.4.0.md` is outward-facing: ask Guy first.
3. The PC STAMP full redeploy (deploy_py.py + deploy_win.py) for v1.4.0, when the PC is quiet; tell Gen3D, 3DP and
   3DS-MCP the new deploy ids first.
4. ClearCache (scan 10:4x, own data only): SAFE 0. ASK (Guy's yes): the 11 phase-9 lane worktrees in
   .claude/worktrees (0.8 GB). All merged in content: their "not on main" commits are pre-rewrite copies (each subject
   is on main). Spent run folders (1.5 GB): runs/p9/911/clone, pre, pre2, pre3, staged-audit, runs/p9/912/dl,
   runs/p9/909b. Also /tmp/p9-apply.rcXt (0.41 GB, a leftover unpack). Trash only with Guy's word, then log.
5. Old clones: 3DP and 3DS-MCP were told of the rewrite 08:2x (3DP passes it to Gen3D).

## Waiting on Guy (only what blocks a step above)
- NIGHT DECISION 2026-12-15 03:54 (laz-1000): live sessions on the PC count against the requester's RAM check, not our
  two-copies rule; keep or flip (LAZ_LIVE_MAX=1).
- The release page notes edit (step 2) and the ClearCache trash (step 4).
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word; after a red CI run he is asked again before the next push.
  Local commits after 6e9aaec are unpushed (docs to published, 912 done, this wrap-up).
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: `docs/plans/phase-9.md` rev 1 (section 4 lanes and pushes, 5 steps, 6 staging); review
  `docs/reviews/phase-9-plan-review.md`; design `docs/research/p9-design.md`, shapes `docs/research/p9-api.md`.
- Release: runs/release/v1.4.0 (published files); pre-push recipe runs/p9/911/pre2.sh (needles on stdin);
  audit runs/reviews/release-legal-audit-v1.4.0.md.
- Lane reports: /tmp/libazahar-py-<lane>-report.md. Briefs from docs/briefs/TEMPLATE.md. Worktrees .claude/worktrees/.
- Mac dev core tree: runs/p9/devcore-mac (build with LAZ_ROOT, LAZ_CORE_PIN, LAZ_CORE_PATCHES set to it and
  LAZ_CORE_LTO=OFF, under tools/maclock.sh). The old lazpy.2 dylib stays at runs/p9/core-lazpy2/.
- PC commands: `docs/map/runners.md`; leak rerun: lane leak9's pc-leak906.sh (args: PC lane dir, baseline, DLL).
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
- Lean startup (/shift 2026-12-15): measured 40.5k at startup, oriented ~48.5k (fresh session de7b4471), under budget,
  nothing cut. Storage map set up: docs/storage/ (30 GB cap, Guy 12-15), storage_check in the pre-commit hook.
