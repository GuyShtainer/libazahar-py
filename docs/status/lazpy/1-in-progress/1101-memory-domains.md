---
id: laz-1101
title: lazpy
order: 1101
kind: step
parent: laz-1100
page: -
hours: -
---
# Memory domain list from the core's memory map

## What it is
S host+Py: expose SET_MEMORY_MAPS (host/env.c:167 only logs the count) as emu.memory.domains; safe read bounds; base for search. (rank 2 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 09:40 quiet probe part merged 8be631a (lane p11-host7 4a5b0b9): azh_mem_probe, Emulator._probe; full-window probe added 0 host.log lines, 33302 mapped pages, heap and thread stack found; planted per-page log RED (1015274 lines). Domains and search: wave 2 lane L1.
- 2026-12-15 09:41 wave 2 lane started (brief docs/briefs/p11-mem.md).

## Pointers
- docs/research/feature-gap.md (rank 2 and its area table, with citations).

## Lessons and notes
- None yet.
