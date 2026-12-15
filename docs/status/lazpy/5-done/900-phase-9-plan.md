---
id: laz-900
title: lazpy
order: 900
kind: phase
page: Phase 9: the next core build (exact-frame inputs and the Windows state-load leak), plan only for now
hours: phase-9
---
# Phase 9: the next core phase, its plan

## What it is
The plan for the next core build: a core patch so recorded inputs replay on exact frames (laz-833, parked), the
Windows state-load handle leak fix (laz-829's finding), the core rebuilt for both systems, the host call and an
`exact_inputs` option with a live test. Widened by Guy's answer (2026-12-03, goodnight round): "if there are more ways of improving it, so my other
sessions would benefit than sure, plan these features and build them". So: plan, one review, revise, then build.

## Exit gate
`docs/plans/phase-9.md` written by an opus planner, one adversarial opus review written beside it, the revision
applied; then the builds per the plan (push and release still need Guy's word).

## Evidence
- 2026-12-03 01:02: plan rev 0 written (docs/plans/phase-9.md, 200 lines; 12 steps 901-912, 12.9 h estimated to a
  staged v1.4.0).
- 2026-12-03: the one opus review: BLOCK (B1: the per-frame lookup's zero-jitter claim holds only for reads near
  VBlank; B2: rev 0 contradicts Guy's answers; majors M1-M8), docs/reviews/phase-9-plan-review.md.
- 2026-12-03 01:20: rev 1 written: all 21 findings applied, none declined (its Review response table); 21.1 h
  estimated to a staged v1.4.0 (range 17-30). The revision is the green light: build lanes next (step 901 first).
- 2026-12-15 19:27: every phase 9 step done (909 last: the quiet state boot passed twice at load ~10). v1.4.0 is published; its notes edit and the PC STAMP redeploy wait on Guy (handoff). DONE.

## Pointers
- The parked step and its findings: `docs/status/lazpy/6-parked/833-c3-exact-inputs.md`
- The leak: `docs/status/lazpy/5-done/829-b9-load-handle-leak.md`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- 2026-12-03, Guy's answers to the plan's questions (asked in this session), word for word:
  - Push a branch p9 for the CI builds: "Yes, branch p9 only (Recommended)" (not main, no tag, nothing published).
  - Docker on the Mac for Windows test builds: "No, use the PC or GitHub".
  - Ship without the leak fix if the 3-hour search fails: "Hold the release".
  - Scope (the other projects' asks in; the remote Emulator and RAM-based admission out): "Yes, as planned (Recommended)".
  - Q5 (ask Gen3D and 3DP to run their own scripts on the candidate) was not asked; taken as yes.
- 2026-12-03: what the revision must apply from Guy's answers: no Docker (Windows test builds on the PC's MSYS2 or CI
  on branch p9); the leak search is not boxed to 3 h for shipping (the release is held until it is fixed); CI may
  push branch p9 only (expected-green pushes; main, tags and releases need his word).
- map_check fails on a pointer to a file not yet written (an item naming its future plan file); wrap the line in
  `<!-- unchecked:begin` / `<!-- unchecked:end -->` until the file exists.
