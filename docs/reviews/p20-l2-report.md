# Phase 20, lane L2 (recording): steps 2.1 to 2.3, rows U6 to U9

Worktree .claude/worktrees/p20-l2, branch p20-l2. Commits: 58080f27 (step 2.1: _apng.py, test_p20_apng.py), 1d9f43ae (steps 2.2 and 2.3
in one commit: _record.py, test_p20_record.py). No push, no other file touched. status_check --strict-handoff OK, docs_check rc 0.

## Test lines
Mac:      "8 passed in 9.67s" (test_p20_apng.py test_p20_record.py); after the faults were undone "8 passed in 6.51s".
Windows:  "7 passed, 1 skipped in 6.10s", SKIPPED test_p20_record.py:205 "no ffmpeg and ffprobe on this machine" (U9).
          Under the shared lock, no emulator; D:/lazpy/p8/p20/l2 deleted afterwards. Log: runs/p20/l2/pc.log.
No old fast test names a file I touched (both source files are new).

## Planted faults (all RED, undone with git checkout, green again)
U6 sequence number off by one:          "assert [0, 1, 3, 3, 5, 5, ...] == [0, 1, 2, 3, 4, 5, ...]", "1 failed"
U7 no liveness check while queue full:  "assert (422180.9 - 422160.9) < 10" (the dies case took 20 s), "1 failed"
U8 replace before the join is checked:  "assert b'half a file' == b'the old film'", "1 failed"
U9 write no silence:                    "assert ['video'] == ['video', 'audio']", "1 failed"

## One-off checks (not tests)
Real ffmpeg 8.1.2, all four containers, sound in the middle of 60 frames: mp4 h264+aac 1.003 s, mkv (every=2) h264+ac3 30 pictures,
mov h264+aac, webm vp9+opus 1.010 s; no file left over. Fake emulator: emulator_closing finishes the file; a dead worker finishes it at
run_ended; zero frames writes nothing and warns; an error from a with block is kept.

## Choices made here (read before merging)
- audio_path is the WAV beside a .png; None for video files (the sound is inside) and with audio=False.
- Frames that ran unseen (step(), a save's extra frames) repeat the next picture for each missed multiple of `every`, so picture and
  sound stay in step. The plan says only that silence goes there. `frames` counts the pictures in the file.
- after load_state / load_raw_state / reset the recorder rebases on the new frame_total (a jump is not silence).
- before_part also looks for silent frames (besides captured frames, run_started, run_ended): catches a save's extra frames.
- A recording with no frame writes no file, leaves an existing target and warns (RuntimeWarning).
- A finish that fails inside close() or after the worker died warns; the first stop() then raises it.
- The video is made with -pix_fmt yuv420p (players cannot show the default 4:4:4 from RGBA input).
- record() takes a private _command= (argv prefix) for the fake ffmpeg of U7/U8.

## Unproven
- Nothing ran with L1's real splitter or a real emulator: _split.audio_count is faked in the tests (V2, V3 do it).
- U9 (real ffmpeg) on Windows. CREATE_NO_WINDOW and the Job object are exercised only by the fake ffmpeg there.
- DEFAULT_EVERY stays 1 (imported from emulator.py; waits for phase 19's M3).

## For the main session
- __init__.py: export Recording (from ._record). Recording and record are in python/libazahar/_record.py.
- Skip list: tests/data/allowed-skips/: "test_p20_record.py::test_u9_a_real_ffmpeg_makes_the_film => ^no ffmpeg and ffprobe on this machine"
- docs/storage/in-use.tsv: this report file.

## Text for the docs (USING 12j "Recording"; 15 LAZ_FFMPEG; 20 names record, Recording)
`emu.record(path, screens="both", every=1, audio=True, ffmpeg=None, timeout=30.0)` records from the call until `stop()` (or the end of its
`with` block). `.mp4 .mkv .mov .webm` need your own ffmpeg: `ffmpeg=`, else `LAZ_FFMPEG`, else `PATH`. `.png` needs nothing: an animated
PNG, with the sound in `<name>.wav` beside it (`Recording.audio_path`). `screens`: "both" (400x480, the bottom screen centred), "top",
"bottom"; left eye only. `every=N` keeps each Nth frame. Sound stays in step with the picture: where the app's sound is off, and for
frames run by `step()`, the recording has silence. Every frame is kept: a slow encoder makes the run wait (webm is slow). An ffmpeg that
dies, takes no picture for `timeout` seconds or stops writing while it finishes raises `HostError`; the unfinished file is removed and an
older file of that name stays. `close()`, a guest exit or a crash finishes the file with the frames so far. A killed script can leave
temporary files (`<name>.lazpy-*`) beside the target. A long animated PNG is big.
