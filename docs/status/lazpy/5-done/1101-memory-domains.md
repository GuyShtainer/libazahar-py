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
- 2026-12-15 10:27 L1 merged 35a65ef (lane 52a594b..7ba4c3a): domains list heap, stack 0xfffc000+0x4000, vram, dsp, tls with no overlaps; default search scanned 96,468,995 bytes in 0.6-0.7 s, search plus narrow added 2 host.log lines; cheatword search for 0x1A2B3C4D returns 0x122000 = ELF g_cheat_word; frame-counter gate relaxed (both record addresses present, at most 8 results: the phase 11 app's hook bookkeeping adds frame-tracking words); 6 planted faults RED; lane fast tier 730 passed; after merge on main fast tier 756 passed 16 skipped; exports Domain, SearchResults. Report /tmp/libazahar-py-p11-mem-report.md.
- 2026-12-15 11:02 done: D2 on the PC (main ebbb875f34, DLL D:\\lazpy\\live\\host\\ebbb875f34, sha 82463944...): test-host 308070 checks 0 failed; check_layout passed (host abi 7, python abi 7, 165 fields); PC not-slow tier 745 passed 27 skipped; the 17 phase 11 test files with slow 225 passed 1 skipped (no lsof on Windows).

## Pointers
- docs/research/feature-gap.md (rank 2 and its area table, with citations).

## Lessons and notes
- None yet.
