---
id: laz-1009
title: lazpy
order: 1009
kind: step
parent: laz-1000
page: -
hours: -
---
# Live save-state and load-state on a big SD

## What it is
A live `save-state` copies the whole SD folder (host/state.c ~230-360, <path>.sd/), and its wait is fixed at
`timeout + STATE_EXTRA_S` = 40 s (python/libazahar/emulator.py ~635). With a 1.1 GB SD on the PC's D: drive the copy
outlasts it: `HostTimeout: save_state timed out after 40.0 s`, then the session ends `ended:timeout`. Fix: the
state wait scales with the SD's bytes (a measured D: copy rate), `live save-state` / `load-state` take `--timeout`,
the reply's `sd_bytes` and USING warn that each state costs the SD's size on disk. Also: `tools/live_remote.py put`
resolves relative local paths.

## Exit gate
Fast tests for the scaled wait and the flags; a PC check that a save-state with a ~1 GB linked SD file succeeds and
load-state restores it; USING updated.

## Evidence
- 2026-12-15 06:58 the requester's report: two PC sessions (SD ~1110 MB each per `live list` size_mb, 3127 and 5049 frames)
  ended `ended:timeout` on save-state; everything else, cstick indoors included, worked; `put` needs absolute paths.

- 2026-12-15 07:03 the requester: the big file is a ~512 MB read-only game file passed with --sd-link (the rest: a ~7 MB .3dsx, settings, a 512 KB save via --sd-file); 1110 MB likely had it twice (linked + inside a seed). Brief docs/briefs/p10-S.md written: Windows hard link of multi-link files in snapshot/restore, SD-scaled wait, --timeout, relative put, tests that stop their holders.
- 2026-12-15 07:03 main: 176 fakeholder.py processes found on the Mac (52-74 min old, only the main thread left: the pre-F1 watchdog died when _end raised, F1 m3 fixed that); a repro with current code ends both a kept and a deleted-dir holder on idle. 153 stuck ones (over 35 min) stopped; ours, started by this project's test runs.

## Pointers
- Plan risk R9 (`docs/plans/phase-10.md` section 8): states on the PC copy linked files.
- Later, a host change (not this step): the snapshot hard-links the SD's linked read-only files instead of copying them.

## Lessons and notes
- Tests in test_live_recipe.py (and others) start live sessions and never stop them; each holder then lives its 30 idle minutes (the LAZ_LIVE_IDLE_S seam is stripped without LAZ_LIVE_TESTING). Before F1's m3 fix a holder whose tmp dir pytest had rotated away lost its watchdog thread and lived forever (measured 2026-12-15: 176 left).
- Measured 2026-12-15 on the PC: a ~1.1 GB SD makes a live save-state exceed the fixed 40 s wait (30 s timeout + 10 s
  STATE_EXTRA_S); the session is ended, not just the reply.
