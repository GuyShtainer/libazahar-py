---
id: laz-1200
title: lazpy
order: 1200
kind: phase
page: Host wave: HOME button, right-eye image and microphone from a WAV file, with no core rebuild
hours: phase-12
---
# Phase 12: host wave (HOME, right eye, mic)

## What it is
The phase 11 items deferred because each needs a spike but no rebuild of the Azahar core: HOME button (laz-1108),
right-eye image (laz-1113), microphone fed from a WAV file (laz-1114). Guy 2026-12-15 21:0x asked for a "true 100%"
finish, so the deferred waves continue after phase 11.

## Exit gate
docs/plans/phase-12.md section 1 (Rev 1).

## Evidence
- 2026-12-15 21:20 opus planner launched (adf327d25fcd6097b), plan to /tmp/libazahar-py-phase-12-plan.md.
- 2026-12-15 21:32 Plan Rev 0 in docs/plans/phase-12.md (419 lines; lanes L0, spikes S1-S3, L1-L5, E, R, F, D1-D3; ~13.5 agent h). Stale item anchors corrected in the plan (1108 input.c:148/:220, 1114 env.c:232). Opus review launched (ae0a85e600344b879).
- 2026-12-15 21:44 Plan review (ae0a85e600344b879, 21:33-21:44): APPROVE WITH CHANGES, 1 blocker (touch under side-by-side is broken in the core: refuse touch under stereo), 10 majors (allow-list modes, factor 2 only, GFX_RIGHT in the app, exact mic calls, unit-test pacing, no load-gated RSS, hooks= start line, golden re-record, D2b deploy, park HOME by desk check), 15 minors; no second review needed if Rev 1 takes them. Q1-Q4 decided as the reviewer recommends. docs/reviews/phase-12-plan-review.md. Rev 1 by the planner.
- 2026-12-15 21:48 Plan Rev 1 (planner, 21:45-21:47; 503 lines, Rev 1 changes table maps B1, M1-M10, m1-m15; all taken but m8, an eye flag in the shared-memory map, with its reason) is the green light. HOME (1108) parked to phase 13 by desk check (applet_manager.cpp:1742-1748). Lanes: L0, D1, spikes S2/S3, L1, L2, D2, L3a, L3b, D2b, L4, E, R, F, D3; ~11.75 agent h + ~4.5 h main loop. L0 launched (a4d1f26756603bdb4).
- 2026-12-15 22:09 L0 merged 9e417be (lane a4d1f26756603bdb4, 21:48-22:03, commits c062e85 a1a3ba2 054df5f): hooks stereo/mic, hooks= start field, testapp_log parsers, stereo_check.py, golden_diff.py. Lane gate: fast with REQUIRE "859 passed, 19 skipped, 155 deselected"; golden "1 passed"; compare "golden_diff: 0 forbidden differences; s= changed on 1 of 600 lines; start line hooks= added 1" (the plan's 'only s=' could not hold: hooks= is new on the start line, allowed explicitly); 4 planted faults RED; boots: none hooks= empty, stereo hooks=stereo, mic 11 rows n=0 under input none. Right eye on PNG waits for L1. D1: make testapp on main 22:09. Report docs/reviews/p12-app-report.md. Spikes S2 (af0ed1c5dcbfa1ed5) and S3 (aeb5e6d9d57d80b36) launched.
- 2026-12-15 22:18 L0 main gate (9e417be): "test-host: 308088 checks, 0 failed"; fast "863 passed, 18 skipped, 156 deselected"; golden with LAZ_CORE=<abs>/build-core/azahar_lazpy_libretro.dylib "1 passed" (first try errored: the default core path dl/lazpy-core/ is absent in the main checkout, set LAZ_CORE). Spikes both SHIP: S3 mic (1114, L2 a2aefe505a8a45f8e), S2 right eye (1113, L1 a68ffdbdb07337c76).
- 2026-12-15 23:29 L1 (eddc960) and L2 (f92a79c) merged; main gate: `test-host: 308259 checks, 0 failed`, `check-obinary: ok 11 open() sites`, `test-version ok`, fast `864 passed, 18 skipped, 170 deselected`, emulator mic/stereo/golden/app `32 passed` + mic `3 passed` (the first try failed 3: build/mic-gate is a separate target, `make build/mic-gate`; logs runs/p12/l1-merge-gate.log, mic-main.log). Wave 3 launched from 4b9f05c: L3a stereo Python (a948bb906cd8fdf88), L3b mic Python (ab769f99ac7ea2f43), D2 PC deploy (afb2c7bd57a69dc13).
- 2026-12-15 23:58 D2 on the PC (lane afb2c7bd57a69dc13, report docs/reviews/p12-d2-report.md): "test-host: 308268 checks, 0 failed", layout gate "host abi 9 py abi 9 rows 174", DLL D:\lazpy\live\host\f4e122a459 (sha f4e122a4...); stereo right PNG 400x240, mic ~87 samples/frame. Its 3 mic test failures (no Windows mic-gate rule, no .exe lookup, shell mkdir) fixed by main: `make build/mic-gate.exe` rc=0, test_p12_mic_host.py "3 passed in 7.49s" and "3 passed in 6.98s" on the PC. Left for D2b: S2 cost/RSS pair, set_mic x100 RSS, L3 emulator tests.
- 2026-12-16 00:00 tests/host/test_abi9.c (exports azh_mic_feed/azh_mic_info, screen bits, mic cap): Mac "test-host: 308271 checks, 0 failed", check clean.
- 2026-12-16 00:26 D2b on the PC (main, runs/p12/d2b/run1.log + run.log, PC core lazpy.3, DLL from 70d12ff): L3a/L3b emulator tests already green in D2 rerun (00:11). set_mic x100 (wav then None, run 2 each, after a 4-cycle settle) `SET_MIC warm=4 base=1075.5MB growth_100=0.00MB live_bytes_after_none=0 PASS`. Stereo cost pair, two plain/stereo boots each 600 timed frames after 120: ratio 0.998, 1.001 (run1) and 1.030, 0.991 (run 2, frames=720 and a right PNG confirm stereo applied); 0.25-0.26 ms/frame, peak RSS 1037-1076 MB, no stereo premium on the PC (S2 measured +12% on the Mac at load 48-50).
- 2026-12-16 00:35 R as-built review (opus adda5dc45303b7efd, 00:26-00:33, docs/reviews/phase-12-as-built.md): SHIP WITH CHANGES, no blockers. Gates 4, 6, 7 hold; check 10 compares guest rows. Should-fix S1 USING right_eye wording, S2 stale no --mic line, S3 section 20 rows, S4 WAV decoded to whole Python lists (+250 MB / 3.3 s 16-bit, +450 MB / 10.2 s 8-bit worst case); nits N1-N8 (base commit 0694015 in the brief was wrong, reviewed from 55ec57f). F launched (a7aa9117774b0a61f, brief docs/briefs/p12-F.md): S1-S4, N1-N5.
- 2026-12-16 00:52 F fix lane (sonnet a7aa9117774b0a61f, 00:34-00:49, brief docs/briefs/p12-F.md, report docs/reviews/p12-fix-report.md) merged 1b6337f: S1-S4 and N1-N5 fixed. Lane gate `test-host: 308271 checks, 0 failed`, fast `1001 passed, 22 skipped, 184 deselected`, live `7 passed`, N4 `3 passed`, every planted fault RED. S4 (WAV load memory, 87 s 192 kHz stereo): 16-bit +275 MB -> +23 MB, 8-bit +332 MB -> +25 MB, same output bytes. Phase 13 gate_c with our core `28 passed, 0 failed` (runs/p13/d1/gate_c.log). Main after the merge (00:54): fast `1005 passed, 18 skipped, 185 deselected` (runs/p12/fix/main-fast.log); make check, make, make test-host rc 0, `test-host: 308271 checks, 0 failed` (runs/p12/fix/main-make.log). Left: D3 on the PC (lane a6fcabe386b807be9 running); PC live restage held at 3DP's ask until "BW2 clear".
- 2026-12-16 01:25 D3 on the PC (sonnet a6fcabe386b807be9, 00:53-01:21, brief docs/briefs/p12-D3.md, report docs/reviews/p12-d3-report.md, logs runs/p12/d3/): `test-host: 308280 checks, 0 failed`; `LAYOUT_GATE ok, host abi 9 python abi 9`; DLL D:\lazpy\live\host\1b6337f\libazhost.dll sha256 9731d586195eca54188050eb70f97a0b2bcd52bc1da91b547d2d15bd412fb081. Full suite `4 failed, 1166 passed, 34 skipped, 3 errors in 978.74s`: 3 failures and 3 errors were the lane's setup (mic-gate.exe not built, LAZ_CORE_OLD unset), green on rerun with them; 1 real Windows failure every run, test_p12_live n1 (PermissionError on holder.log: the fake holder still ran at the test's own clean). Main fixed the test (wait for the holder, reap it if it stays) and proved it on the PC (runs/p12/d3fix): old test `1 failed`, fixed `1 passed` x3, test_p12_live.py `14 passed`. E2E `E2E: 10/10 PASS` (runs/p12-e2e/pc, logs and json only). D2b `SET_MIC warm=4 base=1077.5MB growth_100=0.00MB live_bytes_after_none=0 PASS`, stereo cost ratios 1.009 and 1.004 at 0.26 ms/frame. No load skips. Left for phase 12: the Mac full suite and E2E at load < 10 (Mac load ~1000 at 01:22 from other sessions), the PC live restage (held for 3DP's "BW2 clear").

## Pointers
- Plan section: docs/plans/phase-12.md; deferral reasons docs/plans/phase-11.md:109-115, :704-719
- Review: docs/reviews/phase-12-plan-review.md

## Lessons and notes
- Phases 12 and 13 follow phase 11's deferral split (Q4): host wave first, then the core wave (1111, 1112, 1115).
