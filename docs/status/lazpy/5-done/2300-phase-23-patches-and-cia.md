---
id: laz-2300
title: lazpy
order: 2300
kind: phase
page: Patches and replaced files for homebrew, unencrypted homebrew .cia files
hours: phase-23
---
# Phase 23: patches and replaced files for homebrew

## What it is
IPS and BPS patches on a copy, a mods folder for `.cxi`, unencrypted homebrew `.cia` files, saves outside the SD folder. Python and a small host
change (dropped by its plan, rev 2: Python only, no host change).

## Exit gate
The tests of the phase 23 entry pass on both machines, the legal consult's conditions are met, and the help text names only file types that boot.

## Evidence
- 2026-12-24 20:06 the legal consult that opens this phase started (opus, ip-legal) on `docs/briefs/p23-legal.md`; it covers phase 26 too. No unencrypted-`.cxi` doubt is left (`docs/research/cxi-boot.md`).
- 2026-12-24 20:17 the legal consult is in (`docs/research/legal-phase-23-26.md`): every part may be built, nothing for the owner to decide. Conditions: `.cia` and `.cxi` are checked in Python and refused unless plainly unencrypted, the ticket is never parsed, only patches made from our own test app are shipped, only the running app's saves are shown, the words follow its section 6. The planner started (opus, a1dc3d462d1e80d13, `docs/briefs/p23-plan.md`).
- 2026-12-24 20:26 the planner stopped at 20:21 on the weekly usage limit, before it wrote a file. It is to be resumed (same agent id, SendMessage), not started again.
- 2026-12-24 20:59 the planner resumed (opus, a1dc3d462d1e80d13).
- 2026-12-24 21:06 the plan is written (`docs/plans/phase-23.md` rev 1, 5 to 8 h, report `docs/reviews/p23-plan-report.md`). It needs no host change: replaced files go into a copy of the app. The fresh review starts on `docs/briefs/p23-review.md`.
- 2026-12-24 21:13 plan reviewed: go with changes, 0 blockers, 18 SHOULD, 10 NIT, all accepted. Report: `docs/reviews/p23-review.md`. The planner makes the one revision.
- 2026-12-24 21:22 the plan is final (rev 2, `docs/plans/phase-23.md`): Python only, 5 to 8 h, all 28 findings taken; briefs `docs/briefs/p23-lanes.md`. Lanes A (patch readers), B (`.cxi`/`.cia` reader), C (RomFS, first half) and D (test app) start from branch `p23`.
- 2026-12-24 21:25 lane A (IPS and BPS readers) read and merged into `p23` (5f57e409): "4 passed", four planted faults red. Not proven: a patch made by another tool, anything near 1 GiB (`docs/reviews/p23-a-report.md`). For C: `prepare` checks both sizes on disk before it reads.
- 2026-12-24 21:32 lanes C (RomFS, first half), D (test app as `.cxi` and `.cia`) and B (`.cxi`/`.cia` reader) read and merged into `p23` (7860e349): "50 passed, 1 skipped". B's output of a real makerom `.cia` equals its `.cxi`, and the unpacked code equals the ELF. Not proven: no pack has booted yet, nothing on Windows (`docs/reviews/p23-b-report.md`, `p23-c1-report.md`, `p23-d-report.md`). Lane C goes on with `prepare` and `check_other_overrides`.
- 2026-12-24 21:32 at the wiring: `docs/map/runners.md` line 88 needs the eight files of `--p16-apps` and `make testapp-files` (devkitARM and makerom). The packs for lane L are in `runs/p23/D/`.
- 2026-12-24 21:45 lane C is complete and merged into `p23` (89ee95dd, `docs/reviews/p23-c2-report.md`): all parts before the wiring W are in. Not proven: no prepared copy has booted, nothing ran on Windows. W waits for phase 20 in main.
- 2026-12-24 21:58 the wiring W is on `p23` (82a5b992, map line 82fb6c1b), made after `p20` was merged into `p23`: `patch=`, `mods=`, `.cia` files, `save_dir`, help texts, USING section 12m. "70 passed, 1 skipped" on the files it touches, three planted faults red. Not proven: no prepared copy has booted on a core, nothing on Windows; `azhost run` still prints the core's own text for an encrypted app (phase 25). Next: lane L (live rows V1, V2), one full suite, one as-built review.
- 2026-12-24 22:04 an as-built review of the joined code starts beside lane L (opus, brief `docs/briefs/p23-asbuilt.md`).
- 2026-12-24 22:23 as-built review: merge with fixes, no blocker, 8 SHOULD and 10 NIT, all accepted (`docs/reviews/p23-asbuilt-review.md`). 31,723 damaged files gave only our own errors; 14 of 23 planted faults were not caught by the tests. Lane X makes the fixes (sonnet, a8e2f01592b9ffe97, `docs/briefs/p23-fixes.md`); N10 (release notes, STATUS) is the main session's after lane L.
- 2026-12-24 22:28 lane X, the review's fixes (S1 to S8, N1 to N9), read and merged into `p23` (df135d73): "33 passed, 1 skipped", five planted faults red (`docs/reviews/p23-x-report.md`). Not proven: Windows, files near 4 GiB. Known limit: an app whose own name ends in `.part` can lose its older copy on a failed start.
- 2026-12-24 22:36 lane L merged into `p23` (14a69cad): a patched `.cia` with replaced files boots and its state loads in another folder, Mac "1 passed in 6.80s", PC "1 passed in 3.54s"; both faults red on the Mac (`docs/reviews/p23-l-report.md`).
- 2026-12-24 22:48 `main` merged into `p23` (8222c7a1): two conflicts solved by hand, the guide (12k, 12l from phase 22, 12m from this one) and the symbols, now read by the reader that remembers its file, from the copy that boots. Not tested yet; tests first, then `main`.
- 2026-12-24 22:52 merged into main (620f0476) after "103 passed, 16 skipped" (fast tests of phases 22 and 23); still to do: the joined suite and the live rows on main
- 2026-12-24 23:44 closed: the live test passed on the joined `main` on the Mac and the PC, the as-built review found the ticket never parsed and no key code, and the help names .3dsx, .elf, unencrypted .cxi and unencrypted homebrew .cia.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:217`
- Review: `docs/reviews/p23-review.md`

## Lessons and notes
- First step: an ip-legal consult, which covers phase 26 too. Homebrew examples only.
- If no unencrypted `.cxi` boots (phase 19), the mods folder and `.cia` move to phase 25.
