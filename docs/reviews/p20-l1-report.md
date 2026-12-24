# p20 lane L1 (splitter) report
Branch p20-l1.

## Commits
1.1 7a2388d2 worker ops; 1.2 send/read-back split; 1.3 pure functions.

## Test lines and planted faults
- 1.1 U3: "2 passed". Planted "audio_stop without the disarm" RED "2 failed in 0.48s"; undone "2 passed in 0.51s".
- after 1.2: split + gate + audio files "18 passed in 0.69s".
- 1.3 U1: "6 passed in 0.51s". Planted "first_frame from the last part" RED "1 failed, 3 passed, 2 deselected"
  (assert (111, 112, 112) == (101, 112, 112)); undone "6 passed in 0.44s".
1.3 0fe51df5; 1.4 637ffde5; 1.5 56cf652f; 1.6 e76b021d; 1.7 20704acc.

- 1.4 U2: "7 passed in 1.07s". Planted "no bytes kept over" RED "1 failed, 6 deselected"; undone "7 passed in 0.15s".
- 1.5 U4a-h: "15 passed in 8.92s". Planted "a raising hook skips the later run_ended calls" RED "1 failed, 7 passed,
  7 deselected in 3.41s" (test_u4a_a_raising_cutter); undone "15 passed".
- 1.2 (row U4g) "close before the samples are taken" RED (FAILED test_u4g..., assert 0 == 40 audio bytes); undone "15 passed in 3.12s".
- 1.6 U4i: "16 passed in 3.58s". Planted "drop the check" RED "1 failed, 15 deselected in 0.32s"; undone "16 passed in 3.00s".
- 1.7 V1 (host and core 1.6.0 / lazpy.5 of phase 19, under maclock): "1 passed, 1 warning in 7.36s" (LoadWarning, load 68).
  Planted, one at a time: "keep the extra watch row" RED "1 failed, 2 warnings in 6.06s" (watch); "stop_every in absolute
  frames" RED "1 failed, 1 warning in 7.44s" (frames 77 == 90); "inputs folded once" RED "1 failed, 2 warnings in 7.16s"
  (watch, the A key is lost at frame 69); undone "1 passed, 2 warnings in 6.69s". Logs: runs/p20/l1/v1-*.log.
- Old fast tests naming a touched file (63 files, -m "not slow", two halves): "389 passed, 4 skipped, 10 deselected,
  3 warnings in 264.58s" and "846 passed, 4 skipped, 28 deselected, 29 warnings in 97.22s". Skips seen in half 1 are
  Windows-only. Logs: runs/p20/l1/fast1.log, fast2.log.
- tools/docs_check.py: PASS; tools/status_check.py --strict-handoff: OK. Working tree clean, nothing pushed.

## Against the coordinator's five points
All five hold (at_cut is skipped for any part ending guest_exited or guest_error). None contradicts the plan.

## Beyond the plan's letter
- One more class default on Emulator, `_close_wanted`, and `_split.closing()`; no signature of section 2 changed.
- close() or request_stop() from run_started or before_part: that part is still sent, and the run ends at its cut.
- If audio_start itself fails, cutters get run_ended(None, None, 0) with no run_started before it.
- A bad argument or a refused events_check raises before the run: no cutter method is called.
- Stock core, guest exit in a split run: shots and watch rows of earlier parts are kept (an unsplit run has none).
- Ctrl-C raised inside a callback (not only in a request) also drops the sound.

## Unproven
- Nothing was run on Windows (the plan's V1 row says both: still owed, and the stop text's size from an open handle).
- Sound across parts, camera/NFC refusal and the stock core's exit on a real core: only fake-worker or pure tests.
- close() during run_quietly from before_part after a guest exit: no row (the next part would go to an exited guest).

## Text for docs (USING)
- While a hook, freeze or recording is attached, run() is sent in parts; host.log has one `batch frames=` line per
  part (about 110 bytes each).
- If a debug stop falls in the first frame after a cut, the last watch row was read at the cut, not at the stop.
- A watch list whose rows fit each part but not the whole run is accepted.
- A copy with a hook, freeze or recording cannot join a Wireless link (StateError): remove it first.
- close() in a callback takes effect when the callback returns: the run ends there with stopped_by "closed".
