<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-16 00:26 (main loop, night mode, SlowStop at 05:00)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| Phase 13 spike S2 watchpoints on dev tree runs/p9/devcore-mac, brief docs/briefs/p13-s2.md (laz-1300) | Mac | a6c7761f54d29b4ad | hands back; report /tmp/libazahar-py-p13-s2-report.md; then S3 |
| Phase 12 R as-built review (opus, read-only), brief docs/briefs/p12-R.md (laz-1200) | Mac | adda5dc45303b7efd | hands back; report /tmp/libazahar-py-p12-R-report.md |
| Phase 13 L0 hook-line fix + test_p13_app_live.py, branch p13-app (laz-1300) | Mac worktree .claude/worktrees/p13-app | a7c0bd039982f9304 | hands back |
- laz-1100: DONE 23:16 (phase 11 closed).
- laz-1300: Guy 22:49 via 3DP goodnight round: start phase 13 once phase 12 closes, "Yes, all four (Recommended)". Night mode on from 22:49.
- SLOWSTOP AT 05:00 2026-12-16 (Guy 23:04 via 3DP: "tell all other agents to slowstop at 5am cuz i gotta leave at 8am"): start nothing new from 05:00, let running work finish, /learn, /handoff, /progress, commit, never push; wrapped well before 08:00.
- laz-1110: DONE 20:42 (PC check green but one load-sensitive phase 10 test, rerun in final D4).
- laz-1000 and laz-1006: DONE (phase 10 closed); v1.5.0 only on Guy's word.
- laz-900 and 909: DONE 19:27 (phase 9 closed). laz-500: paused.

## Next steps, in order
1. L0 (p13-app): golden re-recorded on the branch (8b34196, PC lazpy.3, only f=1 s= differs; p12-golden.json must
   get the same content at merge). Hook lines FAILED on the PC (runs/p13/l0pc/run4.log): any home= run logs 0 lines,
   watch=1 logs no watch lines, hooks= empty; sent back to lane a7c0bd039982f9304. Then merge p13-app, D1 (`make
   testapp` on main), PC hook rerun (sh runs/p8/bin/pc runs/p13/l0pc p13-l0pc run.sh).
2. Phase 12 wave 4: E merged d45e692, L4 merged 70d12ff (main fast `940 passed`). PC run green (E2E 10/10,
   25 passed). D2b green (set_mic x100 0 MB, stereo cost ~1.0x on the PC).
   R running. Then F, D3 (full PC
   suite, restage the PC live install, tell 3DP first); close 1113, 1114, 1200. PC scratch D:\lazpy\p8\p12-d2,
   p12-d2-c4, p12-pc2, p13-l0pc to clear at phase end.
3. Phase 13 (plan docs/plans/phase-13.md Rev 1): S1 SHIP (a) (docs/reviews/p13-s1-report.md); S2 running; then S3
   (brief docs/briefs/p13-s3.md, needs L0 merged); then edit exit lines 5-5c from S1, C1 (needs p12-golden.json),
   C2a, C2b, B, H, P/LV, E, R, F, D1-D3. Dev tree runs/p9/devcore-mac: a "incremental" build is a ~17 min full rebuild.
4. The release page's notes edit, PC STAMP redeploy, ClearCache of phase 9 leftovers: Guy's word (below).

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
