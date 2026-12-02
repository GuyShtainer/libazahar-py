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
<!-- unchecked:begin (the plan file is being written) -->
`docs/plans/phase-9.md` written by an opus planner, one adversarial opus review written beside it, the revision
applied; then the builds per the plan (push and release still need Guy's word).
<!-- unchecked:end -->

## Evidence
none yet

## Pointers
- The parked step and its findings: `docs/status/lazpy/6-parked/833-c3-exact-inputs.md`
- The leak: `docs/status/lazpy/5-done/829-b9-load-handle-leak.md`
- Review: none yet

## Lessons and notes
Read this part only when you work on this item.
