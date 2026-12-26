---
id: laz-3400
title: lazpy
order: 3400
kind: phase
page: Next version, 1.11.0: button steps in one line, one shared game file, runs that repeat
hours: phase-34
---
# Phase 34: steps, linked game file, fixed console ids

## What it is
The building phase of 1.11.0, no new core. Lane A: the live step language for plain scripts. Lane B: big files linked in and left out of states, and
fixed console ids. Lane D: the guide. The lanes run one after another, then one as-built review, then one merge into `main`.

## Exit gate
The test plan of phase 34 passes on the joined branch, the as-built review has no open blocker, and the branch is merged (`docs/plans/roadmap-4.md`, section 4).

## Evidence
- 2026-12-26 18:42 started on Guy's "keep building next" (2026-12-26). Lane A starts on branch `p34-a`.
- 2026-12-26 18:51 lane A built, tip da0d9135, core lazpy.8 (694e04be): 61 tests without an emulator, A1 and A1b live, all passed on the Mac. A release sent at once turns A1b red ({0: 3 frames, 8: 2, 15: 2}); A1 alone let it through.
- 2026-12-26 18:51 lane B started on branch `p34-b`, from lane A's tip.

## Pointers
- Plan section: `docs/plans/roadmap-4.md`, section 4
- Review: none yet
- Briefs: `runs/p34/brief-A.md`, `brief-B.md`, `brief-D.md`

## Lessons and notes
- Not proven yet, for the review and phase 35: a live run of the `run --steps` command, `do` with until, home, motion or shot on an emulator, Windows, the full suite.
- Emulator tests in a worktree: `/usr/local/bin/python3` (the shell's first python3 has no pytest) and the released core from `dl/lazpy-core`.
- Main's own rows: B6 (step 0's recipe once more through the new option), the PC job, the join.
- The old `--sd-link` on Windows still hard-links the owner's own file. It is documented 1.x behaviour; it stays in 1.11.0 with a plain warning unless Guy says otherwise.
