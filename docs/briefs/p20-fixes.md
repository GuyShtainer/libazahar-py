# laz-2000: the fixes of the as-built review (two lanes, F1 and F2)

Findings, with how each was reproduced and its fix: `docs/reviews/p20-asbuilt-review.md` (read your findings there; line numbers are of e869fd4a). All are accepted.
Rules: `docs/map/rules.md`. Python rules: `~/.claude/python-golden-rules.md`. Commands: `docs/map/runners.md`.
You work in your own worktree, on your own branch, made from `p20`. Read this brief and the review by their absolute paths in the main checkout.
No emulator, no `make`, no PC, no push, no agents of your own. Touch only your lane's files. Small commits, one per finding or close group, message ends with
`Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>`. Never `git stash`, never `git add -A`.
Tests (Guy 2026-12-24): only necessary ones, one input per code path. Every fix gets one row that is RED on the old code; show the red line and the green line.
Run only the test files you touch: `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" <files>`.
At the end `python3 -I tools/docs_check.py`. Report: `/tmp/libazahar-py-p20-<lane>-report.md` (commits, test lines word for word, planted faults, what differs from the
review's fix and why, unproven, text for USING if a behaviour changed). Hand back in about 12 lines.

## F1: the recorder (`_record.py`, `_apng.py`, `tests/python/test_p20_record.py` and `test_p20_apng.py`, or whatever these are called on p20)
S1, S2, S3, S4, and NIT 2 (the recorder's half: `_fail` keeps the error and `stop()` raises it), 4 (the `_picture()` half: inside the guarded part), 5, 7, 8.
- S2 with NIT 8: a finished film is never deleted because a rename failed; the error names the kept file. Rename the WAV first, or put the PNG back: say which you chose.
- S4: the count, as the review's fix says; `every=1` must give the same bytes as before.
- NIT 5: a name without a folder is looked up on `PATH` (`shutil.which`); one with a folder is taken as it is.
- NIT 4's other half (`record()` refuses a resolution factor it cannot film) sits in `emulator.py`: put the check in a small function in `_record.py` that takes the
  options, and write in the report the one line the main session adds. Do not edit `emulator.py`.

## F2: the splitter and the small ones (`_split.py`, `_hooks.py`, `_freeze.py`, `client.py` if NIT 1 needs its flag, their tests, `test_p20_doctor*`)
S5, and NIT 1, 2 (the splitter's half: a hook error is not lost when the run failed too; chain it, the run's own error stays the one raised), 3, 6, 9,
11 (`on_save_written` skips `PermissionError` of `lstat`; the watch-list difference: docs text only).
- S5: sort once, stable, and find each part with `bisect`. One row for the order of two inputs on one frame; no timing row.
- NIT 1: skip `audio_stop` only when a request really was interrupted. A row for `SystemExit` with `audio=True`.
- The public `on_stop` and `stop_run()` get one row each through the public calls.
- Trim: U4c's reply becomes 3 whole frames plus the open one; of the three failing Restart Manager calls keep `RmStartSession` and `RmGetList`.
