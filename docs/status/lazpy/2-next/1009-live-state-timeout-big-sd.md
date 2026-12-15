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

## Pointers
- Plan risk R9 (`docs/plans/phase-10.md` section 8): states on the PC copy linked files.
- Later, a host change (not this step): the snapshot hard-links the SD's linked read-only files instead of copying them.

## Lessons and notes
- Measured 2026-12-15 on the PC: a ~1.1 GB SD makes a live save-state exceed the fixed 40 s wait (30 s timeout + 10 s
  STATE_EXTRA_S); the session is ended, not just the reply.
