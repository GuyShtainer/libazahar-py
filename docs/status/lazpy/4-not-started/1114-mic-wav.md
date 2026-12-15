---
id: laz-1114
title: lazpy
order: 1114
kind: step
parent: laz-1100
page: -
hours: -
---
# Microphone from a WAV

## What it is
M host: the core reads the libretro mic interface; feed it from a file. (rank 15 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).

## Pointers
- docs/research/feature-gap.md (rank 15 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 12 host wave (docs/plans/phase-11.md D1, section 10): rank 15 of 15, and no requester asked.
- The host refuses GET_MICROPHONE_INTERFACE (host/env.c:229). The core polls the mic every retro_run, so feeding a WAV needs a sample-pacing design tied to emulated time, not wall time. No core patch expected.
