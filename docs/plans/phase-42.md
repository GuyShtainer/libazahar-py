# Phase 42: compare two builds, and the scene player (for 1.14.0)

Rev 1, 2026-12-29, opus planner, after one opus review (`docs/reviews/p41-47-review.md`). Nothing was run. [C] checked, [A] assumed. `py/` = `python/libazahar/`.

## 1. What and why
Same steps on the old and the new app; the first look that differs, both pictures side by side, and what each build did for it. The first try failed its gate: 1 of 12
seeds walked apart between builds without a visible change, allowed was 0 of 12 (`docs/plans/phase-39.md` section 4 [C]). Reason: a press lands on another game frame, the
error grows over 3,600 frames [C, `docs/research/hunt-trial.md`]. The new method gives the error no time to grow: **many short pieces, each from a saved place**, and it believes a difference only when it stays with the presses moved.

## 2. The command
`python -m libazahar compare LIB.ini --old OLD.3dsx [--new NEW.3dsx] [STATE ...] [--pieces 12] [--frames 300] [--seed 1] [--steps FILE] [--copies 2] [--max-places 20] [--out DIR] [--model old|new]`
- `--new`: default the library's app. Each build gets its own copy of the states, made by the library's recipes, in `DIR/old` and `DIR/new`
  (`StateLibrary(file, app=, folder=)` exists, `py/library.py:477` [C]). An old state cannot be loaded into the new app: it holds the old app's code.
- `--steps FILE`: the user's own steps in place of random pieces. An explorer's `map.ini` is a library too, so its screens can be the places. The number of places and frames is printed first; over
  `--max-places` it takes the first 20 and says which it left out (200 places would be 1.4 million frames).
- One console for both builds: the library's (`lib.model`, phase 49 part 1) or `--model`; the report names it. Old against New is not a comparison of builds and is not offered.
- Exit 0 nothing differs, 1 something does, else the CLI's codes. `DIR/report.md`, one folder per difference with `old.png`, `new.png`, `side.png`, `steps.txt`.

## 3. Design
1. **The scene player** (`py/_scene.py`, used again by phase 46): `play(app, state, steps, frames, look_every) -> Scene`. It lets go of all input, loads the state in place, runs with
   `exact_inputs=True`, and at each look keeps the last 9 frames' digests, one picture, and per piece the counters `draws`, `vertices`, `frames the app drew` (non-empty draw
   lists, `py/_draws.py` [C]) and `frames until the text came`. The result is JSON with app, core and system sums and the model. Digests are per machine: input timing differs on Windows
   (`docs/USING.md` 10a [C]), so both sides are always played on the same machine in the same call.
2. **Moves**: the "gentle" set of the trial (holds 12/20/50, gaps 12/20/40, press/circle/tap 8/4/5; `runs/p39/trial/m1x.py` [C]). Wild moves gave 4 of 6 apart, gentle 1 of 6.
3. **Start check.** 60 frames without input on both builds; the shift from -30 to +30 frames that fits best is found, and the earlier build waits that many frames first. Here, and only here, the 10 % cell rule of
   phase 41 (`_screens.py`) decides. No fit: the place itself is the difference; it is reported as such and not played.
4. **Verdict per look.** *Equal*: a digest within the 9 frames. Else the cells that hold still **in both builds** must match (here a cell differs from 8 of 255 on, not 32 [A, set on the quiet pairs]); at most `T` cells may not (first value 3 [A], set on the quiet pairs, far under the 32-40 cells a
   moved text line touches). *Different* only when two looks in a row are, or the last one is. The report names the number and the place of the differing cells ("top screen, 14 cells, x 40-160, y 100-120") and the first
   such look, then plays the frames before it again to name the first frame.
5. **Confirm.** Exact inputs repeat, so the same steps would only show the same thing again. A different piece is therefore played on both builds with **all presses moved by +1, +2 and +3 frames**. Different all
   three times: reported. Else it is listed as "came and went", without a picture folder and without exit 1.
6. **What changed in work**: counters old and new side by side, judged by the rule of phase 46 part 1 when that is in.
7. Depth is not looked at (`emu.screens()` gives the left eye), and the guide says so.

## 4. Gate G2, and the fallback
Measured with a script on the scene player (`runs/p41/compare/`) before the command is written.
- **Quiet: 430 pieces of 300 frames over two pairs of builds without visible change, 0 reported after the confirm.** 0 of 430 rules out more than 0.7 % per piece, which is 8 % per default run and state (12 pieces); 0 of 60
  would have passed 66 times in 100 even at the old method's rate. The measured false rate **per run** goes into the guide. Pairs: two older builds of the port (states in `runs/p39/trial` [C]), and one pair of a first
  app. Step B first looks whether both app files are on disk and the pair shows no change; if not, two pairs of the port, and the result says "one app".
- **How it runs:** 258,000 frames, 16-30 minutes at the trial's speed [C, up to 4 copies]. 16 parts, 8 per pair: a part is one place (from the trial of phase 41: its kept steps, made on both builds) and 27 seeds. A part is one
  process that holds **one slot**: it opens the old build, plays its pieces by loading the state in place, closes, does the same with the new build, then the confirms, and writes `part-NN.json`. The script holds the Mac
  lock and runs 2 parts at once, up to the machine's cap (4) when no other session has a slot; slots queue by themselves. The joiner refuses a missing part or a piece counted twice. A dead part is run again alone.
- **Loud:** testapp with `draw=3d` (the 2D scene is drawn by the processor, its counters are empty), built three ways: as is; `shift` (its loop skips one frame in 50, so its frame counter really differs; the script asserts
  that first): 0 reported; `changed` (one quad named in its README moved by 20 pixels): reported in the first piece that shows it, at the right frame ±1.
- **Too deep to see:** 300 frames show only what is near a place, so the report always names the places compared and the frames played.
- **Fallback when Quiet fails:** no verdict and always exit 0. `compare` then plays only fixed things: each library state's own steps up to its `until`, and `--steps`
  files; the report shows old and new side by side, sorted by how many cells differ, titled "look at these", with the counters. That is still what a person wants after a change.

## 5. Shared with phase 46 (speed watch)
Shared: the scene player, the states per build, the JSON of a run, the counters, the start check. Not shared: compare needs two apps now and looks at pictures; speed keeps
numbers of earlier builds in a file and looks at work.

## 6. Steps
| Step | What | Who |
|---|---|---|
| A | `_scene.py` (uses `_screens.py`, so after phase 41 A2; and after 49 A) and its test; phase 46 part 1 can start when it is in | sonnet |
| B | the pair check, G2; numbers into `docs/research/hunt-trial.md` | sonnet runs, main loop decides command or fallback |
| C | the command, report, `side.png` (the drawing helpers of `_sheet.py` [C]); guide section | the same sonnet lane |
| D | the common as-built review of 41, 42, 43 and 46 part 1 | opus |

## 7. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| C1 | verdicts: equal; new build 7 frames later, and 7 earlier; a small change of 8 cells; different only at some of the moved presses ("came and went"); different at all; a start that does not fit is not played; order of the fallback list | made-up scenes, no emulator | fast pytest | the right verdict and cells for each | the 10 % rule used for the verdict (the 8 cells pass); the confirm plays the unmoved steps |
| C2 | the whole command | the three testapp builds of G2, 1 place, 3 pieces | one live test, 6 boots (each build: its state made, then played; confirms load in place) | `shift`: exit 0, frame counts differ; `changed`: exit 1, right frame, `side.png` holds both | the confirm uses the old app for both sides |

**Size.** Too narrow? Quiet on real apps is only in G2, once, by hand; that is right, since it needs apps that are not in this repo. Overkill? 430 pieces are a one-time measurement, not a test of the suite.

## 8. Risks
| Risk | Answer |
|---|---|
| Random numbers in the app: same place, other enemy | "came and went" catches most; the guide: seed the app's random numbers in test builds |
| A build that boots slower reaches the place later | recipes with `until`, and the shift search in both directions |
| G2 passes here, fails on another app | the report shows both pictures, so a false one costs one look; `--steps` is always there |
| The old app file is gone | said in the guide: keep the build; a scene JSON alone cannot show pictures |
