<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 07:23

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-1000 (main): phase 10 live session, plan rev 1.2 (docs/plans/phase-10.md). All four lanes merged: Mac cut
  d1a1ebd, hardening 6a3c963, recipe 57efb08, PC half 835c27a (fast tier on main 580 passed). PC install dbb9095713 (F2 merged, fast 632 passed) (stage: runs/p10/l2/stageup + locked-install.sh via runs/p8/bin/pc).
- laz-1008 (agent a701c5cf0d493ac40, sonnet): live memory peek and per-do watch, brief docs/briefs/p10-P.md, worktree
  .claude/worktrees/p10-peek from dbb9095; report /tmp/libazahar-py-p10-peek-report.md.
- laz-1009 (agent a12fea138fe58593a, sonnet): save-state on a big SD (Windows hard link, scaled wait, --timeout, relative
  put, tests stop holders, m4 Windows guard), brief docs/briefs/p10-S.md, worktree .claude/worktrees/p10-state from dbb9095.
- laz-900 / 909 / 911 (main): paused; phase 9 left only the quiet Mac reruns (step 6). laz-500: paused.

## Next steps, in order
1. (done 05:54: the sibling session has the PC commands and runs one live session on the PC; it sends any failing
   verb's JSON error here. Answer those first.)
2. F2 hands back: merge, fast tier (baseline 621 passed / 15 skipped), live slow files, remove worktree, re-stage the
   PC (runs/p10/l2/stageup: `stage_live.py stage --out runs/p10/l2/stageup/stage --repo . --testapp build/testapp.3dsx`,
   then `sh runs/p8/bin/pc runs/p10/l2/stageup p10-pc-stage locked-install.sh`), tell the requester the new id.
   (Done: C-stick 6884e3c, guest PASS per the requester; F1 merged after it.)
3. M4: the end-to-end proof of plan section 6 on Mac and PC (runs/p10/e2e-<mac|pc>.txt), then phase 10 close;
   v1.5.0 only on Guy's word.
5. Old phase-9 steps below (renumbered from here on).
6. Quiet Mac rerun (background, under `sh tools/maclock.sh take p9`): test_state_boot alone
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
- 6 orphan fake-holder python processes from L2 part 1 are left on the PC (2 entries in D:\lazpy\p8\p10-pc\tmp); the
  permission check refused the builder's kill; Guy ends them or says to (laz-1003 notes).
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
