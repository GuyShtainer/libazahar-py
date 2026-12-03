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
- 2026-12-03 02:53 Part 1 (lane wincore9 2d40602): MSYS2 MINGW64 dev DLL on 0000-0011, reproduced the leak (4.07 handles per load). Part 2 (10b30d7, merged 5dd9986): D:\lazpy\p9\908\build-dev-r3\azahar_lazpy_dev.dll on 0000-0015 (16 patches, fuzz 0, 0 rejects), sha256 07eb898797b07ed77e6477a0d663ca1e2c0d90e733a0028b00599455641c8fb6, the six lazpy_ exports, version 2126.2-lazpy.3; 60 loads: handles 528 -> 530, 0.03 per load, WITHIN (bound 554.4). Report /tmp/libazahar-py-wincore9-report.md.

## Pointers
- Plan section: `docs/plans/phase-9.md:176`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: wincore.
