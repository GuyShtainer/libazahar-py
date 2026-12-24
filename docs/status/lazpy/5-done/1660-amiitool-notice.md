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
- 2026-12-22 11:13 lane p16-nt (f72edf0) merged as 9284308. `NOTICES.md` names amiitool with its full MIT text; the sweep of 4104 compiled files found two more
  missing credits, bimg and the glslang C interface (both BSD-2), added too. `tools/mknotices.py` exits 1 on a second header no group names.
- Lane-reported: the old script fails 3 of the 5 new test cases. Rerun by the main loop: `test_mknotices.py` 5 passed, `release_check.py --self-test` 66 of 66.
- Still open: the next release notes must mention the added credits; the Windows notices file is written by CI, so read it there at the next core build.
- 2026-12-23 13:37 waits for the next release (Guy's word). At that release: the notes mention the added credits (amiitool, bimg, glslang C interface); read them in the Windows notices of the new core build; take `p16_core` off
  `LAZ_OPTIONAL_INPUTS` in `macos-live.yml` and `test-windows-live.yml`; as-built finding N5 (docs/reviews/p16-r-report.md) at the next core build.
- 2026-12-24 19:11 done with v1.6.0: the published notes (line 70) name amiitool, bimg and the glslang C interface; amiitool is in both published notices files, NOTICES.md and NOTICES-windows-x64.md; p16_core is off LAZ_OPTIONAL_INPUTS in both live workflows; N5's comment went into patch 0025 before the core build (plan phase-17 row 2n).

## Pointers
- Plan section: none (a small fix, its brief is `docs/briefs/p16-notice.md`)
- Report: `docs/reviews/p16-nt-report.md`
- Found by: `docs/reviews/p16-ip-report.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 11:03 checked by the main loop: `amiibo_crypto.cpp` lines 5 to 7 carry the second header; no file under tools/, core/ or NOTICES.md names it.
- Legal consult: no need to pull the published releases; fix it in the next one.
