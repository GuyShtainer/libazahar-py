# Phase 19: what was measured

One section per row of `docs/plans/phase-19.md`. Windows PC: Windows 10, RTX 3060, 16 logical CPUs, Python 3.10.11 without numpy, core `ffc7e9fd2e4e`,
host `d65d85e6a36f` (the published v1.6.0 files). `testapp-3d` is our test app; `REAL` is a large 3D homebrew app with a 12.55 MB state.
M1 on a quiet Mac was the last open row, taken 2026-12-30 (end of the M1 section). Raw logs are in `runs/p19/` (not in git); the lane's report is `docs/reviews/p19-rpc-report.md`.

## M1: how long do saving and loading a state take?
**PC, quiet, 2026-12-24 20:44 to 20:47: one limit missed.** A file save of the large app takes 4.8 s (limit 2 s). A raw save (memory only) takes 0.6 s.
Median / lowest / highest seconds over 10 rounds:

| Call | testapp-3d | REAL |
|---|---|---|
| raw save | 0.472 / 0.437 / 0.508 | 0.605 / 0.582 / 0.628 |
| file save | 0.494 / 0.468 / 0.610 | **4.765** / 2.041 / 6.279 |
| raw load | 1.131 / 1.054 / 1.313 | 1.311 / 1.221 / 1.483 |
| file load | 1.137 / 1.105 / 1.341 | 4.789 / 3.587 / 5.284 |
| file save / raw save | 1.05 | 7.88 |

- The host's log puts the difference in the SD card part: 1.2 to 5.4 s per save and 2.2 to 3.9 s per load for `REAL`. The PC's test folder is on a USB hard disk: the same 46 MB copy takes 0.6 to 1.4 s there and
  0.03 to 0.04 s on the PC's SSD (2026-12-24 21:10). The rest of the host's 1.2 to 5.4 s is slow on the USB disk (the disk itself, many small files or the virus scan: not
  separated); gone on the SSD, where a file save of the large app took 0.623 s against 0.603 s in memory (4.8 s on the USB disk).
- By the plan's rules: no load is over 10 s, so rewind keeps its place; the ratio is over 1.25, so phase 21's plan chooses the kind of state again; the script's
  rewind spacing is 1800 frames.
- Mac: a loaded rehearsal only, so no figure.

**On the Mac, core lazpy.11, 2026-12-30 02:56** (`state_times.py`, 10 rounds, seconds, median and highest; PASS, limits 1 and 2 s for a save, 10 s for a load):

| Call | testapp-3d (265 KB) | large scene (13.7 MB) |
|---|---|---|
| raw save | 0.120 / 0.272 | 0.171 / 0.384 |
| file save | 0.119 / 0.167 | 0.177 / 0.331 |
| raw load | 0.114 / 0.122 | 0.154 / 0.171 |
| file load | 0.114 / 0.118 | 0.155 / 0.169 |
| 60 frames after a load | 0.026 / 0.027 | 0.206 / 0.230 |

The test app ran on a quiet Mac (load under 6). The large scene began at load 5.0 and ended at 6.6, so its figures may be a little high. The first save is the slowest (0.27 and 0.38 s).

## M2: does saving a state change the run?
**No, on both machines.** Mac: three scenes. PC (20:22): `testapp-3d`, with 18 pictures, 2,098 log rows, the SD files and 2,087 memory blocks equal, and every save took
0 frames. One run per way of saving. The PC scene's sound is all zero, so it says nothing about sound there. Mac detail: `docs/reviews/p19-t2-report.md`.

## M3: what does a picture on every frame cost?
**PC, quiet, 2026-12-24 20:37 to 20:43: far under the limit of 60 frames a second.** Lowest / median over 5 repeats of 600 frames:

| Scene | run(600) | run(1) | run(1) + screens() | A picture costs |
|---|---|---|---|---|
| testapp-3d | 1753 / 1912 | 1439 / 1637 | **24.5** / 24.6 | 40.1 ms |
| REAL | 251 / 252 | 235 / 239 | **22.5** / 22.6 | 40.2 ms |

- A picture on every second frame would still give only about 48 frames a second (arithmetic).
- Not the cause (checked on the PC): the failed `import numpy` (0.36 ms) and Python's byte copy (0.012 ms).
- Very likely cause (read in the source and on the PC, not yet proven by a fix): `pick_memory_type` in `host/vk.c` takes the first memory type that is host-visible and
  coherent. On this card that is type 3, which is not cached; type 4 is the same plus cached. `convert` then reads it byte by byte: 192,000 pixels, 3 reads each, and
  40 ms / 576,000 is about 70 ns a read, in the range of uncached memory. Item laz-1903.
- **Fixed and proven (2026-12-24 21:09, PC, quiet):** with the cached type (4) the lowest rates are 454.8 (`testapp-3d`) and 151.9 (`REAL`) frames a second with a
  picture on every frame; a picture costs 1.5 and 2.5 ms. Each scene ends on the same picture as the run above.
- Mac: about 0.8 ms a picture; see the last section.

## M4: does an unencrypted .cxi boot?
**Yes, on the Mac**, with the same pictures as the `.3dsx`; a `.cia` is refused with exit code 3. Not run on Windows. `docs/research/cxi-boot.md`.

## M5: are the unwind tables any use?
**No.** `docs/research/unwind-tables.md`.

## M6: does a changed instruction take effect in a running app?
**Only after a breakpoint is added and removed**, on both machines. `docs/reviews/p19-w-report.md`.

## Rewind's cost and lazpy.5 against lazpy.6 on the PC (2026-12-25, 04:04 to 08:09)
One Windows PC, one emulator at a time, both cores built on that PC (not the released files; the build settings may differ). It was never
quiet: other programs used 14 to 21 % of the CPU all night (limit 10 %), so every row is marked "loaded".

| Scene | frames/s, rewind off | frames/s, rewind on | s per point | MiB per point | 300 frames back | 300 single steps off | on |
|---|---|---|---|---|---|---|---|
| testapp-3d | 4110 | 729 | 0.48 | 0.3 | 0.94 s | 0.11 s | 1.17 s |
| a large scene | 263 | 185 | 0.67 | 58.6 | 2.33 s | 1.22 s | 4.64 s |

| Core, test app, one copy, 20 s | round 1 | round 2 | round 3 | middle |
|---|---|---|---|---|
| lazpy.5, frames/s | 2559 | 2573 | 2567 | 2567 |
| lazpy.6, frames/s | 2644 | 2602 | 2563 | 2602 |

The new core is not slower here. The Mac figures are in the next section.

## On the Mac (2026-12-25, 11:41 to 12:19, load 4 to 8, one copy)

The tools still say "machine loaded" (the Mac had other programs open), so small differences below are not results.

- **A picture on every frame** (`tools/picture_cost.py`, `testapp-3d`, 5 repeats of 600 frames, lowest / median frames a second; the same
  lazpy.5 core): v1.6.0's host and Python layer 785.5 / 901.6, today's 740.9 / 829.6. About 0.8 ms a picture on both; the
  limit is 60 frames a second. The runs were an hour apart at different loads, so they do not show which one is faster.
- **`run(1)`, v1.6.0 against today** (rounds in turn): median 0.2383 ms and 0.2279 ms. The difference (4.4 %) is inside v1.6.0's own spread.
- **Rewind** (`testapp-3d`, 1800 frames, a point about every 600): 2692 frames a second off, 697 on. A point costs 0.39 to 0.54 s and
  250 to 367 KB; going back 300 frames takes 1.23 s.
- **lazpy.5 against lazpy.6** (3 rounds in turn, one copy, frames a second): 3865, 3948, 3951 and 3587, 3975, 3974. The new
  core is not slower; the low first round of lazpy.6 ran at the highest load (7.5).
- **Load a state** (1.11 s, limit 2.5 s): `gate_f2` "0 FAIL".

## Where a rewind point's time goes (2026-12-25, Mac, loaded)
The unstripped build of the released lazpy.6 (`dwarfdump --uuid` equal to the lane's `build-core` file), 12-CPU Mac, never quiet: every second below is **loaded**.
**Shares:** a worker saved raw states back to back for 20 s while `sample` watched it for 10 s (load 30 and 39). Raw files in `runs/p29/` (not in git).

| Part of one save (percent of the samples under `SaveStateBuffer`) | testapp-3d | large scene |
|---|---|---|
| walking the object tree (boost bookkeeping) | 34.8 | 19.1 |
| reading memory out | 13.8 | 11.1 |
| string growth (with the zeroing of the new room) | 12.1 | 10.6 |
| string copy | 6.5 | 3.8 |
| clearing the packing buffer | 6.7 | 5.2 |
| packing (zstd, level 3) | 26.1 | 46.8 |
| copying the result (merged into `SaveStateBuffer` by the compiler: its own samples) | 0.0 | 3.1 |
| other | 0.0 | 0.2 |
| GPU flush | none sampled | none sampled |

- No frames run between the saves, so the GPU had nothing to flush; the cost of a flush after real frames is not measured here.
- System time of the worker process over the loop: **20.7 %** and **17.7 %** of its CPU time.
- Raw state: 227 KB and 12.6 MB packed. A save in the loop took 0.38 s and 0.73 s.

**Seconds, loaded** (`state_times.py`, 10 rounds, median; waited 30 minutes for a quiet Mac, then ran at load 12 to 30):

| Call | testapp-3d | large scene |
|---|---|---|
| raw save | 0.271 | 0.512 |
| file save | 0.287 | 0.590 |
| raw load | 0.592 | 0.878 |
| file load | 0.551 | 0.798 |
| 60 frames after a load | 0.041 | 0.283 |

**Rewind** (`rewind_cost.py`, `testapp-3d`, load 30 to 63): frames a second off and on, 842 / 410 over 1800 frames and 862 / 502 over 3600; a point took 0.64 s and 0.53 s on average
(4 and 7 points). By the difference of the two runs, less the frames themselves, a point is 0.25 s. The two ways disagree and step 4 ran at a lower load, so **whether something
after a save costs time too is not shown**.

**Decisions for patch 0037** (roadmap 3, section 3.4):
- (a) Remove **all three**: string growth (12.1 / 10.6 %), string copy (6.5 / 3.8 %) and the clearing (6.7 / 5.2 %) each reach 5 % in at least one scene. Together 25 % and 20 %
  of a save: the most that this part can gain. The object-tree walk and reading memory out stay.
- (b) Packing is 26 % and 47 % of a save. 0037 builds levels 1 and 3 behind a switch; row S1 decides.
- (c) **Keep the buffer** between saves while rewind is on: system time is 20.7 % and 17.7 %, at least 15 %.
- (d) No quiet run yet: the release text says "rewind points are cheaper" and no number, unless steps 4 and 5 are taken again on a quiet Mac before it is written. (2026-12-26: patch 0037 was left out of 1.9.0, so its release text says nothing about rewind points.)
