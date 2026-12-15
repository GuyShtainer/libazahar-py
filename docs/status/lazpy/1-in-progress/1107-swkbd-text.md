---
id: laz-1107
title: lazpy
order: 1107
kind: step
parent: laz-1100
page: -
hours: -
---
# Software keyboard text

## What it is
M core patch: the default keyboard fills fixed text, so name-entry screens cannot be typed into; let a script supply the text. (rank 8 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 09:52 wave 2 lane L3b started (brief docs/briefs/p11-bootx.md).
- 2026-12-15 10:09 L3b merged c26107f (lane 3962aff..9949612): fast tier 732 passed 18 skipped; live bootx + golden 25 passed under the Mac lock (cheat in log with and without state load, no reread after reset, kbd text fresh and reused workdir, same-workdir log/PNG hashes equal to a clean run, console name restored); 7 planted faults RED; after merge bootx+api+cli 79 passed. Windows cheat folder and NAND config path wait for D2 on the PC. Report /tmp/libazahar-py-p11-bootx-report.md.

## Pointers
- docs/research/feature-gap.md (rank 8 and its area table, with citations).

## Lessons and notes
- None yet.
