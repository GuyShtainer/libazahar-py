---
id: laz-3100
title: lazpy
order: 3100
kind: phase
page: Release version 1.9.0
hours: phase-31
---
# Phase 31: the release of 1.9.0

## What it is
The route of phase 27 with 1.9.0's numbers. The push of the branch and the publishing need Guy's own word each.

## Exit gate
1.9.0 is public, and it installs from GitHub on the Mac and the PC.

## Evidence
- 2026-12-25 23:54 Guy's yes to the push of the branch `release-1.9.0`, once review, full tests and legal check have passed (item 3000 has the words). Publishing is asked again.
- 2026-12-26 00:15 preparation started on branch `p31` (from p30, 2690d90b): changed numbers, texts, scripts in `runs/p31`; brief `runs/p31/brief-prep.md`. It pushes, stages and builds nothing.
- 2026-12-26 00:23 preparation done on `p31` (0d9eb103..1823a9aa, report /tmp/libazahar-py-p31-prep-report.md): the plan file of phase 31 (in docs/plans on that branch), texts, release notes, scripts in runs/p31. Text tests 82 passed, 24 skipped; scripts' dry run 20 cases, none bad. 1823a9aa holds every sentence on lighter states and is dropped if 0037 stays out.
  Open for the release: BUILD_DIR (.claude/worktrees/rel31/build-core), WIN_FIXTURE and the PC's old core paths in `runs/p31/vars.sh` are unchecked; test_abi.py:86 needs 12 in its list of old hosts; NOTICES.md, pins, CI version and the "Tested" lines wait for the files.
- 2026-12-26 00:37 `p31` joined with the fixed `p30` (c1086333). Legal audit of the source done (opus, report /tmp/libazahar-py-p31-audit-source.md): no blocker for the branch push, 6 notes on texts. Two notes fixed in 037dadec (which tests ran on the Mac only, which Windows build was tested). Before the push: decide 0037 and drop or keep 1823a9aa. Before the tag: NOTICES.md from the release build, "in preparation" wording, pins, the audit of the files.
- 2026-12-26 00:37 The audit's look at 0037: it must add its change notice in savestate.cpp itself, needs a licence line in its header and its row in core/README.md. Handed to the agent on `p30-states`; the final patch gets one more legal look before the release core is built.

## Pointers
- Plan section: `docs/plans/roadmap-3.md` section 5
- Review: `docs/reviews/roadmap-3-review.md` (of the plan)

## Lessons and notes
- Lesson of phase 29: copy a state fixture out of a release clone before the clone is deleted.
