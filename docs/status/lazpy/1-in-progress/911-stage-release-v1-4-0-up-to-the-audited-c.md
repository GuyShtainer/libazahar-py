---
id: laz-911
title: lazpy
order: 911
kind: step
parent: laz-900
page: Phase 9: stage release v1.4.0 up to the audited candidate
hours: -
---
# Phase 9: stage release v1.4.0 up to the audited candidate

## What it is
Section 6's list in order: version and docs, fixtures on both machines, the candidate with push P2 for host-bin, fresh-clone runs on both machines, the pre-push release check, the Gen3D and 3DP runs, the legal audit, then stop.

## Exit gate
`release_check.py --pre-push` PASS (check 13 PASS on the Mac); both fresh-clone runs pass; the audit says shippable. Plan: `docs/plans/phase-9.md:180`.

## Evidence
- 2026-12-03 04:11 started: 911.1 (version 1.4.0 and the release docs) dispatched in lane rel14docs from ba508be, brief `docs/briefs/911-docs.md`; 911.2's PC half and 911.3 wait for P1.

## Pointers
- Plan section: `docs/plans/phase-9.md:180`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: stage v1.4.0 (911, with sub-steps 911.1-911.8).
