---
id: laz-1115
title: lazpy
order: 1115
kind: step
parent: laz-1100
page: -
hours: -
---
# Gyro scale pinned to 1.0 under exact inputs (core patch)

## What it is
A core patch that makes the HID gyro scale `GetLastFrameTimeScale()` return 1.0 when exact inputs are on, so gyro
readings repeat run to run. Today the core multiplies gyro by host frame time read from the wall clock
(hle/service/hid/hid.cpp:403-409, perf_stats.cpp:194-198), so phase 11 gates gyro by sign and a band only.

## Exit gate
Set by the core-wave plan: the same gyro input gives the same guest value in two runs, and default runs and saved
states stay byte-identical.

## Evidence
- 2026-12-15 09:02 filed from the phase 11 plan review blocker B1 (docs/reviews/phase-11-plan-review.md) and plan Rev 1 section 10.
- 2026-12-16 00:48 started: phase 13 lane C1 (a77fa36d337a6aada, brief docs/briefs/p13-c1.md).

## Pointers
- docs/plans/phase-11.md D6 and section 10; docs/reviews/phase-11-plan-review.md B1.

## Lessons and notes
- Goes into one core revision with 1111 (registers + step) and 1112 (breakpoints), so the core rebuild, state check
  and release audit are paid once (plan D1).
