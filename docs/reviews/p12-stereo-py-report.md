# p12-stereo-py report (laz-1113, lane L3a)
Worktree .claude/worktrees/p12-stereo-py, branch p12-stereo-py from 4b9f05c. Logs: MAIN/runs/p12/stereo-py/ (fast.log, reds.log).
VERDICT: code and fast tier done and green; the emulator tier was NOT run (Mac lock held by p13-s1; the main loop told me to hand back and run it on the PC). No plan anchor contradicted.

## Commits
- 091d9a9 Emulator(stereo=), 3-path shot, right_eye(), Shot.right, touch refused, run --stereo, fast tests (test_p12_stereo_py.py, one case in test_cli.py)
- 65624aa tests/python/test_p12_stereo_py_live.py (3 emulator tests)
- b7e3878 USING 9 (right eye section), USING 974/987 signature and Shot, storage rows
- 8e6ab4e class default `_stereo = False` (the first fast run had 23 failures: test doubles built without __init__ read it)

## Gate lines
- fast suite (-m "not slow", -rs): `879 passed, 18 skipped, 172 deselected, 27 warnings in 369.38s (0:06:09)`; 0 failed. 17 SKIPPED lines in -rs output are listed in runs/p12/stereo-py/fast.log (Windows-only ones among them).
- NOT RUN: emulator tests, golden, right-eye colour check through Python.
  Run on the PC (or a Mac with the lock) in the worktree, LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<abs core>:
  `python3 -m pytest -q -p no:cacheprovider tests/python/test_p12_stereo_py_live.py` (3 tests; the first is the lane gate, right-eye colour 0x203060 via shot(), Shot.right, right_eye(), copy semantics, touch refused)
  `python3 -m pytest -q -p no:cacheprovider tests/python/test_p11_golden.py` (expect `1 passed`)
  The tests need build/testapp.3dsx with the stereo control hook (ABI 9 host build) and tests/stereo_check.py, check_testapp.py (exist in tree).

## Planted faults (fake-client tier, tests/python/test_p12_stereo_py.py, each reverted)
- shot returns 2 paths under stereo: RED (test_shot_returns_three_paths_under_stereo)
- right_eye() returns a view of the map: RED (test_right_eye_asks_for_a_raw_right_shot_and_returns_a_copy)
- touch accepted under stereo: RED (test_touch_is_refused_under_stereo)
- batch shots stay BOTH under stereo: RED (2 tests)
- stereo + options= clash accepted: RED (2 tests)
SURVIVED: none. The REDs were not repeated on the live tier (no emulator run).

## Files touched
python/libazahar/emulator.py (stereo=, STEREO_OPTIONS, right_eye, _shot_screens, _check_touch, shot, run, set_input, _result), results.py (Shot.right, default None, last field), _cli.py (--stereo, third path on `shot F:` line), docs/USING.md, docs/storage/in-use.tsv, tests/python/test_p12_stereo_py.py, test_p12_stereo_py_live.py, test_cli.py.
Join notes: _cli.py, USING (L3b adds 12c and mic flag near my --stereo/--motion lines), _worker.py NOT touched (no op needed: the existing shot/run ops carry the mask).

## Design notes
stereo=True appends citra_render_3d=side-by-side-full and citra_resolution_factor=2 after the profile; same keys in options= is ArgumentError. Touch (not Touch.up) refused in set_input and run inputs (iterators materialised first). The CLI input script goes through run(), so a script touch is refused too. Live holder (live.py) not changed (L4).

## Unproven
Everything on a real core: the colour check, the CLI --json `right` key, copy semantics on a real map, the golden. The 12% cost / 91-pixel numbers in USING are copied from the host report, not re-measured.

## Housekeeping
My `maclock.sh wait` process stopped (the lock stays with p13-s1, never taken by me). Worktree symlinks build-core, dl, vendor removed; worktree build/ copy remains until merge. No test SD images were made.
