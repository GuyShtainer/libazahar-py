---
id: laz-912
title: lazpy
order: 912
kind: step
parent: laz-900
page: Phase 9: push, tag and publish v1.4.0 (needs Guy's word)
hours: -
---
# Phase 9: push, tag and publish v1.4.0 (needs Guy's word)

## What it is
Push main, CI green, tag, publish; post-publish checks; STATUS and notes updated; tell Gen3D, 3DP and 3DS-MCP the new deploy ids before any shared deploy. Not part of this plan's exit.

## Exit gate
As phase 8's D5; needs Guy's word first. Plan: `docs/plans/phase-9.md:181`.

## Evidence
- 2026-12-03 10:06 started on Guy's word (asked "Publish it: tag, push main and the tag, and make the GitHub release?"; answer
  "Publish now (Recommended)"). Order: restage from this commit, pre-push check in a fresh clone (runs/p9/911/pre2.sh
  runs/p9/911/pre3), push main, CI green, tag v1.4.0 at this commit, publish the 14 staged files with
  docs/release-notes/v1.4.0.md.

## Pointers
- Plan section: `docs/plans/phase-9.md:181`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: after Guy's word.
