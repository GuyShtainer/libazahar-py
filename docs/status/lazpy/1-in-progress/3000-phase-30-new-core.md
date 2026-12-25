---
id: laz-3000
title: lazpy
order: 3000
kind: phase
page: New emulator core: a log of system calls, faster rewind and a list of draw calls
hours: phase-30
---
# Phase 30: one new core with three parts

## What it is
Core lazpy.7, host ABI 13, live protocol 10: the call log (must), lighter states (Guy: "Build it anyway"), the draw list (Guy: "Yes, it may wait").

## Exit gate
The test plan of section 4.5 passes on the Mac release core and the PC dev core; one opus as-built review without an open blocker.

## Evidence
- 2026-12-25 17:17 lane A builds the base (brief `docs/briefs/p30-A.md`, branch and worktree `p30`, core tree `runs/p30/devcore-mac`). Order after it: main reads the base, writes the briefs p30-B and p30-C (lists B and C of plan 4.4), starts both from the base commit in worktrees p30-b and p30-c, and sends lane A part 2 with phase 29's decisions (a) to (c).

## Pointers
- Plan section: `docs/plans/roadmap-3.md` section 4
- Review: `docs/reviews/roadmap-3-review.md` (of the plan)

## Lessons and notes
- Guy, 2026-12-25: the call log shows everything by default; lighter states are built even for a small gain; the draw list may wait. The search for the draw behind a point (`who_drew`) is cut; he was told.
