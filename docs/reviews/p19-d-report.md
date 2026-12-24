# Lane D, phase 19 (2026-12-24)
Commit: 3ccdaae7 on p19-d (STATUS.md, docs/USING.md, python/libazahar/_cli.py, live.py). Ready to merge.

Tests (worktree python, published host):
- test_cli.py, test_live_cli.py, test_info_cmd.py with -m "not slow": "78 passed, 3 deselected, 3 warnings in 40.75s" (LoadWarning: load 103.7)
- tools/docs_check.py: PASS numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images; rc 0
- The first, wide fast-test run hung in test_live_recipe.py::test_after_load_state_the_default_is_segment_2 (socket peer dead); the main loop ended it and files it. Its results are not counted.

M4 (core 0451569ebd73, host 20596f0bf419, under the Mac lock; script runs/p19/cxi/d/check.py, python3 -P from MAIN):
- green: "PASS: 5 of 5 pictures equal (.3dsx draw=3d against .cxi draw=3d)", rc 0
- planted: "FAIL: 0 of 5 pictures equal (.3dsx draw=3d against .cxi draw=2d)", rc 1: the draw=2d pictures are different
- CLI `python3 -m libazahar run testapp.cia --frames 60`: rc 3, "BootError: Failed to obtain loader for the specified ROM."
- Boots: three that ran (3dsx 3d, cxi 3d, cxi 2d) plus the refused .cia load.
- A first attempt used python3 -I, which hides pytest (imported by d_helpers): both script runs stopped at the import and booted nothing; that rc 1 was not the planted RED.

Open:
- Windows not tried for M4.
- runs/p19/cxi/d/ (logs, JSON, check.py) has no row in docs/storage/in-use.tsv from me (main loop's).
- docs/research/cxi-boot.md not extended with these two lines (not in my files).
