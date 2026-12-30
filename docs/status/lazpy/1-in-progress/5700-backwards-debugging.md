---
id: laz-5700
title: lazpy
order: 5700
kind: phase
page: Backwards debugging: step back, run back to the last break, who wrote this value
hours: phase-57
---
# Backwards debugging

## What it is
From any stop (a breakpoint, a watch, a crash) go backwards in the game's time: one instruction back, back to the previous hit of a breakpoint or a watch, and
who last wrote an address. In Python, in the live session and in GDB. Today only whole frames can be taken back (rewind, 1.7.0) and GDB is refused beside it.

## Exit gate
Set by the plan of phase 57, once it is reviewed.

## Evidence
- 2026-12-30 13:02 Guy: "make sure you have backwards debugging". Checked first: frame rewind exists, stepping back and running back do not. The planner started (opus, ab05ded485a77b9fb) on `runs/p57/briefs/P.md`.

## Pointers
- Rewind: `python/libazahar/_rewind.py`, `docs/USING.md` 12n; GDB: `python/libazahar/_gdb.py`, 12l

## Lessons and notes
- None yet.
