---
id: laz-3500
title: lazpy
order: 3500
kind: phase
page: Release 1.11.0: scripted steps, linked game files and fixed console ids, with the same emulator core as 1.10.0
hours: phase-35
---
# Release 1.11.0

## What it is
The release of phase 34. The core, its sources, the notices and the test app are the files of 1.10.0, byte for byte; only the Python code, the texts and the two host zips are new.

## Exit gate
The four rows of the table in the plan section: carried sums, a 1.10.0 state loads, 1.10.0 refuses a state with files left out, fresh installs with the one full suite on the PC. Then Guy's word to publish.

## Evidence
- 2026-12-26 19:30 release tools, branch `p35-tools`, tip f9c19b25 (16e2bb21, 6ccb0792, f9c19b25), merged in 9af92d29: carry mode takes v1.10.0, one variable for the tag and one for its sum in each tool. Self-test 91 of 91; good files 15 PASS rows, no fault of the carried files; one changed byte in a core zip refused by both tools. Report `runs/p35/report-tools.md`.

- 2026-12-26 19:38 version 1.11.0 and the texts are commit 407395e4 (docs_check clean, wording rules clean). `shot NAME` is no step of `Emulator.do`: the notes say `shot`. Release scripts written in `runs/p35`; `clone-mac.sh` also runs the shipped example and lets the 1.10.0 install refuse its state (`refuse.py`).

- 2026-12-26 19:41 source audit of 407395e4 (`runs/p35/audit-source.md`): code, ids, linked files and licences clean; two blockers, wording only, fixed: fixed ids on Windows had no run (test B5 then passed there, 1 passed), and three records had wording that did not belong in this repo.

- 2026-12-26 20:05 branch `release-1.11.0` pushed at 47c1b091 (0 hits, 0 FAIL); host-bin run 51984273873: Windows passed, the Mac job got no machine from GitHub on the first try (19:57) and was run again. First staging made, pins in the commit of this line.

- 2026-12-26 20:39 full suite on the PC in a fresh clone of 69b3a412 with the staged files: 2074 passed, 78 skipped, 2 failed, both in `test_p34_links.py` and both the test's own fault: its stand-in host wrote `.meta` with Windows line ends (the product keeps the bytes), and the holder test did not expect the console window the PC's test run has. Fixed in the commit of this line, tests only.
- 2026-12-26 20:45 the two failed tests fixed in ea6fc907 (tests and records only); staged again, byte for byte equal; `test_p34_links.py` in the same PC clone: 45 passed. The PC check stands on these two runs.
- 2026-12-26 21:21 fresh install on the Mac: 6 passed, the example, the way back to v1.10.0 and its refusal of the new state.
- 2026-12-26 21:22 Guy, asked whether to publish: "always yes! why do i have to say it over and over??" A release of this project whose checks passed is published without asking from now on.
- 2026-12-26 22:08 v1.11.0 is public, tag on ea6fc907, 14 files equal to the staged ones, `main` on GitHub moved to it; installed from GitHub on the Mac and the PC, quickstart ok on both.

## Pointers
- Plan section: `docs/plans/roadmap-4.md:150`
- Brief of the tool change: `runs/p35/brief-tools.md`, report to `runs/p35/report-tools.md`
- Review: none yet

## Lessons and notes
- From 1.10.0: the PC's fresh install waits for 6500 MB of free memory before it starts (`clone-pc.sh`); at 5.5 GB the fourth emulator copy was refused.
- `git diff v1.10.0 p34-b` over `core`, `NOTICES.md` and the files of `tools/build-files.txt` is empty (2026-12-26), so carry mode fits.
- Carry mode crashed since 1.7.0 (a renamed function): its self-test runs only `carry_rows`, never `run_checks_carry`, so a run on real files is the only proof of it.
- The scripts of `runs/p32` for a carried core: `P=runs/p32`, the folder names and the lock names stand in most of them, not only in `vars.sh`. To change: `stage.sh` (no core folder, no Windows core artifact: `--inherit v1.10.0`, the two host folders), `pre.sh` (no `source-check.sh`, no `--gate-f2`, a build folder with the carried core), `after-ci.sh` (host files only), `pins.py` (REL_TAG_PREV becomes v1.10.0, the core sums stay), `p3.py` (new texts), `clone-pc.sh` (6500 MB; the v1.10.0 fixture on the PC), `clone-mac.sh` (the core of 1.11.0 is the one of 1.10.0, so v1.10.0 does not refuse it: that row goes).
- Test app `testapp-sdopen` has a new button: take the `.3dsx` and `.elf` of `p34-b`'s `build/`, not of `runs/p32/apps`.
