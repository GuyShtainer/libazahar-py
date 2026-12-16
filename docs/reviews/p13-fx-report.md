# p13-fx report
Branch p13-fx (worktree MAIN/.claude/worktrees/p13-fx), 4 commits on 5356101: f9fd6b9, fb412a2, f47e2b7, c9c4585.
Gate lines: full suite (LAZ_CORE_OLD=runs/p9/core-lazpy2 core, Mac lock): "1223 passed, 35 skipped in 611.38s (0:10:11)" (runs/p13/fx/full2.log; first run full.log had 1 failed = the py mic ramp test, fixed in c9c4585).
make check clean, make up to date, make test-host: "test-host: 308308 checks, 0 failed", "test-savedrain: 0 failed". docs_check PASS.
1. LAZ_CORE_OLD errors: env only; pass with the lazpy.2 core set.
2. test_p11_live2a_live: pin now LIVE_PROTOCOL from libazahar._live_proto (other protocol 5 pins: none live).
3. Mic rate: cause was the 98302-sample ring wrapping near frame 205 on lazpy.4 (546/frame), so written-count slope over frames 41-300 read ~303. Gate (tests/mic_gate.c) and tests/python/test_p12_mic_py_live.py now measure frames 61-170 (as USING 12c) and step stats from the frame-170 snapshot. Bounds follow the core: 542-548 if the core exports lazpy_watch (lazpy.4) else 86-88 (_mic_rate_bounds in test_p12_mic_host.py). Measured 546.263/frame, mean step 1.468. Jumps allowed <=2 (one resampled pair straddles the ramp's own 32767->0 wrap). USING 12c text (546.25 / ~87) stays true.
4. loads abort: not reproducible; MAIN's build/mic-gate was stale (Dec 15, before ABI 10 azh_batch growth), full run did not rebuild it. mic_gate now compares azh_abi_layout size_batch/size_result with its own sizeof and refuses with "run make build/mic-gate" (not proven against an old-header build; I could not compile one quickly). Host assert at run.c:465 left as is (asserts caller contract; azh_run's check path returns errors for bad frames earlier).
5. tests/p13_watch_cost.py: addresses now g_cheat_word symbol + 0xEE0 / -0x10 / +0xF00; one-rep run under lock resolved 0x124ee0.. correctly (ratios 1.14/1.50 exact, 1.00/1.39 default, 1 rep, not a measurement).
6. USING 12d: added PC x64 numbers 1.82x / 2.10x exact, 1.01x / 1.35x default.
Note: the failing-before case for 4 was not re-run on the old binary; untouched: docs/status, storage, hours, handoff.
