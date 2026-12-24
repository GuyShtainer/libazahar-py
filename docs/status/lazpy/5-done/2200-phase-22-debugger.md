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
- 2026-12-24 21:32 lanes G1 (GDB server) and B (call stack) read and merged into `p22` (cc9cdb99): all phase 22 tests "33 passed, 2 skipped" (capstone not installed). At the merge of G1 a fault was fixed (d5161e09): an error raised by a user's callback during a run was answered as `E01` and lost; now it leaves `serve`. Lane B: 1,312 unwind rows equal readelf's, 1,350 return addresses, 22 guessed, 11 not found (all in `archive_rename`). Not proven: a live stack, a real GDB, Windows (`docs/reviews/p22-g1-report.md`, `p22-b-report.md`). Left: the main session's wiring (step 4.1), then lane G2.
- 2026-12-24 21:32 for the wiring: `gdb_server(port=0)` returns `GdbServer(self, port)`; `backtrace` refuses `limit` below 1; export `Frame`, `Instruction`, `GdbServer`; extra `disasm = ["capstone>=5"]`; a file name from `Lines` can hold the build machine's paths; phase 21's rewind and `serve` must refuse each other.
- 2026-12-24 21:45 the public calls `disasm`, `backtrace` and `gdb_server` are wired (f09f31a6), `p20` merged in (aa0e32aa), user docs and skip rules added (5438193a): "38 passed" for the phase 22 tests, docs check all PASS. Lane G2 (live rows, Mac and PC) started. Not run yet: the whole fast suite on `p22`.
- 2026-12-24 21:53 the as-built review started (`docs/briefs/p22-asbuilt.md`), beside lane G2.
- 2026-12-24 22:11 the as-built review (opus, `docs/reviews/p22-asbuilt-review.md`): merge with fixes, no blocker; 9 SHOULD and 10 NIT, all accepted. Two fix lanes, X1 (damaged and packed ELF files) and X2 (GDB edges, guide), brief `docs/briefs/p22-fixes.md`. `p20` is merged in (f35449e3).
- 2026-12-24 22:11 X2 is read and merged into `p22` (9c7a0391): "28 passed", seven planted faults red; all phase 22 tests on `p22` "43 passed" with capstone (`docs/reviews/p22-x2-report.md`). No test: a range step that never looks at the socket, and a session longer than one 100,000-frame run. The rest needs G2's real core.
- 2026-12-24 22:13: lane X1 merged into `p22` (4cbde276): damaged and compressed debug sections, code compared with the ELF (S2, S3, S4, S7), eight planted faults red. All test_p22 files after the merge: "44 passed". Open, small: long DWARF 5 names given by offset are copied per entry; `.zdebug_*` sections are not read. Report: `docs/reviews/p22-x1-report.md`.
- 2026-12-24 22:16: lane G2, live rows, merged into `p22` (06fa006b, holds `p20`): on the Mac V1, V2 and V3 "3 passed"; on the PC "25 passed" (the GDB server tests) and "2 passed, 1 deselected" (V2, V3; V1 is Mac only by the plan). Three planted faults red. A real GDB drove the core: breakpoints on two cores, `bt`, a code write, `stepi` over a blocking call, Thumb, `watch`, Ctrl-C and a client that vanished. After a plain run the current thread was a library thread, so the "no current thread" error was not reached live. tests/p19_codewrite.py (removed by phase 22, in git before 5a7dcf82) is gone: V2 proves its result (that measurement stays in `docs/reviews/p19-w-report.md`). Report: `docs/reviews/p22-g2-report.md`.
- 2026-12-24 22:24 the whole quick suite on `p22` (Mac, with capstone): "1 failed, 1587 passed, 20 skipped" in 492 s; the one red was the frozen list of public names, which lacked the three names the plan adds. List updated (7ef21f06), its file passes. The branch waits only for phase 20.
- 2026-12-24 22:48 merged into `main` (5a7dcf82), clean. Still open before it closes: the joined fast suite and the live tests of phases 20 to 23 on `main`, Mac and PC.
- 2026-12-24 23:44 closed: on the joined `main` the live tests passed on the Mac (3, with capstone) and on the PC (backtrace, disassembly and the real GDB; the Ctrl-C test was left out of that run; it passed there at 22:16); suites as in laz-2400.

## Pointers
- Plan: `docs/plans/phase-22.md`; its section in the roadmap: `docs/plans/roadmap-2.md:201`
- Review: `docs/reviews/p22-review.md`

## Lessons and notes
- Needs phase 19's unwind and code-write answers and phase 20's batch splitter.
- For its review: capstone is not installed on the Mac (one `pip install`, needed by lane D only), and nobody has looked whether the PC has `arm-none-eabi-gdb`.
