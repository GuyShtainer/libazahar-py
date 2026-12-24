---
id: laz-1904
title: lazpy
order: 1904
kind: step
parent: laz-1900
page: Find out why saving a big app's state to a file takes 5 seconds on the PC
hours: -
---
# File states of a big app are slow on the PC

## What it is
On the quiet PC a file save of a large app takes 4.8 s in the median (2.0 to 6.3) and a file load 4.8 s, while the same state kept in memory takes 0.6 s and 1.3 s.
The host's log puts the difference in the copy of the SD card folder. Rewind (phase 21) wants to carry that folder with each point, so its plan needs the cause.

## Exit gate
The cause is named from a measurement on the PC, and phase 21's plan says how rewind carries the SD folder within its time limit.

## Evidence
none yet

## Pointers
- Figures: `docs/research/phase-19-measurements.md`, M1.
- Script: `tools/state_times.py`.

## Lessons and notes
- Not checked: antivirus, the disk, or the number of files against their size. The small test app has the same copy step at 4 to 46 ms a save.
