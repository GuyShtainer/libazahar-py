# lane p12-fix (laz-1200 F) report
Verdict: all 7 steps done, gate green. Branch p12-fix, worktree .claude/worktrees/p12-fix. Commits on top of cbe6cbd:
7d1af63 F1 docs S1-S3 + live assert; fb7b7eb F2 S4 block WAV; 9e653a4 F3 N1; d157aa0 F4 N2; 808df90 F5 N3; ecb99e3 F6 N4; 8a44e23 F7 N5.
Gate lines: `test-host: 308271 checks, 0 failed` (make check && make && make test-host all rc 0);
fast `1001 passed, 22 skipped, 184 deselected` (0 failed); live under Mac lock, LAZ_REQUIRE_EMULATOR=1: stereo_py_live+mic_py_live+live_live `7 passed`; new N4 azhost tests `3 passed`.
Logs: runs/p12/fix/ (gate1.log, fast.log, live.log, n4.log).
Planted faults: S4 seam off-by-one RED (45 failed); N1 clean-keep removed RED; N1 drift caveat removed RED; N2 session.json-only check RED (3 failed); N2 start no-stop RED; N4 stereo/frontend detection removed RED (2 failed). None survived (one first N1 attempt survived because live.clean() skips in-process fake holder folders; test now calls _clean_one directly and goes RED).
S4 numbers (87 s, 192 kHz stereo, loaded Mac, load ~60): 16-bit old +275 MB / 10.6 s, new +23 MB / 10.3 s; 8-bit old +332 MB / 20.4 s, new +25 MB / 11.0 s; output sha identical old vs new.
Notes: N2 reads the holder's ready.json (a holder still booting has none: no check, start() covers waited starts). The old test that hand-edited session.json now edits ready.json. N4: stereo/frontend are tracked in azhost_main.c by the last citra_render_3d / citra_input_type set (--opt or profile), since azh_g is not linked into azhost. HOST-API mouse_tracker.cpp:74-81 (Azahar source) kept.
Setup: tests' host_paths ignore LAZ_TESTAPP, so I symlinked build/testapp.3dsx and .elf in the worktree (ignored build dir) to MAIN's.
Unproven: PC runs (D3); live tests ran on a heavily loaded Mac. Mac lock released. Hours/status item files not touched (brief did not ask).
