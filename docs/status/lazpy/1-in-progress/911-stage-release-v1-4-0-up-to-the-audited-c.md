---
id: laz-911
title: lazpy
order: 911
kind: step
parent: laz-900
page: Phase 9: stage release v1.4.0 up to the audited candidate
hours: -
---
# Phase 9: stage release v1.4.0 up to the audited candidate

## What it is
Section 6's list in order: version and docs, fixtures on both machines, the candidate with push P2 for host-bin, fresh-clone runs on both machines, the pre-push release check, the Gen3D and 3DP runs, the legal audit, then stop.

## Exit gate
`release_check.py --pre-push` PASS (check 13 PASS on the Mac); both fresh-clone runs pass; the audit says shippable. Plan: `docs/plans/phase-9.md:180`.

## Evidence
- 2026-12-03 04:11 started: 911.1 (version 1.4.0 and the release docs) dispatched in lane rel14docs from 9754c0a, brief `docs/briefs/911-docs.md`; 911.2's PC half and 911.3 wait for P1.
- 2026-12-03 04:14 911.1 merged a8ceecd (lane rel14docs 49f04ba..046170c): version 1.4.0, `docs/release-notes/v1.4.0.md`, README and STATUS (staged, not published); docs_check rc 0; release_check self-test 66 of 66; fast suite on main after merge 450 passed, 10 skipped. Report `/tmp/libazahar-py-rel14docs-report.md`. 912 follow-ups: CI.md and `examples/ci/macos.yml:27` to v1.4.0 at publish; STATUS's pending claims and head after publish.
- 2026-12-03 04:15 911.2 Mac half: on the Mac release core (sha a9eed52e...), v1.0.0's fixture loads (1 passed); the v1.4.0 fixture made (`tools/mkfixture.py v1.4.0`: core 2126.2-lazpy.3, app ba106998..., 600 frames); both load (2 passed). Script and lines: `runs/p9/911/mac-fixtures.sh`, `mac-fixtures.txt`. The PC half waits for the attested DLL (P1).
- 2026-12-03 08:48 911.2's PC half: both release fixtures (v1.0.0 and v1.4.0) load on the attested Windows DLL in PC G (pass, 1.3 s and 1.5 s; 909 Evidence).

## Pointers
- Plan section: `docs/plans/phase-9.md:180`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- The 911.1 brief listed movie play as new; it is not (`lazpy_movie_play` unused by host and Python), so the notes say "Not new".
- Step name in the plan: stage v1.4.0 (911, with sub-steps 911.1-911.8).
