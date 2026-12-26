---
id: laz-2590
title: lazpy
order: 2590
kind: phase
page: Core parts left out of the one rebuild: service call log, GPU registers, lighter save states, direct code writes
hours: -
---
# Four core parts left out of phase 25

## What it is
Phase 25's review (2026-12-24) cut four optional parts, because no planned feature needs them: the service call log (patch 0039), the raw
GPU registers (0033), lighter in-memory save states (0037) and code writes that take effect by themselves (0036). Adding one later costs a new core.

## Exit gate
Guy asks for one of them, or a later phase needs one: then it gets its own plan. Until then nothing is built.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-25.md`
- Review: `docs/reviews/p25-review.md`

## Lessons and notes
- Registers: they describe only the last draw, so they give no usable depth picture; the render target list in patch 0030 does.
- Code writes: adding and removing a breakpoint after the write works today (phase 19, M6), so the host can do it.
- Lighter states: worth it only if a save is at least 30 % faster and at most 1.5 times as large; never measured.
- 2026-12-26 04:02 Lighter states: built and tested in phase 30 on branch `p30-states` (Guy, 2026-12-25: "Build it anyway"), left out of 1.9.0 because no quiet speed run was possible that night. First step of the next version: row S1 on a quiet machine, then merge.
- 2026-12-26 09:34 Guy keeps it that way: lighter states go into the version after 1.9.0. Then: row S1 on a quiet machine, merge `p30-states` (35279b2a), new cores, release tests.
