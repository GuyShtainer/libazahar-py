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
One plain setting for the console: the Old 3DS has 2 cores, less memory and lower limits; the New 3DS 4 cores and a fast mode that apps ask for.

## Exit gate
The plan's gates (being written). First part for 1.14.0: the switch, and a clear error for a state of the other console.

## Evidence
- 2026-12-29 07:18 tried on 1.13.0: the test app boots and runs 120 frames as `citra_is_new_3ds=Old 3DS` and as New.
- Same try, a fault in every release up to 1.13.0: a state saved as one console and loaded as the other kills the worker (signal 5), both ways.
- From the source: both consoles run at 268 MHz; the call by which an app asks for the New 3DS's 804 MHz (`ConfigureNew3DSCPU`) does nothing in the core.
- 2026-12-29 07:18 the planner writes the plan.

## Pointers
- Plan: being written (phase 49)
- Review: none yet

## Lessons and notes
- The try of 07:18 crashed Python and left a "Python quit" popup (told Guy). Never load a state of the other console on purpose: the refusal must come before the core sees the state, and its test plants the fault there.
- Release leftovers of 1.12.0 and 1.13.0 are cleared on the Mac and the PC; the PC keeps D:/lazpy/p40/gh.
- 2026-12-29 another app, booted as Old 3DS, killed the worker 3 of 3 times (core lazpy.5, PC; "access violation reading 0x1678"). Very probable cause, from the source: it starts a thread on core 2 and the core reads past its list of 2 cores (`svc.cpp:1298`, `thread.cpp:408`). Not proven yet; fix in the 1.15.0 core.
