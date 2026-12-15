<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 19:50 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| Phase 13 spike S1 breakpoints/step/registers on dev tree runs/p9/devcore-mac, brief docs/briefs/p13-s1.md (laz-1300) | Mac | aa94682aa987de42f | hands back; report /tmp/libazahar-py-p13-s1-report.md; then S2 |
| Phase 13 L0 test app hooks, brief docs/briefs/p13-L0.md (laz-1300) | Mac worktree .claude/worktrees/p13-app | a7c0bd039982f9304 | hands back; report /tmp/libazahar-py-p13-app-report.md |
| Phase 12 L4 live --stereo/--mic, protocol 5, brief docs/briefs/p12-L4.md (laz-1113) | Mac worktree .claude/worktrees/p12-live | aaa86e45a1810e78d | hands back; report /tmp/libazahar-py-p12-live-report.md |
| Phase 12 E end-to-end checks 9/10 and p12-golden.json, brief docs/briefs/p12-E.md (laz-1114) | Mac worktree .claude/worktrees/p12-e2e | a6df12e87f8f0c1be | hands back; report /tmp/libazahar-py-p12-e2e-report.md |
| Phase 12 L3a/L3b emulator tests on the PC (2 runs) and the Mac fast suite after both merges (laz-1113, laz-1114) | PC D:\lazpy\p8\p12-d2, Mac | main (b2gpmi1si) | logs runs/p12/d2/l3.log, runs/p12/fast-l3.log |
- laz-1100: DONE 23:16 (phase 11 closed).
- laz-1300: Guy 22:49 via 3DP goodnight round: start phase 13 once phase 12 closes, "Yes, all four (Recommended)". Night mode on from 22:49.
- SLOWSTOP AT 05:00 2026-12-16 (Guy 23:04 via 3DP: "tell all other agents to slowstop at 5am cuz i gotta leave at 8am"): start nothing new from 05:00, let running work finish, /learn, /handoff, /progress, commit, never push; wrapped well before 08:00.
- laz-1110: DONE 20:42 (PC check green but one load-sensitive phase 10 test, rerun in final D4).
- laz-1000 and laz-1006: DONE (phase 10 closed); v1.5.0 only on Guy's word.
- laz-900 and 909: DONE 19:27 (phase 9 closed). laz-500: paused.

## Next steps, in order
1. PC restaged 19:23 (7028228308, ABI 8, protocol 4; 3DP told). The pc runner sub-folder for a restage must be
   p10-pc-stage (install.sh hard-codes it).
2. Phase 11 (laz-1100): Windows teardown merged 6b9ea35 and gated. Left: the raw-state leak lane; merge it, gate; if
   it touches C, rebuild the PC DLL (else use D:\lazpy\live\host\05b43d3157\, sha 2a5b5bda5e83...). Set install.sh's
   --host-dll/--host-sha, restage the PC (sub-folder p10-pc-stage), tell 3DP; E2E on the PC
   (`tests/p11_e2e.py --out runs/p11-e2e/pc`); Mac full suite with LAZ_CORE=<abs>/build-core/azahar_lazpy_libretro.dylib
   and LAZ_CORE_OLD=runs/p9/core-lazpy2/azahar_lazpy_libretro.dylib at load < 10; close laz-1100.
3. Phase 12 (laz-1200, plan docs/plans/phase-12.md Rev 1, section 6/8 staging): L0 merged 9e417be; spikes both SHIP;
   L1 (right eye host) and L2 (mic host) running. Next: merge L1 and L2 (join the ABI 9 line and D5's one-line
   conflicts), test_abi9.c done 00:00; D2 done 23:58 (Windows mic gate fixed; PC scratch D:\lazpy\p8\p12-d2 and p12-d2-c4 to clear at phase end), then wave 3 L3a/L3b, D2b, wave 4
   L4/E, R (opus), F, D3. HOME (1108) parked to phase 13. Then phase 13 core wave (1108 HOME patch, 1111, 1112, 1115,
   mic read size, touch fix under stereo). Guy asked 21:0x for a full-finish estimate: ~24 work hours.
4. The 3DP session was told of the PC install at 19:23 (7028228308, ABI 8, protocol 4): answer its failing verbs first.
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
