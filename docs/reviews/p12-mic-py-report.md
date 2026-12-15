# p12-mic-py (laz-1114 L3b) report. Branch p12-mic-py, worktree .claude/worktrees/p12-mic-py, from main 4b9f05c.
Verdict: code, unit tests, docs done and committed; the emulator gate was NOT run (Mac lock held by p13-s1 the whole time; coordinator told me to hand back). Run it on the PC.

## Commits (lane only)
- d5756b3 WAV reader, Emulator(mic=), set_mic, mic_info, worker ops, run --mic, MicInfo
- 85e3bb8 one cap formula (_out_count) for the reader, test fix
- 5231216 USING 12c, tests/python/test_p12_mic_py_live.py
- d5cf1a5 MicInfo in test_api PUBLIC_NAMES snapshot

## Gate lines
- new unit file: "29 passed" (tests/python/test_p12_mic_py.py, no emulator)
- fast suite (log runs/p12/mic-py/fast.log, run before the last commit): "2 failed, 890 passed, 19 skipped, 172 deselected, 27 warnings in 409.16s". The 2 failures: test_api.py::test_all_snapshot (MicInfo not in PUBLIC_NAMES; fixed in d5cf1a5) and test_client.py::test_segv_is_host_crashed_within_a_second (death-to-raise 3.16 s under Mac load 320-345; flaky timing, passes on rerun). After the fix: test_api + test_client rerun "17 passed, 8 skipped". The full suite was not rerun after the fix.
- docs_check.py: all PASS.
- emulator tests: NOT RUN.

## Planted faults (unit, runs/p12/mic-py/red-unit.log), each reverted
- stereo read from left channel only: RED (1 failed)
- resample drops the last sample: RED (2 failed)
- 8-bit read as signed: RED (1 failed)
- 24-bit accepted: RED (1 failed)
- 8 MiB + 1 sample accepted (cap + 2 bytes): RED (1 failed). Note: a first plant on a second, redundant cap check in _resample SURVIVED; I removed the redundancy (one _out_count formula used for the cap and the resample).
- set_mic without mic= accepted: RED (1 failed)

## To run on the PC (needs build/testapp.3dsx, libazhost ABI 9, our core, LAZ_REQUIRE_EMULATOR=1, LAZ_CORE=<abs core>)
    LAZ_P12_MIC_OUT=<dir> LAZ_REQUIRE_EMULATOR=1 python3 -m pytest -q -rs -p no:cacheprovider tests/python/test_p12_mic_py_live.py
    LAZ_REQUIRE_EMULATOR=1 python3 -m pytest -q -p no:cacheprovider tests/python/test_p11_golden.py     # expect 1 passed
test_p12_mic_py_live.py has 3 tests: ramp WAV (per frame 86..88, mean in-chunk step 1.40..1.53, no jumps, two runs identical incl. hash, mic_info state 1 and bytes 400000); set_mic restarts (delivered 0 right after) and set_mic(None) gives bytes 0; set_mic without mic= is ArgumentError and a default boot has bytes 0. It is UNRUN: its buffer search (memory.search of the ramp head, domain heap, align 4096, found exactly once) and its control file (testapp_log.write_control, mic=1, via sd_seed) are untested guesses copied from tests/mic_gate.c; main's b8d4779 changes may need a matching tweak. This test also needs the PC's memory domain "heap" and Windows-safe paths (none known to break).

## Files touched (main loop joins shared ones)
python/libazahar/: _wav.py (reader, MIC_MAX_BYTES), emulator.py (mic= kwarg after motion, set_mic, mic_info, class attrs _mic/_mic_boot, MIC_OPTION), _worker.py (_op_start args[8], ops mic_feed/mic_info), _host.py (2 prototypes), _cli.py (--mic after --motion), results.py (MicInfo), __init__.py (MicInfo export).
docs/USING.md (new 12c; run line, Emulator signature, API bullet). tests/python/test_p12_mic_py.py, test_p12_mic_py_live.py (new), test_api.py (1 name).
Did NOT touch tests/mic_gate.c or test_p12_mic_host.py. Shared-file joins: _cli.py (next to --stereo), emulator.py kwargs (next to stereo=), USING (next to L3a's section 9), __init__.py/test_api names.

## Unproven
Emulator(mic=) on the real host/core; the 87/frame slope through the Python path; two-run equality; set_mic effect in the guest; reset/load restarts through Python; Windows. mic_info/set_mic ops are tested against a fake lib only. Live holder (--mic for live start) is L4.

## Housekeeping
Links build-core, dl, vendor and the copied build/ removed from the worktree. Worktree and runs/p12/mic-py (fast.log, red-unit.log) left; no storage-map rows added (main read-only). My three maclock wait processes stopped; I never held the lock. The remaining "maclock wait p12-mic" processes belong to another lane.
