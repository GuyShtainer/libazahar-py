# Phase 57, backwards debugging: measurements

Mac (Apple silicon), 2026-12-30, core `version 2126.2-lazpy.11` (a local build without the drawing times), busy with
another project's work (load 35 to 60), so the fastest and the 10th percentile stand beside the median. PC (x64): not
measured. "Large scene" is the heavy two-screen scene of `phase-19-measurements.md`.

## Is a replay equal (before the code)

| What | Result |
|---|---|
| Test app with breakpoint, watch and busy counts, 600 frames from a point | equal 3 of 3 |
| Test app `bigdraw=2`, 600 frames | equal 3 of 3 |
| Frame ends, registers and memory after stops and steps, with and without the code cache dropped | equal 6 of 6 |
| Breakpoint, watch, 3 hits, 5 steps (one over a thread switch), one register write in the first run | equal 3 of 3 |
| Large scene, 10 points, 60 frames each, first run as it goes on after a save | **equal 0 of 10** |
| The same, each point loaded again right after it is saved (what `debug=True` does) | equal 10 of 10 |

Why the first large-scene run differed: one byte of the app's memory (and its second address) and the DSP's memory are
not the same in a run that goes on after a save and in one that loads that save; two replays of it were equal to each
other. A run that loads its own save is a replay like the later ones. The DSP's memory is left out of the check.

## The check

| What | fastest / p10 / median |
|---|---|
| One fingerprint, large scene (139 MB) | 0.179 / 0.185 / 0.189 s |
| One fingerprint, test app (136 MB) | 0.269 / 0.287 / 0.338 s |
| Notes every 10 frames against none, large scene (ratio) | 1.00 / 1.02 / 1.02 |
| Notes every 10 frames against none, test app (ratio, 0.6 ms a frame plain) | 1.28 / 1.37 / 1.14 |

## `changed()` and running forward

Five questions each, asked in turn; with five, the 10th percentile is the fastest. Running forward: 12 stretches of 120
frames, the two copies in turn.

| Scene, `every=` | written 0 to 2 frames ago: fastest / median | never written (all history): fastest / median | ms a frame plain: fastest / p10 / median | with `debug=True` | ratio |
|---|---|---|---|---|---|
| large scene, 120 | 2.43 / 3.87 s | 21.7 / 34.0 s (1,909 frames) | 1.79 / 1.83 / 1.88 | 6.19 / 6.35 / 6.45 | 3.47 / 3.48 / 3.43 |
| large scene, 600 | 3.53 / 4.37 s | 20.0 / 35.6 s (3,348 frames) | 3.04 / 3.96 / 4.87 | 5.01 / 5.20 / 7.35 | 1.65 / 1.31 / 1.51 |
| test app, 120 | 0.89 / 0.94 s | 9.65 / 9.71 s (1,500 frames) | 0.18 / 0.25 / 0.33 | 2.41 / 2.55 / 3.05 | 13.1 / 10.3 / 9.2 |

The plan's estimate for the large scene at `every=120` (about 40 % slower) was wrong: it is about 3.5 times.

## Part 2: stepping back (E1, R9)

Mac (Apple silicon), 2026-12-30, core `version 2126.2-lazpy.12` built with the backwards interface (8f1c3a27), Mac lock
held and no other emulator or build beside it. Large scene, `Rewind(every=120, debug=True)`, `exact_watch`. The whole
output:

```
scene start at frame 1849
changed(0x624544) 2.68 s by=store sure=True hits=1, 0 frames back
from a frame end: first step 3.19 s -> pc 0x2fb4ac frame 3410 thread 3
from a frame end: next steps (29) median 0.47 s, min 0.46, max 0.48; 30 bs 16.7 s
run to a breakpoint: breakpoint frame 3410
from a breakpoint: first step 2.99 s -> pc 0x2ed374 frame 3411 thread 3
from a breakpoint: next steps (29) median 0.52 s, min 0.52, max 0.56; 30 bs 18.2 s
```

The targets were 2 s for the first step and 0.5 s for the next ones; the first is 1.5 to 1.6 times over, inside the
factor of 3 at which `step()` would have been left out.

## `times=cpu` with `debug=True` (C6)

Small test app with `rewrite=1` (a function written anew each frame), 3 boots: `last()`, `step()` 1, 20 and 20 and
`cont()` were equal 3 of 3, with the translated code dropped after each point and also without that drop (a load of a
point already drops it, by inference). The drop is kept; no run here fails without it.

## A rule for `why()` (W1)

The rule: take the base register of the failing access, find where it was loaded from, ask `last()` for the last write
there, go to it, take the register it stored, repeat. On the test app's one planted chain (a copied pointer) it gave
`origin_use <- origin_copy <- origin_store` in 3.07 s (core lazpy.12 build above, `every=120`). The other two planted
faults the plan named (a pointer from a table, a sum) are not in the test app and were not run, so the bar (3 of 3) is
not passed and there is no `why()`.
