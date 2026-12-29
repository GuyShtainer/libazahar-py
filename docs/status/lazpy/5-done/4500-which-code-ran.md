---
id: laz-4500
title: lazpy
order: 4500
kind: phase
page: Which code ran: the functions of an app that a test reached, and the tests that reach a function
hours: phase-45
---
# Which code ran

## What it is
Lists the app's functions a run reached and picks the tests for a change. Needs a small change of the emulator core. For 1.15.0.

## Exit gate
Gate G3 of the plan; if it fails, up to 64 named functions per run with today's core.

## Evidence
- 2026-12-29 12:12 step A started: patch 0043 in lane 51-core, in one build with 0044 to 0048.
- 2026-12-29 12:54 step A done, patch 0043, on the Mac: 128 functions against breakpoints, 0 differences (70 reached, 58 not); start again, state load and Thumb work. The limit of 5 % for the cost (G3c) is NOT met as the plan measures it: host time +7.6 % and +17.1 % at a machine load of 12 to 34, where equal runs differed up to 2.4 times; by counted instructions +0.08 % and -0.41 %. Open: host time again on a quiet Mac with the release core. The planned check missed one planted fault (every instruction marked); the added one (second instruction of a function) finds it and joins the core's gate. Not run on x64 yet. Steps B and C: lane 51-py.
- 2026-12-29 13:14 steps B and C merged (69f29ac8): host ABI 14, `emu.cover`, `reached`. R1 and R2 green, their planted faults red (report runs/p51/py/report.md). The fast suite had 3 stale test files (fixed, 48 passed), the whole suite is due once more at the release. The host's own refusal of a state of the other console has no test (Python refuses first). Next: G3a and R2 on Windows, G3c on a quiet Mac, the as-built review.
- 2026-12-29 21:08 the review's findings 2 to 7 are fixed and merged (fbe2f1d7): `--files` says "run all" for an entry without files, `save` refuses an empty result, the guide records from the first frame. 4 tests red before, 7 passed after (runs/p51/fix/report.md).
- 2026-12-29 21:12 the fixed Mac core: G3a, R2 and M5 pass; G3c by instruction count passes (limit 5 %): the watch off against lazpy.8 -0.51 % (3D scene) and -0.06 % (saved state), on against off -0.09 % and -0.11 % (runs/p51/fix/gates.sh).
- 2026-12-30 00:05 public in v1.15.0 (tag on 4cb6d276, 2026-12-30 00:04); `runs/p51/pcgate/pcgate.py` (G3a, R2, M5) passes on the PC with the release files.

## Pointers
- Plan: `docs/plans/phase-45.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
none yet
- 2026-12-29 13:19, core lazpy.9 on the Mac: the cost limit holds (G3c: -1.8 % and -4.9 % host time at load 5 to 8, +0.08 % and -0.41 % instructions; the +7.6 % and +17.1 % before came from a busy Mac). The check for the Windows PC is written and passes on the Mac: `runs/p51/pcgate/pcgate.py` (G3a with its negative half, R2, M5; 7 seconds).
- 2026-12-29 as-built review (`docs/reviews/p51-as-built.md`), open: finding 2 (`reached --files` leaves out a test whose entry has no source files; `save` must refuse an empty result), 3 (guide: key by `request.node.nodeid`), 4 (guide: record from the first frame), 5 and 7 (nits).
