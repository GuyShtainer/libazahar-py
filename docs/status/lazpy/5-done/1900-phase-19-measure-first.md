---
id: laz-1900
title: lazpy
order: 1900
kind: phase
page: Measure first: what saved states cost, what already works, and a private side test
hours: phase-19
---
# Phase 19: measure first

## What it is
The facts the later plans rest on, measured before anything is built: state times, whether a save changes a run, the cost of a picture per frame,
whether an unencrypted `.cxi` boots, unwind tables, code writes. It also holds a private side test, details kept outside the repo. No new feature.

## Exit gate
Each row of the phase 19 table has its answer and log in docs/research, and section 1 of the roadmap is confirmed or changed.

## Evidence
- 2026-12-24 19:44 the planner started (opus, ad17784802b8f739a) on `docs/briefs/p19-plan.md`.

- 2026-12-24 19:49 unwind tables measured (`docs/research/unwind-tables.md`): our code and libctru have entries, newlib (114 functions in the test app) and libstdc++ none,
  9 to 11 libctru stubs have a wrong empty one. `.ARM.exidx` is not worth reading; phase 22 reads prologues instead (roadmap 3.4).
- 2026-12-24 19:56 the plan is written, Rev 0: `docs/plans/phase-19.md`; its review runs on `docs/briefs/p19-review.md`.
- 2026-12-24 19:57 row M4 answered ahead of the revision: an unencrypted `.cxi` boots and equals the `.3dsx`, a `.cia` is refused cleanly (`docs/research/cxi-boot.md`).
- 2026-12-24 20:01 the real 3D scene still loads on the published core (picture read by the main session): the world is drawn at host frame 1669, the same frame in a repeat from a fresh folder with
  identical pictures. The screen still shows the flat game at that frame, so a run waits 180 more. A raw state there is 12,589,071 bytes, not the 3.9 MB of the plan. Loaded Mac: no speed figure counts.
- 2026-12-24 20:02 the review is in (`docs/reviews/p19-review.md`): go with changes, 1 blocker, 12 SHOULD, 7 NIT, all accepted. The blocker: reading guest memory flushes the GPU cache, so the control
  runs of "does saving change the run" were flushed too and the test could pass on a real difference. The planner's one revision started (opus, ad17784802b8f739a).
- 2026-12-24 20:06 the plan is revised (Rev 1, `docs/plans/phase-19.md`), the green light. First four lanes: D docs, B shared tools, W code writes, P the PC tree (`docs/briefs/p19-lanes.md`).
- 2026-12-24 20:08 test plan trimmed on Guy's word ("nesessary, minimal and made with the most efficient way"): M1 takes two scenes and 10 rounds, not three and 20; M2 on the PC takes the 3D scene only.
- 2026-12-24 20:09 M6 on the Mac (lane W, tests/p19_codewrite.py (removed by phase 22, in git before 5a7dcf82), `docs/reviews/p19-w-report.md`): a written instruction reads back at once but is not used until a breakpoint is added and removed; undone the same way; planted fault red. Windows is still to run, so roadmap 3.5's detour stays for now.
- 2026-12-24 20:11 lane B merged (`tools/scenes.py`, `tools/quiet_run.py`, 11 unit tests passed, all four scenes boot, planted fault red; `docs/reviews/p19-b-report.md`); its Windows branch has not run. Lanes T1 to T3 started.
- 2026-12-24 20:12 lane P: the PC tree `D:/lazpy/p8/p19` is ready (published files checked by sum, quickstart passed, the real scene's 28 files complete but not booted there); report in `runs/p19/pc/report.md` (not in git).
- 2026-12-24 20:14 M6 on the PC (run 20:12:52 to 20:12:54, rc 0, PASS): the same answer and the same rows as the Mac, so it holds on x64 and arm64. Roadmap 3.5's route through the breakpoint list is needed and stays; the fix in the write export is not a must-have of phase 25. Not known: whether the add or the remove does it.
- 2026-12-24 20:15 lane T1 merged (`tools/state_times.py`, `docs/reviews/p19-t1-report.md`): planted slowness red, a 2-round rehearsal of both scenes passed in 27 s on a loaded Mac, so none of its times count. Not run: Windows, the 4-minute stop, the LOADED verdict.
- 2026-12-24 20:17 lane T3 merged (`tools/picture_cost.py`, `docs/reviews/p19-t3-report.md`): planted slowness red; even on a loaded Mac a run with a picture taken every frame stayed above 196 frames a second in both scenes (limit 60, one repeat). The 5-repeat run and Windows are still to come.
- 2026-12-24 20:19 M2 on the Mac (lane T2, `tools/save_effect.py`, `docs/reviews/p19-t2-report.md`): saving a state, to a file or raw, changed nothing in all three scenes: pictures, sound, log rows, SD files and about 2,100 memory blocks equal the run without saves, and every save took 0 frames. Going back to frame 600 and running again gave the same pictures, log and SD files. Planted fault red, naming its block. One run per way. The script prints a difference after going back but does not fail on it (plan: it goes to phase 21). The PC is still to run.
- 2026-12-24 20:20 the PC run (M2, M3, M1) started: sonnet, a97fae8d47c0e7d6f, brief `docs/briefs/p19-rpc.md`.
- 2026-12-24 20:26 lane D merged (b2291bad, `docs/reviews/p19-d-report.md`): state sizes corrected, the help names .cxi and says a .cia cannot be run; 78 fast tests passed, docs_check PASS. M4 is complete on the Mac: 5 of 5 pictures equal between .3dsx and .cxi with draw=3d, planted draw=2d red (0 of 5), a .cia ends with exit code 3. Not run on Windows.
- 2026-12-24 20:26 M2 on the PC (test app, 20:22): PASS, the same as the Mac: pictures, 2,098 log rows, SD files and 2,087 memory blocks equal, every save 0 frames. Its sound was all zero, so it says nothing there. M3 and M1 run there now as one job.
- 2026-12-24 20:26 the weekly usage limit cut one agent at 20:21 (phase 23's planner; the notice names Dec 28, 14:00 as the reset). No new agents until then or until Guy says so.
- 2026-12-24 20:51 the PC run is done (a97fae8d47c0e7d6f, `docs/reviews/p19-rpc-report.md`); figures in `docs/research/phase-19-measurements.md`. M3 FAIL on the quiet PC: a picture costs 40 ms, so one per frame gives 22 to 25 frames a second (limit 60) → laz-1903, with a very likely cause in `host/vk.c`. M1: one limit missed, a file save of the large app takes 4.8 s (limit 2), raw 0.6 s → laz-1904. No load over 10 s, so by the plan the phase order stands. Open: M3 and M1 on a quiet Mac, the private side test.
- 2026-12-24 23:01 a private side test is done on the PC, details kept outside the repo. It changes nothing in the roadmap's order.
- 2026-12-25 17:54 M1 was taken again by phase 29, but under load (30 to 63), so it does not count. The quiet run is row O1 of phase 30.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:146`
- Review: `docs/reviews/p19-review.md`
- 2026-12-30 02:58 M1 on the Mac, the last open row: a state is saved in 0.12 s (test app) and 0.17 s (large scene) and loaded in 0.11 and 0.15 s, all limits kept (`docs/research/phase-19-measurements.md`). Every row has its answer: done.

## Lessons and notes
- Needs the PC switched on. It can change the order of the phases after it (roadmap section 1).
- A live call without a time limit can wait forever for a dead session: laz-1902.
- 2026-12-26 12:27 Correction: row O1 of phase 30 (cost of the call log, now PASS) does not answer M1. M1 is the time of a saved state on a quiet Mac. The PC has it: phase 19's own run, and row S1 of 2026-12-26 (raw save 0.62 s for the real scene, 0.46 s for the test app, lazpy.6 packing). Only the Mac figure is open; nothing waits for it. Take it with the next version's speed run.
- 2026-12-29 13:25 Still open: M1 only, how long a saved state takes on a quiet Mac; taken with the speed run of the next core build.
- The large scene's folder holds no game file on purpose: borrow it for the run and delete it after, as runs/p54/m1/run2.sh does. Without it the scene never gets ready, on any core.
