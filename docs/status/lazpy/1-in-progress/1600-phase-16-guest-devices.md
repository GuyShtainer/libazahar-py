---
id: laz-1600
title: lazpy
order: 1600
kind: phase
page: Phase 16: fix files after a saved state, audio on the Mac, wireless between copies, camera, NFC tags, Linux
hours: phase-16
---
# Phase 16: saved-state file fix, Mac audio, wireless, camera, NFC tags, Linux

## What it is
Guy asked for all of it on 2026-12-22. Facts first, then one plan, one Opus review, a revision, then the build. Steps: laz-530 (new SD file
after a restore), 1610 audio on macOS, 1620 local wireless, 1630 camera, 1640 NFC tags, 1650 Linux,
1660 a missing licence notice.

## Exit gate
The gate section of the phase 16 plan, once written.

## Evidence
- 2026-12-22 11:30 the one plan review: GO AFTER FIXES, 2 blockers, 10 should fix, 13 small (`docs/reviews/p16-review.md`). All accepted; rulings in `docs/briefs/p16-rev.md`.
  Both parts are being revised. Prep done: `gate_f2.py --extra-names` (checked with the spike's four names, red without them and red when a named one is missing),
  `*.bin` and `*.nfc` ignored, the lazpy.4 Mac core kept in `runs/p16/core-lazpy4`.

## Pointers
- Plan: part A `docs/plans/phase-16-a.md` and part B `docs/plans/phase-16-b.md`; the one review is running (brief `docs/briefs/p16-review.md`)
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 10:58 Guy: "Id like it if you fix the bug and work on audio capture on mac, along with the bigger features. Ill give you 1 more expensive
  agent along with 6 cheap ones". Taken as 2 expensive and 6 cheap agents at a time.
- 2026-12-22 10:59 Guy: "12 cheap ones". So 2 expensive and 12 cheap at a time.
- No push and no release is granted with this.
