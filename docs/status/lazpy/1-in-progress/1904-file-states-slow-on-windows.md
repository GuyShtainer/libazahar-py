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
- 2026-12-24 21:08 source read: on Windows the SD folder is copied file by file with `CopyFileA` (`host/plat/win_sdcopy.c`), nothing slow in the code; on macOS the same step clones the files. The scene's folder is 28 files, 46 MB.
- 2026-12-24 21:08 the PC's test folder is on `D:`, an external USB hard disk (WD My Passport, asked from Windows); `C:` is an NVMe SSD with 78 GB free. Windows Defender's live check is off; another antivirus may still scan that drive (seen on 2026-12-01). Likely cause: the USB disk, alone or with that scan.
- 2026-12-24 21:10 measured, PC lock free: the same 28 files (46 MB) copied 5 times on each drive. USB disk 748, 610, 955, 621, 1438 ms; SSD 32, 32, 29, 37, 41 ms. So the drive is the main cause: about 20 to 40 times slower.
- Still unexplained: the host logged 1.2 to 5.4 s for its SD step, more than 0.6 to 1.4 s. Not checked: load on the disk at that time, clearing the old folder, the antivirus, a larger live SD folder.

## Pointers
- The drive test: `runs/p19/1904/copy.ps1`, output `copy.out` (the same copy on both drives, 5 rounds, cleans up after itself).
- Figures: `docs/research/phase-19-measurements.md`, M1.
- Script: `tools/state_times.py`.

## Lessons and notes
- For phase 21: on an SSD the SD copy of this app costs about 0.03 s a point. A decisive check is one `tools/state_times.py` run with the workdir on `C:`. The small test app has the same copy step at 4 to 46 ms a save.
