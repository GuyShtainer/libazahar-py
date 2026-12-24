# Lane L5 report (phase 20)
## laz-1902
- Commit: live.py + tests/python/test_live_hang.py (the fake holder is inside the test: the real fake holder gives an end of file when killed, so it cannot show the hang).
- Red without the fix: "2 failed, 1 passed in 23.14s" (`the call still waits 10 s after the holder died`, cases reply and handshake).
- Green with it: "3 passed in 5.20s".
- Commits (branch p20-l5): a74b0771 (laz-1902), 52897022 (step 5.1).

## U12 (step 5.1)
- Mac: "3 passed, 1 skipped in 0.63s" (skip: "needs Windows: the Restart Manager").
- PC: tests/python/test_p20_doctor.py + test_live_hang.py "7 passed in 5.61s" (no emulator boot). The Restart Manager names the holder of a share-mode-0 lock file: plan risk 4 does not apply.
- Planted (return our own pid): Mac "3 failed, 1 skipped in 0.41s"; PC "1 failed, 3 deselected in 0.26s" (`pid 14588` vs child `9260`). Undone: Mac "3 passed, 1 skipped in 0.72s".
- PC, undone + old files (test_cli, test_live_session, test_live_spawn_win, test_p15_fix15, test_p15_end, test_live_harden): "149 passed, 1 skipped, 3 deselected in 82.16s".
- tests/python/test_cli.py changed by one line (outside L5's file line): test_doctor_counts_a_held_slot asserted "pid unknown" on Windows.

## For the main session
- Allowed skip on the Mac: test_p20_doctor.py::test_doctor_names_the_child_that_holds_a_slot => ^needs Windows: the Restart Manager
- Exit codes: the new path (dead holder, no end of file, no end record) is exit 13 as the item asks; a killed holder that DOES give an end of file is still exit 14 `holder-died` (unchanged, USING 2b, test_live_harden.py).
  Dead holder that left an end record: exit 14 (SessionEnded), as for any ended session.
- USING 15a (doctor): "`doctor` names the process that holds each slot: on Windows through the Restart Manager, elsewhere through `lsof`; `unknown` when neither can tell."
- USING 2b (live): "A call with no `--timeout` waits as long as the session works. If the session's process dies and the connection gives no sign of it, the call ends within a few seconds with exit 13 (`crashed`), or 14 when the session left an end record."
- Unproven: the macOS hang itself was never reproduced (the test simulates its two possible places: handshake and reply read); the handshake wait ignores `timeout` while the holder lives (as before).
- Mac old fast tests that name _cli or live (45 files, -m "not slow", load 35 to 49): "533 passed, 10 skipped, 41 deselected, 3 warnings in 492.50s (0:08:12)".
