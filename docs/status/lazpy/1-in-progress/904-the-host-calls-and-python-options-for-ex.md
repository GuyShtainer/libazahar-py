---
id: laz-904
title: lazpy
order: 904
kind: step
parent: laz-900
page: Phase 9: the host calls and Python options for exact inputs and faults
hours: -
---
# Phase 9: the host calls and Python options for exact inputs and faults

## What it is
ABI 6 (host, `_abi.py`, `HOST-API.md`); the exact table and flag; `CStick`; `stop_on_fault`, `RunResult.fault`; the exit watch row; `NeedsLazpyCore`; USING updates; fake-worker and live tests.

## Exit gate
Mac G on the dev lazpy.3 core, then PC G on 908a's DLL; X1, E1, E2, E3 checks and their planted REDs exactly as the plan's row 904 lists. Plan: `docs/plans/phase-9.md:172`.

## Evidence
- 2026-12-03 02:53 Part A (lane host9 b5460d2..a093adc, merged 664bc07): host ABI 6, Python, docs, live tests. Fast "439 passed, 10 skipped, 108 deselected"; Mac G on the dev core "1 failed, 531 passed, 25 skipped" (the one failure: test_state_boot 5.43 s vs the 2.5 s bound at load 45-95, an A/B against the release core runs); "test-host: 308012 checks, 0 failed". X1 every change on the predicted frame at 0, 8, 15 ms and IR_RST 20 ms, after load_state too; E1 store size 4 at address 4, pc in probe_fault_here, batch ends frame 83; E2 svc 0x11 returns 0; E3 exit row read back. All plants RED. Report /tmp/libazahar-py-host9-report.md. Part B (PC G) running.
- 2026-12-03 03:05 A/B of test_state_boot on main 664bc07, same host, at load 75-92: dev lazpy.3 core 4.98 / 4.75 s, the v1.3.0 release core 4.52 / 5.31 s; both fail the 2.5 s bound alike, so the failure is the machine's load, not phase 9. The bound stays; it is rerun on a quiet Mac in 909b's Mac G (runs/p9/904/ab-stateboot.txt).

## Pointers
- Plan section: `docs/plans/phase-9.md:172`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: host9.
