---
id: laz-1002
title: lazpy
order: 1002
kind: step
parent: laz-1000
page: Live core on the Mac (lane p10-live, L1)
hours: -
---
# Live session on the Mac: start, step, shoot, save, stop (first usable version)

## What it is
The holder, IPC, CLI verbs, step language, --sd-file, copy-sd, fault handling; fast tests on a fake holder plus the testapp end-to-end run.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 L1 (rev 1).

## Evidence
- 2026-12-15 04:15 merged d1a1ebd (lane p10-live, 7 commits c6a315f..e6b42c2, agent a6c9057de0af74d70). Gate: fast `528 passed, 10 skipped, 112 deselected, 27 warnings in 59.30s` (load ~41); slow under the Mac lock, core 2126.2-lazpy.3: `2 passed in 9.98s`. Planted faults all RED (step 3 redone; step 4's stdout=None plant needed test b2). Main-loop smoke on main: start/do/stop on build/testapp.3dsx, do 37 frames 0.53 s, both PNGs. Fix on main: `--plain` start crashed on "fault": true (test pinned, RED without the fix). Report /tmp/libazahar-py-p10-live-report.md. Emulator only; no hardware claim.

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 L1
- Brief: `docs/briefs/p10-L1.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
Measured (testapp, Mac load 36-41): start 2.5-4.3 s; a 47-frame do 0.8-1.0 s wall; guest log offset 0 (f=31 is session frame 31).
press N and touch N each take N+1 frames. load-state's default shot uses one frame.
A plain `stop` drops the SD, so copy-sd after it exits 2; it works after `stop --keep` or a fault end (USING must say so, L4).
Findings fixed in the lane: a fault batch took no shot (holder now shoots the stopping frame); clean/list took the slots folder for a session; _slim kept the wrong sys folder.
