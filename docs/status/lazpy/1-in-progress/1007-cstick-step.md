---
id: laz-1007
title: lazpy
order: 1007
kind: step
parent: laz-1000
page: -
hours: -
---
# C-stick step for live sessions

## What it is
A `cstick X Y N` live step, recipes that carry the C-stick (9-field records for `run`), help through the remote,
and local PNGs for `do --embed none`. Asked by the requester 2026-12-15 06:04: its camera yaw, tilt and zoom run on the
C-stick plus ZR, so its gym lane cannot make the zoom/angle sheet without it.

## Exit gate
`docs/briefs/p10-C.md` step 7, then the main loop's PC smoke after the merge and re-stage.

## Evidence
- 2026-12-15 06:04 brief docs/briefs/p10-C.md; lane p10-cstick launched.

## Pointers
- Brief: `docs/briefs/p10-C.md`
- Review: `docs/reviews/phase-10-as-built.md`

## Lessons and notes
- The requester's first real use: no live verb failed (one PC session, boot to street in ~13 s, stopped clean).
  Quirks it saw: `-h` on start/do gave usage inside a RemoteError (exit 13); `do --embed none` gave no local PNG.
- The answer at the request time said "no C-stick"; the host has had the C-stick since ABI 6 and Python has CStick,
  so only the step, the recipe and the script parser were missing.
