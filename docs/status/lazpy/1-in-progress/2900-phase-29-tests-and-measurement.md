---
id: laz-2900
title: lazpy
order: 2900
kind: phase
page: Tests on GitHub fixed, slow saves explained, and what makes a rewind point slow is measured
hours: phase-29
---
# Phase 29: what 1.9.0 needs before a new core

## What it is
Three jobs that need no new core: the 14 live tests that stop in setup on GitHub, the texts about slow saves on a USB disk (laz-1904), and the measurement
that shapes the lighter states. It also remakes the 1.8.0 Windows state fixture.

## Exit gate
The test plan of section 3.6 passes, and the four decisions of section 3.4 are written into item 3000.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/roadmap-3.md` section 3
- Review: `docs/reviews/roadmap-3-review.md` (of the plan)

## Lessons and notes
- 2026-12-25: the 1.8.0 Windows fixture was made in the PC's release clone and, as far as the records show, went with that clone when the main loop deleted the release copies.
  No loss: `tools/mkfixture.py` makes it again from the public release (lane M). Lesson: look for a fixture inside a clone before deleting it, and copy it out first.
