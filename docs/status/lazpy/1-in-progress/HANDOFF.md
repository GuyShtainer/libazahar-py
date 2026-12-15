<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-15 19:02 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| PC 35-min survive rerun after m2 (laz-1000/1006 last gate) | main (runs/p10/m4/ssh35) | main | prints ssh-check: ok/FAIL (~40 min); log runs/p10/m4/ssh35/ssh-check.log |
| Deploy D3: ABI 8 (motion) DLL on the PC + PC tests of wave 3 (laz-1100, laz-1105) | PC D:\lazpy\p8\p11-d3 | a6a619085f56b2074 | hands back; report /tmp/libazahar-py-p11-d3-report.md |
| Live motion step, start flags, recipe keys (L7b, laz-1110) | .claude/worktrees/p11-live2b | a8991d5bc2a534e95 | its gate ran; report /tmp/libazahar-py-p11-live2b-report.md |
- laz-1100 (main): phase 11 parity, plan Rev 1 (docs/plans/phase-11.md). Waves 1-2 merged, wave 3: L7a and motion (L5a+L5b, c224336) merged; D2 done, D3 running.
- laz-1110 (main): live parity; L4 and L7a merged (live protocol 3); L7b running.
- laz-1000 (main): phase 10 live sessions; Mac live gate passed 18:26, M4 PASS on Mac and PC; left: the 35-min rerun.
- laz-900 / 909 (main): 911 done (Mac clone passed); 909 left only the quiet state boot (step 6). laz-500: paused.

## Next steps, in order
1. When D3 hands back: restage the PC live install as in D2 (runs/p10/l2/stageup/install.sh --host-dll
   D:\lazpy\live\host\c2243364d8\libazhost.dll + the sha D3 prints; move the old stage/ out first, stage_live.py
   refuses a non-empty --out), tell the 3DP session (ABI 8, run --motion), 1105 to done, D3 report row in storage.
2. When L7b hands back (after D3 is done): merge p11-live2b (MERGE IN PROGRESS first), main gate with
   LAZ_P11_RUN_DIR set to scratch, records, remove the worktree. Then R (opus as-built review), F, D4, E2E: plan section 5 and section 7.
   Deferred: 1108, 1111, 1112, 1115 (one core wave); 1113, 1114 (phase 12).
3. Notes for lane F (fixes): test_p11_app_live and test_p11_motion_live write to runs/p11-app, runs/p11-motion by default (use a tmp dir; the storage check refuses commits until cleared); L2a gate.py does not
   assert AZH_E_ORDER; the AZH_TEST_RESET_MESSAGE test-only env var; the 10-reset RSS gate has no test (D2 used
   runs/p11/d2/up/rss.py); a Windows test leaked two fake holders in D2 (/tmp/libazahar-py-p11-d2-report.md).
4. The 3DP session was told of the new PC install at 18:24 (77c560abb8, ABI 7, protocol 3): answer its failing verbs first.
5. When the 35-min rerun prints ok: phase 10 close (Evidence, laz-1006 and laz-1000 to done); v1.5.0 only on
   Guy's word. Ended m4/p10chk session folders stay in the live roots (live clean would touch other sessions).
6. Quiet state boot (909's last check) when load < 10: LAZ_CORE=<v1.4.0 macOS zip unpacked> pytest test_state.py
   -k test_state_boot, twice, under the Mac lock (2.5 s bound; fails at load 37+). Pass -> 909 and 900 to done.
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
