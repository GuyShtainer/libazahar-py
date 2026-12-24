---
id: laz-1901
title: lazpy
order: 1901
kind: step
parent: laz-1900
page: Fix the memory search, which skipped an area that every app uses
hours: -
---
# The memory search covers the linear heap

## What it is
`memory.domains()` and the default `memory.search()` left out the linear heap of every `.3dsx` (0x30000000), and
`search(domain="heap")` covered only the first run of the heap. Both are in v1.6.0 and earlier.

## Exit gate
A marker written into the test app's linear heap is found by the default search, on the emulator.

## Evidence
- Before, 2026-12-24: marker at 0x31ffffc0 in testapp, the default search found nothing; no `linear` in `domains()`.
- 6dc8d0bb: `test_memory_live.py` m8 passes (linear 0x30000000, 32 MiB); `test_memory_live.py` 6 passed, m5 skipped (needs the
  stock core); `test_p11_mem_live.py` and `test_p12_mic_py_live.py` 5 passed; unit: 143 passed, 7 skipped.

## Pointers
- Code: `python/libazahar/memory.py` (`_WINDOWS`, `_select`)
- Release: goes out with 1.7.0 (laz-2400)

## Lessons and notes
- The window was dropped as "an alias" from a header comment, and a unit test pinned the mistake. The kernel picks one window
  per process (`Process::GetLinearHeapAreaAddress`: below 0x22C the old one). A live test on the real app would have shown it.
- The default search now reads about 130 MB on testapp, 32 MB more than before.
