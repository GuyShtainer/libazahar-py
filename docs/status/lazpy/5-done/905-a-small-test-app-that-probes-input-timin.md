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
- 2026-12-03 02:18: lane probe9 merged (be65dd7): `testapp-probe/` (GPLv3), `make testapp-probe`, ring reader
  `tests/python/probe_ring.py`. Built once on the PC with r67.1 after `make clean`; .3dsx sha256 5301bdef...,
  .elf 149045eb..., equal on PC and Mac (runs/p9/905/build.txt); no home path in either. Gate: `-k probe` "10 passed,
  1 skipped"; planted: sample offset 16 -> 20 RED. Unproven until 904: the IR_RST period change, svc 0x11's value,
  the fault at address 4, the busy-wait timing.

## Pointers
- Plan section: `docs/plans/phase-9.md:173`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: probeapp.
