# laz-2000: phase 20 plan, report

Plan: `docs/plans/phase-20.md` (198 lines, rev 1, not reviewed, not committed).

## Checked by reading
- `python/libazahar/`: `emulator.py` (run, states, close, boot), `_worker.py`, `_client.py`, `_cfg.py`, `inputs.py`, `results.py`, `wireless.py`, `_slots.py`, `_cli.py` (doctor), `images.py`, `_wav.py`, `errors.py`.
- `host/`: `run.c` (stop order, batch loop), `match.c`, `mem.c` (watch rows, flags), `log.c`, `audio.c`, `guestdev.c`.
- Core patches 0001 (memory write), 0012 (exact inputs), 0020 (watch hook): the text only.
- Azahar source: birthday block 0xA0001 is 2 bytes, default 7 November (`cfg_defaults.cpp:42,84`). An existing config file in `runs/` holds `0B 07` in the row itself.
- `testapp` and `testapp-tone` sources; the test helpers; `docs/hours.tsv`; phase 19's plan (M3, lane D).

## Measured (Mac, nice 15, synthetic 400x480 noise, 120 frames, no emulator)
- ffmpeg 8.1.2, default codecs: mp4 4 ms a frame, mkv 3, mov 6, webm 42. Raw pipe, then a second pass that joins a WAV: exit 0 for all four; mp4 has 120 frames, 2.0056 s, h264 + aac.
- zlib level 1 on noise: 12.9 ms and 768 KB a frame.
- The Mac's load was not checked, so these are rough. The runs took about 10 seconds near 19:55; discard any phase 19 timing taken then.
- Scripts and clips are in the session scratchpad, folder `ff`.

## Not checked
- That a freeze write does not trip a watchpoint: read in the patches, not run.
- That a split run equals an unsplit one for every field: shown on record for sound only. The plan's row 1 is the proof.
- That exact inputs do not change at a cut: inferred.
- That Restart Manager names the holder of a file opened with share mode 0. Fallback in the plan.
- Whether the Windows PC has ffmpeg.
- That the app's debug prints reach `host.log` at `LAZ_LOG_LEVEL=debug`: inferred from code and from their absence in info logs.
- Lane hours are guesses; only the phase total has a basis.

## For the main session
- Phase 19's lane D must merge before S0 (USING.md, _cli.py).
- Add a row for this file to `docs/storage/in-use.tsv`.
- `docs/STATUS.md` and `CHANGELOG`, named in the brief, do not exist; the plan uses `STATUS.md` and `docs/release-notes/`.
