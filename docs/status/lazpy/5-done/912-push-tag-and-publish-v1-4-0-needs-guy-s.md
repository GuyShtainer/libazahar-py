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
- 2026-12-03 10:14 final pre-push (10:09) on 24c47b2 in a fresh clone (runs/p9/911/pre3): 21 PASS, FAIL 12 = the 37 accepted
  history hits, check 13: 2681 blobs, 0 hits. Push check PASS (19 commits, no-reply, 0 findings); make check and fast
  tests (453 passed) on the Mac. Pushed main f702d3e..24c47b2; test-windows 47064098719 and test-windows-live
  47064098706 green. Tag v1.4.0 (annotated) at 24c47b2, pushed; release published
  (https://github.com/GuyShtainer/libazahar-py/releases/tag/v1.4.0), 14 files; downloaded back: the 13 digests match
  and SHA256SUMS equals the staged one.
- 2026-12-03 10:32 after publishing: PC (Windows 10) fresh clone from GitHub at v1.4.0, the no-compiler route (--no-build, no make
  step): 559 passed, 14 skipped, skips_check 0 problems (list w7). macos-live 47064832609 with host: release: recipe
  "verdict ok", but its pytest step 529 passed, 27 skipped, 17 errors; test-windows-live 47064873819 (dispatch, on the
  published core): 78 passed, 17 errors, RESULT: NOT A PASS. All 17 are setup errors of the new phase-9 tests under
  LAZ_REQUIRE_EMULATOR=1: 14 need the probe app (devkitARM; no runner has it), 3 a lazpy.2 core (none fetched on a
  runner). Not a release defect (the PC ran them all). Fix: LAZ_OPTIONAL_INPUTS (conftest; both live workflows set
  "probe_app old_core"; USING documents it): listed inputs skip with their reason, unlisted still fail; test_paths +3
  cases, fast tests 456 passed. The next push waits for Guy (a red CI run).
- 2026-12-03 10:49 the CI fix pushed on Guy's word ("Push and rerun (Recommended)"), main 6e9aaec: test-windows 47067687638
  green; dispatched reruns on the published release: macos-live 47067687361 (host: release) success, pytest 532 passed,
  44 skipped, 0 errors; test-windows-live 47067692972 success, 78 passed, 28 skipped, RESULT: PASS (lavapipe).
  STATUS, README and docs/release-notes/v1.4.0.md now say published, with these runs; examples/ci/macos.yml pins v1.4.0.
  Left as next steps, not this item's exit: the release page's notes still say "Not yet run" for macOS (a `gh release
  edit` is outward-facing, Guy's word); the PC STAMP redeploy and telling Gen3D, 3DP and 3DS-MCP first.

## Pointers
- Plan section: `docs/plans/phase-9.md:181`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: after Guy's word.
- Lesson (measured 2026-12-03): push-time runs of test-windows-live skip its live job; only a dispatch runs the
  emulator tests, and macos-live is dispatch-only. So new tests that need inputs a runner cannot make (the probe app
  needs devkitARM; a lazpy.2 core) went unseen until after publishing. Next release: dispatch both live workflows on
  the candidate commit before tagging (with host: build), and read their summary line, not the run's conclusion.
- Lesson: macos-live's "verdict ok" comes from the recipe step only; the pytest step's summary line is the result.
- `brew unpin openssl@3` is refused by the permission check (classed destructive); give Guy the command instead.
- `gh release view --json` has no isLatest field (use name, isDraft, isPrerelease, assets).
