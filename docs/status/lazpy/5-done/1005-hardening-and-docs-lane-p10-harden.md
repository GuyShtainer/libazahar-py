---
id: laz-1005
title: lazpy
order: 1005
kind: step
parent: laz-1000
page: -
hours: -
---
# Live sessions: cap, idle end, faults, list, docs

## What it is
Cap, idle timeout, probe fault, stale list, clean, USING docs.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 L4 (rev 1).

## Evidence
- 2026-12-15 04:35 merged 6a3c963 (lane p10-harden: deab124, e38695c, 0932b5c; agent a004dcf4705061e09). Gate: fast `542 passed, 10 skipped, 115 deselected, 27 warnings in 154.21s (0:02:34)`; slow under the Mac lock `5 passed in 36.75s`; docs_check exit=0. Planted faults steps 1, 2, 3, 4, 6 RED (step 2 redone). On main after merge: live tests `82 passed, 9 skipped in 56.91s`. Report /tmp/libazahar-py-p10-harden-report.md. Mac emulator only; PC untested (needs L2).

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 L4
- Brief: `docs/briefs/p10-L4.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
ALONE_OK bug found: the owner's own session was ended by _watch 30 s after start; _watch now skips the ALONE end with LAZ_LIVE_ALONE_OK=1.
Killed holder: list shows dead; do exits 14 (end reason holder-died, end exit_code 13); a new start moves the old folder to _ended/<name>-<stamp>; clean keeps recipe-1.txt (+ end.json), clean --all removes it.
Killed worker: do exits 13, end.json reason crashed, pids gone. --fault off: probe app fault at frame 80, `do "wait 200"` exits 0, 200 frames, session alive.
touch default is 4 frames (DEFAULT_TOUCH), circle has no default (USING 2b corrected). A planted fault that drops only `self.slot = found` survives (the fd stays held); plant an early return instead.
