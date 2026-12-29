---
id: laz-4500
title: lazpy
order: 4500
kind: phase
page: Which code ran: the functions of an app that a test reached, and the tests that reach a function
hours: phase-45
---
# Which code ran

## What it is
Lists the app's functions a run reached and picks the tests for a change. Needs a small change of the emulator core. For 1.15.0.

## Exit gate
Gate G3 of the plan; if it fails, up to 64 named functions per run with today's core.

## Evidence
none yet
- 2026-12-29 12:12 step A started: patch 0043 in lane 51-core, in one build with 0044 to 0048.
- 2026-12-29 12:54 step A done, patch 0043, on the Mac: 128 functions against breakpoints, 0 differences (70 reached, 58 not); start again, state load and Thumb work. The limit of 5 % for the cost (G3c) is NOT met as the plan measures it: host time +7.6 % and +17.1 % at a machine load of 12 to 34, where equal runs differed up to 2.4 times; by counted instructions +0.08 % and -0.41 %. Open: host time again on a quiet Mac with the release core. The planned check missed one planted fault (every instruction marked); the added one (second instruction of a function) finds it and joins the core's gate. Not run on x64 yet. Steps B and C: lane 51-py.

## Pointers
- Plan: `docs/plans/phase-45.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
none yet
