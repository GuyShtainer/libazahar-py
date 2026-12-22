---
id: laz-1660
title: lazpy
order: 1660
kind: step
parent: laz-1600
page: Add a missing licence credit to the released cores' notices
hours: -
---
# A missing MIT notice in NOTICES

## What it is
One Azahar source file that is compiled into our cores carries two copyright headers. `NOTICES.md` credits only the first (yuzu); the second,
"2017 socram8888/amiitool", MIT, is missing. The releases already out have the same gap.

## Exit gate
Every NOTICES file names amiitool with the full MIT text, `tools/mknotices.py --check` (or its test) fails when a compiled file has a second
licence header that no group names, and the next release notes mention the fix.

## Evidence
none yet

## Pointers
- Plan section: none (a small fix, its brief is `docs/briefs/p16-notice.md`)
- Review: none yet
- Found by: `docs/reviews/p16-ip-report.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 11:03 checked by the main loop: `amiibo_crypto.cpp` lines 5 to 7 carry the second header; no file under tools/, core/ or NOTICES.md names it.
- Legal consult: no need to pull the published releases; fix it in the next one.
