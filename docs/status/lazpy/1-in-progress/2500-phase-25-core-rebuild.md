---
id: laz-2500
title: lazpy
order: 2500
kind: phase
page: One rebuild of the emulator core: lid, battery, POWER, muting single sound channels
hours: phase-25
---
# Phase 25: one core rebuild

## What it is
Everything that needs the core, once: core lazpy.6, host ABI 12. Must have: lid, battery and charging, POWER, voices, texture list, drain without a
save. May drop: sleep messages, steps, registers, lighter compression, cheats on and off, cycle counter, call log, code writes.

## Exit gate
The tests of the phase 25 entry pass for every row that ships, the full suite passes on both machines, and speed stays within the spread of lazpy.5.

## Evidence
- 2026-12-24 19:46 facts for its plan: a source reading on re-reading options and texture addresses (sonnet, acf2262f9e0c250de). No feature is built yet.
- Facts for the plan (2026-12-24, source reading only, nothing run): `docs/research/option-and-texture-facts.md`. The 3D slider gets
  its own small export; re-reading all options on a running app is not clean.
- 2026-12-24 21:32 the planner started (opus, a84289e89a1d54834) on `docs/briefs/p25-plan.md`.
- 2026-12-24 21:45 the plan is written (`docs/plans/phase-25.md` rev 1, 8 to 20 h, one patch file per part, `docs/reviews/p25-plan-report.md`); the fresh review runs (`docs/briefs/p25-review.md`).
- 2026-12-24 21:51 the review is back: go with changes, 4 blockers, 12 smaller findings, 7 nits, all accepted (`docs/reviews/p25-review.md`). Four optional parts are cut before any building (item laz-2590). The one revision is running, with the lane briefs.
- 2026-12-24 22:04 the plan is final (rev 2, `docs/plans/phase-25.md`, 7 to 18 h, the upper half likelier; briefs `docs/briefs/p25-lanes.md`; finding by finding `docs/reviews/p25-rev2-report.md`). Two halves of findings were refuted from the source: the app must always be sent the wake message, and options cannot change while running. The host clears translated code after a write into the program. Branch `p25` made from main; lanes A (base patch, export list, dev build), F (host, ABI 12) and H (test apps) start; B to E wait for A's build, G for F and the merges of phases 20, 22, 23.
- 2026-12-24 22:11 lanes A (base patch), F (host) and H (test apps) started from 7c71241f. H is read and merged into `p25` (5bc2950b): both apps build without warnings, "host_test ok", one planted fault red (`docs/reviews/p25-h-report.md`); neither app has been booted, and the app writes its exit line from `main`, because libctru calls the exit hook after the log is closed.
- 2026-12-24 22:23 lane F (host side, ABI 12) read and merged into `p25` (c80e9036): make, `make check`, `make test-host` (309675 checks) and `make test-version` ok, 0 failed, `test_raw_state.py` "7 passed", four planted faults red (`docs/reviews/p25-f-report.md`). Not proven until a run on the new core: the three places that send kept values again, the call before each frame, the drain in a live session, dropping translated code after a write; Linux and Windows builds.
- 2026-12-24 22:32 three details settled before lanes C and D, from phase 26's review: voice word 33 is the last buffer id, a texture row's stride is in pixels, a second `tex_watch(1)` empties the lists. No export is missing for the viewers, so one core rebuild is enough.
- 2026-12-24 22:33 lane A read and merged into `p25` (cded2e19): base patch 0026, one export list, version lazpy.6; the Mac dev build is green (22:13 to 22:31), "20 passed", self-test "75 of 75 cases passed", 25 retro_ and 21 lazpy_ names, one planted fault red (`docs/reviews/p25-a-report.md`). Not proven: a boot of the new core, real Linux and Windows builds.
- 2026-12-24 22:36 lanes B, C, D and E started from `p25` cded2e19.
- 2026-12-24 22:48 lanes C and D merged into `p25`: patch 0029 (voices muted by mixing them into a buffer nothing reads, a table of 40 words for each voice) and 0030 (texture and render target lists, physical read). Accepted: the four memory regions listed again, since the core's own check is private; the voice table describes the buffer now playing; muting without the HLE sound is an error. Changed at the merge: the texture list is that of the frame just run, not the one before. Compile and patch checks only, no build and no boot (`docs/reviews/p25-c-report.md`, `docs/reviews/p25-d-report.md`; the report of D describes the list before that change).
- 2026-12-24 22:52 core lanes B (lid, battery, POWER, sleep) and E (drain, slider, steps, cycles, cheats) merged into `p25`, then main (phases 20, 22, 23) joined it (b12c0f92). All core patches are written; nothing is linked or booted. 0..65535 is the range of steps per hour (P2 and USING must say so)
- 2026-12-24 22:56 the core join: 18 names added (39 in the export list on `p25`), all 36 patches and 14 stacks with parts left out apply at `--fuzz 0`, "lazpy sleep rule: all checks passed"; nothing linked yet, the Mac dev build is next (runs/p25/join/build.sh)
- 2026-12-24 22:59 lane G (Python controls) is merged into `p25` (15adf051): "1 passed", its fault red; no emulator (`docs/reviews/p25-g-report.md`). Step P2 (`emulator.py`, `errors.py`) started from there. An opus review of the joined core patches runs beside it.
- 2026-12-24 23:06 the Mac dev build of the joined core passes (build rc=0, 39 `lazpy_` names), not booted yet; step P2 is built and read (`p25-g` 7dc0ed58, 8 passed, `docs/reviews/p25-p2-report.md`), not merged yet.
- 2026-12-24 23:09 step P2 is merged into `p25` (66d9af24): 8 passed, 7 deselected. The review of the joined core patches is in (`docs/reviews/p25-core-review.md`): go with changes, no blocker, 1 should, 4 nits, all accepted; fix brief `docs/briefs/p25-fixes.md`. A second Mac dev build follows the fixes, before the Windows build.
- 2026-12-24 23:14 `main` with rewind is merged into `p25` (95571a2e): 143 passed, 15 skipped. Step P3 (rewind repeats the controls) started, brief `docs/briefs/p25-p3.md`; the core review's fixes are still being built.
- 2026-12-24 23:15 the core review's five fixes are merged into `p25` (e826ebd2): test-host 309681 checks 0 failed, sleep rule table passes, all 36 patches and every left-out stack at `--fuzz 0`, three faults red (`docs/reviews/p25-fix-report.md`). Known limit: a state saved after the lid opens, before the app reads the wake-up, loses a POWER press that was waiting. The second Mac dev build is next.
- 2026-12-24 23:16 step P3 is built (`p25-p3` 284ed0b1, `docs/reviews/p25-p3-report.md`): `back()` repeats the eight kinds of control at their frames and undoes later values after the load; a listener that raises on "load" no longer skips the breakpoints. 55 passed, 2 deselected on the fake host, three faults red. Not merged yet, not run on a core. Limits: a control changed inside an open frame breaks the journal; `back()` past the first `set_battery` leaves the battery with the caller's values.
- 2026-12-24 23:17 step P3 is read and merged into `p25` (13061689).
- 2026-12-24 23:20 the ABI 12 host builds on the Mac from `p25` 13061689. Started beside each other, brief `docs/briefs/p25-last.md`: the live tests (written first, run when the core is built), the user docs, and the as-built review of the host and Python side.
- 2026-12-24 23:26 the user guide of the new controls is merged into `p25` (f3499138, `docs/reviews/p25-docs-report.md`); docs_check 8 PASS. 24 `p25 live` marks wait for the live rows. Found there: a `voices`, `gpu` or `cheats` object kept from before a Wireless link still sends; fix with the review's findings. No test covers `back()` past the first `set_battery`: L1 checks it.
- 2026-12-24 23:28 lane I part one is committed on `p25-i` (e98976fa): 18 live tests of the new controls and the state test, collected and skipped cleanly without a core; none has run on a core yet. Part two waits for the core build with the fixes.
- 2026-12-24 23:31 as-built review of host and Python side (`docs/reviews/p25-asbuilt-review.md`): SHIP WITH CHANGES, no blocker. All four findings accepted (encrypted-app message, two test gaps, objects kept from before a Wireless link); fix lane `p25-fix2`. No blocker, so no re-check.
- 2026-12-24 23:36 the as-built review's four findings are fixed (eb7f38ff, sonnet aea0763b98d53b205, `docs/reviews/p25-fix2-report.md`) and merged into `p25`, `p25-i` and `p26`. The review had no blocker, so no re-check. Lane I part one's report: `docs/reviews/p25-i-report.md` (18 tests collected, all skipped without the new core). Nothing of phase 25 ran on a real core yet.
- 2026-12-24 23:38 the first Windows dev build started on the PC (sonnet, ab9c65d68794a70f5), from `p25` fdea356f.
- 2026-12-24 23:43: tests/python/test_abi.py still expected ABI 11 (7 failed); it now follows the constant and refuses an ABI 11 host too: 19 passed on `p25` 4d479379, merged into `p25-i` and `p26`.
- 2026-12-24 23:51 the Mac dev core with the review's fixes is built (23:48, 36 patches, 0 rejects, lazpy.6, sha256 ca228622, `runs/p25/devcore-mac/`). Lane I part two runs the live rows on it since 23:49: its first boot.
- 2026-12-24 23:54 the new Mac core boots and every live row passes at the first run (lane I part two, sonnet a8a36912c05899864, `docs/reviews/p25-i2-report.md`): L1 "7 passed", L2 to L5 "10 passed", states between lazpy.5 and lazpy.6 "1 passed"; median in-memory load 798 ms on lazpy.5, 556 ms on lazpy.6 (Mac in use). Host fault H6 red, then green. The 8 core faults wait for a fault build, which is running. `p25-i` is merged into `p25` (80c8fe32) and `p25` into `p26` (5fbb500d). Not proven: Windows, Linux, a real 3DS.
- 2026-12-24 23:55 all 8 core faults are red in the rows they should break and the other rows stay green, on a core built with its fault switches on (`runs/p25/faultbuild.sh`, `runs/p25/i/faults.sh`): L1 "4 failed, 3 passed", L2 "1 failed, 2 passed", L3 "1 failed", L4 "1 failed, 2 passed", L5 "2 failed, 1 passed"; the same core with no fault on "17 passed in 13.44s". The dev core is unchanged (sha256 ca228622) and holds no fault switch.
- 2026-12-24 23:56 the live results are in the user guide (`p25` 38e936fd, sonnet a2810e0bb0f4975c3, `docs/reviews/p25-marks-report.md`): no mark is left, docs_check 8 PASS, map_check OK; one wrong sentence corrected (objects kept from before a Wireless link are refused); claims no row proves are marked as not tested on the real core. Merged into `p26` (095e7adf).
- 2026-12-25 00:03 to do before the release core is built: correct the wrong notice line in patch 0026 (the base patch, on `p25`) (`docs/reviews/p27-n-report.md`); the patch sum changes, so not later. The Windows dev build waits only for a free slot for its one boot.
- 2026-12-25 00:05 the wrong notice line is out of patch 0026 (`p25` 49253023, comment only): all 36 patches apply to the clean source with fuzz 0 and no offset, sweep "0 gaps". Both dev cores (Mac, PC) were built before it, so the release core needs its own build, as planned.
- 2026-12-25 00:15 patch 0032 changed (`p25` cadfcbe7): `lazpy_slider` also writes the kernel's shared page, so the app sees the slider in the next frame. All 36 patches apply to the clean source, none rejected, no offset. The Mac dev core is rebuilt (4a9a8add; the old one kept in runs/p25/core-ca228622); phase 25's live file runs on it (`runs/p25/i/slider.log`). The PC's dev core has the old behaviour until its next build. To do: the licence sweep once more on the release-core commit.
- 2026-12-25 00:17 phase 25's live file on the rebuilt Mac core (4a9a8add, `p25` cadfcbe7): "17 passed in 17.89s" (`runs/p25/i/slider.log`).
- 2026-12-25 00:17 the interface docs lane (ABI 12 section of docs/HOST-API.md; sonnet a5479d4dcadbe22cc, worktree p25-api) started from cadfcbe7. It merges into `p25`, then `p25` into `p26`.
- 2026-12-25 00:18 the ABI 12 section of docs/HOST-API.md is written (`p25-api` d46edd5a, sonnet a5479d4dcadbe22cc, `docs/reviews/p25-api-report.md`): 16 calls in header, exports and page, docs_check passes. Read, not merged yet. Before the merge, correct: the "Tested" lines (the slider in the next frame IS proven on core 4a9a8add, phase 26 live file; both files ran on it); in host/azhost.h the meaning of `*dropped` (uses, not rows) and voice word 33; the `face` text in _controls.py (a shadow row may hold binding + 1); the sentence in USING "Writes to code" that a `.cia` header gives the code range (it does not; the whole range is used).
- 2026-12-25 00:18 open, from the same report: only `azh_read_phys` refuses an open frame; the setters pass (host/controls.c `gate()`), and a control changed inside an open frame breaks rewind's journal. Proposed: the setters refuse with AZH_E_ORDER "a frame is open: run on first", with a test; do it together with the phase 26 review's fixes, on `p25`.
- 2026-12-25 00:19 the interface docs are corrected and merged into `p25` (68824c46), and `p25` into `p26` (636e0da4); docs_check passes on both. Only comments, a docstring and docs changed. The open-frame guard is still to do.
- 2026-12-25 00:23 first Windows build of the new core (sonnet ab9c65d68794a70f5, 23:38 to 23:57): 36 patches, 0 rejects, build rc 0 in 15 minutes, the DLL exports the 39 names of core/EXPORTS, host built, "abi=12". Its boot did not run: two emulator copies of others were on the PC. It is not finished on that build, because patch 0032 and the host change; one new build proves both. Logs: runs/p25/pcdev/job.log.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:248`
- Review: `docs/reviews/p25-review.md`

## Lessons and notes
- Guy named sleep on 2026-12-24: that row is dropped last, and Guy is told.
- A dropped row gets its own item here and ships no public name.
- From phase 23 (its review, S18): reword the core's "must be decrypted" text; `azhost run` prints it too.
