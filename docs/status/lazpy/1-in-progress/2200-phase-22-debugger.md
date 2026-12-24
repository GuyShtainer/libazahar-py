---
id: laz-2200
title: lazpy
order: 2200
kind: phase
page: Debugging tools: disassembly, call stack, GDB connection
hours: phase-22
---
# Phase 22: debugger

## What it is
Disassembly (capstone, an optional extra), a call stack from the app's unwind tables, and our own GDB server on 127.0.0.1. Python only.

## Exit gate
The tests of the phase 22 entry pass on the Mac, and on Windows with GDB where devkitARM is installed.

## Evidence
- 2026-12-24 19:46 facts for its plan: GDB's requests are being logged against a dummy server (sonnet, a62e35d295edec269). No feature is built yet.
- Facts in (2026-12-24, GDB 14.1 against a dummy server, no emulator): `docs/research/gdb-packets.md`. For the plan: GDB removes and
  reinserts every breakpoint at each stop, so only the difference is applied at resume; `Z0` must never get the empty reply (GDB then
  writes into code); a watch stop is followed by one single step; a second client gets `E.busy: ...` and is closed.
  Not tried: Thumb breakpoints, Windows, the `-i=mi` mode.
- Source check (core patch 0020, not run): our watch hook fires after the load or store, while GDB on ARM expects the stop before it and
  steps once. So a GDB watch stop would show one instruction late. The plan decides: accept and document it, or hide the step in the server.
- 2026-12-24 20:17 the planner started (opus, a1f4714e64ae69a09) on `docs/briefs/p22-plan.md`.
- 2026-12-24 20:26 the plan is written, rev 1: `docs/plans/phase-22.md` (4 lanes, 7 tests without a boot, 2 boots on the Mac and 1 on the PC, 11 to 14 hours; `docs/reviews/p22-plan-report.md`). Not reviewed yet. It corrects the source check above: with `exact_watch=True` a watch stop already comes before the access.
- 2026-12-24 20:59 the plan review started: opus, a1b2d3dad71871b7f, brief `docs/briefs/p22-review.md`.
- 2026-12-24 21:07 the review is back: go with changes, 2 blockers (plan text only), 14 smaller findings, 7 nits, all accepted (`docs/reviews/p22-review.md`); the one revision started.
- 2026-12-24 21:08 the PC has `arm-none-eabi-gdb.exe` (`C:/devkitPro/devkitARM/bin`, also on `D:`), so the GDB row can run there.
- 2026-12-24 21:20 the plan is final (rev 2, 307d52b4), lane briefs `docs/briefs/p22-lanes.md`. Lanes S0 (a07ac9d1e732b0c17) and G1 (ab4ff8fc3b918bcad) started.
- 2026-12-24 21:20 S0 (the code map) read and merged into `p22` with `p20`: "3 passed", the planted fault red (`docs/reviews/p22-s0-report.md`). Lanes D (disassembly) and B (call stack) started. capstone 5.0.7 is in `runs/p22/pylib` only.
- 2026-12-24 21:25 lane D (disassembly, source lines) read and merged into `p22` (dc2bfd73): "7 passed" with lane S0's rows, both planted faults red. At the merge: `thumb=` now counts outside `.text`, and a damaged line table names the ELF. Not run on live memory or on Windows (`docs/reviews/p22-d-report.md`).

## Pointers
- Plan: `docs/plans/phase-22.md`; its section in the roadmap: `docs/plans/roadmap-2.md:201`
- Review: none yet (the roadmap's: `docs/reviews/roadmap-2-review.md`)

## Lessons and notes
- Needs phase 19's unwind and code-write answers and phase 20's batch splitter.
- For its review: capstone is not installed on the Mac (one `pip install`, needed by lane D only), and nobody has looked whether the PC has `arm-none-eabi-gdb`.
