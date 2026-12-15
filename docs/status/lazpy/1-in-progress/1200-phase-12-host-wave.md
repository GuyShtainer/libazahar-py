---
id: laz-1200
title: lazpy
order: 1200
kind: phase
page: Host wave: HOME button, right-eye image and microphone from a WAV file, with no core rebuild
hours: phase-12
---
# Phase 12: host wave (HOME, right eye, mic)

## What it is
The phase 11 items deferred because each needs a spike but no rebuild of the Azahar core: HOME button (laz-1108),
right-eye image (laz-1113), microphone fed from a WAV file (laz-1114). Guy 2026-12-15 21:0x asked for a "true 100%"
finish, so the deferred waves continue after phase 11.

## Exit gate
Defined by docs/plans/phase-12.md once the plan and its one opus review are done.

## Evidence
- 2026-12-15 21:20 opus planner launched (adf327d25fcd6097b), plan to /tmp/libazahar-py-phase-12-plan.md.
- 2026-12-15 21:32 Plan Rev 0 in docs/plans/phase-12.md (419 lines; lanes L0, spikes S1-S3, L1-L5, E, R, F, D1-D3; ~13.5 agent h). Stale item anchors corrected in the plan (1108 input.c:148/:220, 1114 env.c:232). Opus review launched (ae0a85e600344b879).
- 2026-12-15 21:44 Plan review (ae0a85e600344b879, 21:33-21:44): APPROVE WITH CHANGES, 1 blocker (touch under side-by-side is broken in the core: refuse touch under stereo), 10 majors (allow-list modes, factor 2 only, GFX_RIGHT in the app, exact mic calls, unit-test pacing, no load-gated RSS, hooks= start line, golden re-record, D2b deploy, park HOME by desk check), 15 minors; no second review needed if Rev 1 takes them. Q1-Q4 decided as the reviewer recommends. docs/reviews/phase-12-plan-review.md. Rev 1 by the planner.
- 2026-12-15 22:03 L0 p12-app (branch p12-app): test-app hooks `stereo` and `mic`, `hooks=` on the start line, parsers, stereo_check.py, golden_diff.py, golden re-recorded (only the start line's hooks= and f=1's s= differ). Fast suite 859 passed, 0 failed; golden passes with LAZ_REQUIRE_EMULATOR=1; boots per key logged. Report /tmp/libazahar-py-p12-app-report.md.

## Pointers
- Plan section: docs/plans/phase-12.md; deferral reasons docs/plans/phase-11.md:109-115, :704-719
- Review: docs/reviews/phase-12-plan-review.md

## Lessons and notes
- Phases 12 and 13 follow phase 11's deferral split (Q4): host wave first, then the core wave (1111, 1112, 1115).
