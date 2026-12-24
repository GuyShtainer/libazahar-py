# Lane F1 of laz-2000 (the recorder). Branch p20-f1, from 62bd80b9. Not pushed, not merged.

## Commits
- 94175fd4 S1, NIT 2 (recorder half): abort() never raises OSError, temporaries always unlinked; _fail keeps the error, stop() raises it
- ca9aca73 S2, S3, NIT 8: failed rename keeps the finished film; the join ffmpeg is killed and reaped by abort()
- 1479f1c1 S4: sample count with `every` above 1
- 9622bebb NIT 5, NIT 7: bare ffmpeg name on PATH; no .stderr left when ffmpeg cannot start
- a1c8ffd5 NIT 4: _picture() inside the guarded part; check_resolution()
Files: python/libazahar/_record.py, _apng.py, tests/python/test_p20_record.py.

## The one line for the main session (emulator.py, NOT edited by me)
In `Emulator._boot`, right after `lazpy_pairs = _read_profile(lazpy_file) if lazpy_file is not None else []`:
        self._option_pairs = lazpy_pairs + pairs        # record() reads it: _record.check_resolution
Until it is there, record() does not refuse the factor early (getattr default ()); the first cut then ends the recording with a HostError (guarded part), run() raises once and later runs work.

## Red on old code (each shown before its fix)
- S1: `FAILED ...test_a_full_disk_is_a_host_error_and_leaves_nothing[.part.png]` and `[.sound.wav]` : `E       OSError: [Errno 28] No space left on device`
- NIT 2: `FAILED ...test_u7_a_bad_encoder_is_an_error_within_the_limit[dies-...]` and `[stuck-...]` : `E           Failed: DID NOT RAISE HostError`
- S2/NIT 8: `FAILED ...test_a_failed_last_rename_keeps_the_finished_film[clip.mp4-...]`, `[...clip.wav...]`, `[...clip.png-clip.png...]` : `Expected regex: 'open in a player.*kept as'` / `Actual message: 'the recording failed: [Errno 13] it is open in a player'`
- S3: `FAILED ...test_ctrl_c_while_the_sound_is_joined_leaves_no_ffmpeg` : `E           AssertionError: assert (None is not None)` (returncode: the join still ran)
- S4: `...comes_and_goes...[10]` : `E           assert 54703 <= (2 * 547)`; `[2]` : `E           assert 10942 <= (2 * 547)`
- NIT 5: `test_a_bare_ffmpeg_name_is_looked_up_on_path` : `HostError: record(): .../p20-f1/myff is not a program`
- NIT 7: `test_an_ffmpeg_that_cannot_start_leaves_nothing` : left `work/record-86ea9372.stderr`
- NIT 4: `test_a_picture_that_cannot_be_taken_ends_the_recording` : `Actual message: 'raw shots need a 400x240 top screen'`; `test_a_resolution_factor_that_cannot_be_filmed_is_refused` : `E       Failed: DID NOT RAISE ArgumentError`
## Green (last run, test_p20_record.py + test_p20_apng.py)
`20 passed in 7.79s` (no skips, so the real-ffmpeg row ran). tools/docs_check.py: 8 PASS.
Planted faults: none beyond the red-on-old runs.

## Differs from the review's fix
- NIT 8: chose "the WAV is renamed first". If the WAV rename fails nothing has changed. If the PNG rename then fails, the new WAV has its name and the PNG stays under its temporary name; the error names both.
- S4: the shortfall ADDS UP across looks (silence once it passes 1.5 frames), not per look: per look, `every=2` loses up to one frame at each sound and never corrects (row [2]). Looks one frame apart are not counted, so every=1 gives the same bytes (U8 exact row unchanged and passing). A surplus is remembered only up to 1.5 frames.
- NIT 5: not shutil.which: the module's own PATH search (absolute entries only), since which() also looks in the current folder on Windows.
- NIT 2: stop() raises the kept error once, also when run() already raised it; a `with` block whose own error is that same one does not warn it again.
- NIT 4: an error of a dead worker is not turned into a recording failure, so the frames so far are still kept.
- The U7 row gained the second stop() raise (NIT 2).

## Unproven
Windows; a real core (sample counts per look, the check_resolution line, whether stereo still films); a real Ctrl-C from a terminal; a really full disk (faked at the file object).

## Text for USING section 12j (not edited)
- Replace the "ffmpeg dies ..." bullet's end with: "`run` raises `HostError` and `stop()` says it once more. A full disk does the same."
- Add: "If only the last rename fails (an old film open in a player), the finished film is kept as `<name>.lazpy-*` and the error names it. The `.wav` takes its name before the `.png`."
- Add: "A name without a folder (`ffmpeg=\"ffmpeg\"`) is looked up on `PATH`."
- "Sound stays in step with the picture": add "With `every` above 1 a short silence may be placed up to `every` frames early or late; the length stays right."
- Add (once the emulator.py line is in): "A `citra_resolution_factor` other than 1 without `stereo=True` is refused (`ArgumentError`)."
