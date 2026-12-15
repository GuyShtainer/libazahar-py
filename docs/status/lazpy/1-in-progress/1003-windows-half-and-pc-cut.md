---
id: laz-1003
title: lazpy
order: 1003
kind: step
parent: laz-1000
page: Windows half and PC cut (lane p10-pc, L2)
hours: -
---
# Live session on the Windows PC over ssh

## What it is
Detached holder on Windows by L0's route, named pipes, D: sessions, hard-linked game file, ALONE marker, live.cmd for the requester.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 L2 (rev 1).

## Evidence
- 2026-12-15 05:02 part 1 (acd3fbd30230d41b9) PARTIAL: branch p10-pc 9e552b6..08d4b66, Mac suites pass, 3 planted faults RED; PC gate, 35-min check, PC faults, copy-sd, cleanup left; slot-HANDLE bug in Holder._end on Windows. Part 2 brief dd044f8, builder a0385407c1279e785.

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 L2
- Brief: `docs/briefs/p10-L2.md`, part 2 `docs/briefs/p10-L2b.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
- A new /tmp lane report must get its docs/storage/in-use.tsv row before the next commit: the pre-commit storage_check refuses an unmapped /tmp/libazahar-py-* path (measured 2026-12-15).
