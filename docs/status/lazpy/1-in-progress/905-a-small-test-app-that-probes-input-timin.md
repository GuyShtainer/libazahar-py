---
id: laz-905
title: lazpy
order: 905
kind: step
parent: laz-900
page: Phase 9: a small test app that probes input timing and faults
hours: -
---
# Phase 9: a small test app that probes input timing and faults

## What it is
`testapp-probe/` (GPLv3) to the plan's spec: HID and IR_RST reads at about 0, 8 and 15 ms after VBlank, an unmapped write in a named function, svc 0x11, C-stick readings, all logged per frame. Built once on the PC with r67.1.

## Exit gate
Builds on the PC; its per-frame log parses in a host test; both machines hold the same sha256. Plan: `docs/plans/phase-9.md:173`.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-9.md:173`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: probeapp.
