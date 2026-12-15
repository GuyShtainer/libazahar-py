# p12-stereo-host report (laz-1113, lane L1)

Worktree .claude/worktrees/p12-stereo-host, branch p12-stereo-host from main fa91764. Run output: MAIN/runs/p12/stereo-host/ (logs, gate/ PNGs; SD images deleted).
VERDICT: PASS. No plan anchor contradicted.

## Commits (5, all on the branch)
- 3aa019b pure crop: modes AZH_CROP_DEFAULT / AZH_CROP_SBS_FULL, right rect, azh_crop_mode_parse (allow-list), tests/host/test_crop.c, test_rawcopy call updated, storage rows
- ca53e09 host: mode read once in azh_boot (new azh_opts_peek), AZH_SCREEN_RIGHT=4 / ALL=7, azh_screens_check (1..7, RIGHT needs stereo, raw RIGHT alone), `_right.png`, raw right eye into the map's top slot, raw check is now "top rect 400x240", azhost CLI adds the right PNG to each --shot when --opt citra_render_3d=side-by-side-full is given
- f94331a ABI 9 (azhost.h), python/libazahar/_abi.py mirror (version 9 + two constants), HOST-API.md "ABI 9" section, layout rows, old "== 8" asserts moved to 9
- 568dde9 tests/python/test_stereo_host_live.py (11 emulator tests)
- 30d17a4 test_memory.py layout row count 172 -> 174

## Gate lines (word for word)
- make check: `analyze host/watch.c` ... `check rc=0`; make: `make rc=0`
- `test-host: 308113 checks, 0 failed` ; `test-savedrain: 0 failed`
- `test-version ok`
- fast suite (-m "not slow", tests/python): `860 passed, 21 skipped, 166 deselected, 27 warnings in 283.93s` (0 failed; the first run had 1 failed, test_memory n_fields 172 vs 174, fixed in 30d17a4; skip count moved 20 -> 21 between the two runs, reasons not shown because the run had no -rs; the layout test passes alone)
- live host test: `11 passed, 12 warnings in 17.45s` (restored tree: `11 passed, 12 warnings in 15.04s`)
- golden: tests/python/test_p11_golden.py with LAZ_REQUIRE_EMULATOR=1 and LAZ_CORE set: `1 passed, 1 warning in 5.50s` (default run unchanged)

## Planted faults (all RED, removed, tree clean after each; host tests rm'd the binary each time because make's 1 s timestamp missed a rebuild once)
Host unit tests (test_crop.c): crop ignores the mode: 6 FAIL; right rect off by one (x 401): 2 FAIL; anaglyph accepted: 1 FAIL ("anaglyph refused").
Live test (reds.summary): crop-ignores-mode RED (HostError "unexpected frame size 800x960"); right-off-by-one RED (stereo_check right: marker corner colours wrong); anaglyph-accepted RED (DID NOT RAISE at boot); azh_shot still refuses 4 RED (ArgumentError "azh_shot: screens must be 1, 2 or 3"); RAW RIGHT+TOP accepted RED (DID NOT RAISE). Restored tree: 11 passed.
CLI gate plant (stereo treated as the default layout): azhost rc=6, no right PNG, top shot 800x480 ("expected 400x240"): RED. SURVIVED: none.

## Measured (CLI shots at frame 300, runs/p12/stereo-host/gate/)
- Crop rects: left (0,240,400,240), right (400,240,400,240), bottom (40,480,320,240); frame 800x960 only (other sizes refused). Same as S2.
- 2D: stereo_check left on _top.png ok (markers at the rect corners), right on _right.png ok; stereo top vs factor-1 top: 0 differing pixels; bottom: 0.
- 3D: right eye colour ok (--no-markers); bottom 0 differing pixels; top 91 of 96000 differ from factor-1 (decimated 2x render, not a rule).
- Counter box: I chose to EXCLUDE it (x184..214, y118..122) in the right-eye equality check (test_stereo_host_live.py); no app change, so the golden needed no re-check. The right eye equals the factor-1 top apart from the background colour and that box.
- Touch: not touched (host does no touch work); S2's stale-139 result stands.
- Cost (S2, for USING, decides nothing): about +12% frame time at factor 2 stereo on the 3D scene at load 48-50, no reliable RSS premium (250 MB run-to-run swing).

## Findings
- Factor 2 default (non-stereo) raw shots stay refused ("raw shots need a 400x240 top screen"); stereo raw works (top = left eye).
- Stereo needs citra_resolution_factor=2, refused at azh_boot otherwise (extra rule, AZH_E_ARG); other render modes refused at azh_boot with AZH_E_ARG (allow-list); the host refusal text names both allowed values only via the HOST-API doc and the message "supports only off and side-by-side-full".
- CLI: stereo detection for the right PNG looks at --opt only (a profile file that sets side-by-side-full does not add the right PNG; the host call still works). --raw-shot stays BOTH.
- ABI line: 9 in host/azhost.h and python _abi.py; L2 also bumps it (one-line conflict). Tests with "== 8" (test_abi.py, test_memory.py, test_reset_probe.py, test_raw_state.py, tests/host/test_motion.c) changed to 9; L2 will touch the same lines.
- No new exports (libazhost.exports/.def unchanged): ABI 9 here adds constants only. n_fields 172 -> 174.
- Not done (out of lane): Python Emulator(stereo=), right_eye(), CLI --stereo, USING text, live protocol 5 (L3a); item file move (main loop); progress/handoff not edited.
- Hand-back state: git-ignored symlinks build-core, dl, vendor removed from the worktree; worktree build/ (copy of testapp.3dsx plus host build) remains until the lane merges.
