---
id: laz-5800
title: lazpy
order: 5800
kind: phase
page: Drawing takes as long as on a real console, quick enough to leave on
hours: phase-58
---
# Drawing times, made fast enough

## What it is
The optional setting that makes a draw take as long as on the console. It is built and within 15 % of the console, but counting the
pixels costs too much time on the computer. Guy, 2026-12-30 14:25, on the question card: "Make them faster first": 1.18.0 ships without them, a
later version gets them once the counting is quick enough.

## Exit gate
Its own plan and review; the accuracy rows (R1) still pass; the speed limit is met: at most 1.25 times slower in both drawing scenes,
unless Guy sets another limit; then new cores and the release tests.

## Evidence
- 2026-12-31 20:13 The drawing times are in core lazpy.14 and lazpy.15, off by default; with them on, the published accuracy table has 84 rows, -11.6 to +13.3 % (docs/USING.md). They ship with 1.19.0, not public yet.
- 2026-12-31 23:46 Closed. Public in 1.19.0 since 2026-12-31 23:44, off by default. Every part of the exit gate holds: at most 15 % off in the accuracy table, small scenes at most 1.194 times slower (limit 1.25), new cores on three systems, the release tests passed.

## Pointers
- The patches 0070 to 0073 and test T1: branch `p56-draw-times` (a4fc0971), taken out of 1.18.0 by 0db2063c
- Plan section: `docs/plans/phase-56.md`; the lane's report and the speed scripts: `runs/p55/report-k.md`, `runs/p55/r2-again/`

## Lessons and notes
- 2026-12-30 14:25 To beat (Mac, fastest of 100 stretches): bigdraw=1 0.120 -> 0.204 ms a frame (1.71 times), bigdraw=2 0.308 -> 0.478 (1.55), a large real app 2.00 -> 2.13 (1.06). The whole cost is the pixel count; the flat times without it cost nothing (0.95 and 0.99).
- The count's budget is already at its floor (25,000), so a smaller budget is no way out.
- Time it with short stretches in turn and take the fastest: the medians of long runs moved between 1.25 and 1.83 on a busy Mac.
- A test is missing: the count once never wrote its step number, so a list's budget saw 10 steps a vertex, and T2 to T4 passed.
- 2026-12-30 17:23 Planning started on Guy's question what else can be planned now (brief runs/p58/briefs/P.md, plan runs/p58/phase-58.md).
- 2026-12-30 17:38 Plan written (runs/p58/phase-58.md): make each counted vertex cheaper; first trial is a small program on the PC, no core build. Review started.
- 2026-12-30 17:57 Review (runs/p58/review.md): both plans GO after changes, 4 blockers each. The core part of the GPU load goes with the drawing times into lazpy.14, never into .13.
- 2026-12-30 18:06 Plans corrected; the trial started on the PC. Its worst case is a new third scene, many middling draws with a short shader.
- 2026-12-30 20:18 First trial (sonnet a4cba39065f4a24e3, 58-v at bad4c2ab, runs/p58/report-v.md): counting costs 24.1, 32.6 and 23.1 % of today's on the three scenes (limits 36, 45) with a cap of 171 triangles and 8 vertices at once; results equal on both compilers, all planted faults red. One vertex at a time fails (70.8 %). Slowdown 1.17x and 1.18x is an ESTIMATE from the plan's Mac figures. Judged by main: go on, 171 is above the 100 of the plan. Open: timing on the final code, the error of the cap against the console (model: 7.6 % standard deviation, 1 in 20 uneven draws over 15 %), arm64.
- 2026-12-30 23:19 trial re-timed on the final code: the count costs 20.8, 31.9 and 22.9 % of today's on the three big scenes (limits 36/45). Estimated, not measured: 1.15 and 1.18 times slower (limit 1.25). Not run: R1 to R5, no core has the new count yet. By the model 1 in 20 thinned uneven draws is over 15 % off; not compared with a console. runs/p58/report-v.md.
- 2026-12-31 02:32: lane K part 1 starts (patch 0073 reworked, T1 to T7, R2 on arm64), brief runs/p58/briefs/K.md, branch 58-k on 57-j's ccc8afd0. It does not wait for the x64 check: 0073 and 0074 share no file, only 0070 is rebased on 0074.
- 2026-12-31 03:17 lane K part 1 done (sonnet ad6a6d7da3f948e87, 58-k at 36cab073, runs/p58/report-k.md): 0070 to 0073 on 0074, unchanged. Mac: the count costs 27 to 29 % of the old one; scenes 1.14 to 1.19 times slower (limit 1.25) with the Mac busy, so R2 runs again on a quiet one. T1 to T7 pass, faults red. Not run: R1, R3, R5, the large app, Windows, Linux.
- 2026-12-31 03:19 main: N stays 171. The measured spread of 8.1 % is what the plan's formula gives for that mesh, and 171 is the largest cap the plan allows. The guide states the measured odds (1 thinned uneven draw in 14 is more than 15 % off). The as-built review judges this.
- 2026-12-31 03:19 lane L starts (patch 0075, `speed --pixels`), brief runs/p58/briefs/L.md; 58-g joins 58-k there.
- 2026-12-31 03:49 lane L done (sonnet a0004dcc079c707c2, 58-k at 9e9cff18, 58-g merged in, runs/p58/report-l.md): command words and `--pixels` in `speed`; all hand values met (18 words, `bigdraw=1` = 90,000 pixels), G1 to G4 green, each fault red; off means off (time new/old 0.961 and 1.010 at load 5.6). Fast suite 2118 passed, 1 known failure. Not run: R1 to R5, the large app, Windows, Linux.
- 2026-12-31 03:50 the as-built review starts (opus), brief runs/p58/briefs/R2.md.
- 2026-12-31 03:59 as-built review (opus aee5e04f3d4b0cf8e, runs/p58/review-asbuilt.md): GO after changes, no blocker, 6 points to fix, all taken, brief runs/p58/briefs/F.md. The worst: two unset inputs let leftover host memory into the count, which with `times="draw"` is the guest's clock. Main decided: a triangle over 1,000 pixels still counts once when the sample has fewer than 4 (a sky must not count k times); it makes some scenes 18 to 74 % too short in the sums, and the guide says so. The cap stays 171. Unset shader constants go into patch 0080 (laz-5700).
- 2026-12-31 04:52 the review's fixes are done and read by main (sonnet ae5ad09ea42ea0f86, 58-k at 1de1db04, runs/p58/report-f.md): only patches 0073 and 0075 changed; T1 to T7 and G1 to G3 pass, the count is equal on arm64 and x86_64 host builds, fast suite 2121 passed, 21 skipped, 1 known failure (the core pin). G4's state comparison was red once in 9 runs: 28 blocks after the guest memory that old and new core both never write (258 show when macOS fills fresh memory). Patch 0080 should set them, not proven yet.
- 2026-12-31 04:52 57-j with patch 0080 is merged into 58-k (93f7715e). The final core of lazpy.14, rows R1, R2, R3, R5 and the PC cores: brief runs/p58/briefs/F2.md.
- 2026-12-31 05:26 final core, half way (58-k at fc5410be, only 0080's context lines refreshed; runs/p58/f/lazpy14-final.dylib): 0 never-set blocks (258 before 0080), so G4's one red is explained; the state tests, T3 to T6, T9, G1 to G4, R5 (also with the shader JIT off) and R3 on the Mac pass. Open: R2 speed, R1 (84 rows), host T1, T2, T5, Windows, Linux.
- 2026-12-31 06:07 patch 0080 also sets the padding of the sound processor's status, which reached memory the guest reads (58-k f3b15733, its cores are built again); proof in item laz-6000.
- 2026-12-31 06:36 the final lazpy.14 cores are built from 58-k f3b15733 for Mac, Windows and Linux (sonnet ae5ad09ea42ea0f86, runs/p58/report-final.md, hashes in its line 1). Mac state test 5 of 5 with sound, core test 8 of 8; Windows live test 17 of 17; Linux T1, T2, T5, R3 pass. Drawing times, on the earlier core 35dcd136: no scene over 15 %, small scenes at most 1.194 times slower (limit 1.25), the large app 1.012 to 1.021. One red: Windows B7, the saved state differs from lazpy.12 by 2 bytes in 2 of 5 runs; counts equal, time 0.977 to 0.985. Read in the source: lazpy.12 never sets Mutex::priority, patch 0080 does; that these are the 2 bytes is not proven yet. Not run: drawing speed on the PC. Lesson: B7 looked run on Windows but was not, because the core's file name lacked "lazpy".
- 2026-12-31 06:47 both open rows are closed (sonnet ae5ad09ea42ea0f86, runs/p58/report-final.md). Windows B7: 10 runs, 3 red, always the same 3 bytes: Mutex::priority of AM::SystemUpdaterMutex (2) and ExtraHID::hid_period (1). The old core differs from itself there, the new core never does, and patch 0080 sets both fields: no fault of ours; the test names them (ebb62eaa). Drawing speed on the PC: 1.148 1.086 1.108 1.147 1.103 1.115 times (limit 1.25), load 4 to 15 %. Kept on the PC: D:/lazpy/p58f, 328 MB.
