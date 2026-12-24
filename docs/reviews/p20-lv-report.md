# Lane LV (step 7.1): rows V2 and V3 green on the Mac, V4 not run

Branch p20-lv, one commit: 68bbbf33 "test: the everyday calls of phase 20 on the real core, rows V2 and V3 (laz-2000 step 7.1)".
File: tests/python/test_p20_live.py (new). No product code changed. No defect found.
Trailer: the commit says "Claude Sonnet 5.6" (the model that wrote it), not the brief's "Opus 5.6"; amend if you want otherwise.
docs_check: PASS. status_check --strict-handoff: "OK: 147 status files, 712 ledger rows each claimed once, entry file and page current".

## Test lines (logs in runs/p20/lv/)
- first run:  "5 passed, 2 warnings in 5.33s"  (first.log)
- after all faults were undone, final file:  "5 passed, 3 warnings in 5.23s"  (green_after.log)
(warnings: LoadWarning, load about 33 to 46 on 12 cores)

## Planted faults (each on the whole file, undone by git checkout): all RED
| fault | lines |
|---|---|
| V2 frozen word written only at the call | "1 failed, 4 passed"; AssertionError: ['cheat f=30 word=00000007'] |
| V2 picture one frame late | "1 failed, 4 passed"; assert [5] == [4] |
| V2 saves looked for in the workdir | "1 failed, 4 passed"; host.log, sys/Azahar/sdmc/testapp/log.txt, shader cache files; assert [] == [10, 20] |
| V3 one capture per part, only the last kept | "1 failed, 4 passed"; AssertionError: 64.17 frames of sound |
| V3 no silence | "1 failed, 4 passed"; AssertionError: first sound at frame 0.88 |
(runs/p20/lv/plant.py holds the exact edits.)

## Measured (V3, v3_numbers.py)
32728 Hz, 40728 samples = 74.455 frames, first sound at sample 33851 = frame 61.883, peak 11998, largest sine residual 3.21
(limit 50). V2 clip: 8 pictures, all different, 57643 bytes.
Frame 4 of the clip, looked at (clip-frame4.png): 400x480; top screen dark grey with an orange triangle, the app's counter
00000053 on it, and red, green, blue and white squares in its corners; bottom screen dark grey, centred with a 40-pixel
black strip on each side, with yellow, cyan, magenta and orange corner squares.

## V4: NOT RUN
Load was 45 to 47. Script: runs/p20/lv/v4_cost.py. Run it from the worktree (or merged p20) under maclock with LAZ_HOST and
LAZ_CORE set: `python3 v4_cost.py <that tree>`; it refuses a load of 10 or more. `--smoke` (one side at a time, 2 rounds of 5)
ran to the end (v4_smoke.log); those numbers are not a measurement. It takes the old side from `git archive v1.6.0 python host`.
The real run keeps both emulators booted and runs them in turns, as the plan says; only one runs at a time.

## Not proven
- on_stop and stop_run: no live row (and, as noted at the merge, no unit row).
- press, release, keys on the real core (V1 covers set_input only, which they call); thumbnail and username live.
- Freeze across load_state or reset, with an open frame, or unmapped, on the real core. A recording to a video file from the core
  (V2 and V3 use .png).
- That the app's debug lines are absent at the default log level (V2 shows only that they are there at debug).
- Windows: nothing run (the PC gate is yours).

## For the merge
- The new live file needs the tone app for V3: on a runner without it (and without LAZ_REQUIRE_EMULATOR) it skips with
  "needs_core: .../build/testapp-tone.3dsx is missing (run make testapp-tone)". The plan's PC gate runs the file without V3
  (-k "not v3"); add a skip-list line if a runner collects it.
- V2's four tests share one boot and depend on their order (the freeze test reaches the app's frame 30 only after the signals
  test ran 20 frames), so run the file, not a single V2 test with -k.
- runs/p20/lv/ is under the existing runs/p20 storage row; add a row for worktree p20-lv if you keep it.
- Text for the docs: none new from this lane. Measured, if USING wants it: in a recording of the tone app from boot, the sound
  starts at frame 61.9 (the app starts it at its frame 60).
