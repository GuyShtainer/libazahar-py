---
id: laz-1004
title: lazpy
order: 1004
kind: step
parent: laz-1000
page: -
hours: -
---
# A walk found live replays exactly with run

## What it is
Trimmed recipes, run --exact-inputs/--stop-on-fault, replay equal by log fields and final PNG digests.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 L3 (rev 1).

## Evidence
- 2026-12-15 04:42 merged 57efb08 (lane p10-recipe: 1240492, c430856, b75bd7c, 531fa21, a87a3d3; agent abcafcebf6c3215d8). Gate: fast `543 passed, 10 skipped, 115 deselected, 27 warnings in 54.77s`; slow under the Mac lock `5 passed in 20.17s`; docs exit=0. Planted faults 1a, 1b, 2, 3 RED. Replay on the real core (testapp): case 1 T=82 frames 1..81 equal on all 9 fields, frame 82 equal by shot (max_delta 0); case 2 save-state mid-walk equal (drain 0 frames, so the drain caveat is not exercised); case 3 segment 2 after load-state T=16 equal. On main after merging L3 + L4: fast tier `556 passed, 10 skipped, 119 deselected in 73.38s`. Report /tmp/libazahar-py-p10-recipe-report.md. Mac emulator only.

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 L3
- Brief: `docs/briefs/p10-L3.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
The guest log copied out by copy-sd lacks its last line (ends at f=T-1; not flushed), so the last frame is compared by shot, not by log.
Index a replay log by the guest frame counter, not by segment frame (the lane's first case-3 mismatch was that test bug).
The fast tier is `-m "not slow"`; a bare `pytest tests/python` also runs slow fixtures (release-fixture and lazpy2-core tests fail or error without them).
