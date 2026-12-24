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
none yet

## Pointers
- Plan section: `docs/plans/roadmap-2.md:201`
- Review: none yet (the roadmap's: `docs/reviews/roadmap-2-review.md`)

## Lessons and notes
- Needs phase 19's unwind and code-write answers and phase 20's batch splitter.
