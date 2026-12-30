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
`docs/plans/phase-54.md` section 11.

## Evidence
- 2026-12-30 01:18 plan Rev 1 (`runs/p54/phase-54.md`), 01:28 its review (`runs/p54/review.md`): 2 blockers, both in the drawing times; the refusals hold.
  Rev 2 is being written by the planner (aa64c35e6c0a2e238). Settled by main: all of it behind settings that are off in 1.x (`strict`, `times`), the
  service question too; refusals first and able to ship alone, then SD card times, drawing times last with a stop rule; ticks in whole numbers.

- 2026-12-30 01:32 Rev 2 is the approved plan, `docs/plans/phase-54.md`; lanes 54-k (core) and 54-l (library, test app, guide) build it from release-1.16.0, sonnet.
- 2026-12-30 01:50 core lane done (54-k, d26ed87f; `runs/p54/report-k.md`): refusals, SD card times and drawing times all pass on the dev core, each seen red first;
  drawing stays (clear, triangle, call and queued rows within 15 % of the console after the one fix round). Not run: the long-run equality on the frozen core.

## Pointers
- Comparison: `runs/p53/measured/FINDINGS.md`; every row: `compare-new.txt` beside it
- Plan `docs/plans/phase-54.md`, briefs `runs/p54/briefs/`, review `runs/p54/review.md`

## Lessons and notes
- 2026-12-29, New 3DS, firmware 11.15.0-47E. The console stops an app at 32 threads, 32 events, 32 mutexes, 8 semaphores and 8 timers; here there is no limit.
  A thread on core 1 without a processor limit gives 0xE0A01839 there and works here. mvd:STD and nfc:u are registered here always, there probably only while their module runs.
- With `speedup=True` the processor is 3.0 times faster, as on the console; it is off by default. To decide: on by default for the New model?
- No cache is modelled; drawing time is always 0.25 ms (console 0.9 to 9.9); a small file written takes 0.5 ms (console 67 to 100).
- 2026-12-30, Old 3DS, firmware 11.17.0-50E, the same app: the same limits and errors as the New 3DS, and at 268 MHz the same speed (processor within 1 %,
  drawing within 12 %). On it qtm:u is not registered, and the New 3DS's clock calls give 0xF8C007F4 (here 0xD8E007ED). Memory sizes and the missing cores are right.
- 2026-12-30 02:07 library lane done (54-l, 11b31f81; runs/p54/report-l.md): 27 lane tests pass on the dev core, 1903 fast ones pass. Open: L4, a live session's replay
  gave other words than the session once in about 60 runs; the test now prints which. The plan's red proof for L5 was replaced by a flipped byte.
