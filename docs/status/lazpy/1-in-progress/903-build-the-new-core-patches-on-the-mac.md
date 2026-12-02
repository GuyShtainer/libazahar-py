---
id: laz-903
title: lazpy
order: 903
kind: step
parent: laz-900
page: Phase 9: build the new core patches on the Mac
hours: -
---
# Phase 9: build the new core patches on the Mac

## What it is
In the Mac dev tree: patches 0012 (X1), 0014 (E1), 0015 (E2), 0005's suffix to `lazpy.3`, `LAZPY_REV=3`; the new exports in every place 902b lists.

## Exit gate
Mac, dev core: `gate_f2 --only keyblob,symbols` PASS with the new names; planted: a missing `.def` line makes `symbols.ours` RED; `tests/gate_c.py` "28 passed, 0 failed"; every listed fixture loads; planted (m7): a fixture copy with one archive byte flipped after the zstd header is refused. Plan: `docs/plans/phase-9.md:171`.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-9.md:171`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: core9.
