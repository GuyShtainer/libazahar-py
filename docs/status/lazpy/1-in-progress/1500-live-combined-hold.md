---
id: laz-1500
title: lazpy
order: 1500
kind: phase
page: One live step that holds touch, C-stick and buttons together for N frames (asked by a peer session's camera tests)
hours: phase-15
---
# Live step that holds touch, C-stick and keys at once

## What it is
A peer session's camera rows need a finger held on the bottom screen while the C-stick turns the camera. Today a live
`do` runs its steps one after another; `touch` and `cstick` (python/libazahar/_live_steps.py:174, :213) each go through
`build.touch` for their own frames, and the C-stick has no key bit, so the two cannot be held together. Asked shape:
one step taking {touch x,y | none, cstick dx,dy | none, keys mask, frames}, holding all of them each frame, then
releasing. A stick-only version that leaves a held touch in place also covers it.

## Exit gate
To set in its phase plan (after v1.5.0): the step's JSON/text shape, a live test that holds touch + C-stick for N
frames and reads both back in the guest (the test app), and the install sha it ships in, told to the asking session.

## Evidence
- 2026-12-21 23:18 planning started (opus), brief docs/briefs/p15-plan.md; builds and merges wait for the v1.5.0 release.

## Pointers
- Plan section: being written, brief docs/briefs/p15-plan.md (phase builds after laz-1400)
- Review: none yet

## Lessons and notes
- 2026-12-21: asked by the 3DP session for BW2-3DS rows CS-14 and WD-3 (measured on the phase 13 PC install that day):
  "No rush. When you schedule it, a one-line reply with the step's JSON shape and the install sha it ships in is
  enough." They accept the PC session cap as it is (at most 3 live while 8 GB are free).
