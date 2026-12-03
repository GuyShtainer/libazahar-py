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
- 2026-12-03 02:23 (main): lane leak9 merged (cdb7666; 0e8684e, with wincore9 merged in as 9cfcab3). Owner named:
  the Vulkan Memory Allocator's `VmaRWMutex` (a `std::shared_mutex`); MinGW libstdc++ defaults its destructor, so the
  winpthreads rwlock built lazily on first `wrlock` is never destroyed: 2 semaphores per renderer, one renderer per
  load. Stack (IAT hook on CreateSemaphore, 71 identical pairs): pthread_cond_init <- pthread_rwlock_init <-
  rwlock_static_init <- pthread_rwlock_wrlock <- VmaAllocator_T::AllocateMemoryOfType <- vmaCreateImage <-
  RendererVulkan / System::Load. Patch 0013 (`_WIN32` + libstdc++ only: `VMA_RW_MUTEX` as an SRW lock). PC dev DLL
  with 0013, 60 loads: handles 526 -> 530, 0.07 per load, within the 5 % bound (552); Semaphore +4, Event +2 (before:
  4.07 per load, +124 / +122). All 16 patches 0000-0015 apply at fuzz 0 in order on a fresh unpack (main, 02:23).
  Software-renderer A/B impossible (host stops: "the core did not ask for a Vulkan render context", host/api.c:378).
  Open: the attested release DLL in 909b, the strict xfail removed on XPASS.
- 2026-12-03 04:17 Mac: the descriptor variant passes on the Mac release lazpy.3 core (sha a9eed52e...): `test_descriptors_flat_over_loads` passed in Mac G (runs/p9/909b/macG.log; its one failure was the state-boot time under load). Every Mac fixture loads (911 item, 04:15).
- 2026-12-03 08:48 done: the strict test passes on the attested DLL with no xfail: `test_handles_flat_over_loads_windows` passed in 85.3 s in PC G (60 loads). PC G on the attested core-win64 DLL (run 47047057862, attestation verified, sha256 cf1319aacb68e024...), tree = main f702d3e plus the xfail drop and two w7 skip rules, 08:38-08:47 under the PC lock: make check 25 analyzed 0 FAIL; "test-host: 308015 checks, 0 failed"; "561 passed, 13 skipped, 1 warning in 533.94s"; skips_check w7 "574 tests, 13 skipped, 0 problems"; docs_check rc 0 (runs/p9/909b/pcG.out, pcG-full.xml). A first try at 08:37 errored at setup (105 errors): my tree wipe had deleted the PC's built test apps; setup, not code; the rerun ships the Mac-built apps.

## Pointers
- Plan section: `docs/plans/phase-9.md:174`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: leak9.
- Part 1 evidence (2026-12-03, PC, v1.3.0 Windows core + host): baseline 440 -> 566 handles over 60 loads after 10 warm-up = 2.10 per load, OVER the 5 % bound (462). Growth is Semaphore +126 (88 -> 214), Event +2, Thread +1; every other type flat. L2 on the test app's state: 0 of 6 restore boots crashed (3 rounds x 2 copies). Tools: `tools/leak_baseline.py`, `tools/restore_probe.py`, `tools/pc-leak906.sh`.
- Rerun on another DLL (PC, lock taken inside): ship the repo files by tar, then `bash tools/pc-leak906.sh <lane-dir> baseline <dll>`; it prints the baseline lines and the by-type table.
- Part 2 (2026-12-03, leak9): owner named by an IAT hook on CreateSemaphore*/CloseHandle (scratch shim, not in git): VMA's `VmaRWMutex` = `std::shared_mutex` in the Vulkan renderer. libstdc++ defaults the destructor (PTHREAD_RWLOCK_INITIALIZER), winpthreads makes the rwlock at first lock (2 semaphores, plus 2 Events on the MSYS2 runtime) and only pthread_rwlock_destroy frees them; one VmaAllocator per state load. Fix: `core/patches/0013-lazpy-vma-srw-lock.patch` (SRW lock on `_WIN32` + libstdc++). Dev DLL with 0013, 60 loads: handles 526 -> 530 (0.07 per load, WITHIN the 5 % bound); Semaphore +4 (was +126), Event +2 (was +122). The software-renderer A/B was not possible: the host refuses a core that asks for no Vulkan context (host/api.c). `tools/leak_baseline.py --option k=v` and `LEAK_OPTS`/`LEAK_OUT` in `tools/pc-leak906.sh` were added for it.
