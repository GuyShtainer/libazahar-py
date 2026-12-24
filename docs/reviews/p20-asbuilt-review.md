# Phase 20 as-built review

Code: branch `p20` at `e869fd4a`, against `v1.6.0`. The branch has moved on since; `python/` and `host/` are the same
there, so the line numbers hold. The later commits add docs, the live rows V2 and V3 and one change in `test_api.py`.

**Verdict: no blocker. Fix the five SHOULDs before the release; four are in the recorder, one in the splitter.**
Counts: BLOCKER 0, SHOULD 5, NIT 11.

The splitter's merge is sound: 12,000 random runs in a model of the host gave the same result split and unsplit.
The weak spot is the recorder when something fails at the end.

How each finding is known:
- **reproduced**: seen with the project's own fake workers on macOS, not on a real core
- **read**: follows from the code, not run
- **inferred**: depends on behaviour I could not see here (mostly Windows)

Paths are under `python/libazahar/` unless they say otherwise.

## SHOULD

### S1. A full disk while recording: a raw OSError and a file left behind (reproduced)
`_record.py:455-460` (`_fail`), `317-322` (`_PngFile.abort`), `244-246` (`_Sound.abort`), `_apng.py:82-84`

- Calls: `emu.record("clip.png")`, then `emu.run(n)`, and the disk fills. I used a file size limit, once for the
  picture file and once for the WAV.
- Wrong: `_fail` calls `file.abort()`. That closes a buffered file, which flushes and fails again. `run()` raises a
  bare `OSError`, not the promised `HostError`, and `clip.lazpy-….part.png` stays.
- The same escape is open in `_finish_quietly` (451), which catches only `HostError`. There my `close()` run behaved.
- Fix: `abort()` never raises `OSError`. Close inside `try/except OSError`, then always unlink every temporary.

### S2. A failed last rename deletes the finished film (reproduced, by making `os.replace` fail)
`_record.py:279` and `313`, then `441-442` and `459`

- Calls: record to `clip.mp4` while the old `clip.mp4` cannot be replaced, then `stop()`. On Windows an old clip open
  in a player should do this (inferred).
- Wrong: `HostError`, and the folder has no new film. It was complete, and `abort()` removed it. A long recording is
  lost for a reason the user could have cured in a second.
- Fix: when only the rename fails, keep the finished temporary file and name it in the error.

### S3. Ctrl-C while the sound is joined leaves the second ffmpeg running (reproduced)
`_record.py:277`; `abort` at `282-286`

- Calls: `stop()` on a video with sound, and `KeyboardInterrupt` during `_wait_growing` of the join.
- Wrong: `abort()` ends only `self._encoder`. The join process was still alive after `stop()`. It has its own session
  (76), so the terminal's Ctrl-C does not reach it. It goes on writing to a file already removed.
- On Windows `_remove()` would fail on the open file, and its `PermissionError` would replace the
  `KeyboardInterrupt` (inferred).
- Fix: keep the join process in `self` and kill and reap it in `abort()` before removing files.

### S4. With `every` above 1, sound runs ahead of the picture, more with each sound (reproduced)
`_record.py:405-412` (`_look`) and `390` (`run_ended`)

- Calls: `record("a.png", every=10)`, 600 frames, 20 beeps of 5 frames that start and end between two looks.
- Wrong: the film is 10.03 s, its sound 8.36 s. With `every=1` both are 10.03 s.
- This is the known design point. "Up to `every - 1` frames" is true **per sound**, but the losses add up. After some
  minutes of short effects the sound is seconds early. USING says "Sound stays in step with the picture".
- It affects only apps whose sound output stops between sounds. Another hook that cuts every frame hides it.
- Fix: count, do not guess. In `_look`, expected samples = frames since the last look x samples per frame (about 547).
  If more than about 1.5 frames are missing, add that much silence: before the new samples if the last look was
  silent, else after them. The place may be off by less than `every` frames, but the length is right and nothing adds
  up. If you do not fix it, USING must say it.

### S5. Many inputs in a run cut at every frame cost quadratic time (reproduced)
`_split.py:154-166`, used at `371`, `378` and `380`

- Calls: a recording at the default `every=1` (or a freeze, or `on_frame`), and `run(n, inputs=[one per frame])`. That
  is "film a recorded input replay".
- Wrong: every part scans the whole input list. Time in `slice_inputs` alone:

| Frames and inputs | Time |
|---|---|
| 2,000 | 0.13 s |
| 4,000 | 0.83 s |
| 8,000 | 6.2 s |
| 20,000 | 29.7 s (sampled and scaled) |

- Fix: sort the lists once by frame (a stable sort keeps the order inside a frame) and find each part with `bisect`,
  or keep a cursor. `self.parts` also keeps one `RunResult` per frame (about 370 bytes); merging as it goes would
  remove that, but it matters less.

## NIT

1. **Sound capture stays on after `SystemExit`, `pytest.fail` or `pytest.skip` in a callback** (reproduced).
   `_split.py:427` skips `audio_stop` for every non-`Exception`, although no request was interrupted. The requests were
   `audio_start, run`. The emulator stayed usable, and the next plain run went on writing the capture. Results stay
   right, but in `host/audio.c` the file stays open and grows, unlinked, about 130 KB per second of guest time, until
   the next capture or `close()`. Fix: skip `audio_stop` only when a request really was interrupted (a flag in the
   client).
2. **A recorder failure at the end of a run that already failed is lost** (recorder half reproduced, the drop read).
   At `_split.py:438-441` `hook_error` is dropped when `error` is set. The recording is over and its files are gone,
   but `frames` still counts and `stop()` says nothing. Fix: `_fail` stores the error, and `stop()` raises it.
3. **A callback's exception with its own `.result`** (reproduced). `_split.py:436` hands any `error.result` to the
   cutters; a string reached `run_ended`. `on_stop` and the recorder then fail inside, unseen. Fix: only for
   `GuestError`.
4. **Recording with `citra_resolution_factor` other than 1, without stereo** (read). `record()` accepts it. The first
   cut fails with "raw shots need a 400x240 top screen" (`host/run.c:207-211`), raised by `_picture()` at
   `_record.py:365`, outside the `try`. The recorder stays attached, so every later `run()` fails too until `stop()`.
   Fix: refuse in `record()`, and move `_picture()` inside the guarded part.
5. **A bare `ffmpeg="ffmpeg"` or `LAZ_FFMPEG=ffmpeg`** (reproduced). `_record.py:50-56` looks in the current folder and
   says "… is not a program". Most tools look on `PATH`. Fix: look a name without a folder up on `PATH`. This is public
   behaviour, so settle it now.
6. **`press("A + B")` says "unknown key 'A '"; `press("")` says "unknown key ''"** (reproduced). `_freeze.py:125`.
   Fix: strip each name.
7. **An ffmpeg that cannot start leaves `record-….stderr` in the work folder** (reproduced). `_record.py:77-79, 264`.
   Fix: remove it when `Popen` raises.
8. **The PNG takes its name before the WAV** (read). `_record.py:313-315`: if the second rename fails, a new PNG lies
   beside an old or missing WAV. Fix together with S2.
9. **`audio_start` fails** (read). `run_ended` then comes without `run_started`, and the recorder uses the last run's
   `_base` (`_record.py:382-387`): that run's length is added again as silence. Fix: call `run_ended` only after
   `run_started`.
10. **Unsaid costs and limits.** The sound of one `run()` is held in memory whole, about 470 MB per hour of guest time
    plus a copy (read). A script that ends without `stop()` or `close()` leaves `.lazpy-…` temporaries beside the
    target (inferred). The docstrings of `on_log`, `freeze`, `press` and `record` in `emulator.py:1018-1073` are one
    line each. `on_log` does not say that the app's prints need `LAZ_LOG_LEVEL=debug`; USING does. Fix: docs only.
11. **Two rare differences** (inferred). A watch list too big for the host's row area is refused unsplit but accepted
    split. On Windows `on_save_written` may end a run with `HostError` when `lstat` meets a file that is being deleted;
    skip `PermissionError` there.

## Tests

### Planted-fault gaps, most useful first
| Add | Would show |
|---|---|
| a disk that fills, at the picture and at the WAV (one parametrized row) | S1 |
| a final rename that fails: the new film is kept and named | S2 |
| `KeyboardInterrupt` in the join: no child left | S3 |
| sound that starts and stops between two cuts with `every=10`. The U8 silence row looks at every frame, so it cannot fail on S4 | S4 |
| `SystemExit` from a callback with `audio=True`. U4d covers only an interrupted request | NIT 1 |
| `on_stop` and `stop_run()` through the public calls. U4b uses the private `request_stop`; no row tests `on_stop` | public API unproven |

One real-core gap: V1 compares inputs, shots, watch rows, the stop text and `exact_inputs`. No row compares
`audio=True`, `camera`/`nfc`, `debug_text` or `wall_limit`, split against unsplit. Add `audio` and `debug_text` to V1's
run, not as new rows.

S5 needs no timing test; a row for the order of two inputs on one frame is enough if the slicing is rewritten.

### Cut or trim
- **U4c** scripts a reply the host cannot give: 4 whole frames and an open one in a part of 4. Make it 3 whole frames
  plus the open one.
- **The three failing Restart Manager calls** in the doctor tests: two are enough, one before a session is open
  (`RmStartSession`) and one after (`RmGetList`).

I would keep the rest. In particular `test_v2_the_core_keeps_the_birthday` proves something else than the profile row.

## Checked and found right

**Split against unsplit.** I wrote a Python model of the host's batch loop and compared `run()` with and without random
cutters.
- 12,000 random scripts of 1 to 3 runs each; 11,375 were cut into more batches.
- Compared: every `RunResult` field but `wall_s`, plus the held keys, the stop, each frame's input, the device events
  and the shot frames.
- Covered: overlapping inputs, repeated shots, `watch_every`, stop text with `stop_every` and `stop_new` (also written
  across two checks), debug text, a breakpoint with a frame open and the run after it, a guest error, a guest exit.
- 0 differences. Three of five faults planted in the splitter were caught; the fourth changes nothing by design, and
  the fifth needs a one-byte file write, which the model never makes.
- Not in the model: sound, `wall_limit`, `stop_on_fault`, `exact_inputs`. For these I read the code against `host/`:
  the fault merge, the order of the stop reasons and `wall_limit` on the last frame agree.

**Reading found no fault in:**
- the paths for a worker death, a guest exit, and `close()` in a callback; `_in_callback` and `_stop_request` are put
  back on every path
- the refusal of nested `run`, `step`, `load_state`, `reset` and `record`
- a cutter added or removed inside a callback
- freeze while a frame is open, and its order against the recorder
- the refusal of `Wireless` both ways, and `Pool` closing its copies
- a script without callbacks: it still sends one batch, as 1.6.0 did
- the recorder's queue: bounded at 32 pictures, and a stuck ffmpeg ends in `timeout`
- the live client's watched handshake and reply, and a restart under the same name (one lock per holder, checked again)
- the order and cleanup of thumbnails

**Fast tests**, each file alone, all passing: split, record, hooks, freeze, gate, apng, doctor (one row skipped, Windows
only), profile, live hang.

## Not checked
- Anything on Windows: every Windows statement here is read or inferred.
- A real core: I started no emulator. V1, V2 and V3 were read, not run.
- Speed of a plain or split run on a real core.
- A real ffmpeg, beyond the one fast row that uses it.
- The whole suite.
- The live client's rarest case: a holder that dies in the middle of a message without closing the pipe.
