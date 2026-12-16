# p13-p part 1 report

Lane p13-p tip 03eb9d6 (a59b6dc python API + unit tests; 03eb9d6 live tests). Verdict: GREEN, part 1 done, part 2 not started.

## Gate lines
- fast: `1023 passed, 18 skipped, 190 deselected, 27 warnings in 211.69s (0:03:31)` (runs/p13/p/fast.log; run with LAZ_CORE/LAZ_REQUIRE_EMULATOR exported)
- live: `14 passed, 13 warnings in 21.79s` (debug_live 6 + stereo_py_live + app_live; 0 failed, 0 skipped) (runs/p13/p/live_gate.log)
- map_check: `FAIL: docs/map/plans.md:7: docs/status/lazpy/4-not-started/ is gone` - pre-existing (H saw it too), a main-loop docs/status matter, not touched. mkmap made no diff.

## Planted faults (each reverted, tree clean after)
- (a) no re-apply after load_state: RED (boot D fails) - red_a.log
- (b) HOME accepted without home=True: RED (test_home_is_refused_without_home_true) - red_b.log
- (c) StopInfo.pc read from stop_addr: RED (exact_route watch test) - red_c.log

## Anchors corrected / differences from the brief
- Save refusal: host `stopped` stays set until the next run/step/load, so save_state returns E_ORDER even after run() returned the stop (brief said "after reading the stop"). StateError text says "continue it first with run() or step()". Test boot A pins this.
- step that runs all n steps has stop_reason 0 -> StopInfo not set; RunResult.stopped_by "frames".
- Watch stop `value` is 0 on the default route (and not pinned on exact): the core's stop_value is not the stored word. Test only checks the type/range. LV/E must not rely on value.
- Boot options citra_lazpy_home / citra_lazpy_exact_watch are passed via new worker "start" args[9]; refused key -> NeedsLazpyCore. options-lazpy.txt unchanged (6 keys).
- errors.from_code gained `op`; check_buttons/apply_item/fold gained `home`.
- New module python/libazahar/debug.py (Breakpoints, Watchpoints; max 64 / 16).

## For LV and E
- API names equal the brief. Extras: Registers.tid is Optional (fallback to current core-0 thread), Emulator.breakpoints/.watchpoints objects (.add/.remove/.clear/len/iter), StopInfo/Registers exported.
- Emulator._check_touch removed (stereo touch accepted). Still stale, not touched: help texts in live.py and _cli.py mention the stereo touch refusal; tests/gate_p13_c1.py and gate_p13_h.py monkeypatch Emulator._check_touch (no longer exists) - need updating by E/main loop.

## runs/ folders made
MAIN/runs/p13/p/ only (quick.log, live1.log, live2.log, red_a/b/c.log, fast.log, live_gate.log). Worktree runs/d-pytest deleted. Mac lock released. No states or SD folders left.

## Unproven
- Step with threads other than core 0 (regs tid choice), regs on non-stopped guest under load only lightly covered; watch value semantics; no timing gate (load 400 on the Mac).
