# p13-p part 2 report
Lane tip a35adf9 (303c4a4 CLI + gate/help fixes + tests; a35adf9 USING). Verdict GREEN.
Gate lines:
- fast2: `1031 passed, 19 skipped, 191 deselected, 27 warnings in 212.85s (0:03:32)` (runs/p13/p/fast2.log)
- live CLI (-k break, LAZ_REQUIRE_EMULATOR=1): `8 passed, 64 deselected in 2.76s`; test_live_run_break alone PASSED (stop.reason breakpoint, pc == bp_target, r15 == bp_target)
- docs_check: all PASS (quickstart, steps, links, first-paragraph, images)
- map_check: `FAIL: docs/map/plans.md:7: docs/status/lazpy/4-not-started/ is gone` (pre-existing, main-loop docs/status matter)
Extra steps: gate_p13_c1/h no longer monkeypatch _check_touch; --help works for both. Under the Mac lock: gate_p13_h --only touch PASS (4 points left-eye); gate_p13_c1 --only touch expected the old host mapping (200->40), updated to left-eye coordinates, PASS. live.py --stereo help and _cli.py --stereo help no longer say touch is refused.
CLI: run --break (repeatable, int or symbol), --watchpoint TARGET[:LEN][:r|w|rw], --home, --exact-watch; JSON top-level keys stop and regs (null without a debug stop); text prints a stop line and r0-r15/cpsr line; --save skipped on a debug stop (save would fail with unread stop). Bad specs exit 2 before boot. 4 new unit tests + 1 live.
Findings: pre-existing map_check failure; part-1 note "value is 0 on default watch route" documented in USING 12d.
runs/ folder: MAIN/runs/p13/p/ only (cli_live.log, fast2.log); gate output folders deleted. Mac lock released.
Unproven: emulator run, not hardware; --watchpoint/--home CLI paths only unit-tested with fake emulator (live run covers --break only).
