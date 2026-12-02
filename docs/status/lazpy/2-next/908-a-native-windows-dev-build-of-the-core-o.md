---
id: laz-908
title: lazpy
order: 908
kind: step
parent: laz-900
page: Phase 9: a native Windows dev build of the core on the PC
hours: -
---
# Phase 9: a native Windows dev build of the core on the PC

## What it is
Section 3's PC dev tree (908a) on MSYS2 MINGW64, LTO off, unstripped; first on patches 0000-0011, then with 0012-0015. Boxed at 3 h; the CI fallback if the box is missed.

## Exit gate
The dev DLL loads in our host on the PC, `make test-version` passes, the leak baseline is reproduced; else the CI fallback. Plan: `docs/plans/phase-9.md:176`.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-9.md:176`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: wincore.
