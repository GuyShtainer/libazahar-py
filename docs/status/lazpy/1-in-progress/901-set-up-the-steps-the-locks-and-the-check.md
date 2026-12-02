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
- 2026-12-03: items 901-912 made; tools/maclock.sh and tools/pushcheck.py with tests (planted REDs shown); runners.md Mac section and p9 PC line; preflight record in runs/p9/901/preflight.txt (git-ignored). Missing: PC MSYS2 cmake, ninja, python, pkgconf, nasm, patch, diffutils (908a installs them); Mac fixtures older than v1.0.0.

## Pointers
- Plan section: `docs/plans/phase-9.md:168`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: preflight.
