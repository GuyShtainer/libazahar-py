# fix15 report (lane fix15, branch fix15 from 437b365)
Verdict: steps 1-11 done, gate green. Nothing pushed, no emulator/PC, no host C or protocol change.

## Commits (worktree .claude/worktrees/fix15)
6b41882 step 1 (open frame in Emulator._held, H `_held_by`, H `_after_run`; fake open-frame mode LAZ_FAKE_OPEN; tests/python/test_p15_open_frame.py a-d). NOTE: the step-5 `audio_file is not None` one-liner went into this commit by mistake (a failed sed revert); step 5's test is in 441ea7e.
0bbddcc step 2 (USING.md combo row + breakpoint text)
332fdd3 step 3 (run guard -> `_end("crashed")`; `_authenticate` drops a connection whose thread cannot start)
08058ea steps 4, 6, 7, 8 (+ USING.md lines)
441ea7e tests for 3-8, step 5 test, step 9b (Windows test faults)
bb7c677 step 9 (commit reading vs Win32_OperatingSystem.FreeVirtualMemory within 20%, Windows-only, not run here)
8061dc7 step 10 extra tests for two plants that survived
Pending release: still cleared when run returned (as the brief said). Recipe.record already replaced a same-frame record (later wins), no change needed; test c proves it.

## Decisions to know
- Step 7: `live last` is read client-side from last.json, so a holder flag alone never reached the CLI. The holder now also writes a marker file `last.json.failed` (removed on a successful write); `LiveSession.last()` refuses on it (ArgumentError, exit 2, "last is refused..."). The CLI `last` now goes through `LiveSession.last()`. Constants in _live_proto.py. test_p15_end test 10 now expects the new message.
- Step 8: the later post-close `_flush_recipe()` in `_end` was removed (a retry would make the record's recipe_failed misleading).
- Step 9b (coordinator): test_p15_end tests 8, 9, 11 wait on `_lock_is_free` before reading end.json/sys; test_p15_pending compares `f"1:{Buttons(0)!r}"`. Not run on Windows/3.10.

## Planted faults (runs/p15/fix15/plants.log)
RED: 1-emulator (after a new unit test; first it SURVIVED, the fake does not use Emulator), 1-held_by, 1-after_run, 3-run-guard, 3-auth-guard, 4-flush, 5-audio, 7-marker, 7-last (after a new unit test of Holder._last; first SURVIVED), 8-flush, `_loop` catch, 6-message. SURVIVED: none now. All files restored, tree clean.

## Gate
`1129 passed, 19 skipped, 194 deselected, 27 warnings in 374.71s (0:06:14)` (log runs/p15/fix15/gate.log), 0 failed.

## Unproven
- The FreeVirtualMemory test and the 9b fixes only run on the PC.
- a stop in a *later* frame (frames k>0) is documented only, as the brief said.
- No live core run; the open-frame behaviour is proven on the fake that models host/run.c:430-434.
