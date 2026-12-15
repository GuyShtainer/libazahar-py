# p12-mic-host (laz-1114) report. Lane branch p12-mic-host, worktree .claude/worktrees/p12-mic-host, from main e31fd37.

## Commits (all in the lane, none on main)
1. 75bceb9 pure host/mic.c (feed, cursor, exact int64 due(n), silence padding, 8 MiB cap, live byte counter) + tests/host/test_mic.c; azh_pure.h decls; Makefile TEST_SRC and WIN_TEST_SRC
2. b72e6f1 host/mic_cb.c (callbacks + interface answer), env.c, run.c tick before every retro_run, api.c rewinds (boot, reset, azh_load_state, azh_state_mem_load) and teardown
3. 1d42ff2 ABI 9: azh_mic_feed, azh_mic_info (exports, azhost.h, AZH_MIC_MAX_BYTES), azhost run --mic RAW, HOST-API.md, python/_abi.py ABI constant 9
4. 528dbc8 (emulator gate) tests/mic_gate.c, Makefile target build/mic-gate, tests/python/test_p12_mic_host.py
5. 1ba8c4b Python ABI pins 8 -> 9 (test_abi, test_memory, test_raw_state, test_reset_probe)

## Gate lines (word for word; logs in <MAIN>/runs/p12/mic-host/)
- make check: check-obinary: ok 11 open() sites; all host/*.c analyzed clean (gate-make.log)
- make test-host: "test-host: 308234 checks, 0 failed" and "test-savedrain: 0 failed" (test_mic included)
- make test-version: "test-version ok"
- fast suite: "862 passed, 20 skipped, 158 deselected, 27 warnings in 342.93s" (0 failed). The first pass had 6 failures, all tests pinning ABI 8 (test_abi older-host x3, test_memory layout, test_raw_state, test_reset_probe); fixed in commit 5.
- emulator (LAZ_REQUIRE_EMULATOR=1, our core): test_p12_mic_host.py (3 tests) + test_p11_golden.py: "4 passed, 1 warning in 22.19s"

## Measured (ramp feed i mod 32768, app mic=1, citra_input_type=frontend, our core)
- samples per frame in the guest buffer: mean 87.000 (frames 41-300; steps of 87 per frame: 1218, 1305, 1392, ...)
- in-chunk slope: mean step 1.471 over 25055 steps (expected 1.4666); no step outside 0..9 mod 32768 (the wrap 32766 -> 0 is a step of 2 mod 32768)
- two runs: whole output (per-frame counts, slope, hash of all samples) identical (cmp)
- host counters: delivered 36864 after 288 sampling frames = 128 per frame (pacing dormant, as planned); due 239072
- file load and raw-state load: delivered=0 due=0 right after the load; the feed restarts at ramp sample 0 (0,1,2,4 at the saved write offset) 11 frames after (10 warm-up + 1), same as S3
- no feed: interface refused, delivered=0 due=0 state=0 bytes=0

## Planted faults
Unit (clang, mic.c copy substituted, run through the real test-host sources; scripts in scratchpad, output runs/p12/mic-host/red.log):
- read(2000) not equal due(n) - delivered (read ignores due): RED (12 failed)
- wall-clock pacer (due from clock_gettime): RED (21 failed)
- due = n * 48000 * 4481136 / 268111856: RED (3 failed, due(1e8), due(1e8+1), due(1e12))
- cursor not reset on set_mic_state(true): RED (3 failed)
- old buffer leaks on feed replace (live bytes not 0 after 100 replace/close cycles): RED (5 failed)
- cap off by one: planted as "accept MAX+2" RED (2 failed). Note: MAX+1 is odd, so it is refused by the even-size rule too; the cap test uses MAX+1 and MAX+2.
- interface answered without a feed (planted in mic_cb.c, host rebuilt): test_no_feed_means_no_interface RED (state/bytes check fails); test_p11_golden SURVIVED (default profile has citra_input_type=none, the core never asks for a mic, so the golden cannot see it). The plan's "(golden, emulator)" check therefore lives in my mic_gate nofeed test, with the golden kept as the default-run gate. Plant removed, host rebuilt.

## Findings
- Callbacks live in host/mic_cb.c (not in mic.c): mic.c stays pure so it can go in TEST_SRC; the plan lists only mic.c.
- azh_mic_feed semantics: allowed after azh_open (before boot makes the interface answered; NULL or "" = silence and still answers); after boot it swaps the feed and zeroes the cursor, AZH_E_ORDER if no feed was given before boot. Odd size, over 8 MiB: AZH_E_ARG; unreadable: AZH_E_IO.
- Cursor rewinds are in api.c wrappers (not state.c) because tests/hostfake/test_savedrain.c links state.c with stubs.
- Python _abi.py AZH_ABI_VERSION bumped to 9 in this lane (needed or every Python test refuses the host). L1 also bumps azhost.h; the main loop joins azhost.h, _abi.py, HOST-API.md, libazhost.exports, Makefile at merge. No layout field rows added (n_fields still 172).
- Test-app: the testapp.3dsx used is MAIN's build/testapp.3dsx (symlinked, removed).
- Storage map rows for runs/p12/mic-host and this report not added (main checkout read-only for me). runs/p12/mic-host holds only logs now (SD images and the 400 KB feed deleted).
- Mac lock taken once and released. Worktree left for the main loop; links build-core, dl, vendor and build/testapp.3dsx removed.
