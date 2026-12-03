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
- 2026-12-03 02:18: lane core9 merged (02f83d6): 115695c patch 0012 exact inputs (+14 notices in 0000), 4181c31
  0014 fault hook, e066e69 0015 svc 0x11 (GetCurrentProcessorNumber), 2603f02 lazpy.3 (0005 suffix, LAZPY_REV=3, six
  export names everywhere, build-core-win64.sh:182 count 6). Gate on the Mac dev core: "PASS keyblob all f1 checks
  hold", "PASS symbols.ours the 25 retro_* names plus the 6 lazpy_* names", "PASS symbols.stock exactly the 25 retro_*
  names", gate_c "28 passed, 0 failed", v1.0.0 fixture "1 passed" (with LAZ_ANY_CORE=1 until host9 pins lazpy.3).
  Planted: `_lazpy_fault` dropped -> symbols.ours RED. Patches 0000-0012, 0014, 0015 apply at fuzz 0 on a fresh
  unpack, identical to the dev tree.
- 2026-12-03 02:18 (main): review m7's plant does not fit: the Mac fixture state is not zstd-framed and has no
  whole-file checksum. Flips at offsets 64, 200, 52512 and mid-file SURVIVED (loaded and ran); a flip at 209948 was
  refused with StateError (RED). Main-loop call: the refused flip stands as the plant; "a corrupted state can load
  silently" (pre-existing, no promise covers it) goes to 909's as-built review as a finding.

## Pointers
- Plan section: `docs/plans/phase-9.md:171`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: core9.
