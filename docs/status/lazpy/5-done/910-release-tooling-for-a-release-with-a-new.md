---
id: laz-910
title: lazpy
order: 910
kind: step
parent: laz-900
page: Phase 9: release tooling for a release with a new macOS core
hours: -
---
# Phase 9: release tooling for a release with a new macOS core

## What it is
`release_check.py`'s inherited-asset model, `mkrelease.sh`, `fetch.sh` (`lazpy.3` names and pins), `mknotices` from the new link line; laz-845's N6 and N4 merged from `audit-fu`.

## Exit gate
`release_check.py --self-test` all pass, each new check RED on its planted fault. Plan: `docs/plans/phase-9.md:179`.

## Evidence
- 2026-12-03 02:18: lane rel9 merged (8bf9b13 audit-fu N6+N4, 1bcc25f, 3b9640f): release_check's new-core model,
  mkrelease inherit mode, fetch.sh lazpy.3 and REL_TAG v1.4.0, build-core.sh in build-files.txt. Gate:
  "release_check self-test: 66 of 66 cases passed" (31 plants RED), shellcheck rc=0, docs_check rc=0,
  fetch_fallback "15 cases passed, 0 failed"; the same self-test on merged main 66 of 66. Placeholders for 911:
  LAZPY_CORE_SHA (FAIL), LAZPY_CORE_SHA_WIN, LAZPY_HOST_SHA_WIN, LAZPY_HOST_SHA_MAC (PEND). Live Mac checks SKIP until a
  lazpy.3 release core exists.

## Pointers
- Plan section: `docs/plans/phase-9.md:179`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: rel9.
