---
id: laz-1400
title: lazpy
order: 1400
kind: phase
page: Release v1.5.0: phases 10 to 13 (live sessions, feature parity, HOME, right eye, microphone, registers, step, breakpoints, watchpoints) published on GitHub
hours: phase-14
---
# Phase 14: release v1.5.0

## What it is
Publish phases 10 to 13 as v1.5.0 by the v1.4.0 route (items 911 and 912): version and release docs, the lazpy.4
cores (attested Windows DLL from CI, Mac dylib), host zips from host-bin, staging with mkrelease.sh, the v1.5.0 state
fixture, fresh-clone checks on Mac and PC, the pre-push release check, the legal audit, then tag, push and publish,
post-publish checks, and the users told.

## Exit gate
The release is published with every asset; a fresh download passes clone_check on the Mac; release_check --pre-push
PASS; the release-legal-audit says shippable. Plan: docs/plans/phase-14.md.

## Evidence
- 2026-12-18 10:35 started on Guy's word ("i recall saying yes" to publishing, after "You can push to github"). Main pushed
  66fa1f3, Windows CI green on bdaed16. Version v1.5.0 (v1.4.0 is the latest published; a v1.5.0 notes draft exists).
- 2026-12-18 plan written (opus a8b478ed700cbde40): docs/plans/phase-14.md, 14 steps; report docs/reviews/p14-plan-report.md.
  New attested core-win64 run needed (none for lazpy.4); fresh Mac core build so build.inputs names a public commit.
- 2026-12-18 10:55 review (opus a4a1e707a3f42a8fc, docs/reviews/p14-review.md): go after fixes. Blockers: B1 GitHub's
  Windows runners lost unzip (test-windows-live dies at fetch.sh:222 since 12-17, hidden by continue-on-error; host-bin
  uses unzip -l too), B2 build-core.sh reads only its first argument (use --detach alone), B3 w7.txt lacks the Windows
  skips fast.txt got. Should-fix S1-S9 (route a in test_live_windows, winlive list from dispatch 47067692972, the
  source app to the PC, one app for both v1.5.0 fixtures, --no-build clone options, a Mac runner simulation, legal
  source read early, Guy's word asked once, a busy-Mac fallback). Cost 8-10 h.
- 2026-12-18 10:55 Guy (asked once, S8): PC shared install switch to v1.5.0 "Yes, switch and tell them (Recommended)";
  CI-only fix pushes after publishing "Yes, CI-only fixes (Recommended)" (anything touching released code or files asks).
- 2026-12-18 10:59 revision 1 (opus a8b478ed700cbde40): every review finding taken, none rejected; cost 8-10 h; briefs
  docs/briefs/p14-rel15.md and p14-docs15.md. The revision is the green light. Steps are tracked as Evidence lines
  here (one item, as phase 13 did), not as items 1401-1415. Apps checked: REL_APP ba106998, SRC_APP f076f4a2.
- 2026-12-18 11:01 step 1 preflight PASS: PC lock free, 9.48 GB free, stock core and lazpy.2 core present, STAMP.json
  there, PC fixtures D:/lazpy/p8/fixtures, Mac copy runs/p9/911/fixture-win; Mac lock free, openssl@3 pinned. Lanes
  rel15 (aec959503e15bca4a) and docs15 (a8a9235df1fc207c1) from 727f833. Step 4c started early (pid 93301, Mac lock
  p14-core) at 12edda3, which P1 publishes: same core inputs as at P1 (lanes touch no core/ file); old dylib 7edec3b9
  kept at runs/p14/pre-4c-core.dylib.
- 2026-12-18 11:01 step 4c done: build.exit 0, dylib sha cacc3b48..., version lazpy.4 (0005 patch), head=12edda3
  (published by P1). Incremental: the build tree's objects were current, so it linked in minutes; input lines are
  compared with CI's build.inputs at 4a.
- 2026-12-18 11:15 steps 2-3 merged: docs15 (68e1451; version 1.5.0, notes for phases 10-13, README, STATUS, USING,
  HOST-API, CI.md; reports docs/reviews/p14-docs15-report.md) and rel15 (976b2ff; unzip, live job route b + winlive
  skip list, w7 skips, need_source_app, RELEASE_REV 4, clone_check --app-dir, mkfixture --app; report p14-rel15).
  Notes line 'v1.4.0 Python refuses lazpy.4' had no code behind it: reworded to 'tested with the 1.5.0 Python and host
  only'. On main ecbd7b4: fast 1078 passed, 18 skipped; release_check self-test 66/66; skips_check 22/22; docs_check 0.
- 2026-12-18 11:17 P1: push check found a private session prefix on plan lines 187-188 in 2 of 20
  unpushed commits: rewrite 2 of the unpushed commits only (filter-repo, 2 literal replacements), old main kept as
  main-before-p14rw, 19 rows appended to docs/commit-map-g13.tsv (12edda3 -> 2fbc5f3). Push check 0 FAIL; pushed
  0ae6332..319a449. Dispatched core-win64 50264573909 and host-bin 50264578186; push CI test-windows 50264563149,
  test-windows-live 50264563066. Mac core re-linked at 319a449 (pid 16902, lock p14-core2) so head= is public. Legal
  source half (3a) dispatched: release-legal-audit a401b1fa52b32519d -> runs/reviews/release-legal-audit-v1.5.0-source.md.
- 2026-12-18 11:21 step 3a SHIPPABLE (release-legal-audit a401b1fa52b32519d, runs/reviews/release-legal-audit-v1.5.0-source.md):
  no blockers, nothing for Guy. Notes taken: NOTICES (4d) adds 0016-0020 sums, the new lazpy_debug.h/.cpp (ours,
  GPLv2+), 0020's 7 dynarmic files (0BSD), and names arm_dynarmic.h and citra_libretro/CMakeLists.txt as modified
  (no in-file notice yet; add at the next core revision, with 0000's environment.cpp '-lazpy.3' note); core/README
  0017 row trimmed; USING 'Gateway cheat file' -> 'a cheat file in Azahar's Gateway format'. Left: testapp/source/2.c
  (empty, tracked; removing it could change SRC_APP's build), the local backup branches main-before-g13 and
  main-before-p14rw are never pushed and get deleted after publishing.
- 2026-12-18 11:31 SlowStop (Guy rebooting). Mac core re-link done: exit 0, head=319a449 (public), sha 55752819.
  host-bin 50264578186 green. Push CI at 319a449: test-windows FAILED 3 (test_clone_check --app-dir dry-run tests need
  LAZ_WIN_PY on win32), 1060 passed; test-windows-live ran its tests for the first time (unzip fix proven): 110 passed,
  18 failed, 7 errors, 29 winlive skip problems, expected before the tag. core-win64 50264573909 still running.
- 2026-12-21 13:57 core-win64 run 50264573909 (319a449) FAILED at its NOTICES step: "mknotices: src/ notice missing from the table: src/citra_libretro/lazpy_debug.cpp" (our own new file's 'Copyright 2026 libazahar-py' header had no table row). Fix: tools/mknotices.py gains a SRC_NOTICES row for it (GPL-2.0-or-later) and reads the patches for the legal notes N1/N2: the sentence now names files no patch gives a notice (0020: CMakeLists.txt, arm_dynarmic.h) and a component's section says which patch changed how many of its files (dynarmic: 0020, 7 files). NOTICES.md regenerated on the Mac core (step 4d): 21 patch sums equal core/patches, diff = 0005 sum, 0016-0020 rows, the sentence, the libazahar-py src group, the dynarmic line. Also: test_clone_check's 2 Windows dry-run tests skip without a PC venv ("no PC venv:"), listed in allowed-skips/fast.txt (test-windows 50264563149 failed 3 there).
- 2026-12-21 14:03 the peer session relayed Guy's ask ("dont silent it, tell it to fix it"): our test runs pop macOS "Python quit unexpectedly" dialogs. 31 Python-*.ips since 12-15, sorted by stack: (A) os.kill SIGSEGV in tests/python/fakeworker.py segv mode, 10; (B) faulthandler re-raise after test_live_errors' SIGSEGV kill of the real worker, 6; (C) SIGSEGV in __cxa_finalize_ranges at exit, parent pid 1 (a worker whose parent died exits through sys.exit, so the core's C++ static destructors run with the emulator up), 9; (D) SIGABRT: Dynarmic MachHandler::MessagePump -> catch_mach_exception_raise_state -> std::mutex::lock throws (mutex already destroyed) -> terminate, 5 (12-15/16, dev core); (E) SIGTRAP in VideoCore::GPU::ReadReg from our patch 0020 PreCodeReadHook's memory.Read32OrNullopt(pc & ~3) under exact watch, 1 (12-16 23:49, dev core). Tested and REJECTED: task_set_exception_ports(EXC_MASK_CRASH, MACH_PORT_NULL) still writes the report (3 test reports 14:00). Fix for A+B (uncommitted at this point): tests use proc_helpers.CRASH_SIGNAL = SIGUSR2 (ends the process by signal, no core, no report: measured 0 new .ips); test_errors keeps the SIGSEGV name check with a faked -11. C, D, E: being worked.
- 2026-12-21 14:08 Crash causes D and E (the peer session relay of Guy: "dont silent it, tell it to fix it"). D (5 SIGABRT, 12-15/16): after `close` the worker left through the normal interpreter exit, whose C++ static destructors run ~System -> ~CheatEngine -> UnscheduleEvent, fault, and dynarmic's fault thread throws on its already-destroyed mutex -> abort; fix: python/libazahar/_worker.py `close` also leaves via `_leave(0)` (flush, os._exit on POSIX; hard_exit on Windows as before). E (1 SIGTRAP, 12-16 23:49:20): GPU::ReadReg UNREACHABLE from patch 0020's PreCodeReadHook reading a LUMA-alias IO pc; it fell inside lane F2's mutation plants (23:18-00:01), plant P1 leaves the guest registers unrestored so the guest jumps to junk (P1 RED was "Fatal Error ... testapp-main") (inference from times); upstream MemoryReadCode reads the same word right after the hook and traps the same, so a shipped core crashes only when guest code itself jumps into IO space: no core change. Check run runs/p14/main/crashfix.sh (live crash tests + fast suite, counts new Python-*.ips).
- 2026-12-21 14:19 Crash fix check runs/p14/main/crashfix.sum: live test_live_errors + test_parent_death + test_client on the Mac core `35 passed, 5 skipped`, fast suite `1079 passed, 18 skipped, 194 deselected`, `new reports: 0` (no new ~/Library/Logs/DiagnosticReports/Python-*.ips across both). Committed with the notices fix.
- 2026-12-21 14:47 LEAK: 319a449..6b1f575 (5 commits) was pushed before the push check's result was read; it said FAIL 3 (private words 5 and 8: two session names in item notes, the handoff and one commit message). Guy: "Rewrite and force-push". filter-repo --refs 319a449..main, 2 text + 1 message replacement, backup branch main-before-p14rw2, 5 rows in docs/commit-map-g13.tsv (6b1f575 -> 53df09d); push check rerun on 319a449..main before the force push (runs/p14/push-4.txt). The old ids stay reachable on GitHub by sha until a Support purge (already waiting on Guy).
- 2026-12-21 14:49 4b: host-bin run 50264578186 (319a449; host C unchanged since) zips in runs/p14/host-win (libazahar-py-host-1.5.0-windows-x64.zip, 5 files, SOURCE.md names 319a449 and lists the MSYS2 packages) and runs/p14/host-mac (macos-arm64, 4 files). Pushed cb086a7: test-windows, test-windows-live and core-win64 50804069219 (4a) running. Mac load 70-140 from another session's VM: step 5 (load under 10) waits.
- 2026-12-21 15:25 CI on cb086a7: test-windows success, test-windows-live success with `RESULT: NOT A PASS` (D4: release assets not published yet), core-win64 50804069219 success. 4a PASS: artifact in runs/p14/attested (dll sha e0b8d4f5f01c..., gate_f2.txt head=cb086a7, droplist/deps 1106/fresh/window/pe/imports PASS, END), `gh attestation verify` rc 0 (workflow .github/workflows/core-win64.yml, refs/heads/main), `-lazpy.4` literal present, 12 lazpy_ exports; build.inputs equal to the Mac build-core/build.inputs on tarball, pin, script and all 21 patch lines (only cmake flags and the toolchain lines differ by platform). Brief docs/briefs/p14-pc15.md (steps 6, 7).
- 2026-12-21 15:48 pc15 part 1 PARTIAL (sonnet a36ae4481340121dc, 15:2x-15:48, docs/reviews/p14-pc15-report.md): ship ok (bundle e50429b, DLL/SRC_APP/REL_APP shas match), clone + venv 3.10.11 + cenv.sh/cenv-llvm.sh in D:\lazpy\p14\pc15; step 2 PASS: `make check` (llvm-mingw) rc 0, gcc `test-version ok`, `test-host: 308317 checks, 0 failed`. Steps 3-4 NOT RUN: PC free RAM 0.27-0.47 GB (needs 2.6), a ~10.6 GB vmmem not ours; fix.sh waited 12.5 min, exit 70. One setup.sh ran before the lock helper was uploaded (file ops + fetch.sh --headers only). Resume: `runs/p8/bin/pc runs/p14/pc15/job` (subfolder p14/pc15/s, script fix.sh) (3a-3d), step 4 script still to write. Waiters: PC RAM (b0zxinasi), Mac load for step 5 (b3qo1e9ht).
- 2026-12-21 15:59 Guy's cards: PC memory "Keep waiting (Recommended)" (waiter b0zxinasi); page "Yes, republish (Recommended)" (republished, version 1797861587-752a); GitHub purge "After the release (Recommended)": main writes the request text with every old commit id (12-18 rewrite + 12-21 rewrite: docs/commit-map-g13.tsv) after v1.5.0, Guy sends it; audit N5 "Drop it (Recommended)" (845 closed).
- 2026-12-21 16:39 Step 5 PASS (runs/p14/main/gates5/sum): core sha 5575281920d66c9e; gate_f2 rc 0, 0 FAIL; fixtures before 2 passed; E2E golden equal (8 entries), `E2E: 31/32 PASS, 1 SKIP, 0 FAIL`; mkfixture v1.5.0 rc 0 (darwin, 2126.2-lazpy.4, app ba106998); fixtures after 3 passed.
- 2026-12-21 16:39 Step 8 staged: `mkrelease.sh --inherit v1.0.0` rc 0 into runs/release/v1.5.0 (log runs/p14/main/mkrelease-1.log): 14 files, both core zips `-lazpy.4-`, SHA256SUMS 56ef9052; pins moved in tools/fetch.sh (REL_TAG v1.5.0, mac core b7035788, win core 505b07d8, host win 4b5eab8c, host mac 0df3bcfb, comments :27 :30 :68 :216). Restage next.
- 2026-12-21 16:42 Restage from 97ac445: rc 0 (runs/p14/main/mkrelease-2.log); SHA256SUMS differ from the first stage only on libazahar-py-core-build-v1.5.0.tar.gz (06d1c201; a re-tar, the audit found its contents equal to main's): the restage is runs/release/v1.5.0. Dispatched: 9a+9c Mac (runs/p14/clone/mac.sh, bundle 97ac445, task b1pdef9fj, Mac lock p14-clone); step 11 assets audit early (release-legal-audit a9414793f7ba0e3c6, brief runs/p14/audit-brief-v1.5.0.md, report runs/reviews/release-legal-audit-v1.5.0.md); pc15 part 2 brief docs/briefs/p14-pc15b.md (part 1 steps 3-4 + 9b) waits for PC RAM; step 10 script runs/p14/pre.sh ready. The first RAM waiter never fired: PowerShell's CRLF broke the number test (fixed with tr -d '\r', task b51zwbmqp).
- 2026-12-21 16:48 Step 11 assets audit SHIPPABLE (release-legal-audit a9414793f7ba0e3c6, 16:4x-16:5x, private report runs/reviews/release-legal-audit-v1.5.0.md): 14 staged files match SHA256SUMS; both lazpy.4 cores' source complete on the page (mac built at 319a449, win at cb086a7, both public); host zips' SOURCE.md 319a449 true; inherited assets carry v1.0.0's digests; 452 commits since v1.4.0 clean. Fixed: S1 notes History now states the 12-21 rewrite of five pushed commits + commit-map pointer; S2 notes Windows/macOS no longer claim STATUS lists release-core runs; note 1 watch costs are ratios; note 2 STATUS As of 2026-12-21. Open at publish: flip 'staged' in README:10, STATUS:3/:10, CI.md:56 (step 13); delete the backup branches; purge request for Guy; carried N4 (host-bin azhost layout after signing).
- 2026-12-21 17:00 9a Mac fresh clone (bundle 97ac445) FAIL: `3 failed, 1251 passed, 36 skipped`, all test_p12_mic_host.py: `build/mic-gate is missing: run make build/mic-gate` (the README build route's `make` does not build it; strict fail under LAZ_REQUIRE_EMULATOR). 9c runner simulation FAIL: `23 failed, 1201 passed, 66 skipped`: D3's source_app wiring is incomplete: tests needing the source-built app (motion rows, kbd text, golden log, p13 hooks, p13 debug ELF, stereo shots, debug_break example) and the mic-gate tests fail on the release v1.0.0 app instead of skipping under LAZ_OPTIONAL_INPUTS=source_app. Fix next: wire need_source_app (tests only), decide mic-gate (README make target or optional input). Logs runs/p14/clone/mac/clone.log, runs/p14/clone/sim.out.
- 2026-12-21 17:02 Fix 72292ed (tests only): need_source_app wired as an autouse fixture in test_debug_break_live, test_p11_golden, test_p11_motion_live, test_p13_app_live; per test in test_p11_bootx (kbd text) and test_stereo_host_live (2); test_p13_debug_live's sym() checks the ELF before reading it; test_p12_mic_host skips under source_app and runs `make build/mic-gate` when the gate is missing (Makefile untouched: the host zips' SOURCE.md promises host/ and the Makefile unchanged since 319a449). 9a+9c rerun on a bundle of 72292ed (task b9epj3a4o; first run's logs kept as runs/p14/clone/mac-1.out, sim-1.out). pc15b brief moved to BASE2 72292ed.
- 2026-12-21 17:25 9a PASS (bundle 72292ed, Mac load ~13): `clone ok: 700 s wall; 188M in dl/`, `1254 passed, 36 skipped`, clone_check rc 0. 9c PASS (same clone, release v1.0.0 app, no ELF, LAZ_OPTIONAL_INPUTS="probe_app old_core source_app"): `1201 passed, 89 skipped`, 0 failed; skips name an optional input (16), a platform (Windows only, Job object, ...) or the environment (no LAZ_STOCK_CORE on a runner, RSS gate deferred at load 13, no release fixture). Step 10 pre-push started (runs/p14/pre.sh -> runs/p14/pre1, task b2hc50egd).
- 2026-12-21 17:31 step 10 rerun (runs/p14/pre2, notes fix + MACOSX_DEPLOYMENT_TARGET=15.0 in the check's local build, precise needles: two bare-word private needles matched common English words): 21 PASS, only FAIL 12 = 44 = the 37 accepted plan-path hits + 7 HANDOFF.md versions naming a peer session's project (local, never pushed). Rewrote the 15 unpushed commits with filter-repo --replace-text (backup main-before-p14rw3, never push): ids d4f29f6>6da6e05, 4da5e2e>97ac445, 1b83bfe>5b34a75, 22c3133>f095878, 120642c>bfa7f9d, 4de073f>72292ed, 1a20d72>cee30b1, bc148b3>9460cf0, 5b584a2>30bc43f; code unchanged (diff only the 2 handoff lines). Restaged from 30bc43f: only build-files + SHA256SUMS differ from the first stage.
- 2026-12-21 22:08 PC lane part 2 (sonnet, report docs/reviews/p14-pc15b-report.md) on 227a50c: step 1 PASS (E2E 31/32 PASS, 1 SKIP, 0 FAIL after adding USERNAME to its env -i; fixtures 3 passed; fixture copied to runs/p14/fixture-win/v1.5.0); step 2 PASS (118 passed, 73 skipped; skips_check 0 problems after 2 probe_app lines added to tests/data/allowed-skips/winlive.txt, committed here); step 3 (9b fresh clone) BLOCKED: its first full-suite run exhausted the PC (fork 'Cannot allocate memory', Python stack overflow) and after it the RTX 3060 is in Error (CM_PROB_FAILED_POST_START), so no Vulkan device. Likely our run took the driver down. Guy 20:5x on a remote restart: "Its on. Dont crash it" (no restart). Found by the lane: tools/clone_check.sh's Windows env -i list lacked USERNAME (_live_win needs it); added, test_clone_check 4 passed.
- 2026-12-21 22:11 PC GPU: Guy said the PC is on and not to crash it, then yes to restarting only the driver: `pnputil /restart-device <RTX 3060 id>` over ssh brought it from Error (CM_PROB_FAILED_POST_START) to OK with no reboot. 9b rerun started on bundle 61c4a35 (clone_check USERNAME fix) with runs/p14/pc15b/job/clone3.sh: start gate 5 GB free, and guard.ps1 ends only our python processes under D:\lazpy\p14\clone if free RAM < 1.2 GB.
- 2026-12-21 23:12 Guy's goodnight answer (relayed by the collecting peer session), to "if the PC's NVIDIA graphics driver stops again tonight during the tests, may it restart just that driver over ssh?": "Yes, restart the driver (Recommended)". Tonight only; no PC reboot; says nothing about publishing.
- 2026-12-21 23:16 CORRECTION of the cause above: our run did not use up the PC. Windows' own events (Resource-Exhaustion-Detector 2004, 20:26:36, 20:43:56, 20:48:56) name explorer.exe at 49.7 to 56.1 GB of virtual memory, vmmem 3.2 GB, one python 1.5 GB. The limit hit was commit (page file), not free RAM (6.7 GB free at the start). explorer.exe restarted 21:47 and is at 0.18 GB; commit 13.7 of 25.9 GB at 23:16. That the driver failed because of it is inference. guard.ps1 watches free RAM only, so it would not catch this case; watch commit headroom next time.
- 2026-12-21 23:29 9b third run on the PC (bundle 61c4a35, 22:15-23:20): clone, build, host tests ("test-host: 308317 checks, 0 failed") and quickstart ok; pytest "6 failed, 1250 passed, 34 skipped" in 52:47, guard.log empty, GPU OK. None is a fault in the released code: (1, 2) test_app_dir_copies: MSYS turns /apps/src into a Windows path; (3) test_k_a_source_changed: the test changed the file between the holder's hard link and its stat (measured: a write there gives guard() == []); (4) the reap test counted a venv launcher that ends by itself when its child dies; (5) test_p13_live_live used `ps` and os.getloadavg, first run with a source-built app on Windows; (6) test_g1_g2_g4 (3 copies): the core died at "Failed to allocate Stream buffer of preferred size 2048 KiB (DeviceLocal | HostVisible)" while a peer's live session ran: the card's BAR1 window is 256 MiB, 227 MiB in use at 23:2x with no copy running. Tests fixed in b0baa2d (Mac: 36 passed, 2 skipped); (6) needs no code change, a rerun with the window free. Next: runs/p14/pc15b/job4 six.sh, then clone4.sh.
- 2026-12-21 23:41 six-test rerun on the PC (23:29-23:40, runs/p14/pc15b/six.out): five of the six now pass ("9 passed", three times "1 passed", idle stopped holder 0.00 s CPU). test_g1_g2_g4 (3 copies) died again at "Failed to allocate Stream buffer" while a peer's live session ran; two peer copies were on the card at 23:41, and runners.md allows two copies in all. Its 2-copy twin test_b7 passed. Fourth full clone started; the 3-copy test is then rerun alone in a quiet window asked of the peer session.
- 2026-12-22 00:44 9b fourth full fresh clone on the PC (bundle b0baa2d, 23:41-00:43, runs/p14/pc15b/clone4.out, r4/): clone,
  build, host tests and quickstart ok; pytest "1256 passed, 34 skipped, 1 warning in 2629.95s", 0 failed, with the card
  free of a peer's copies: test_g1_g2_g4 (3 copies) passed in 10.3 s, test_k_a_source in 16.5 s, test_b7 in 9.3 s. The
  last step ended rc 1: skips_check "1290 tests, 34 skipped, 1 problems (list w7)", because the POSIX-only
  test_leave_skips_the_normal_exit_on_posix (new in this release) was on the fast list but not on w7. Fixed: one line in
  tests/data/allowed-skips/w7.txt; the same junit file rechecked on the Mac gives 0 problems. The PC clone was not run
  again after that one line. 9b closed.
- 2026-12-22 00:46 final pre-push (runs/p14/pre4) on 42ecce4: only FAIL 12 = the 37 accepted hits; check 13 "4520 blobs, 0 hits".
  Restage from 42ecce4: only the core-build tar and SHA256SUMS changed.
- 2026-12-22 00:47 step 12, P2: gated push cb086a7..42ecce4 (32 commits, runs/p14/push-6.txt, no FAIL). test-windows run
  50918038904: "1060 passed, 37 skipped", skips_check 0 problems, "test-host: 308317 checks, 0 failed".
- 2026-12-22 00:56 PUBLISHED v1.5.0 (annotated tag on 42ecce4, no-reply identity), 14 assets, not a draft, not a prerelease;
  downloaded back to runs/p14/dl and identical to runs/release/v1.5.0. https://github.com/GuyShtainer/libazahar-py/releases/tag/v1.5.0
- 2026-12-22 00:57 step 13 started: dispatched on 42ecce4 test-windows-live 50919661535, macos-live 50919665810 and
  50919670084 (host=release and host=build). The push-time test-windows-live run had no live.xml (the release was not
  published yet); its green conclusion proves nothing, read the summary lines. Docs changed to "published" (README,
  STATUS, docs/CI.md, examples/ci/macos.yml at v1.5.0).
- 2026-12-22 01:24 live CI on 42ecce4 read: test-windows-live 50919661535 "110 passed, 79 skipped", RESULT: PASS; macos-live with the built host
  50919670084 "1185 passed, 105 skipped"; macos-live with host=release 50919665810 "1 failed, 1184 passed": test_raw_cycles_do_not_leak grew
  23.5 MB over 100 raw cycles, limit 21.0 MB, on a runner under load 38-63. Cause not known yet; the limit stays, the run is repeated as 50923364774.
  Published docs pushed (push-7, no FAIL): origin/main d9fd2c4.
- 2026-12-22 01:24 PC shared install switched 01:20:09-01:20:33: native.win_lib deploy-win-76f6a295f3, py.root deploy-py-85d3a695f0, lazfp Mac = PC
  e831daa6e99a, stamp_mismatch empty for native and py. The boot smoke failed twice on "Failed to allocate Stream buffer": three copies of a peer
  session were on the card (limit two). It reruns by itself when at most one copy runs. Lesson: count the copies before a smoke, not after.
- 2026-12-22 01:28 PC boot smoke on the switched install, one other copy running: `GATE lane-pc PC PASS: host=pcn:3dcbd788a6 fp=e831daa6 wall=4s` (300 frames, A seen). The switch (step 14) is done; both PC users told.
- 2026-12-22 01:39 first real user of v1.5.0 on the PC's shared install: 3DP reports its 14-state batch passed (PCJOB PASS, 01:35 to 01:39, no rerun; reported by that session, not run here). Its quiet window for the fresh-clone check comes after its last lanes.
- 2026-12-22 01:48 macOS live rerun with the released host, 50923364774 on 42ecce4: 1185 passed, 105 skipped, 0 failed. test_raw_cycles_do_not_leak, which failed once in 50919665810 (23.5 MB over 100 cycles, limit 20 MiB), passed on the same commit and host. So it is not steady; one-time growth after the warm-up is the likely cause (inference, not measured). Limit left alone.
- 2026-12-22 03:12 step 13, fresh clone from GitHub at the tag v1.5.0 on the PC, no-compiler route (02:22-03:03, logs runs/p14/pc15b/clone5/): clone, fetch of
  the published files, quickstart and host-files ok; pytest "3 failed, 1253 passed, 34 skipped, 1 warning in 1937.12s". All 3 are test_p12_mic_host.py:
  "build\mic-gate.exe is missing": this route compiles nothing, but --app-dir puts the source-built app in place, so the tests ask for a compiled helper.
  A gap in the check, not in the release: the same tests passed on this PC on the build route (00:44, 0 failed). Fix on branch end15 (not merged):
  --no-build names `mic_gate` optional, so they skip; proof job runs/p14/pc15b/job6. No full rerun of the route is planned.
- 2026-12-22 03:19 the no-compiler fix proven in that same PC clone (runs/p14/pc15b/mic6.out): as published "3 failed"; changed, `mic_gate` named optional "3 skipped"; changed,
  not named "3 failed". On the Mac the 3 tests first failed for another reason: build/mic-gate (12-15) was older than libazhost.dylib (12-17). Rebuilt: "3 passed";
  the test now fails with "is older than" when that happens (checked with an old file date: "3 failed"). Merged c8ed265. Step 13 is done.
- 2026-12-22 03:30 close started: rebuildable parts of runs/p14 (clones, bundles, downloads whose hashes equal the public release, unpacked zips) marked unused
  and being deleted through ClearCache; logs, purge/ and pre-4c-core.dylib stay. The clones held no commit missing from this repo. The four
  main-before-* branches wait for Guy: deleting them cannot be undone.
- 2026-12-22 03:38 ClearCache deleted the 19 listed paths; runs/p14 is 25 MB (was about 2 GB). Logs, purge/ and pre-4c-core.dylib stay.
- 2026-12-22 04:16 PC scratch cleared: D:\lazpy\p14 (3.6 GB) and D:\lazpy\p15 deleted, small logs copied to runs/p15/pc-logs first; nothing ran from them
  and the shared install is untouched. The Mac scratch was cleared at 03:45. Nothing of the release is left open but the purge request, which Guy sends.
- 2026-12-22 10:45 the GitHub Support purge of the 5 old commits is dropped (Guy: "Na ill drop it"). They stay reachable by exact id; do not ask again.

## Pointers
- Plan section: docs/plans/phase-14.md; the v1.4.0 route: docs/status/lazpy/5-done/911-*.md, 912-*.md
- Review: docs/reviews/p14-review.md

## Lessons and notes
- Guy 2026-12-18, verbatim: "i recall saying yes. did you push to github? do we need a release? make sure the page is up
  to date with updates and features."
- Lesson (2026-12-18): a lane's dry-run tests of a shell tool pass on the Mac and fail on Windows CI when the tool
  checks a Windows-only setting first (clone_check's LAZ_WIN_PY); new tool tests need a win32 path or a skip.
- Lesson (2026-12-18): plans written by agents can name private session prefixes (here a session-name rule copied from
  the main-loop rules); the push check caught it in 2 of 20 unpushed commits. Run the push check right after a plan
  commit, not only at push, so the rewrite stays small.
- Lesson (2026-12-18): an incremental build-core.sh --detach re-links in minutes when the build tree is current and
  only head= changes; the release core can follow the public commit cheaply.
- Lesson (12-21 leak): run the push check and the push as one command gated on its result (`pushcheck ... --out f && ! grep -q '^FAIL' f && git push`); a check whose output is read after the push protects nothing. Item notes never name another session: write "a peer session".
- Lessons (12-21): a bare-word private needle can match common English words (and a word can sit inside a longer one), so use the exact private spelling and \b; the build-files tar is a git archive of HEAD, so restage after the final commit (check 10 fails on any later commit); the PC can run out of commit (page file) while RAM looks free (a leaking explorer.exe, 12-21), and the NVIDIA driver was then in Error until `pnputil /restart-device` (no reboot needed); clone_check's Windows env -i must pass USERNAME (_live_win refuses without it); PowerShell output over ssh ends lines with CR, so strip it before integer tests.
- 2026-12-21: a PC suite that boots 3 copies needs BAR1 room (`nvidia-smi -q -d MEMORY`, 256 MiB in all, about 20 MiB per copy by the core's log): check it beside RAM and commit. A test never run on Windows with a real app is unproven there, whatever its skip line says.
- 2026-12-21: unexplained: the second of three runs of test_k_a_source took 445 s (17-20 s otherwise) and passed. Its Python had no child process and 2.9 s of CPU; it ended before a stack dump. The PC's slow D: disk under a peer's build is a guess, not measured. If it returns: `D:\lazpy\p14\pyspy\bin\py-spy.exe dump --pid <base python pid>`.
- 2026-12-21: BAR1 read 227 of 256 MiB used with one, two and four copies running, so that number does not show how many copies still fit; the count of copies does.
- 2026-12-21: python.exe crashes at python310.dll+0x10e5d7 in the PC's log are the toolkit's remote build runner (command lines read from the eight newest dumps), not this library.
- Lesson (12-22): a new test that skips on one system must go on every allowed-skip list that runs it (fast, w7, winlive).
  The fast list had it and CI was green; the 44-minute PC run ended red on the w7 list only.
