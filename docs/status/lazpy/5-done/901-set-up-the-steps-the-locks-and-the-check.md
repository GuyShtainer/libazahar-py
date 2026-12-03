---
id: laz-901
title: lazpy
order: 901
kind: step
parent: laz-900
page: Phase 9: set up the steps, the locks and the checks
hours: -
---
# Phase 9: set up the steps, the locks and the checks

## What it is
Items 901-912 made; runs/p9/; the Mac lock helper; the push check as a script; the Mac and PC preflight record.

## Exit gate
A preflight record in `runs/p9/901/`, a line per check; a missing piece named with its fallback. Plan: `docs/plans/phase-9.md:168`.

## Evidence
- 2026-12-03 01:29: lane pre9 merged (9b80630; 9e8a7f8, 17e7880, 3b2907d). tests/maclock_test.sh GREEN 10 cases, planted second take
  RED; test_pushcheck.py 13 passed, needle matching off RED (3 failed); mkmap, map_check, status_check, docs_check pass.
  Preflight (runs/p9/901/preflight.txt): Mac openssl@3 3.6.5 pinned, devkitARM r68-1; PC reachable, lock free,
  7.3 of 15.9 GB RAM free. Missing: PC MSYS2 cmake, ninja, python, pkgconf, nasm, patch, diffutils for 908a
  (fallback: pacman under the PC lock, else CI); fixtures: Mac only v1.0.0, PC only v1.2.0 (911.2 makes the rest).

## Pointers
- Plan section: `docs/plans/phase-9.md:168`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: preflight.
