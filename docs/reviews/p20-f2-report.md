# p20 lane F2 (laz-2000): splitter and small fixes

Branch p20-f2, on 62bd80b9. Not merged, not pushed.

## Commits
- 8d08b58d NIT 6: key names stripped; an empty name ("A+", "") says "empty key name in ..."
- 9f9c9786 NIT 11: on_save_written skips a PermissionError of lstat (win32 only)
- e45c30f1 trim: RmRegisterResources row dropped
- 40804cf3 S5, NIT 1, 2, 3, 9; rows for on_stop and stop_run; U4c trimmed

## Tests
Command: pytest -q -rs -m "not slow" tests/python/test_p20_{split,hooks,freeze,doctor}.py
GREEN:
=========================== short test summary info ============================
SKIPPED [1] tests/python/test_p20_doctor.py:43: needs Windows: the Restart Manager
29 passed, 1 skipped in 4.93s
Also green before the commits: test_client.py with those four (41 passed, 2 skipped); test_p20_record.py + test_audio.py (22 passed).
docs_check: all PASS, rc 0.

RED on the old code (new rows, old python/): "6 failed, 23 passed, 1 skipped"
- NIT 2  test_u4a_a_raising_cutter: assert 'None' == 'end'
- NIT 1  test_u4d_system_exit_...: assert ['audio_start', 'run'] == ['audio_start... 'audio_stop']
- NIT 3  test_u4m_...: assert [('not a RunResult', None, 0)] == [(None, None, 0)]
- NIT 9  test_u4n_...: assert [('run_ended', None, None, 0)] == []
- NIT 11 test_u13_a_file_that_lstat_...: HostError: cannot read the SD folder ...: delete pending
- NIT 6  test_u10_key_names_...: ArgumentError: unknown key 'A '

## Planted faults (each row turned red, code restored)
- u4j, no sort: ArgumentError: input frame 5 is outside 1..3
- u4j, one frame's order reversed: [[2, 1024], [2, 1]] == [[2, 1024], [2, 2]]
- U1, bisect off by one: [(0,'a'),(1,'b'),(1,'d')] == [(1,'b'),(1,'d')]
- u4k, on_stop also on "frames": extra result
- u4l, stop_run does nothing: (10, 'frames') == (3, 'callback')
- U4d Ctrl-C, reply_pending never set: audio_stop sent

## S5
No behaviour change, so its order row (u4j) is a guard: green on old code, red on the planted faults. No timing row. One-off measure of slice_inputs alone, one call per frame: 8,000 in 0.005 s, 20,000 in 0.012 s (review: 6.2 s, 29.7 s).
RunResult-per-part memory (about 370 bytes a frame) is left as it was.

## Differences from the review / brief
- NIT 11: PermissionError is skipped only on win32; elsewhere it still raises HostError.
- NIT 6: besides stripping, an empty name got its own message.
- NIT 2: the later error goes to the END of the run error's cause/context chain, so nothing already chained is replaced. The guest_error + hook error path is unchanged (hook error raised, guest error as context).
- U4d (Ctrl-C) now interrupts with the reply unread; before it raised after the reply was read, which the new flag rightly calls not interrupted.
- U4c trim: with 3 whole frames + open, no cut is reached, so at_cut(stopped=True) is no longer asserted anywhere in test_p20_split.py.

## Unproven
No real core, no real host, nothing on Windows (NIT 11 is faked with sys.platform and os.lstat). Whole suite not run.
The merge with F1 is untried: F1's stop() re-raising a kept error is independent of the chaining here.

## For the main session
- docs/storage/in-use.tsv needs a row for /tmp/libazahar-py-p20-f2-report.md (not edited by this lane).
- USING, watch list (NIT 11, docs only), suggested text: "A watch list too big for the host's row area is refused when the run is one batch, but may be accepted when callbacks, a freeze or a recording split the run."
- USING/notes, if wanted: "press() and release() allow spaces around + ('A + B'). An error raised by on_stop or a recording at the end of a run that already failed is chained to the run's error."
