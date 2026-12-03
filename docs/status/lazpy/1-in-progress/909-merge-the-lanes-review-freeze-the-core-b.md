---
id: laz-909
title: lazpy
order: 909
kind: step
parent: laz-900
page: Phase 9: merge the lanes, review, freeze the core, build the release cores
hours: -
---
# Phase 9: merge the lanes, review, freeze the core, build the release cores

## What it is
909: lanes merged in order, an opus as-built review (patches first), ip-legal reads the new patch headers, then `core/` is frozen. 909b: the Mac release core, the push check, push P1, one `core-win64.yml` release dispatch, then Mac G and PC G.

## Exit gate
909: the review's findings closed; the freeze commit named. 909b: both G pass with no laz-829 xfail; the attested artifact's exports include every new name. Plan: `docs/plans/phase-9.md:177` (909) and `docs/plans/phase-9.md:178` (909b).

## Evidence
- 2026-12-03 lane fix9 (branch fix9, not merged): the as-built review's shoulds and nits fixed (S1-S6, N1-N12, R1). Gate: fast suite 449 passed, 11 skipped; make test-host 308016 checks, 0 failed; docs_check PASS; live files 12 passed. Report: /tmp/libazahar-py-fix9-report.md.

## Pointers
- Plan section: `docs/plans/phase-9.md:177`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: merge, review, freeze, release cores (909, 909b).
