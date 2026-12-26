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
none yet

## Pointers
- Plan section: `docs/plans/roadmap-4.md:150`
- Brief of the tool change: `runs/p35/brief-tools.md`, report to `runs/p35/report-tools.md`
- Review: none yet

## Lessons and notes
- From 1.10.0: the PC's fresh install waits for 6500 MB of free memory before it starts (`clone-pc.sh`); at 5.5 GB the fourth emulator copy was refused.
- `git diff v1.10.0 p34-b` over `core`, `NOTICES.md` and the files of `tools/build-files.txt` is empty (2026-12-26), so carry mode fits.
