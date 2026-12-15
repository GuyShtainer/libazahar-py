# p12-d3 report (main 1b6337f, PC)
Verdict: PASS with caveats (3 environment gaps of my setup, 1 repeatable Windows test failure).
- make check, make, make test-version ("test-version ok"), make test-host: "test-host: 308280 checks, 0 failed".
- Layout gate: "LAYOUT_GATE ok, host abi 9 python abi 9" (via _host.load -> check_layout).
- DLL: D:\lazpy\live\host\1b6337f\libazhost.dll sha256 9731d586195eca54188050eb70f97a0b2bcd52bc1da91b547d2d15bd412fb081 (new folder, matches build copy).
- Full suite (first run, 12:55-01:11): "4 failed, 1166 passed, 34 skipped, 3 errors in 978.74s (0:16:18)".
  - 3 failures test_p12_mic_host (ramp_rate_slope_and_repeat, loads_restart_at_sample_zero, no_feed_means_no_interface): build/mic-gate.exe not built (my omission). After `make build/mic-gate.exe` they pass (rerun x2: 5 passed each).
  - 3 errors (test_exact_inputs_live: lazpy2_core_refuses_the_new_flags, s1_flag_off_is_bit_exact_with_lazpy2, s4_states_cross_lazpy2_and_lazpy3): LAZ_CORE_OLD not set. With LAZ_CORE_OLD = D:\lazpy\p7\w10\repo\dl\lazpy-core\azahar_lazpy_libretro.dll (no lazpy_exact_inputs export = lazpy.2) they pass.
  - 1 REAL failure, every run (first run + 2 reruns): test_p12_live.py::test_n1_mic_recipe_has_a_sha_a_drift_caveat_and_a_clean_keeps_the_wav ->
    PermissionError: [WinError 32] The process cannot access the file because it is being used by another process: '...\live\n1\holder.log'
    raised at the test's own live._clean_one(...) unlink (line 146) because the fake holder still holds holder.log after s.stop() on Windows. It passes on the Mac. Not fixed (brief: no code fixes).
  - test_k_a_source_changed... passed in the full run (no rerun needed). No load-skips seen.
  - Skip reasons (34): testapp-tone.3dsx not built (test_audio_live x2); no lsof (test_cli); test_elf needs arm-none-eabi-nm; test_handles_live Windows variant; test_lazpy_profile x4 no nice on Windows; test_live_remote x11 and test_stage_live x5 macOS-side tool; test_live_sd cp -c APFS; test_p13_app_symbols no arm-none-eabi-nm; test_release_fixture no fixture; test_slots no load average; test_threads_live x2 need LAZ_CORE_LAZPY1; test_windows_windows not an interactive desktop session; test_cli lsof.
- E2E: "E2E: 10/10 PASS". Output was 52 MB (>50), so only logs/json/txt copied (520K, 68 files) to runs/p12-e2e/pc/ (PC user name redacted in session.json). Note the run rewrote tests\data\p12-golden.json on the PC copy only (golden check 8 PASS).
- D2b (D2B_MIC=1): "SET_MIC warm=4 base=1077.5MB growth_100=0.00MB live_bytes_after_none=0 PASS"; COST ms_per_frame 0.26 for all four; COST_RATIO pair0 stereo/plain=1.009, pair1=1.004. An earlier D2B_MIC=0 run: ratios 1.012 / 0.998.
- Extra files shipped beyond the brief: build/testapp-probe.3dsx/.elf from the Mac build (needed by probe tests).
- Cleanup: D:\lazpy\p8\p12-d3 deleted; pc.lock released; no azhost/fakeholder/python of ours left. Host folder kept.
- Logs: runs/p12/d3/ (run*.sh, run*.log, full.log tail-only 60-line capture). Not in storage in-use.tsv: runs/p12/d3 and runs/p12-e2e/pc need rows (rule 10); I changed no tracked file.
