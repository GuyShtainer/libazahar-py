<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 10:29

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-1100 (main): phase 11 feature parity, plan Rev 1 (docs/plans/phase-11.md; review docs/reviews/phase-11-plan-review.md
  go-with-fixes, all fixed in Rev 1). Wave 1 from briefs docs/briefs/p11-*.md, base 773860621f.
- laz-1104 (agent main): L2b merged e608d66 (in-memory states); 100-cycle RSS waits for D2.
- laz-1101 (agent main): L1 merged 35a65ef (memory domains, search; 1101, 1102); Windows run waits for D2.
- laz-1106 (agent main): L3b merged c26107f (cheats, keyboard text); its Windows paths wait for D2 (1106, 1107).
- laz-1100 (agent a3af5dfc7d74098a1, sonnet): deploy D2 on the PC (brief docs/briefs/p11-d2.md); restage the live install after it.
- laz-1110 (agent ad482af69c569ee22, sonnet): L7a p11-live2, live verbs domains, search, reset, title (brief docs/briefs/p11-live2a.md).
- laz-1000 (main): phase 10 live sessions. All lanes merged; PC install 8778ea7b68, host DLL D:\lazpy\live\host\fadead6103
  (stage: runs/p10/l2/stageup + locked-install.sh via runs/p8/bin/pc). Left: Mac gate rerun and M4 (steps 4-5).
- laz-900 / 909 / 911 (main): paused; phase 9 left only the quiet Mac reruns (step 6). laz-500: paused.

## Next steps, in order
1. Wave 1 hands back (L2a p11-host7, L3a p11-app, L4 p11-live, step-0 golden p11-gold): all merged (L3a 96ea34e); D1 done (main's build/testapp.3dsx has the hooks; golden re-recorded). Book hours; 1103, 1109 and 1110 to done after D2's PC tests.
2. Wave 2 all merged (L3b c26107f, L2b e608d66, L1 35a65ef; main fast tier 756 passed). L7a running (wave 3). Then D2:
   DLL from main on the PC, PC tests, restage the live install, tell the requester (ABI 7).
3. Waves 3-5, R, F, D3/D4, E2E as plan section 7. Deferred: 1108, 1111, 1112, 1115 (one core wave), 1113, 1114 (phase 12).
4. The requester (in SlowStop since 08:49; lanes WD2/WK1b may still run live sessions on the PC: never touch them)
   may send failing verbs' JSON errors: answer those first.
5. Mac gates are load-blocked (load ~80-120): rerun main's fast tier + live slow files when load < 30.
6. M4: phase 10 end-to-end proof (plan-10 section 6) on Mac and PC (runs/p10/e2e-<mac|pc>.txt), then phase 10
   close (laz-1006, laz-1000 to done); v1.5.0 only on Guy's word.
7. Quiet Mac rerun (phase 9, under the Mac lock): runs/p9/909b/ab-stateboot.sh pattern and runs/p9/911/quiet.sh
   (waits for load < 10). Then 909, 911, 900 to done.
8. The release page's notes edit (`gh release edit v1.4.0 --notes-file docs/release-notes/v1.4.0.md`): ask Guy.
9. The PC STAMP full redeploy for v1.4.0, when quiet; tell the dependent projects the new deploy ids first.
10. ClearCache ASK (Guy's yes): 11 phase-9 lane worktrees (0.8 GB), spent run folders runs/p9/* (1.5 GB),
   /tmp/p9-apply.rcXt (0.41 GB).

## Waiting on Guy (only what blocks a step above)
- 6 orphan fake-holder python processes from L2 part 1 may still be on the PC (2 entries in D:\lazpy\p8\p10-pc\tmp);
  the permission check refused the builder's kill; Guy ends them or says to (laz-1003 notes). Lanes since killed only their own.
- The release page notes edit (step 8) and the ClearCache trash (step 10).
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word; after a red CI run he is asked again before the next push.
  Local commits after 6e9aaec are unpushed.
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 11: plan docs/plans/phase-11.md (section 5 lanes + load policy + deploy steps, 7 staging); research
  docs/research/feature-gap.md. Mac lock: `sh tools/maclock.sh wait <lane> [MAX_S]` queues lanes.
- Phase 10: docs/plans/phase-10.md rev 1.2; as-built docs/reviews/phase-10-as-built.md.
- Release: runs/release/v1.4.0; pre-push recipe runs/p9/911/pre2.sh (needles on stdin).
- Lane reports: /tmp/libazahar-py-<lane>-report.md. Briefs from docs/briefs/TEMPLATE.md. Worktrees .claude/worktrees/.
- PC commands: `docs/map/runners.md`. Storage: docs/storage/ (30 GB cap), storage_check in the pre-commit hook.
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
