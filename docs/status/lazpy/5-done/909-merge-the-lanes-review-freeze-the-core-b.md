---
id: laz-909
title: lazpy
order: 909
kind: step
parent: laz-900
page: Phase 9: merge the lanes, review, freeze the core, build the release cores
hours: -
---
# Phase 9: merge the lanes, review, freeze the core, build the release cores

## What it is
909: lanes merged in order, an opus as-built review (patches first), ip-legal reads the new patch headers, then `core/` is frozen. 909b: the Mac release core, the push check, push P1, one `core-win64.yml` release dispatch, then Mac G and PC G.

## Exit gate
909: the review's findings closed; the freeze commit named. 909b: both G pass with no laz-829 xfail; the attested artifact's exports include every new name. Plan: `docs/plans/phase-9.md:177` (909) and `docs/plans/phase-9.md:178` (909b).

## Evidence
- 2026-12-03 03:30 lane fix9 (agent a1d18bab99e9ac575, merged 81854d9): the as-built review's shoulds and nits fixed (S1-S6, N1-N12, R1). Gate: fast suite 449 passed, 11 skipped; make test-host 308016 checks, 0 failed; docs_check PASS; live files 12 passed. Report: /tmp/libazahar-py-fix9-report.md.
- 2026-12-03 03:10 As-built review (agent ae6125fc978129d81, opus): SHIP WITH CHANGES, 0 blockers, 6 should, 12 nits; docs/reviews/p9-as-built.md. Legal read (agent aab6512eb4da08267): clear with one change (R1, credit VMA's MIT SRW-lock class in 0013); docs/reviews/p9-legal-patches.md. All fixed in fix9.
- 2026-12-03 03:33 Merged main 81854d9: fast tests "449 passed, 11 skipped, 110 deselected" (after make), release_check self-test 66 of 66, docs_check PASS. core/ FROZEN at 81854d9 (sha256 of the 16 patches + PIN + PIN-nokeys, first 16 hex: b708253c98fce145); any later change under core/ rebuilds both release cores and reruns 909b's gates.
- 2026-12-03 03:46 909b Mac release core: tools/build-core.sh --build in the main tree from frozen core/ (81854d9), 16 patches 0 rejects, ENABLE_LTO ON, 249 objects built, 03:33-03:46 under the Mac lock; version -lazpy.3, 6 _lazpy_ exports; build-core/azahar_lazpy_libretro.dylib sha256 a9eed52e899c3f07406bcc26966eb29175d3631279179b8bd6678b52c4c16f8e. Mac G on it runs (runs/p9/909b/macG.log).
- 2026-12-03 04:01 909b Mac G on the release core (LAZ_CORE=build-core, LAZ_CORE_OLD=runs/p9/core-lazpy2), 03:47-04:01 under the Mac lock at load 58 -> 37: "test-host: 308016 checks, 0 failed"; "1 failed, 545 passed, 24 skipped, 144 warnings in 844.92s" (runs/p9/909b/macG.log). The one failure: test_state_boot 4.89 s vs 2.5 s (load); A/B at 04:03, load 35-40: release core 4.22 / 3.89 s, lazpy.2 core 4.59 / 3.82 s, alike, so load; the 2.5 s bound stays and gets one quiet rerun (runs/p9/909b/ab-stateboot.txt). (A first run at 03:46 had no LAZ_CORE set and errored on the missing fetched core; setup, not code.)
- 2026-12-03 04:09 PC check on the dev DLL (build-dev-r3, lane D:\lazpy\p9\904): fix9's live tests "12 passed, 1 skipped in 189.60s" (state crossing 1, exact inputs incl. flag-off equality with lazpy.2 7, fault 4; agent a0f11e6cb3a87052b, /tmp/libazahar-py-pcfix-report.md); the skipped old-state fixture shipped from runs/release-fixtures/v1.0.0 and run by the main loop: "1 passed in 1.47s". test-host on the PC "308015 checks, 0 failed" (the Mac 308016; the one fewer is likely the file-symlink case tests/host/test_sdcopy.c:119 skips without Developer Mode, by design). The attested CI DLL repeats this in 909b.
- 2026-12-03 04:21 push check fixed before P1 (9d2a1b2): it had never run over the whole unpushed range, and there its built-in patterns failed on its own made-up test paths and regex line; they now skip `tools/pushcheck.py` and its test (private words still apply), 16 passed, plant RED. Option 1 of the history question prepared, not applied: `runs/p9/p1-rewrite.sh` (scratch clone, git filter-repo on origin/main..main only, then one commit mapping the 95 cited hashes in 19 docs). Dry run: push check parts 1, 3, 4 PASS on 101 commits, status_check OK, the tree differs only in the mapped hashes.
- 2026-12-03 04:24 push check parts 2 and 6 run ahead of P1 on main 4b3edd4. Part 2 (check 13, key-bytes history scan, alone on the Mac): 2545 blobs, 0 hits; the rewritten dry run 2563 blobs, 0 hits. Part 6 on the PC: `make check` 25 files analyzed, 0 FAIL (llvm-mingw's clang; MSYS2 has none); make, test-version, test-host 308015 checks 0 failed; fast suite 456 passed, 7 skipped. Rerun both on the commit that is pushed.
- 2026-12-03 07:11 the quiet state-boot rerun did not run: the Mac's 1-minute load stayed over 10 from 04:12 to 07:11 (last 47; other sessions). The waiter restarts for 3 more hours.
- 2026-12-03 07:58 Guy's history answer (good morning, relayed): "Rewrite all of main"; asked again directly with the consequences (305 commits, the v1.1.0-v1.3.0 tags move, the v1.3.0 host zip names a commit that leaves main, re-clone needed, old ids reachable until GitHub Support purges them): "Yes, force-push all (Recommended)". So: main and the three tags rewritten and force-pushed, then p9 as planned.
- 2026-12-03 08:03 history rewritten and P1 pushed: `runs/p9/p1-full-rewrite.sh` (git filter-repo on main and tags v1.0.0-v1.3.0, 306 commits, then 9afcc38 mapping the cited ids in 57 docs); no commit or tag holds the word; backups local under refs/backup/. Push check on v1.0.0..9afcc38 (`runs/p9/push-1.txt`): parts 1, 4, 5 PASS; part 3 0 private words, 12 built-in hits all in already-public history and harmless (third-party build paths, placeholders, a mailing list); part 2 key-bytes 2627 blobs 0 hits; part 6 on the PC make check 25 analyzed 0 FAIL, test-host 308015 0 failed, fast 456 passed. Forced: main 7c03fb0->9afcc38, v1.1.0 14ee1f9, v1.2.0 f1cf2a7, v1.3.0 2490904 (the four releases still listed); p9 created at 9afcc38. core-win64.yml dispatched on p9: run 47047057862.
- 2026-12-03 08:31 core-win64 run 47047057862 on p9 green (build, load-test, leak-check, attest). test-windows on p9 (47047014441) and main red on one thing only: fast-tier skips_check refused `test_probe_ring.py::test_built_app_names_the_fault_function`, whose skip message lacked the `needs_core:` prefix (no devkitARM on the runner). Fixed the message; checked: skipped -> skips_check 0 problems, built -> 1 passed. The moved tags' test-windows runs passed. The fix needs Guy's word to push (red-run rule).
- 2026-12-03 08:48 PC G on the attested core-win64 DLL (run 47047057862, attestation verified, sha256 cf1319aacb68e024...), tree = main f702d3e plus the xfail drop and two w7 skip rules, 08:38-08:47 under the PC lock: make check 25 analyzed 0 FAIL; "test-host: 308015 checks, 0 failed"; "561 passed, 13 skipped, 1 warning in 533.94s"; skips_check w7 "574 tests, 13 skipped, 0 problems"; docs_check rc 0 (runs/p9/909b/pcG.out, pcG-full.xml). A first try at 08:37 errored at setup (105 errors): my tree wipe had deleted the PC's built test apps; setup, not code; the rerun ships the Mac-built apps. Named tests all passed: handles_flat (Windows, no xfail), S4 states crossing lazpy.2 and lazpy.3, the four fault tests, both release fixtures. The export tuple with the new names is checked by core-win64's attest job (green). The fix and the records pushed to main and p9 at f702d3e on Guy's word (push check runs/p9/push-2.txt parts 1, 3, 4, 5 PASS, check 13 2638 blobs 0 hits); test-windows on both and test-windows-live green. Left for 909b: Mac G's one state-boot time failure gets its quiet rerun.
- 2026-12-15 18:39 quiet state-boot rerun on the v1.4.0 release core (unpacked from runs/release/v1.4.0; dl/lazpy-core is gone): 18:27 load 37 FAILED, 18:28 load 43 FAILED (27 s runs), after 18:35 load 34 PASSED (9.9 s). The Mac was not quiet (the load rose from 9 as other jobs started), so the check is still open; same load pattern as 04:01. Rerun under load < 10.
- 2026-12-15 19:26 quiet state-boot rerun, v1.4.0 release core (scratch unpack of runs/release/v1.4.0, LAZ_CORE set, LAZ_REQUIRE_EMULATOR=1), under the Mac lock, twice: 19:26:06 load 9.68 "1 passed, 2 deselected in 12.96s"; 19:26:19 load 9.89 "1 passed, 2 deselected in 12.07s". The release core boots from a state when the Mac is near quiet: the earlier failures were load (37-43). DONE.

## Pointers
- Plan section: `docs/plans/phase-9.md:177`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: merge, review, freeze, release cores (909, 909b).

- Lessons 2026-12-03 (main loop, measured): after merging a lane that adds a layout row, the main checkout's fast
  test_layout_is_abi_6 fails (164 vs 165) until `make` rebuilds the host library there. Under load 45-95 from other
  sessions the 2.5 s state-boot bound fails on the v1.3.0 core too (4.5-5.3 s), so it is load, not code. The legal
  read found 0013's lock class is VMA's own (MIT, AMD): copied code gets its origin credited in the patch header and
  tools/mknotices.py's SRC_NOTICES. release_check.py:203 needs the release tag to descend from the CI build commit,
  so a squashed p9 branch would not avoid the history choice. The main tree's old lazpy.2 dylib is kept at
  runs/p9/core-lazpy2/ before the release build overwrites build-core/ (LAZ_CORE_OLD for refusal tests).
- 2026-12-15 (quiet rerun, measured): dl/lazpy-core/ no longer exists in main, so the default-core state-boot run fails
  at conftest ("is missing"); the release core comes from unzipping runs/release/v1.4.0/*-macos-arm64.zip into a scratch
  folder (LAZ_CORE). The Mac's load rose from 9 to 43 within two minutes once other jobs started: a "load < 10" wait
  must hold through the run, or the result is load-bound again.
