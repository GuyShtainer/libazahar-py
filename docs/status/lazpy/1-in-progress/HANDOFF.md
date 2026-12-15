<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 19:14 (main loop)
MERGE IN PROGRESS p11-fix, p11-fix2 (laz-1100)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| PC check of L7b + --narrow fix, brief docs/briefs/p11-d4.md (laz-1110) | PC D:\lazpy\p8\p11-d4 | a2599d8eb330b0251 | hands back; report /tmp/libazahar-py-p11-d4-report.md |
| Lane F part a: Python/docs fixes from R, brief docs/briefs/p11-fix-a.md (laz-1100) | .claude/worktrees/p11-fix | a4fe280799c2b156a | hands back; report /tmp/libazahar-py-p11-fix-a-report.md |
| Lane F part b: reset live test, hook rename, ABI Y rows, ssh poll, brief docs/briefs/p11-fix-b.md (laz-1100) | .claude/worktrees/p11-fix2 | a18a7e7eb665ff7df | hands back; report /tmp/libazahar-py-p11-fix-b-report.md |
- laz-1100 (main): phase 11 parity, plan Rev 1 (docs/plans/phase-11.md). Waves 1-2 merged, wave 3: L7a and motion (L5a+L5b, c224336) merged; D2 done, D3 running.
- laz-1110 (main): live parity; L4, L7a merged; L7b green, merge after D3 (live protocol 3 -> 4).
- laz-1000 and laz-1006: DONE (phase 10 closed); v1.5.0 only on Guy's word.
- laz-900 and 909: DONE 19:27 (phase 9 closed). laz-500: paused.

## Next steps, in order
1. PC restaged 19:23 (7028228308, ABI 8, protocol 4; 3DP told). The pc runner sub-folder for a restage must be
   p10-pc-stage (install.sh hard-codes it).
2. R done (SHIP WITH CHANGES, docs/reviews/phase-11-as-built.md). When the F lanes hand back: merge part a, then part b
   (MERGE IN PROGRESS first, LAZ_P11_RUN_DIR scratch), one main gate; add part b's USING line; then the plan's final
   D4: build the DLL from main on the PC (C changed in part b), layout check, full suite on Mac and PC, restage the PC
   live install (sub-folder p10-pc-stage), tell 3DP; then E2E (plan section 6); close laz-1110 and laz-1100.
3. Lane F notes: all now briefed to the F lanes (review F1-F15).
4. The 3DP session was told of the new PC install at 18:24 (77c560abb8, ABI 7, protocol 3): answer its failing verbs first.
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
