# p12-app (laz-1200 L0) report

Lane: .claude/worktrees/p12-app, branch p12-app from main 7b491db. Mac lock taken at 21:54 and released after the gate. Output: runs/p12/app/ in MAIN (logs; boot and golden SD folders deleted).

## Commits
- c062e85 test-app hooks: `stereo` (gfxSet3D(true); 2D draws GFX_TOP/GFX_RIGHT on LAZ_BG_RIGHT_RGB 0x203060 with the four markers and no counter; 3D scene adds C2D_CreateScreenTarget(GFX_TOP, GFX_RIGHT), cleared to the right colour and marked with C3D_FrameDrawOn), `mic` (memalign 0x1000 x 0x30000, micInit, MICU_StartSampling(PCM16_SIGNED, MICU_SAMPLE_RATE_32730, 0, micGetSampleDataSize(), true); row `mic f= off= first= last= n=` every 10 frames, off = micGetLastSampleOffset(), first = sample 0, last = newest sample before off, n = non-zero samples; exit: MICU_StopSampling, micExit, free), `hooks=<list>` on the start line (fixed order cheatword,kbd,motion,stereo,mic; empty when none), host_test.c cases, storage rows.
- a1a3ba2 tests/testapp_log.py (parse_start, parse_mic with range check, hook_skip_reason, start_line), tests/stereo_check.py, tests/golden_diff.py, tests/python/test_p12_app.py (20 tests).
- 054df5f golden re-recorded; comment at test_p11_golden.py:30-35 updated; item Evidence line.

## Gate lines
- `make testapp`: builds (runs/p12/app/testapp-build.log); `make check && make && make test-host && make test-version`: all ok, "test-version ok".
- host_test: "host_test ok".
- fast suite `pytest -m "not slow" tests/python` with LAZ_REQUIRE_EMULATOR=1: "859 passed, 19 skipped, 155 deselected, 27 warnings in 416.30s" (0 failed).
- test_p11_golden.py with LAZ_REQUIRE_EMULATOR=1, LAZ_CORE=build-core dylib, against the new golden: "1 passed, 1 warning in 6.96s".
- golden_diff old vs new: "golden_diff: 0 forbidden differences; s= changed on 1 of 600 lines; start line hooks= added 1".

## Golden field by field
frames, shots, ticks, all four png_sha256 digests, line count (600) and 598 of 600 lines identical. Changed: line 0 (start) gained ` hooks=`; line 1 `f=1` s=4763563 -> s=4764757. Every later s= is identical.

## Planted faults
- RED1 right eye drawn in the left colour (stereo_check right BG = left BG): RED (1 failed).
- RED2a mic row prints off as n (record.c): RED (host_test "mic line format"). RED2b parser n range check removed: RED (2 failed).
- RED3a hooks list omits mic (control.c): RED (host_test "hooks list, one key"). RED3b skip rule ignores the list: RED (2 failed).
- RED4 golden compare tolerates k= changes: RED (1 failed).
All plants restored; tests green after.

## Boots (120 frames each, runs/p12/app/boots.log)
- none: `hooks=` empty, no mic rows.
- stereo (2d): `hooks=stereo`; left-eye check on both top shots passes (default render_3d=off shows only the left eye; the right eye is L1's).
- mic with citra_input_type=none: `hooks=mic`; rows `mic f=10..110 off=0 first=0 last=0 n=0` (11 rows).
- stereo + draw=3d: `mode=3d hooks=stereo`, scene3d init ok, 120 frames.

## Findings
- Plan inconsistency: "only s= may differ" cannot hold because commit 3 adds `hooks=` to the start line, which the golden keeps. golden_diff.py allows exactly that token and s=; everything else fails.
- Commits 1-3 are one commit (c062e85) and 4 is one commit, not five: the edits share main.c, record.c and control.c.
- In the 3D scene the right target is cleared and marked for transfer but carries no markers (as the plan says); stereo_check has `--no-markers` for it.
- A fresh worktree needs `build-core` and `dl`, `vendor` links and LAZ_CORE=<abs dylib>; without LAZ_CORE the host_paths fixture looks only in dl/lazpy-core and fails under REQUIRE.
- Machine load was 83-86 during the boots (other sessions). docs/hours.tsv row not written (main loop books it).
- If phase 11 lanes change the golden, re-run: `python3 -I tests/golden_diff.py runs/p12/app/p11-golden.old.json tests/data/p11-golden.json` plus the golden test.
