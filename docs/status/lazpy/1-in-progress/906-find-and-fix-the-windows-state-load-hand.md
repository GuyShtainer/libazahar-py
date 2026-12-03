---
id: laz-906
title: lazpy
order: 906
kind: step
parent: laz-900
page: Phase 9: find and fix the Windows state-load handle leak
hours: -
---
# Phase 9: find and fix the Windows state-load handle leak

## What it is
Part 1 (PC): the baseline handles per load, the L2 probe. Part 2: rungs 2-4, patch 0013 with the owner in its header, the strict xfail removed when it passes. Checkpoint with Guy at 4 h.

## Exit gate
PC: 60 loads within the 5 % bound on the dev DLL with 0013, XPASS turned pass; Mac: the descriptor variant passes; every fixture still loads. Final proof on the attested DLL in 909b. Plan: `docs/plans/phase-9.md:174`.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-9.md:174`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: leak9.
- Part 1 evidence (2026-12-03, PC, v1.3.0 Windows core + host): baseline 440 -> 566 handles over 60 loads after 10 warm-up = 2.10 per load, OVER the 5 % bound (462). Growth is Semaphore +126 (88 -> 214), Event +2, Thread +1; every other type flat. L2 on the test app's state: 0 of 6 restore boots crashed (3 rounds x 2 copies). Tools: `tools/leak_baseline.py`, `tools/restore_probe.py`, `tools/pc-leak906.sh`.
- Rerun on another DLL (PC, lock taken inside): ship the repo files by tar, then `bash tools/pc-leak906.sh <lane-dir> baseline <dll>`; it prints the baseline lines and the by-type table.
- Part 2 (2026-12-03, leak9): owner named by an IAT hook on CreateSemaphore*/CloseHandle (scratch shim, not in git): VMA's `VmaRWMutex` = `std::shared_mutex` in the Vulkan renderer. libstdc++ defaults the destructor (PTHREAD_RWLOCK_INITIALIZER), winpthreads makes the rwlock at first lock (2 semaphores, plus 2 Events on the MSYS2 runtime) and only pthread_rwlock_destroy frees them; one VmaAllocator per state load. Fix: `core/patches/0013-lazpy-vma-srw-lock.patch` (SRW lock on `_WIN32` + libstdc++). Dev DLL with 0013, 60 loads: handles 526 -> 530 (0.07 per load, WITHIN the 5 % bound); Semaphore +4 (was +126), Event +2 (was +122). The software-renderer A/B was not possible: the host refuses a core that asks for no Vulkan context (host/api.c). `tools/leak_baseline.py --option k=v` and `LEAK_OPTS`/`LEAK_OUT` in `tools/pc-leak906.sh` were added for it.
