<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 18:26 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| Motion, host side (L5a, laz-1105, ABI 7 to 8) | .claude/worktrees/p11-motion | a006f1f9c2bd2b680 | its gate ran; report /tmp/libazahar-py-p11-motion-a-report.md |
| Phase 10 end-to-end proof M4 on Mac and PC (laz-1000) | main (runs/p10/m4) | afdbda7d48923b707 | both machines ran; report /tmp/libazahar-py-p10-m4-report.md |
| Quiet phase 9 Mac rerun, fixed recipe (laz-909/911: state boot x2 on the v1.4.0 release core, then the fresh-clone suite from a bundle of tag v1.4.0) | main | main | its script prints quiet.txt; results runs/p9/911/quiet.txt, clone/mac.out |
- laz-1100 (main): phase 11 parity, plan Rev 1 (docs/plans/phase-11.md). Waves 1-2 merged, wave 3: L7a merged, L5a running. D2 done.
- laz-1110 (main): live parity; L4 and L7a merged (live protocol 3); L7b still to come.
- laz-1000 (main): phase 10 live sessions; Mac live gate passed 18:26 (laz-1006 Evidence); left: M4 (running, step 5).
- laz-900 / 909 / 911 (main): phase 9's quiet Mac rerun is running (step 6 then only records). laz-500: paused.

## Next steps, in order
1. When L5a hands back: read its report's verdict, merge p11-motion into main (MERGE IN PROGRESS line first), main
   fast tier, records (1105 Evidence; it stays in progress until L5b), storage rows, hours.
2. Wave 4 L5b (motion Python and CLI): brief docs/briefs/p11-motion-b.md is ready (replace BASE with main after the
   L5a merge; worktree p11-motion-b, map it, Evidence line on 1105, one sonnet). Then D3
   (ABI 8 on the PC, same as D2 + motion tests; D2 brief docs/briefs/p11-d2.md is the pattern; restage the PC live
   install as in D2: runs/p10/l2/stageup/install.sh --host-dll/--host-sha, move the old stage/ out first, stage_live.py
   refuses a non-empty --out), wave 5 L7b, R (opus as-built review), F, D4, E2E: plan section 5 and section 7.
   Deferred: 1108, 1111, 1112, 1115 (one core wave); 1113, 1114 (phase 12).
3. Notes for lane F (fixes): test_p11_app_live writes to runs/p11-app by default (use a tmp dir); L2a gate.py does not
   assert AZH_E_ORDER; the AZH_TEST_RESET_MESSAGE test-only env var; the 10-reset RSS gate has no test (D2 used
   runs/p11/d2/up/rss.py); a Windows test leaked two fake holders in D2 (/tmp/libazahar-py-p11-d2-report.md).
4. The 3DP session was told of the new PC install at 18:24 (77c560abb8, ABI 7, protocol 3): answer its failing verbs first.
5. M4 (running): when it hands back, SUMMARY lines as Evidence on 1000; all PASS -> phase 10 close (laz-1006,
   laz-1000 to done); v1.5.0 only on Guy's word.
6. Quiet Mac rerun (running, scratch copy of runs/p9/911/quiet.sh with queueing locks): read quiet.txt and clone/mac.out,
   Evidence on 909 and 911; if both pass, 909, 911, 900 to done (911's release step 912 still waits on Guy).
7. The release page's notes edit (`gh release edit v1.4.0 --notes-file docs/release-notes/v1.4.0.md`): ask Guy.
8. The PC STAMP full redeploy for v1.4.0, when quiet; tell the dependent projects the new deploy ids first.
9. ClearCache ASK (Guy's yes): 11 phase-9 lane worktrees (0.8 GB), spent run folders runs/p9/* (1.5 GB),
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
