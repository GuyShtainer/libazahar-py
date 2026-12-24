# laz-2000 lane L6 (callbacks), step 6.1, row U13
Worktree .claude/worktrees/p20-l6, branch p20-l6. Commit 4d3b0f90 (python/libazahar/_hooks.py, tests/python/test_p20_hooks.py). Not pushed, not merged.

## Tests (Mac, fake emulator, real files, no boot)
- test_p20_hooks.py: "2 passed in 0.66s"
- planted fault 1 (hand out half a line): RED "assert ['[debug] half '] == []", "1 failed, 1 passed in 0.27s"; undone "2 passed in 0.28s"
- planted fault 2 (base list not taken again at run start): RED "assert ['seed.txt'] == []", "1 failed, 1 passed in 0.22s"; undone "2 passed in 0.17s"
- docs_check rc 0; status_check --strict-handoff OK
- old fast tests of touched files: none to run (no old test uses _hooks or the callbacks)
- uncommitted smoke script (scratchpad/smoke.py), by eye: order log, saves, frame, stop; next_cut 10/15; on_frame only at multiples; bad every refused;
  stop_run outside and in on_stop StateError, inside sets "callback"; remove twice safe.

## Unproven
- Nothing here ran with the real splitter (L1) or a core.
- No row in section 5 covers on_stop or stop_run at all; on_frame only by V2's freeze callback.
- Windows branch of the save stamp (size from an open handle) not run: V2 on the PC is its proof.

## What the splitter (L1) must do for these hooks
- call at_cut only for complete frames (not the exit/crash frame), with _in_callback True also around run_started and run_ended
- set _stop_request to None before run_ended (on_stop's stop_run then raises)
- pass GuestError.result to run_ended

## Behaviour choices (for review)
- on_log / on_save_written also check in run_ended when result is None (run raised).
- If an on_log or on_save_written callback raises, the other lines/names of that same check are not handed out again.
- A hook removed by its own on_log callback still gets the rest of that check's lines (plan: counts from the next cut).
- on_save_written on Windows: a file that refuses read sharing keeps lstat's size and time.

## Text for USING section 12h
- Callbacks run in your thread, between two frames, never inside one.
- on_log gives lines added to host.log since you registered, without the host's own "batch frames=" and "audio capture to" lines. The app's debug prints need LAZ_LOG_LEVEL=debug set before the boot.
- on_save_written compares each SD file's size and time with the start of the run: what your script writes between runs is not reported, deleted files are not reported, links are not followed.
- If a callback raises, the exception leaves run(); the frames stay run.

## Main session
- add Hook to __all__ (from ._hooks import Hook is free of an import cycle only because emulator imports _hooks lazily)
- storage row for /tmp/libazahar-py-p20-l6-report.md in docs/storage/in-use.tsv (not a lane file)
