---
id: laz-4900
title: lazpy
order: 4900
kind: phase
page: Old 3DS and New 3DS: choose the console an app is tested on
hours: phase-49
---
# Old 3DS and New 3DS

## What it is
One plain setting for the console: the Old 3DS has 2 cores and less memory; the New 3DS 4 cores and a fast mode that apps ask for.

## Exit gate
1.14.0, gate G7a: the switch, and a clear error for a state of the other console. 1.15.0, gates G7b and G7c: the New 3DS's fast mode, and an error in place of a crash when an app starts a thread on a core the console does not have.

## Evidence
- 2026-12-29 07:18 tried on 1.13.0: the test app boots and runs 120 frames as `citra_is_new_3ds=Old 3DS` and as New.
- Same try, a fault in every release up to 1.13.0: a state saved as one console and loaded as the other kills the worker (signal 5), both ways.
- From the source: both consoles run at 268 MHz; the call by which an app asks for the New 3DS's 804 MHz (`ConfigureNew3DSCPU`) does nothing in the core.
- 2026-12-29 07:18 the planner writes the plan.
- 2026-12-29 07:33 one opus review: go with changes. Revision 1 takes all of them.
- Found by the review, from the source: an app that starts a thread on core 2 or 3 ends the emulator on the Old model. Another app died that way 3 times out of 3; the address read fits. Not proven yet: step C1 is that proof.
- 2026-12-29 07:39 the final plan is filed (`docs/plans/phase-49.md`); roadmap 6 and the plans 41, 42 and 46 follow it. Part A starts (lane 49-a).
- 2026-12-29 08:01 part A merged (lane tip 014b1488; report runs/p41/49-a-report.md). Fast suite 1290 + 648 passed, one expected value (live protocol 11 → 12) fixed and its file green again; live 10 passed. Measured: memory byte 2 on Old, 6 on New; a state unpacks to 164,293,407 bytes on Old, 302,738,595 on New. Four planted faults red. Not shown: Windows, Linux, real hardware, an app that uses core 2.
- 2026-12-29 08:02 by hand on the real core: `run` as old and as new, a state of the other console refused (exit 13), `states make` as old, `hunt` on both. All as planned (runs/p41/49-hand.run).
- 2026-12-29 11:59 part 1 is public in v1.14.0 (tag on 30c81f78). Next: step C1 of phase 49, on the PC, with the cube map fix.
- 2026-12-29 12:11 step C1 done, on the PC with the published 1.14.0 (core lazpy.8), one process per case. Red: `testapp-probe` with `thread_core=2` as Old = HostCrashed 0xC0000005, as New it runs 60 frames with rc 0. Red: HOME in `testapp-files.cia`, started directly = HostCrashed 0xC0000005, the log's last line is `unknown GetPointer @ 0x1f180000`. Not red on Windows: `cube=1` with five state loads, so that crash is seen on the Mac only. Next: step C2.
- 2026-12-29 12:54 step C2 done on the Mac: fast mode 0.3333 of the ticks, also after a load and in a fresh process, option off equals lazpy.8 (0045); a thread on core 2 as Old gets 0xD8E007FD and the app runs its 60 frames (0046; the part for an app header has no test); HOME and back without video memory mapped works (0047); 4 runs of five loads with the cube map pass, lazpy.8 died in its one run (0048). Merged as core lazpy.9; not run on Windows yet. Step D: lane 51-py.
- 2026-12-29 13:14 step D merged (69f29ac8): `speedup` in Python, `run`, `states`, `speed` and the library; M4 green, its planted fault (option never sent) red. The command line options have no test of their own; `live` has none.
- 2026-12-29 21:08 the review's finding 1 is fixed and merged (fbe2f1d7, patch 0045): with speedup on, a loop of one or two ticks hung the old core (HostTimeout after 10 s) and returns 30 frames on the new Mac core; the 3D scene at 100 % is unchanged, cycles and picture.
- 2026-12-30 00:05 part 2 is public in v1.15.0 (tag on 4cb6d276, 2026-12-30 00:04). The numbers of a real New 3DS are laz-5400.

## Pointers
- Plan: `docs/plans/phase-49.md`
- Review: `runs/p41/review-49.md`
- Brief of part 1: `runs/p41/briefs/49-A.md`; it starts when phase 43 A, B is merged

## Lessons and notes
- The try of 07:18 crashed Python and left a "Python quit" popup (told Guy). Never load a state of the other console on purpose: the refusal must come before the core sees the state, and its test plants the fault there.
- Release leftovers of 1.12.0 and 1.13.0 are cleared on the Mac and the PC; the PC keeps D:/lazpy/p40/gh.
- 2026-12-29 another app, booted as Old 3DS, killed the worker 3 of 3 times (core lazpy.5, PC; "access violation reading 0x1678"). Very probable cause, from the source: it starts a thread on core 2 and the core reads past its list of 2 cores (`svc.cpp:1298`, `thread.cpp:408`). Not proven yet; fix in the 1.15.0 core.
- 2026-12-29, for the new core of 1.15.0 (found by lane 42-a, not fixed): test app with `cube=1` on lazpy.8, Mac: signal 11 in `retro_run` (MoltenVK descriptor write) on the first run after a state load. 4 of 5 tries, with the draw watch on and off; without the cube the same test passed. Look at it in step C1's core; do not provoke it on the Mac without need.
- 2026-12-29 12:08, a third fault for the new core of 1.15.0 (seen once on lazpy.8, Mac; cause read in the source): HOME in an app whose .cia maps no video memory ends the worker with signal 11. `SaveVramSysArea` copies video memory through the app's own page table (`gsp_gpu.cpp`, `SaveVRAMBank` and `RestoreVRAMBank`), gets no address and copies from 0. With the usual mapping (0x1F000000 to 0x1F600000) in the same app HOME works. Fix: take the physical address. Test: HOME in `testapp-files.cia`, on the PC, red before the fix.
- 2026-12-29 as-built review (`docs/reviews/p51-as-built.md`), open: finding 1, needs the core built again. With `speedup=True` and the app's 804 MHz mode on, a guest loop of 1 or 2 ticks (`while(1);`) never ends its slice and the run ends in HostTimeout (measured). Fix in `Timer::AddTicks`: when ticks > 0 scale to 0, take off 1. Test: the 1-tick loop, red on today's lazpy.9 (`runs/p51/review/live.py`). lazpy.9 was never released, so it keeps its number.
