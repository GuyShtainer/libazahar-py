# Phase 46: the speed watch (part 1 for 1.14.0 with today's core; part 2 for 1.15.0, core lazpy.9)

Rev 1, 2026-12-29, opus planner, after one opus review (`docs/reviews/p41-47-review.md`). Nothing was run. [C] checked, [A] assumed. `py/` = `python/libazahar/`; `S/` = the core's `src/core/`.

## 1. What and why
The same steps on every build; a warning when a scene needs more work than before. It builds on the scene player of phase 42 and gives `compare` its work column.

## 2. What is measured
| Number | Part | Use |
|---|---|---|
| Draws, vertices, fills and copies per frame (`emu.gpu.draws()`, `py/_draws.py` [C]) | 1 | warned about |
| Frames in which the app drew, per 60 (non-empty lists [C]) | 1 | warned about: a scene that fell from 60 to 30 |
| Frames until a text came (loading time; `until` [C]) | 1 | warned about |
| Host seconds | 1 | shown, **never** a warning: this machine runs other work beside it |
| **Busy ticks per app core and frame**: how full the processor is | 2, patch 0044 | the main number from 1.15.0 on |

`emu.cycles` cannot serve: it is the clock of the guest, the same per frame whether the app works or waits [C, `py/emulator.py:1799`, patch 0035].
Busy ticks = ticks run minus ticks idled. The core knows both, but forgets the idle part at every step of its clock (`idled_cycles = 0`, `S/core_timing.cpp:227`; `Idle()` adds to it, `:260` [C]).
**Patch 0044** adds, just before that line, `busy_ticks += cycles_executed - idled_cycles`, and one export `lazpy_busy(u64 out[4])`. Always on (one line per time slice), not part of a saved state, so Python uses differences only.

**The limit, printed in every report:** "Work in the emulator, not speed on a real 3DS." The core counts each instruction with a fixed table (`S/arm/dynarmic/arm_tick_counts.cpp:552` [C]); it knows no cache
misses or slow memory, graphics work finishes in no guest time apart from small fixed waits (`S/hle/service/gsp/gsp_gpu.cpp:427-524` [C]), and a loop that waits by spinning counts as work.
So it finds "this build does 20 % more in this scene", and not "this scene misses 60 frames on the console". A 2D app that draws with the processor has empty draw lists: part 1 then says "no draws to compare".

## 3. The command
`python -m libazahar speed LIB.ini [STATE ...] [--app FILE] [--frames 600] [--steps FILE] [--save FILE] [--against FILE] [--limit 5] [--model old|new]`
- For each state: made by the recipe for this build, then 600 frames without input (or `--steps`), in the scene player. One line per scene (part 2: and core).
- `--save`: writes the numbers (JSON: app, core and system sums, version, model, scenes; part 2: `speedup` too). `--against`: compares; exit 1 when a scene needs more, 0 when not.
  A file from another core version, system or model (part 2: or with another `speedup`) is refused with the reason: the numbers do not carry over.
- "More" = above `--limit` percent **and** above the scene's noise. Noise = the spread of three plays that start 0, 7 and 13 frames later, saved with the numbers; not the scene's own rhythm, which would blind the
  tool on a scene that swings. The report prints the limit used for each scene. Scenes with less are listed without a warning. Shown too: the worst group of 5 frames (the core's clock adds up in slices, so one frame alone is not exact).
- `emu.busy` (a tuple per core, part 2) for people's own scripts.

## 4. Gates
- **G4a (part 1, before the command is merged):** the same build twice: spread 0 in draws, vertices, drawn frames and loading time (exact inputs repeat on one machine [C, `docs/USING.md` 10a]); the quiet pairs of G2: 0 warnings
  over at least 10 scenes; testapp `draw=3d` against `draw=3d cube=1` (one more quad per frame, `testapp/README.md:9` [C]): warned. **Fallback:** numbers are shown, no warnings.
- **G4b (part 2, on the development core, same build job as G3 of phase 45):**
  1. One build, 5 fresh runs of 600 frames: spread 0.5 % at most in busy ticks.
  2. The quiet pairs: 0 warnings at 5 % over at least 10 scenes.
  3. The number is right: testapp's new key `load=N` (N thousand rounds of plain arithmetic per frame; `busy=` will not do, its thread sleeps [C, `testapp/source/hooks.c:195-201`]): twice the N adds twice the ticks ±5 %; without it: under 2 % busy.
  4. Loud, on a scene that swings: 10 % more work is warned about.
  **Fallback:** when 1 or 2 fails, ticks are shown without a warning and part 1's warnings stay. When only 2 fails, first try `--limit 10` and say so in the guide.

## 5. Shared with compare (phase 42)
Same player, states per build, JSON and start check. `compare` prints the same "more" line for each place, from the one rule in `py/_speed.py`; part 2 adds the ticks to both.

## 6. Steps
| Step | What | Who |
|---|---|---|
| 1A | `py/_speed.py`, `py/_speed_cli.py`, the line in `compare`, guide, S1 and S2; G4a. Starts when phase 42 A is in | sonnet |
| 2A | patch 0044 beside 0043 in the development tree, G4b | opus writes, sonnet runs |
| 2B | export (`core/EXPORTS`, Windows export list), `host/controls.c` part, host 14: one change with phase 45 step B | the lane of phase 45 step B |
| 2C | `emu.busy`, the ticks in `speed` and `compare`, guide; S1 and S2 get the ticks; phase 49 step D in the same lane | sonnet, after phase 45 C (both touch `emulator.py`) |
| D | part 1 in the review of 41-43, part 2 in that of 45 | opus |
| E | hand run: a first app, its last two builds; read the report with a person's eye | main loop |

## 7. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| S1 | the rule: over the limit but inside the noise, over both, less, no draws, loading time; a file of another core or model refused | made-up JSON | fast pytest | right verdict for each | noise left out |
| S2 | the numbers and the command | testapp `draw=3d` saved, then `cube=1` with `--against` (part 2: `load=` in the same two boots) | one live test, 2 boots | exit 1, names the scene and the number that rose (part 2: and the core) | part 1: only the first frame's list counted; part 2: idle ticks not taken off |

**Size.** Too narrow? Cores 2 and 3 of the New 3DS are counted by the same line of code; G4b looks at them once. Overkill? No: "same build, no warning" is G4a's and is not repeated in the suite.

## 8. Risks
| Risk | Answer |
|---|---|
| Read as real console speed | the sentence of section 2 in the output, the guide and the JSON |
| Draws alone miss a slower processor part | said in 1.14.0's guide: "work of the graphics chip and loading time only"; part 2 closes it |
| The app waits by spinning (part 2) | busy near 100 % on an idle scene: the report says "this scene spins or is full" |
| Old numbers after a new core | refused by the sum; run the old build again |
