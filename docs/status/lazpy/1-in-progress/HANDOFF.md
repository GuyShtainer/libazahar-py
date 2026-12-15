<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 11:04 SLOWSTOP DONE (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- Nothing runs. All phase 11 lanes so far are merged (last: L7a 6a880e0); D2 done on the PC. No open lane worktree.
- laz-1100 (main): phase 11 feature parity, plan Rev 1 (docs/plans/phase-11.md). Waves 1-2 merged, wave 3 half (L7a).
- laz-1110 (main): live parity; L4 and L7a merged (live protocol 3); L7b still to come.
- laz-1000 (main): phase 10 live sessions; left: Mac gate rerun and M4 (steps 6-7).
- laz-900 / 909 / 911 (main): paused; phase 9 left only the quiet Mac reruns (step 8). laz-500: paused.

## Next steps, in order
1. Finish D2: restage the PC live install with the ABI 7 DLL. In runs/p10/l2/stageup/install.sh set --host-dll to
   D:\lazpy\live\host\ebbb875f34\libazhost.dll and --host-sha to
   824639442c313053e86430f1fa8351c24cbd04390b4e0fa7cad66d791e2d698f (host C unchanged since ebbb875f34; L7a is Python
   only). Then `python3 -I tools/win/stage_live.py stage --out runs/p10/l2/stageup/stage --repo . --testapp build/testapp.3dsx`
   and `sh runs/p8/bin/pc runs/p10/l2/stageup p10-pc-stage locked-install.sh`. Tell the requester (3DP session) the new
   install id, ABI 7, live protocol 3 (old sessions get "restart the session"). Never touch its running sessions.
2. Wave 3, motion host side (L5a, laz-1105, ABI 7 to 8): brief docs/briefs/p11-motion-a.md (replace BASE with main's
   short hash). Make worktree .claude/worktrees/p11-motion (branch p11-motion), map it in docs/storage/in-use.tsv,
   git mv 1105 to 1-in-progress with an Evidence line, launch one sonnet agent on the brief.
3. Then wave 4 L5b (motion Python and CLI), D3 (ABI 8 on the PC, same as D2 + motion tests; D2 brief
   docs/briefs/p11-d2.md is the pattern), wave 5 L7b, R (opus as-built review), F, D4, E2E: plan section 5 table and
   section 7. Deferred: 1108, 1111, 1112, 1115 (one core wave); 1113, 1114 (phase 12).
4. Notes for lane F (fixes): test_p11_app_live writes to runs/p11-app by default (use a tmp dir); L2a gate.py does not
   assert AZH_E_ORDER; the AZH_TEST_RESET_MESSAGE test-only env var; the 10-reset RSS gate has no test (D2 used
   runs/p11/d2/up/rss.py); a Windows test leaked two fake holders in D2 (/tmp/libazahar-py-p11-d2-report.md).
5. The requester (in SlowStop since 08:49) may send failing verbs' JSON errors: answer those first.
6. Mac gates are load-blocked (load ~60-95): rerun main's live slow files when load < 30.
7. M4: phase 10 end-to-end proof (plan-10 section 6) on Mac and PC (runs/p10/e2e-<mac|pc>.txt), then phase 10
   close (laz-1006, laz-1000 to done); v1.5.0 only on Guy's word.
8. Quiet Mac rerun (phase 9, under the Mac lock): runs/p9/909b/ab-stateboot.sh pattern and runs/p9/911/quiet.sh
   (waits for load < 10). Then 909, 911, 900 to done.
9. The release page's notes edit (`gh release edit v1.4.0 --notes-file docs/release-notes/v1.4.0.md`): ask Guy.
10. The PC STAMP full redeploy for v1.4.0, when quiet; tell the dependent projects the new deploy ids first.
11. ClearCache ASK (Guy's yes): 11 phase-9 lane worktrees (0.8 GB), spent run folders runs/p9/* (1.5 GB),
   /tmp/p9-apply.rcXt (0.41 GB).

## Waiting on Guy (only what blocks a step above)
- 6 orphan fake-holder python processes from L2 part 1 may still be on the PC (2 entries in D:\lazpy\p8\p10-pc\tmp);
  the permission check refused the builder's kill; Guy ends them or says to (laz-1003 notes). Lanes since killed only their own.
- The release page notes edit (step 9) and the ClearCache trash (step 11).
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word; after a red CI run he is asked again before the next push.
  Local commits after 6e9aaec are unpushed.
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 11: plan docs/plans/phase-11.md (section 5 lanes, load policy, deploy steps; section 7 staging); item notes
  docs/status/lazpy/1-in-progress/1100-*.md (Evidence + lessons). Mac lock: `sh tools/maclock.sh wait <lane> [MAX_S]`.
- Lane worktree setup: links vendor and dl from main (without dl/ every boot fails "cannot load MoltenVK"): runners.md.
- Phase 10: docs/plans/phase-10.md rev 1.2; as-built docs/reviews/phase-10-as-built.md.
- Release: runs/release/v1.4.0; pre-push recipe runs/p9/911/pre2.sh (needles on stdin).
- Lane reports: /tmp/libazahar-py-<lane>-report.md. Briefs from docs/briefs/TEMPLATE.md. Worktrees .claude/worktrees/.
- PC commands: `docs/map/runners.md`. Storage: docs/storage/ (30 GB cap), storage_check in the pre-commit hook.
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
