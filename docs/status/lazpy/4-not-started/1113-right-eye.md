---
id: laz-1113
title: lazpy
order: 1113
kind: step
parent: laz-1100
page: -
hours: -
---
# Right-eye (3D) image

## What it is
M host: the core renders it with side-by-side-full; a new crop gives the third screen for stereo tests. (rank 14 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).

## Pointers
- docs/research/feature-gap.md (rank 14 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 12 host wave (docs/plans/phase-11.md D1, section 10): lowest value of the top 15 after the mic, and no requester asked.
- Needs a spike on the side-by-side-full layout (core_settings.cpp:534-557, :1023-1035) and a new crop; host/crop.c:9-30 handles only the default layout. No core patch expected.
