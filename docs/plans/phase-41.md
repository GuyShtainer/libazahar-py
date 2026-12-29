# Phase 41: the explorer, a hunter with a memory (for 1.14.0)

Rev 1, 2026-12-29, opus planner, after one opus review (`docs/reviews/p41-47-review.md`). Nothing was run. [C] = checked at the place named, [A] = assumed. `py/` = `python/libazahar/`.

## 1. What and why
`hunt` starts every session at the same saved places, so 60 seconds of play is as deep as it ever gets. The explorer saves a state at each screen it has not seen
and goes on from there, also in the next run. It leaves a map: one picture per screen, the steps to it, and a state library file. It reports breaks as `hunt` does.
No new core, no new host. Weak point, said openly: in a 3D world every camera angle is a new picture. So the trial (section 3) comes before any product code.

## 2. The command
`python -m libazahar explore LIB.ini [STATE ...] [--frames 43200] [--seed 1] [--copies 2] [--keys A,B,...] [--no-touch] [--elf FILE] [--out DIR] [--max-mb 1024] [--max-screens 200] [--model old|new]`
- Start places: the library's states, as in `hunt`. The console is the library's (`lib.model`, phase 49 part 1). `--out`: default `LIB-map` beside LIB, for Old `LIB-map-old`: one map per console.
  On Old, ZL and ZR are left out unless `--keys` names them. A second run with the same folder goes on from it.
- `DIR/map.png` (contact sheet), `DIR/map.md` (per screen: number, parent, picture, steps, state kept or not), `DIR/map.ini` (a state library), `DIR/index.json`, findings as in `hunt`. Exit 0 / 1 / error as `hunt`.
- `--frames` counts every guest frame of the run, looks included.

## 3. First step: the trial (gate G1), a script in `runs/p41/trial/`, no product code
Two arms, same number of guest frames (43,200 per seed), same moves (`make_events`, `py/hunt.py:83` [C]), same start state:
- **plain**: 12 sessions of 3,600 frames from the start state (what `hunt` does); **explorer**: bursts of two 300-frame segments, each from the state 4.2 picks, until the 43,200 frames are spent (about 60 bursts, looks included).
- Moves are made in segments of 300 frames; both arms look only **between** segments and pay the same looks out of their frames. "Distinct screens" is counted by rule 4.1 in both arms.
  **The cap of 12 new screens per parent is never applied to the G1 count, in either arm**; it only limits what the product keeps.
- 2 apps (a first app, a young port; start states in `runs/p39/trial` [C]) x 3 seeds: 518,400 frames, about 35-60 minutes (12 sessions of 3,600 frames took 164 and 286 s [C, `docs/research/hunt-trial.md`]).
  Seed 1 of both apps goes first; below 1.1 on both, stop and take the fallback.
- **The rule is honest** when (a) 3,600 frames without input from each start state add at most 1 screen, and (b) 20 new screens of the explorer arm are put on a sheet, each beside its **nearest** known screen,
  and the main loop calls at least 16 really different. Thresholds are tuned on seed 1 only, then fixed.
- **G1: the explorer finds at least 1.5 times the distinct screens (median of 3 seeds) on each app, and no seed is below 1.0.**
- **Fallback:** no explorer; `hunt --map` ships instead: map, steps and library file from the screens that plain sessions met. Parts 4.1, 4.4 and 4.5 serve both.

## 4. Design (`py/explore.py`, `py/_screens.py`, command in `py/_explore_cli.py` after the pattern of `_hunt_cli.py`)
1. **New screen** (`_screens.py`, shared with phase 42). Both screens are cut into cells of 20x20 pixels (top 20x12, bottom 16x12: 432 cells); a cell is the mean of 16
   sample points per colour, and two cells differ when a colour is more than 32 (of 255) apart. A look lets go of all input, waits and takes 3 pictures 20 frames apart; cells that differ between them are *moving* and do not count.
   Two looks are the same screen when at most 10 % of the cells that hold still in both differ; a look with under 25 % still cells is "busy" and never new. A look is new when it equals no known screen, and
   still so 60 frames later (fades, loading). 10 %, 25 % and 32 are first guesses [A]; the trial sets them. Second candidate: the still cells **and** the set of texture sizes and formats of the frame's draw list
   (`emu.gpu.draws()`, `py/_controls.py:268` [C]) must both be new. The left eye's picture is used (`emu.screens()`); depth is not looked at, and the guide says so.
2. **Where to go on from.** Of the screens with a kept state: the fewest bursts started from it; equal: the newest. Every 4th burst takes a random one. A screen whose last
   5 bursts found nothing rests until all rest. Bursts run in rounds of `--copies`; results are folded in burst order, so a seed gives the same map for any timing.
3. **Playing** is `EmulatorRunner` (`py/hunt.py:298` [C]) with a look hook in place of `_digest`; a break goes through `settle` and `write_finding` (`:266`, `:496` [C]).
   Every frame a look waits is written into the screen's steps as a `wait` line, so the steps lead to exactly the saved frame.
4. **States and disk.** A state is 13-35 MB plus its SD folder [C, `runs/p39/trial`]; linked files are left out (`leave_links_out`). Over `--max-mb` the state with the most bursts and no children loses its file; when none
   is childless, the one with the most bursts that is no start state of the user. Its picture and steps stay. Under 2 GB of free disk it stops cleanly. Outside the cap, and said so: the workers' own folders, and states made
   by `states make --library map.ini`.
5. **`map.ini`.** A parent must be in the same file (`py/library.py:208-210` [C]), so the user's start states are copied in as their own entries: `[library]` lines `model`, `seed`, `links`, `fixed_ids`, `stop_on_fault` and each start
   state's `steps`, `parent`, `seed` are taken over; relative paths are written relative to `map.ini`. Each screen is one entry `screen12`: `parent=`, `steps=`, `shows=screen 12`, `exact_inputs = yes`.
   `exact_inputs` is a new key of one **state** (`_STATE_KEYS`, `:44` [C]), default **no**, never written on the user's states; `_yes_no` (`:153-157`) answers "yes" for a missing key today and gets a default argument.
   It enters the recipe text only when on, so no present state becomes old. If a user's state is called `screen` plus digits, all our names get the prefix `x-` for this map. A number is never given twice.
   The explorer writes the same `record.json` as `states make` (`_check_fresh`, `:532` [C]), so `states` and `compare` take its states as fresh.
6. **Going on, and a new build.** `index.json` holds app, core and system sums, the model (another model is refused), screens, bursts and random state; written whole after each round (`_paths.write_whole` [C]). Same app and core: goes on. Changed: every screen is
   played again and its end picture compared: same screen: kept; else "not reached on this build", never a start place, its old picture stays. This walks the tree in **one emulator per branch**, children from the state just
   made, not one boot per state as the library does (`:755` [C]). The expected frames are printed first; at the end one line: `31 of 36 screens reached again`.

## 5. Steps
| Step | What | Who |
|---|---|---|
| A | trial script, seed 1, thresholds, then seeds 2 and 3; result into `docs/research/explore-trial.md` | sonnet (`runs/p41/briefs/41-A.md`), main loop judges |
| A2 | the tuned rule as `py/_screens.py` with its part of E1; in the same small lane step T: `rooms=`, `load=`, `fast=1`, builds `changed`, `shift` of testapp, and `thread_core=2` of testapp-probe (phase 49). Phase 42 A waits for it | sonnet |
| B | after phase 49 A is merged: sections 2 and 4 (or the fallback); tests; a section in `docs/USING.md` | sonnet |
| C | one opus as-built review with phases 42, 43 and 46 part 1; fixes | opus, main loop |
| D | one hand run on each of the two apps, one on an older build of the port for the "reached again" line | main loop |

## 6. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| E1 | the rule: a counter and a moving corner are the same screen, another menu is new, noise is busy; choice of start; the cap drops the right state, also when none is childless; round order does not change the map; a cut index is refused; a user's `screen12` | pictures made in the test, a stand-in runner with a known graph of 6 screens | fast pytest | all 6 found, the right states dropped, equal maps with 1 and 3 copies | moving cells counted; results folded in arrival order |
| E2 | goes deeper, writes a usable map, goes on, meets a new build | testapp `draw=2d rooms=3` (a door opens only 400 frames after entering its room, so one burst passes one door), a start state with a seed and a link; 6 bursts; a second call; then testapp `changed` | one live test, 3 boots | 3 rooms; `StateLibrary(map.ini).make` of the last gives the same picture, and the copied start state the same as the user's; the second call finds nothing new; the new build: `2 of 3` | bursts always start at the root; the app's sum left out of the index |

**Size.** Too narrow? The threshold is proven only on two apps by the trial; that is where it can be wrong, and no unit test would say so. Overkill? No: breaks, shrinking and library making have their own
tests (H1-H3, phase 36) and are not run again. `changed` must therefore also draw room 3 in another colour. E2 needs devkitARM, like H2.

## 7. Exit gate
G1 (or the fallback, said in the release notes), E1 and E2 green once on the final tree; hand run: at least 80 % of the screens reached again on a build without visible change (below: the line stays, and the guide says old maps are a hint).

## 8. Risks
| Risk | Answer |
|---|---|
| A 3D world floods the map | busy rule, 12 per parent (product only), draw-list candidate; measured first |
| The way to a deep screen drifts on a new build | short links of 600 frames; the line says how many held |
| Private paths leave with a map | a state's `.links` file holds full paths [C, `docs/USING.md` 10]: the guide says to share only `map.png`, `map.md` and `map.ini`, the last without absolute paths; the explorer warns when it has to write one |
| Pictures of someone's game in a map | the map stays in the user's folder; the guide says it belongs to the app's author |

## 9. Decision after the trial (2026-12-29 08:08): the fallback, leaner. This section wins over the ones above
G1 is missed (`docs/research/explore-trial.md`), so sections 2, 4.2, 4.3, 4.4 and 4.6 are not built. What is built:
1. **`_screens.py`**: rule 4.1 as it stands (32, 10 %, 25 %), shared with phase 42.
2. **`hunt --map`**: sessions look between segments of 300 frames. The looks of all sessions are folded in session order, so `--copies` never changes the map. `OUT/map.png`, `map.md` and `map.ini` are written beside the findings.
3. **No states are kept**, so there is no disk limit to manage: `map.ini` (4.5, with `exact_inputs`) holds each screen's steps from the user's start state, and `states make --library map.ini` makes a state when one is wanted.
4. **Said in the guide:** a map of what random play met, not of the whole app; about half of its pictures can be the same room from another spot.
5. Tests: E1 without the start choice, the disk cap and the index; E2 = one live test, 2 boots: testapp `rooms=3`, one session with `--map` finds the 3 rooms, then `StateLibrary(map.ini).make` of the last room gives the same picture. No "reached again" run.
