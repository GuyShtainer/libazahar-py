---
id: laz-1610
title: lazpy
order: 1610
kind: step
parent: laz-1600
page: Audio capture tested on the Mac
hours: -
---
# Audio capture on macOS

## What it is
`run(audio=True)` and `do --audio` were proven on the PC; on macOS they are untested. Prove them, fix what fails.

## Exit gate
The audio live tests pass on macOS with the project's own core, with a check of the pitch heard, not only "not silent".

## Evidence
- 2026-12-22 11:06 done, merge 28128dd (lane commit d86f752). `tests/python/test_audio_live.py` 3 passed on the Mac with core lazpy.4 (runs/p16/main/au.log).
  Nothing was broken: CI skipped the audio tests because no release ships the tone app. Measured: left 439.995 Hz, right 659.986 Hz,
  equal samples on repeat and across batch seams, and `do --audio` equals `run(audio=True)`. New test: `test_split_batches_join_and_repeat`
  (goes red when the single run is one frame longer).

## Pointers
- Plan section: none yet (the phase 16 plan comes after the facts)
- Brief: `docs/briefs/p16-facts.md`
- Report: `docs/reviews/p16-au-report.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- Not checked: LLE DSP, a homebrew app other than the tone app, long batches. The macOS CI job still skips these tests (no tone app there).
