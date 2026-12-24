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

## Pointers
- Figures: `docs/research/phase-19-measurements.md`, M3.
- Code: `host/vk.c`, `pick_memory_type` (line 499) and `convert` (line 608).

## Lessons and notes
- Very likely cause, not proven: the read-back buffer asks for host-visible and coherent memory only and takes the first match. The PC's card lists type 3 (visible, coherent)
  before type 4 (visible, coherent, cached), so the CPU reads uncached memory byte by byte.
- Fix to try: first look for a type that is also `HOST_CACHED`, then fall back to today's choice. Keeping coherent in both searches means no invalidate call is needed.
- It needs a new host build on both machines. No change to the core or the ABI is expected.
