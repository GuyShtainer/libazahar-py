# Phase 26 lane V (laz-2600): live rows on the real core

Verdict: 13 of 14 rows green, 1 red (test_v3_log: the 3D slider arrives one frame late). Row kept strict. All 4 planted faults RED.

## Commit (branch p26-v, not pushed)
96f196f9 test(p26): live rows V1 to V5 on the real core, and the film / save_dir row
- tests/python/test_p26_live.py (new)
- tests/python/test_run_replay_flags.py (+ test_record_makes_the_film_and_json_names_save_dir; no emulator)
- tests/python/fakeemu.py: FakeRecording got __enter__/__exit__ (outside the lane's file list; test helper only)
No product file changed.

Core: runs/p25/devcore-mac/build-core/azahar_lazpy_libretro.dylib, sha256 ca228622d8e6f39d..., read only.

## Gate lines, word for word
Full live file (green3.log): `================== 1 failed, 13 passed, 3 warnings in 25.90s ===================`
  `E       AssertionError: first frame after the set is 59; wrong lines: [('59', '1', '0')]`
  `v5: drained 0, rest 0, clipped 0, voices [0, 1]`
Emulator-free (test_run_replay_flags.py + test_live*.py): `221 passed, 26 skipped in 203.68s (0:03:23)`
docs_check: rc=0 (all PASS), run again after the commit
`status_check: OK: 148 status files, 786 ledger rows each claimed once, entry file and page current`
`map_check: OK: 160 files read, 29 top-level entries and 39 scripts covered, generated lists current`

## Planted faults (one run of the row each, file restored with git checkout; green again in green3.log)
1 target turned the other way (_textures.upright) -> test_v1_target RED:
  `E       AssertionError: the colour target differs from the screen inside [(280, 184, 32, 16), (316, 184, 32, 16), ...`
2 set-at one frame late (_live_holder._note_change) -> test_v4_replay RED:
  `first difference (live, replay): ('sys f=59 shell=1 batt=1 ... slider=0 ...', 'sys f=59 shell=1 batt=5 ...')`
3 back leaves the lid's line (_live_recipe.cut_entries) -> test_v4_replay RED:
  `first difference (live, replay): ('sys f=119 shell=1 ...', 'sys f=119 shell=0 ...'); 297 and 240 lines`
4 mix pass without the load (_stems._passes) -> test_v5_stems RED:
  `E        +  where 12118 = Stems(... files={0: ..., 1: ...}, rest=12118, clipped=0).rest`
Green again: `test_v1_target PASSED`, `test_v4_replay PASSED`, v5 stems rest 0 (test_v5_after PASSED; the v5_stems PASSED line is split by its print).

## Finding F1: slider shows one frame after battery
`set battery=1 slider=0.5` (recipe: both `--set 61:...`). App log: f=59 (session frame 61) batt=1 slider=0; f=60 slider=500.
Every other line is right, battery included. The app's counter runs 2 behind the session's (last line f=148 at frame 150).
Red twice the same way (green1.log, green2.log, then green3.log). Logs: MAIN/runs/p26/v/green1.log, green2.log,
green3.log; app log MAIN/runs/p26/v/live/v3/log.txt.
Likely cause (read from the patches, not measured): lazpy_slider (core patch 0032) only sets Settings factor_3d;
the guest's shared page gets it at the next HID pad tick (234 Hz), and the once-per-VBlank pad write of patch 0012
leaves the slider out. So a program reading right after VBlank sees the old value. Battery is written to the shared
page at once. Phase 25's L1 reads only some frames later, so it could not show this.
Choices for main: (a) patch 0032 writes the shared page and HID memory inside lazpy_slider (new core build; not in
this lane's files), or (b) state in the contract that the slider reaches the app one frame later and change the row.
It also affects `run --set` and Python set_slider, not only sessions (inference).

## The three points the fake could not show
- `live textures` before watch on: exit 2 with "switch it on first" text (test_v3_unwatched PASSED).
- `status` after `back`: battery 1, slider 0.5, lid open (test_v3_status PASSED).
- Real rewind points: the recipe had no drain lines; the V4 replay equals the live log and the last picture exactly.

## Test notes
test_v3_lid was split out of test_v3_log so the lid check still runs while the slider assert fails.

## Boots
The five-row run takes 5 boots. In all this lane started the core 17 times: green1 5, the V3 rerun 1, faults 6
(faults 2 and 3 need V3 and V4), final green 5. No screenshot kept, no limit raised. Mac lock released each time
(maclock status: free). No window.

## Unproven
Slider on the first frame (F1); a drained rewind point on the real core (none occurred); backtrace and patch/mods
through a session on the real core; D24/D24S8, cube and shadow textures; Windows, Linux, real hardware.

## For main
- Add docs/storage/in-use.tsv rows: runs/p26/v (logs, live.sh, faults.sh, run folders) and this report
  (MAIN was read-only for this lane apart from runs/p26/v).
- Status item laz-2600 and hours.tsv not touched.
