---
id: laz-1103
title: lazpy
order: 1103
kind: step
parent: laz-1100
page: -
hours: -
---
# Reset

## What it is
S host+Py: retro_reset is loaded (host/core.c:48) and never called; emu.reset() and a live reset verb. (rank 4 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 09:03 wave 1 lane started from plan Rev 1 (docs/plans/phase-11.md section 5).
- 2026-12-15 09:40 merged 8be631a (lane p11-host7 6b4d2f7..2ca007f): azh_reset + Emulator.reset, ABI 7. Mac gate: test-host 308028 checks, 0 failed; fast tier 666 passed, 19 skipped; reset vs fresh boot 120-frame log lines equal (minus time); shot right after reset refused (HostError 'no frame has been delivered yet'), after one frame works; guard: planted reload failure gives BootError and later calls refused. Planted REDs: no in_reset guard, img_valid not cleared, failed reload keeps BOOTED: all RED. Left: 10-reset RSS and the PC tests run in deploy D2. Report /tmp/libazahar-py-p11-host7-report.md.
- 2026-12-15 11:02 done: D2 on the PC (main ebbb875f34, DLL D:\\lazpy\\live\\host\\ebbb875f34, sha 82463944...): test-host 308070 checks 0 failed; check_layout passed (host abi 7, python abi 7, 165 fields); PC not-slow tier 745 passed 27 skipped; the 17 phase 11 test files with slow 225 passed 1 skipped (no lsof on Windows); 10-reset RSS +13.4 MB of 50 MB at PC load 0-8%.

## Pointers
- docs/research/feature-gap.md (rank 4 and its area table, with citations).

## Lessons and notes
- None yet.
