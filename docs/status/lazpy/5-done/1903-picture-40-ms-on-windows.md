---
id: laz-1903
title: lazpy
order: 1903
kind: step
parent: laz-1900
page: Make pictures fast on Windows, where each one costs 40 ms today
hours: -
---
# A picture costs 40 ms on Windows

## What it is
`screens()` takes about 40 ms on the PC (RTX 3060) in every scene, so a script that looks at every frame runs at about 24 frames a second. On the Mac it is 1 to 2 ms
(loaded rehearsal). Phase 20's callbacks and video take pictures the same way, so this is settled before they choose a default.

## Exit gate
On the quiet PC `tools/picture_cost.py` stays at 60 frames a second or more in both scenes with a picture on every frame, the pictures are byte-identical to the old
host's, and the Mac is not slower.

## Evidence
- 2026-12-24 20:59 the fix started: sonnet, ab2897500ff6f8c06, brief `docs/briefs/p19-1903.md`.
- Fixed in 50d6cd17, merged into main 2026-12-24. PC, quiet, 2026-12-24 21:06 to 21:09: `tools/picture_cost.py`, lowest frames a second with a picture on
every frame: testapp-3d 454.8, REAL 151.9 (were 24.5 and 22.5), "PASS". The host log: "memory type 4 (flags 0xe)". testapp-3d's pictures at frames 301, 400 and
600 are byte-identical between the published v1.6.0 host and the new one on the PC and on the Mac. `make test-host`: Mac 309654, PC 308444 checks, 0 failed;
the new check was red with the old choice ("the cached type wins (got 3)"). Mac speed was not timed.
- Open: the Mac speed, timed old against new in the quiet Mac window (handoff). The Mac now logs memory type 1 (flags 0xf). Report: `docs/reviews/p19-1903-report.md`.
- 2026-12-25 13:40 the Mac's speed is measured: a picture on every frame, lowest 785.5 frames a second with v1.6.0's host and Python, 740.9 with today's, an hour apart at different loads; about 0.8 ms a picture on both, limit 60 a second. Done. (`docs/research/phase-19-measurements.md`, last section)

## Pointers
- Figures: `docs/research/phase-19-measurements.md`, M3.
- Code: `host/vk.c`, `pick_memory_type` (line 499) and `convert` (line 608).

## Lessons and notes
- Cause, proven by the fix: the read-back buffer asks for host-visible and coherent memory only and took the first match. The PC's card lists type 3 (visible, coherent)
  before type 4 (visible, coherent, cached), so the CPU reads uncached memory byte by byte.
- Fix to try: first look for a type that is also `HOST_CACHED`, then fall back to today's choice. Keeping coherent in both searches means no invalidate call is needed.
- It needs a new host build on both machines. No change to the core or the ABI is expected.
