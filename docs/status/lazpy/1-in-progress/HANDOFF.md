<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 09:04

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-1100 (main): phase 11 feature parity, plan Rev 1 (docs/plans/phase-11.md; review docs/reviews/phase-11-plan-review.md
  go-with-fixes, all fixed in Rev 1). Wave 1 from briefs docs/briefs/p11-*.md, base 773860621f.
- laz-1103 (agent a353de210020e2e31, sonnet): L2a p11-host7, reset + quiet probe, ABI 7.
- laz-1109 (agent ac48f584945de239b, sonnet): L3a p11-app, title info + opt-in test app hooks.
- laz-1110 (agent aeba7012d4d067bb1, sonnet): L4 p11-live, live batch parity + live protocol number.
- laz-1100 (agent acbc38ce9f22ee0fb, sonnet): step 0 p11-gold, golden digests of a phase 10 default run.
- laz-1000 (main): phase 10 live sessions. All lanes merged; PC install 8778ea7b68, host DLL D:\lazpy\live\host\fadead6103
  (stage: runs/p10/l2/stageup + locked-install.sh via runs/p8/bin/pc). Left: Mac gate rerun and M4 (steps 4-5).
- laz-900 / 909 / 911 (main): paused; phase 9 left only the quiet Mac reruns (step 6). laz-500: paused.

## Next steps, in order
1. Wave 1 hands back (L2a p11-host7, L3a p11-app, L4 p11-live, step-0 golden p11-gold): merge p11-gold first, then
   L3a, then D1 (plan section 5 "Deploy steps"), then L2a and L4 (join the _worker.py op-table lines, add __init__
   exports and USING section 20 rows). Book hours; move items 1103/1109/1110 by evidence.
2. Wave 2 briefs: L1 p11-mem (after L2a), L2b p11-host7 part 2 (after L2a), L3b p11-bootx (after L3a + D1). Then D2:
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
