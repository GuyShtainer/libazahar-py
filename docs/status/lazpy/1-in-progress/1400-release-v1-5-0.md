---
id: laz-1400
title: lazpy
order: 1400
kind: phase
page: Release v1.5.0: phases 10 to 13 (live sessions, feature parity, HOME, right eye, microphone, registers, step, breakpoints, watchpoints) published on GitHub
hours: phase-14
---
# Phase 14: release v1.5.0

## What it is
Publish phases 10 to 13 as v1.5.0 by the v1.4.0 route (items 911 and 912): version and release docs, the lazpy.4
cores (attested Windows DLL from CI, Mac dylib), host zips from host-bin, staging with mkrelease.sh, the v1.5.0 state
fixture, fresh-clone checks on Mac and PC, the pre-push release check, the legal audit, then tag, push and publish,
post-publish checks, and the users told.

## Exit gate
The release is published with every asset; a fresh download passes clone_check on the Mac; release_check --pre-push
PASS; the release-legal-audit says shippable. Plan: docs/plans/phase-14.md.

## Evidence
- 2026-12-18 10:35 started on Guy's word ("i recall saying yes" to publishing, after "You can push to github"). Main pushed
  66fa1f3, Windows CI green on bdaed16. Version v1.5.0 (v1.4.0 is the latest published; a v1.5.0 notes draft exists).
- 2026-12-18 plan written (opus a8b478ed700cbde40): docs/plans/phase-14.md, 14 steps; report docs/reviews/p14-plan-report.md.
  New attested core-win64 run needed (none for lazpy.4); fresh Mac core build so build.inputs names a public commit.
- 2026-12-18 10:55 review (opus a4a1e707a3f42a8fc, docs/reviews/p14-review.md): go after fixes. Blockers: B1 GitHub's
  Windows runners lost unzip (test-windows-live dies at fetch.sh:222 since 12-17, hidden by continue-on-error; host-bin
  uses unzip -l too), B2 build-core.sh reads only its first argument (use --detach alone), B3 w7.txt lacks the Windows
  skips fast.txt got. Should-fix S1-S9 (route a in test_live_windows, winlive list from dispatch 47067692972, the
  source app to the PC, one app for both v1.5.0 fixtures, --no-build clone options, a Mac runner simulation, legal
  source read early, Guy's word asked once, a busy-Mac fallback). Cost 8-10 h.
- 2026-12-18 10:55 Guy (asked once, S8): PC shared install switch to v1.5.0 "Yes, switch and tell them (Recommended)";
  CI-only fix pushes after publishing "Yes, CI-only fixes (Recommended)" (anything touching released code or files asks).
- 2026-12-18 10:59 revision 1 (opus a8b478ed700cbde40): every review finding taken, none rejected; cost 8-10 h; briefs
  docs/briefs/p14-rel15.md and p14-docs15.md. The revision is the green light. Steps are tracked as Evidence lines
  here (one item, as phase 13 did), not as items 1401-1415. Apps checked: REL_APP ba106998, SRC_APP f076f4a2.

## Pointers
- Plan section: docs/plans/phase-14.md; the v1.4.0 route: docs/status/lazpy/5-done/911-*.md, 912-*.md
- Review: docs/reviews/p14-review.md

## Lessons and notes
- Guy 2026-12-18, verbatim: "i recall saying yes. did you push to github? do we need a release? make sure the page is up
  to date with updates and features."
