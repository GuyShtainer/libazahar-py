---
id: laz-1008
title: lazpy
order: 1008
kind: step
parent: laz-1000
page: -
hours: -
---
# Live memory reads: peek and per-do watch

## What it is
`live start --elf PATH [--watch TARGET:BYTES ...]` and a `live peek NAME ADDR|SYMBOL LEN` verb that returns guest
bytes as hex in the JSON; each `--watch` entry's bytes are added to every `do` reply. Asked by the requester
2026-12-15 06:48: its bot reads a small position block its own code writes each frame (its own symbol, in its build's ELF), to
pathfind from RAM rather than steer by screenshots. Not urgent: its gym lane runs on the current verbs.

## Exit gate
Fast tests (FakeEmu) for peek by address and symbol, bad symbol, range errors, the watch rows in `do`; one slow test on
the test app ELF; PC smoke through tools/live_remote.py; USING updated.

## Evidence
- 2026-12-15 06:48 asked by the requester; queued behind the fix round (F2 edits live.py and _live_holder.py).

## Pointers
- Reuse: `python/libazahar/elf.py` (`resolve`), `Emulator.memory.read` (`python/libazahar/memory.py`), `run`'s
  `--elf` / `--watch` parser (`python/libazahar/_cli.py` ~line 90-125).
- Brief: `docs/briefs/p10-P.md` (base sha filled at launch, after F2 merges)

## Lessons and notes
none yet
