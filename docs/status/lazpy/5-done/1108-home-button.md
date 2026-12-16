---
id: laz-1108
title: lazpy
order: 1108
kind: step
parent: laz-1100
page: -
hours: -
---
# HOME button

## What it is
M core+host: never pressed (host/input.c:174); on this core it shares L3 with the screen-swap toggle. (rank 9 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-16 00:47 S3 SHIP (see laz-1300 Evidence, docs/reviews/p13-s3-report.md).
- 2026-12-16 00:48 started: phase 13 lane C1 (a77fa36d337a6aada, brief docs/briefs/p13-c1.md).
- 2026-12-16 01:17 C1 core patches (sonnet a77fa36d337a6aada, 00:48-01:16, brief docs/briefs/p13-c1.md, report docs/reviews/p13-c1-report.md) merged ddb0532: 0016 HOME option, 0017 gyro pin, 0018 mic read 1024, 0019 stereo touch, 0021 lazpy.4. Fresh-tree apply --fuzz 0 ok, dev build reads lazpy.4, test-host 308277 checks 0 failed, C1 gate 5/5 PASS (home1, home2, home_off, gyro, touch), E2E checks 1, 9, 10 PASS, fast `937 passed, 22 skipped`. REDs: HOME gate, mic 128 (87.00/frame), stereo touch, gyro stretch, PIN rev RED; Prepare round trip SURVIVED without the new host.log assertion (RED with it). Open: mic 158 samples/frame, not 545 (desk check a973cbb623c2c95e4 running); citra_lazpy_home kept out of options-lazpy.txt (lazpy.3 refuses the key, core default off); Python mask and touch refusal (P), host touch mapping (H). Dev tree reverted clean.
- 2026-12-17 01:04 Closed with phase 13 (laz-1300 Evidence: E2E Mac and PC, full suite green, PC live on protocol 6).

## Pointers
- docs/research/feature-gap.md (rank 9 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 12 host wave (docs/plans/phase-11.md D1, section 10; review finding m17). Home and the screen-swap toggle are both on L3 (citra_libretro.cpp:210-211, :258-290; host/input.c:174 never sends id 14).
- A host-only route may work with no core patch: swap mode Hold instead of Toggle (host/options-default.txt:23) plus a one-frame press, with the swapped frame dropped from crops (host/crop.c knows only the default layout).
- Unknown: what HOME does under HLE with no Home Menu installed. Phase 12 starts with a spike on that before any build.
- 2026-12-15 21:48 Phase 12 Rev 1 parks HOME by desk check: the core sends HOME only when a Home Menu is registered (applet_manager.cpp:1742-1748, a deliberate gate). Filed as a phase 13 core step: an option-gated HomeButtonSingle patch (docs/plans/phase-12.md section 11; review docs/reviews/phase-12-plan-review.md M10).
