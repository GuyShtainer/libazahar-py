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

## Revision

Rev 2 of `docs/plans/phase-20.md`, after `docs/reviews/p20-review.md`. All 28 findings are taken; none was found wrong in the code. "Changed" means: taken, but done another way than the review proposed.
Read only: no build, no boot, no test was run. `map_check.py` OK, `docs_check.py` PASS.

| Finding | Answer | Where |
|---|---|---|
| B1 | taken: `Cutter.changed`, `Part.held`, a table of 11 kinds with arguments and call sites | section 2, S0, U4h |
| B2 | taken: `run_quietly`. Added: no `audio=True`, and `StateError` while a capture is on, or its frames would land in the recording's sound | section 2, U4h |
| B3 | taken: `at_cut(frame, stopped)` | section 2, U4c |
| B4 | taken: silence in the gaps, worker op `audio_count`, also for `step()` and lost sound. The mp4 check (U9) needs no boot | 1, 2, steps 1.1 and 2.3, U8, U9, V3 |
| S1, S2 | taken: `run(13)` first; the cut frames are noted and checked | V1 |
| S3 | changed: 8 frames instead of 60, and the host's own shot is the reference, not a second raw picture | V2 |
| S4 | taken for 1.2 (U4g) and 4.3 (U11). 6.2 changed: a unit test with real files (U13) instead of the live row | section 5 |
| S5, S6, S7, S8, S9 | taken | sections 1 and 2; U4d, order of the loop, U2, U4a and c |
| S10 | taken; listed as a choice for the owner | section 1, step 3.2, U10 |
| S11 | taken, 31 frames instead of 60 (the app logs the word every 30) | V2 |
| S12, S13 | taken | U6, U7 |
| S14 | taken, also in section 6 of the phase 19 plan (one clause) | section 4 |
| S15 | taken by pointing. The M3 pass rule itself stands in section 3 of that plan, so sections 3 and 7 are named | sections 1 and 4 |
| S16 | taken: the request bytes are the gate. Timing changed from 10 boots to 2, five rounds inside one boot | U5, V4 |
| S17 | taken | Size, U4e, U4f |
| N1 to N7 | taken | S0; known differences; merge table; docs; main session's list; merge table; stop-text row |

Found while revising: L1 cannot use `on_frame` or `press` in its live row, because L6 and L3 build them at the same time. V1 uses a small Cutter of its own.

Tests cut or merged (rev 1 row numbers): 1's tone pair into V3; 2 from 10 boots to 2; 3 into V1; 5, 6 and 8's picture into one boot (V2); 7 needs no boot (U9); 9's name part cut (an old live test proves the same field), its birthday in V2;
10 live cut (U11 shows it); 4, 11, 12 stay as U4, U7, U12. Lanes L2b, L3b and L6b became one lane, LV, because their rows share a boot.
Totals: live rows 9 to 4. Mac 24 to 7 boots, about 16,800 to 2,460 frames. PC 13 to 4 boots, 1,650 to 265 frames. These are counts from the plan, not measurements. Rows without a boot: 13; rev 1 had most of them in its step table.
Both counts leave out the reruns with a planted fault.

Not checked: that the app's debug prints reach `host.log` at debug level, that a freeze write does not trip a watchpoint, that `KeyboardInterrupt` leaves only `close()` useful, the Restart Manager on a file with share mode 0. V2, U4d and U12 show them, or the plan marks them [I].
The plan is 251 lines, over the brief's 200, because the interface is now written out in full.
