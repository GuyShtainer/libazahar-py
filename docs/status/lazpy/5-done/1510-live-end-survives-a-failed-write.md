---
id: laz-1510
title: lazpy
order: 1510
kind: step
parent: laz-1500
page: A live session that ends when the PC is out of memory still tells its caller why
hours: -
---
# A live session's end survives a failed end.json write

## What it is
`Holder._end` (python/libazahar/_live_holder.py) writes `end.json` first and unguarded. When that write fails, the
holder dies there: the caller gets no reply (it sees holder-died, not the real reason) and the emulator close, slot
release and lock release are skipped. Every later step already runs through `_quietly`; the first one does not.
The `last.json` write in `_handle` is unguarded too.

## Exit gate
A test that makes the `end.json` write raise OSError: the caller still gets the reply with its end record, the slot
and lock are released, holder.log names the failed step. The same for `last.json`: the call's reply still goes out
and the session lives on. Both on Mac and Windows.

## Evidence
- 2026-12-22 01:24 lanes end15 (sonnet a32692ba5759a8053) and admit15 (sonnet adef7ea5370b7aa99) started from d9fd2c4.
- 2026-12-22 01:28 admit15 merged (331c89c; sonnet adef7ea5370b7aa99, docs/reviews/p15-admit15-report.md): commit-headroom check after the RAM check
  (2 GB + 0.6 GB placeholder), stat before link in _live_sd.py, the 1 s sleep in test_live_exits.py removed. Gate "58 passed, 8 skipped", two planted
  faults RED. Unproven until the PC lane: the 8 Windows-only tests, the 0.6 GB number, and test_live_exits test_k on Windows without the sleep.
- 2026-12-22 01:59 end15 merged as 37ef250 (sonnet a32692ba5759a8053, docs/reviews/p15-end15-report.md): gates "107 passed, 6 skipped" and "191 passed, 6 skipped", five planted
  faults RED plus one for laz-1500. Whole merged tree: fast suite "1113 passed, 19 skipped". The Windows half of the exit gate waits for the PC lane.
- 2026-12-22 02:06 as-built review: SHIP WITH CHANGES; the guard around `run` that the plan names was not built, a failed old recipe can be lost at a new segment, and three
  smaller ones. All taken in lane fix15 (docs/briefs/p15-fix15.md).
- 2026-12-22 02:09 on the PC, no emulator (437b365, Python 3.10, script runs/p15/pc15/job1/win1.sh): "3 failed, 226 passed, 1 skipped". The Windows-only commit-check tests
  and test_live_exits test_k without its sleep pass. The 3 failures are test faults (two read the disk before the holder is done, one compares a repr
  that differs on 3.10); with lane fix15. Still open on the PC: the 0.6 GB number, test 7, test 14.
- 2026-12-22 02:28 review findings 3, 4, 6, 7, 8 and the three PC test faults fixed and merged (f7017ad); the PC rerun is still to do.
- 2026-12-22 02:44 the 3 Windows test faults (tests, not code) are fixed in caea4cd; the rerun on the PC is runs/p15/pc15/job2 (branch p15b, 14c62ca).
- 2026-12-22 03:12 the no-emulator Windows tests on the PC at 14c62ca (03:04-03:09, runs/p15/pc15/win2.out): "255 passed, 1 skipped" (the skip is APFS-only);
  the 3 test faults of the run at 437b365 are gone.
- 2026-12-22 03:30 the PC emulator run above also covers this item's live tests. Memory number still open: that run's sampler saw a worker at
  1.83 GB commit, but "pair" equalled "worker", so the peak had no holder beside it and is not proof for a live session. New run
  runs/p15/pc15/job4/meas4.sh: one session alone (boot, wait 300, shot, save and load state, reset), then the live tests, each process with its parent and
  its own peak (PeakPageFileUsage). COMMIT_PER_SESSION_GB becomes the larger of the live number (holder + worker) and 0.8.
- 2026-12-22 03:49 memory of one live session on the PC (test app only, not a real game; runs/p15/pc15/meas4.out): the worker holds 1.24 to 1.31 GB commit while
  running, 2.37 GB for a moment while a state is saved, 1.12 GB after a reset; the holder 0.01 GB (0.07 GB peak). So COMMIT_PER_SESSION_GB = 1.4 and a start
  needs 3.4 GB of commit headroom; the 2 GB base covers the save-state peak. The live tests in the same run: "57 passed", nothing skipped.
- 2026-12-22 03:55 the final code (36b56d0) on the PC: test_live_spawn_win, test_live_exits and test_clone_check "56 passed", nothing skipped.
- 2026-12-22 04:10 the fast suite had 1 failure at a load of 70 to 90 (test_alone_appearing_during_a_do...: a 0.7 s timer beat the slow client). A test fault: the
  file now appears when the step runs (b9d6fe7), 5 of 5 at the same load. The main loop merged b2e6c22 before reading that result; nothing was pushed.
- 2026-12-22 04:26 the whole fast suite on b9d6fe7: "1134 passed, 19 skipped", 0 failed; merged into main. Exit gate met on the Mac and the PC.

## Pointers
- Plan section: docs/plans/phase-15.md, sections D6 to D8 and lanes L2a, L2b
- Review: docs/reviews/p15-review.md (plan); docs/reviews/p15-asbuilt.md (as built)

## Lessons and notes
- 2026-12-21: reported by a peer session (PC session wf6d, code 7d210438a0, about 290k frames). Read from its folder:
  no end.json; holder.log's `activity.json: [Errno 22]` is the caught, harmless write; the traceback's line 526 is the
  `_end(...)` call in `_handle`, so the session was already ending on an error (which one is lost: the traceback is cut).
  Measured: last writes 20:26:48; Windows logged low virtual memory at 20:26:36 (explorer.exe 49.7 GB). A retry on
  activity.json would not have saved it.
- Lesson (12-22): a merge goes in a separate command after the suite's result has been read, or is gated on it (`grep -q failed || git merge`), as for a push.
- Lesson (12-22): some live tests start a second emulator copy (a batch replay beside the live session), so our run needs both of the PC's two places: beside one
  copy of another session it reached three for 26 of 580 samples. Nothing failed, but count two for ourselves.
- 2026-12-22 follow-up, not in this phase: RAM_PER_COPY_GB (0.6) looks low too: free RAM fell by about 0.9 GB per session in the same run.
