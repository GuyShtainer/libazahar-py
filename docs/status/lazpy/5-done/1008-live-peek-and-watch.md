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

- 2026-12-15 07:53 merged a8b13cf (agent a701c5cf0d493ac40): `live start --elf --watch T:BYTES` (max 32), `live peek NAME TARGET LEN`, `watch` rows in every do/last reply, recipe replays word-sized watches. Lane: 18 fast + 1 slow test, 7 planted faults RED. Merged main: fast `1 failed, 649 passed, 17 skipped, 124 deselected` (the failure test_alone_appearing_during_a_do_ends_the_session_after_it is a load flake at Mac load ~95: alone `1 passed in 5.41s`), slow peek + session files `3 passed`, map_check OK. PC staged a8b13cf719; smoke via live_remote: start 0; do 25 frames twice, watch g_record hex 525a414c18000000 -> 525a414c31000000 (frame counter +25 exactly); peek g_record 8 = the same hex; peek 0x10 4 exit 2 GuestMemoryError, session alive; stop 0.

## Pointers
- Reuse: `python/libazahar/elf.py` (`resolve`), `Emulator.memory.read` (`python/libazahar/memory.py`), `run`'s
  `--elf` / `--watch` parser (`python/libazahar/_cli.py` ~line 90-125).
- Brief: `docs/briefs/p10-P.md` (base sha filled at launch, after F2 merges)

## Lessons and notes
none yet
