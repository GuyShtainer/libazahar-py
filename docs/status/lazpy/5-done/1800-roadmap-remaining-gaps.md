---
id: laz-1800
title: lazpy
order: 1800
kind: phase
page: Plan the remaining gaps in phases: rewind, debugging tools, viewers, recording, power and lid, compatibility
hours: phase-18
---
# Roadmap: every remaining gap, in phases

## What it is
Guy 2026-12-24: "so we have much to do. please plan all of these gaps in phases an revise ones). than we plan each phase again and
build like we usually do. of course using backlog files, maps, short handoff, etc". One whole-scope plan, one Opus review, one
revision. Then each phase gets its own plan, review, revision and build.

## Exit gate
The roadmap plan (roadmap-2 in docs/plans) is revised after its one review, and every phase in it has an item file in `2-next/` or `4-not-started/`.

## Evidence
- 2026-12-24 19:19 the planner started (opus, a4c56758e37fe6691) on docs/briefs/p18-roadmap.md.
- 2026-12-24 19:31 the plan is written: nine phases, 19 to 27 (`docs/plans/roadmap-2.md`), and the recount (`docs/research/feature-gap-2.md`): of 72 rows once partial, missing or not
  possible, 27 are closed and 45 open. Report: `docs/reviews/p18-plan-report.md`. Its one review started at 19:30 (opus, af7cb20a8b42e7bd6) on `docs/briefs/p18-review.md`.
- 2026-12-24 19:39 the review is back: GO AFTER FIXES, 0 blockers, 11 should-fix, 7 small (`docs/reviews/roadmap-2-review.md`). The main loop accepted all 18;
  the planner (opus, a4c56758e37fe6691) started the one revision at 19:39.
- 2026-12-24 19:44 Rev 1 is written: all 18 findings fixed, none refused (roadmap section 8). Read by the main loop, no private detail in it. Nine item files made,
  1900 to 2700. Done.

## Pointers
- Plan: `docs/plans/roadmap-2.md`. Brief: `docs/briefs/p18-roadmap.md`. The first inventory: `docs/research/feature-gap.md`.
- Review: `docs/reviews/roadmap-2-review.md`.

## Lessons and notes
- The gaps named to Guy on 2026-12-24: rewind; disassembly, call stack, GDB connection; a sprite/tile (texture) viewer; muting single sound
  channels; callbacks per frame and per event; game patching; video recording; lid and sleep, battery level, POWER button; a private side
  test, details kept outside the repo. Named as not working: encrypted titles, HOME Menu, system apps, online services, hardware timing.
- Main loop's points for the revision, beside the review's: game patches and `.cia` boot need a legal consult before phase 23 is built.
- Choices Guy may flip, shown to him with the phase list: roadmap section 5.
