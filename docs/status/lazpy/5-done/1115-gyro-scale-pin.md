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
- 2026-12-16 01:17 C1 core patches (sonnet a77fa36d337a6aada, 00:48-01:16, brief docs/briefs/p13-c1.md, report docs/reviews/p13-c1-report.md) merged ddb0532: 0016 HOME option, 0017 gyro pin, 0018 mic read 1024, 0019 stereo touch, 0021 lazpy.4. Fresh-tree apply --fuzz 0 ok, dev build reads lazpy.4, test-host 308277 checks 0 failed, C1 gate 5/5 PASS (home1, home2, home_off, gyro, touch), E2E checks 1, 9, 10 PASS, fast `937 passed, 22 skipped`. REDs: HOME gate, mic 128 (87.00/frame), stereo touch, gyro stretch, PIN rev RED; Prepare round trip SURVIVED without the new host.log assertion (RED with it). Open: mic 158 samples/frame, not 545 (desk check a973cbb623c2c95e4 running); citra_lazpy_home kept out of options-lazpy.txt (lazpy.3 refuses the key, core default off); Python mask and touch refusal (P), host touch mapping (H). Dev tree reverted clean.
- 2026-12-17 01:04 Closed with phase 13 (laz-1300 Evidence: E2E Mac and PC, full suite green, PC live on protocol 6).

## Pointers
- docs/plans/phase-11.md D6 and section 10; docs/reviews/phase-11-plan-review.md B1.

## Lessons and notes
- Goes into one core revision with 1111 (registers + step) and 1112 (breakpoints), so the core rebuild, state check
  and release audit are paid once (plan D1).
