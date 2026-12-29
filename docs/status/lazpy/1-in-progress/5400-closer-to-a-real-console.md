---
id: laz-5400
title: lazpy
order: 5400
kind: phase
page: Closer to a real 3DS: refuse what the console refuses, with real speeds as a setting
hours: phase-54
---
# Closer to a real console

## What it is
The same test app ran on a real New 3DS, a real Old 3DS and here, and the numbers were compared. The emulator lets an app do things the console refuses,
so a test can pass here and fail there. This phase takes those away, and offers the console's drawing and SD card times as a setting.

## Exit gate
To be set by the phase's plan, after 1.16.0.

## Evidence
- 2026-12-30 01:08 the plan is being written (opus).

## Pointers
- Comparison: `runs/p53/measured/FINDINGS.md`; every row: `compare-new.txt` beside it
- Review: none yet

## Lessons and notes
- 2026-12-29, New 3DS, firmware 11.15.0-47E. The console stops an app at 32 threads, 32 events, 32 mutexes, 8 semaphores and 8 timers; here there is no limit.
  A thread on core 1 without a processor limit gives 0xE0A01839 there and works here. mvd:STD and nfc:u are registered here always, there probably only while their module runs.
- With `speedup=True` the processor is 3.0 times faster, as on the console; it is off by default. To decide: on by default for the New model?
- No cache is modelled; drawing time is always 0.25 ms (console 0.9 to 9.9); a small file written takes 0.5 ms (console 67 to 100).
- 2026-12-30, Old 3DS, firmware 11.17.0-50E, the same app: the same limits and errors as the New 3DS, and at 268 MHz the same speed (processor within 1 %,
  drawing within 12 %). On it qtm:u is not registered, and the New 3DS's clock calls give 0xF8C007F4 (here 0xD8E007ED). Memory sizes and the missing cores are right.
