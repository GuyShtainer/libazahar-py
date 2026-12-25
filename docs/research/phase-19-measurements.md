# Phase 19: what was measured

One section per row of `docs/plans/phase-19.md`. Windows PC: Windows 10, RTX 3060, 16 logical CPUs, Python 3.10.11 without numpy, core `ffc7e9fd2e4e`,
host `d65d85e6a36f` (the published v1.6.0 files). `testapp-3d` is our test app; `REAL` is a large 3D homebrew app with a 12.55 MB state.
Still open: M3 and M1 on a quiet Mac. Raw logs are in `runs/p19/` (not in git); the lane's report is `docs/reviews/p19-rpc-report.md`.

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
  0.03 to 0.04 s on the PC's SSD (2026-12-24 21:10). The rest of the host's 1.2 to 5.4 s is unexplained (laz-1904).
- By the plan's rules: no load is over 10 s, so rewind keeps its place; the ratio is over 1.25, so phase 21's plan chooses the kind of state again; the script's
  rewind spacing is 1800 frames.
- Mac: a loaded rehearsal only, so no figure.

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
- Mac: a loaded rehearsal showed 1 to 2 ms a picture; the quiet run is open.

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

The new core is not slower here. The Mac figures are still open.
