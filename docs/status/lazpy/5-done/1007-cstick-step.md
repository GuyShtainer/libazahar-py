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
- 2026-12-15 06:15 lane C (a488b0fd43b7ac987) DONE, merged 6884e3c (tip 678a147): lane gate `595 passed, 15 skipped, 121 deselected`, slow live session 2 passed, planted faults RED (12 + 2 tests). Fast tier on merged main `594 passed, 16 skipped, 122 deselected`. PC: `stage: ok sha=6884e3cfff host=8194f28b core=cf1319aa` under the PC lock; smoke over ssh (runs/p10/csmoke/smoke.sh): list/start/do (wait, cstick, press ZR, shot: 50 frames, 2 PNGs)/copy-sd/recipe/stop all exit 0, `do -h` prints usage, ZR seen by the guest (k=00008000). The test app does not log the C-stick, so the guest-side C-stick value is proven only by phase 9's ABI-6 tests and the fast fold tests; the requester checks its camera.
- 2026-12-15 06:21 the requester reports guest-side PASS on the PC: the C-stick yaws and tilts its camera and `down ZR; cstick 0 32767 30; up ZR` zooms; no `do` error. One map where the stick did not turn the view (and only RIGHT moved the player) it treats as a game-side camera zone.

## Pointers
- Brief: `docs/briefs/p10-C.md`
- Review: `docs/reviews/phase-10-as-built.md`

## Lessons and notes
- The requester's first real use: no live verb failed (one PC session, boot to street in ~13 s, stopped clean).
  Quirks it saw: `-h` on start/do gave usage inside a RemoteError (exit 13); `do --embed none` gave no local PNG.
- The answer at the request time said "no C-stick"; the host has had the C-stick since ABI 6 and Python has CStick,
  so only the step, the recipe and the script parser were missing.
