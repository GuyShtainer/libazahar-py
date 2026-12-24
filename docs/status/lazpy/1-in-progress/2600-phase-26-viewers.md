---
id: laz-2600
title: lazpy
order: 2600
kind: phase
page: Graphics and sound viewers, and the new features in live sessions
hours: phase-26
---
# Phase 26: viewers and live sessions

## What it is
The textures a frame used as pictures, the depth image, sound per voice, and the features of 20 to 25 in live sessions and on the command line
(protocol 9).

## Exit gate
The tests of the phase 26 entry pass on both machines, and USING has one section per viewer.

## Evidence
- 2026-12-24 20:17 the legal consult covers this phase (`docs/research/legal-phase-23-26.md`, section 4): the texture viewer may be built; sample pictures only from our own test app; Azahar's texture dump and custom textures are described with our own art, no packs and no links.
- 2026-12-24 22:11 the planner started (opus, aa35369121092a621) on `docs/briefs/p26-plan.md`; it first says what phase 25 must still add for the viewers.
- 2026-12-24 22:23 the plan is written (`docs/plans/phase-26.md` rev 1, 4 to 6 h, report `docs/reviews/p26-plan-report.md`): Python only plus one test app key, no core or host change; lanes D, S and T can start right after the revision. The fresh review runs (opus, a7c2c808cff6e69fd, `docs/briefs/p26-review.md`). Its side remark about the linear heap at 0x30000000 is out of date: laz-1901 fixed that on main.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:310`
- Review: none yet (the roadmap's: `docs/reviews/roadmap-2-review.md`)

## Lessons and notes
- Needs phase 25's core and phase 23's legal consult.
