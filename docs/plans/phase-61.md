# Phase 61: a stick that moves like a real thumb, and a number for smooth motion (laz-6100)

Revised after its review and the asker's answers; this is the go-ahead for building. Base: 1.19.0 (core lazpy.15, host ABI 18, live protocol 17). Its place in the repo later: `docs/plans/phase-61.md`.
Marks: **[M]** measured, **[C]** read in the code or a document, **[A]** the asker's own words from their code, not measured, **[I]** inferred, **[?]** only a console can settle it. `P/` = `python/libazahar/`, `S/` = `src/` of the core source. **No emulator was run for this plan.** What the review found is in section 11.

## 1. What and why
| Wish | The case it is built for |
|---|---|
| A stick path | An app whose walking speed follows how far the Circle Pad is pushed: push slowly from 0 to full and look at what it does. Today that takes one step per frame |
| A pad that is not perfect | Does the character creep when a tired pad rests at 6 and not at 0? Does it still run when the pad only reaches 140 of 154? |
| A real thumb, played again | A movement recorded on a console, given to the emulator |
| A number for smooth motion | "It jerks." Where, by how many pixels, and is the new build better? |

**What the asker told us [A], and what it sets:**
| Answer | What follows |
|---|---|
| The pad is read once per screen frame; the game logic runs 30 times a second, so a direction shorter than two frames can be missed | `--every 1` (1c) is right for them and stays the default. The guide says: hold a direction for at least two frames |
| Up to 60 different pictures a second on a New 3DS: 30 real scenes, one halfway picture between each two. On an Old 3DS 7 to 10 in the heaviest place | Expected `held`: 1 on New. A slow walk is about half a pixel a picture, so parts of a pixel matter (step 0, A2). 7 pictures a second is a hold of 8 to 9 frames, so "resting" starts at **20** held frames, not 8 |
| A fixed step per game tick, not by time; a late tick slows the character and does not make it jump | the summary gives the **mean speed** beside the largest jump |
| An even run of repeats is no fault, an uneven one (1, 1, 3, 1) is. Judge only while the map scrolls | `check(limit, holds=...)`; only rows in motion count |
| With an older tool, pictures taken from outside stood still for up to 3 game frames and then jumped, though the app was even | 5.4 "Which picture"; test T10 |
| No pair of recordings judged jerky and smooth exists | no default limit of ours |

## 2. Scope
| Part | What the user gets | Release | Lane |
|---|---|---|---|
| 1a | the step `path` (live, `emu.do`, `run --steps`, state library), a path file, `stick_path()` for `run(inputs=)` | first | **K**, alone |
| 2 | `emu.smooth(...)`, `live smooth`, `python -m libazahar smooth FILE` for our own recordings | first, after step 0's verdict | **S**, **W** |
| 1b | `emu.thumb = Thumb(...)`, `live thumb` | second | **K2**, **W2** |
| 1c | `python -m libazahar stick REC --out FILE`: a console's input recording becomes a path file or an input script (Circle Pad only) | second | **K2**, **W2** |

If part 2 fails its measurement, 1a goes out alone.

**Left out:** pads named "new" or "worn" with numbers from us (nobody has measured one, 4.3); C-stick, buttons and touch out of a console recording (the format has no C-stick; the rest was not asked for); other videos (lossy, so "the same picture twice" cannot be seen); the bottom screen, the right eye, turning and zooming; missed frames on a real console (first line of 5.4).

## 3. Decisions
1. **One path format, and no new input format.** A path becomes plain `(frame, Circle)` and `(frame, CStick)` pairs before anything is sent. Python, live, replays and `azhost --inputs` stay as they are.
2. **At the end of a path the stick goes back to the middle**, as after `circle X Y N` today; a step on that same frame that sets the stick wins.
3. **The averaging of the last three polls is done by the core when exact inputs are off, and by `Thumb` when they are on; never both.** The emulator object knows the flag of its own run and hands it over.
4. **We ship no pad that claims to be real.** `Thumb` takes numbers; names live in the user's own file. The guide's example is called `made-up`.
5. **Shift by matching row sums and column sums in twelve tiles; each tile is compared with itself one picture earlier.** Near and far ground may move at different speeds. Quarter pixels only if step 0 proves them; else whole pixels over several pictures.
6. **Emulated frames only.** The new modules never read a clock. A slow computer gives the same list.
7. **No new core, no host change, no new ABI number. numpy stays optional** (`pyproject.toml:30`) [C]; the same code runs with and without it.
8. **Not used means not there:** no path, no `thumb`, no `smooth()` gives the same records, log lines and states as 1.19.0.
9. **No limit of ours.** `check` takes two limits from the caller: the speed jump and the unevenness of the holds.

## 4. Facts that carry the design
### 4.1 What the core does with a stick
- Circle Pad: `roundf(v * 154)` a side, then the whole-number mean of the new value and the two polls before it, 234 polls a second (`S/core/hle/service/hid/hid.cpp:224-241`, `hid.h:368-374`) [C]. Three polls are 12.8 ms, **less than one frame**.
- With exact inputs that history is filled with the new value, so it arrives whole and stays for the frame (`core/patches/0012-lazpy-exact-inputs.patch`) [C]. `run` and `do` have them off by default, a live session on (`P/emulator.py:1371`, `P/_live_holder.py:447`) [C].
- C-stick: times 156 and **cut off, not rounded**, no averaging (`S/core/hle/service/ir/ir_rst.cpp:96-100`) [C]. No dead zone and no round limit anywhere [C].
### 4.2 What is there to build on
- The step compiler is pure and has one entry, `compile_steps`; `do`, live, `run --steps`, library, hunt, scene and speed all call it [C].
- A cutter (`P/_split.py`) is called at every frame; `Recorder` (`P/_record.py:384-504`) takes a raw picture there [C]. `smooth` is a second one of these. `record` to `.png` keeps every pixel; equal pictures in a row are stored once with a longer time (`P/_apng.py`); `every` is not in the file [C].
- **The held value is used in five places that 1b must not mix up:** `P/emulator.py:1459-1513` and `:1807-1822`, `P/_split.py:314` and `:405-407` (a cut run folds the inputs itself), `P/_rewind.py:410,638`, `P/_past.py:122,228,418`, `P/_live_holder.py:1198` (the recipe) [C].
### 4.3 What a real pad does
| Value | What is known |
|---|---|
| Full reach | 154 in the core ("seems to be the calibrated limit") [C]; the public console wiki says about 156 [C, search summary only]. **[?]** |
| Rest offset, jitter, reach of a used pad; averaging of the C-stick | no source found: **[?]** |
| Averaging over three polls | chosen by what games need, not measured on the pad (`hid.h:368-374`) [C]: **[?]** |

A sitting of its own can settle them; it is **not part of this phase**.
### 4.4 The console tool's recording
Its public `ABI.md` describes version 1: 16 bytes of header (`MCPT`, version, frame count, CRC-32 of the frames), then 16 bytes a frame (keys, touch x and y, Circle Pad x and y, a zero word), at most 36,000 frames [C]. **One entry per input scan of the app, not per screen frame**; the values are what the app saw, so rounding, averaging and rest offset are already in them. No real recording was found on our disks: the notes say so until somebody has tried one.

## 5. Design
### 5.1 The path (1a)
```
path circle 0 0 0 32767 30                               from the middle to full up in 30 frames
path circle 0 0 0 32767 cstick 0 0 20000 0 30            both sticks at once
path @walk.txt                                           one line per frame: CX CY  or  CX CY SX SY
```
- Values as everywhere: -32767..32767, y up. The first of N frames has X0 Y0, the last X1 Y1, straight between, rounded with `_lerp` as `drag` does (over N - 1). N = 1 gives X1 Y1. Two lines joined show the meeting point for two frames; a curve that must not pause there is a file.
- The file: text, `#` starts a comment, empty lines are skipped, every line has the same number of values, at most 36,000 frames. A bad line is named by its number.
- **The file is read by the front end, before the compiler**, which stays without file access. `expand_paths(text, folder)` turns `path @some/walk.txt` into `path rows walk.txt cx,cy cx,cy ...` and gives a text without `path @` back untouched. Doors: `emu.do`, `live do`, `run --steps` (expanded once, then handed on), `read_steps`, the state library. **A name counts from the folder of the file that holds the step; in typed text from the current folder.** Hunt and scene get one clear refusal from the compiler.
- **A file name with a space, `;` or `#` is refused** with a sentence that says so: the step language cuts there. `run(inputs=stick_path(file))` takes any name.
- **One helper makes the short text:** `path walk.txt (120 frames, 1a2b3c4d)`. It is used in `Compiled.steps`, the reply, the recipe's comment and every error line. The recipe holds plain records, so a replay needs no path file.
- **State library:** the values are in the text it compares, so a changed file makes the state old. A missing or bad path file makes **only the states that use it** old, with the reason; the library still opens. A new library file (the hunt's map) gets the line `path @file` again, relative to its own folder; when that relative name cannot be written (a space in it), the `path rows` line.
- Python: `stick_path(rows_or_file, start=1)` gives the pairs for `run(inputs=)`.
- Live protocol 18: `"path": 18` in the client's table (`P/live.py:898`). An older session gives the usual "restart it".
### 5.2 The pad (1b, second release)
```python
emu.thumb = Thumb(rest=(5, -3), jitter=1, reach=140, seed=7)    # in the console's own units; None takes it off
```
- For each frame, in this order: the wanted position; pulled back to a circle of radius `reach`; plus `rest`; with exact inputs on, the mean of three polls 4.27 ms apart on the straight line from the last frame's wanted position (reach and rest applied, no mean, no jitter) to this one, cut towards zero as the core does (changed by the as-built review: it started from the sent position, so a held position never arrived); plus `jitter`, a whole number from -j to j a side; kept within 154 (C-stick 156). `Thumb(seed=7)` alone has no rest, no jitter and no round limit: only the averaging under exact inputs. Back to our scale so that the core lands on exactly that unit.
- **Two values are kept, never one.** `_held` stays what the caller **wanted**; a new `_sent` is what the core got. `set_input`, kept releases and the holder's `held` are wanted; the journal, `recorded_inputs()` and the recipe hold what was sent. One function in `P/_thumb.py` bends the wanted records into sent ones, and both folds (`emulator.run` and the cut run in `P/_split.py`) call it, so nothing is bent twice.
- **Rewind and past:** a point stores both values. A replay after `back` sends the sent records again and restores both; the journal keeps the changes of the wanted value only while a thumb is set.
- **The recipe is written from what the emulator sent in that run**, not from the steps. So a `wait` with nothing pressed and a pad that rests at 5 is in it.
- **The draw comes from the seed and `frame_total`, no counter.** The host puts `frame_total` back at every load, so load, same steps, same jitter; and one run of 60 equals 60 runs of 1. The first frame after a load takes no mean; after `back` the mean starts from the wanted position of the frame gone back to. In a frame that a debug stop, a step or a refusal left the guest in, a stick that does not move keeps the position sent for that frame (added by the as-built review).
- Only changes are sent. More than 1,000,000 records in one run get an error in our words, not the host's.
- **The two modes read differently** (one reading a frame against three polls). The guide says: a pad looks the same only within one mode; compare builds with exact inputs on.
- `Thumb.read("pads.ini", "made-up")` reads the user's own file. `cstick=Thumb(...)` gives the C-stick its own numbers; without it the C-stick is left alone. Refused in a `Wireless` link. Live protocol **19**.
### 5.3 A console's recording (1c, second release)
`python -m libazahar stick rec.bin --out walk.txt [--every N] [--to path|inputs]`, `--every` 1 by default. It checks magic, version, length and CRC. Values beyond 154 are set to 154 and **counted in the output**. The file starts with a comment: play this with exact inputs and without a `Thumb`, as it already holds a real pad's faults.
### 5.4 Smooth motion (2)
**It judges the pictures the emulator made: how even the steps are. It does not say that a console draws them in time** (that is `speed` and a console). This is the first line of its guide section and of its help text.
```python
with emu.smooth(box=(0, 40, 400, 160), small=(184, 100, 32, 40)) as s:
    emu.do("path circle 0 0 32767 0 30; circle 32767 0 120")
print(s.result.jump, s.result.mean); print(s.result.check(limit=1.0, holds=0))
```
**Which picture, and can it be late?** [C] Read in the core's source and ours:
- One frame of ours ends at the console's vertical blank. There the core first takes the input, then sends the display interrupt, in which the system's graphics service puts the app's **newest handed-over** screen in place, and then draws the picture from exactly that (`S/video_core/gpu.cpp:530-545`, `S/core/hle/service/gsp/gsp_gpu.cpp:640-670`). It returns to us right after. So the picture of frame n is what the screen starts to show at blank n.
- The recorder's cutter asks for a new raw picture after each such frame. The host waits until the graphics card is done, copies it, and the picture carries its frame number; a picture of another frame is an error, not an old picture (`host/vk.c:677`, `P/_record.py:486-491`).
- The core can leave out equal pictures; that switch is off and we never turn it on (`S/common/settings.h:541`).
- **So it cannot lag or repeat by our doing.** The same code is in 1.0.0, 1.5.0 and 1.12.0, no patch of ours touches it, and neither commits nor release notes name such a fault: **there was nothing to cure in this library.** Which tool the asker used, I do not know. T10 proves it by running.
- What still shows is the app's: with drawing times on (`draw`), a late drawing makes the app hand over later, as on a console.

**The rows.** One per new picture: `frame, held, dx, dy, spread, speed, small_dx, small_dy, why`.
- **The shift:** green values; the box in 4 x 3 tiles; per tile the row sums and column sums less their mean, so an even change of light does no harm; the best fit within `max_shift` (16, up to 32; with holds of 8 frames a run needs more than 16). `dx, dy` is the middle value of the told tiles, `spread` the smallest and largest.
- **Held:** the picture before is held on when most told tiles are byte for byte equal, or have shift 0 with an equal profile, even if a flower, a clock or the character changed elsewhere. Motion slower than 1/8 pixel a frame counts as rest.
- **Speed** is a tile's shift divided by the frames the picture before was held. **Jump** is the middle value, over the tiles told in both pictures, of how much each tile's **own** speed changed. Near ground at 4 and far ground at 2, both steady, is a jump of 0.
- **The small box** gets its own shift, on the screen. If the character stays in the middle, that is 0. Its pixels are left out of the tiles.
- **The summary:** `jump` with its frame; `mean`, the told distance divided by the frames it took; `holds`, how often 1, 2, 3 ... frames while in motion; `untold`, rows in motion without a number, by reason. After 20 held frames the picture rests; the start after it is not a jump.
- **`check(limit, holds=None)`**, over frames in motion only: `fail` if a told jump is over `limit`, or if the longest and shortest hold in one stretch differ by more than `holds`; else `cannot tell` if more than one row in ten is untold (the start value, fixed after step 0) or nothing moved; else `pass`. Without `holds` the answer says it: `pass; held 1 to 3 frames`.

| Case | Answer |
|---|---|
| Fewer than 4 tiles with anything to match | `flat`, no number |
| A pattern that repeats within the search range | `repeats`, no number |
| Another scene, or a shift over `max_shift` | `cut`, no number; the next row starts anew |
| Some tiles stand still while others move (a third of the told ones each) | `layers`, no number, with what the groups saw. Choose a smaller box |
| Something that moves through the box | outvoted while it covers less than half of the told tiles |
| `load_state`, `back`, `reset` in the middle | `cut`; the list goes on |

- **One picture a frame for both:** when `record` runs too, the two cutters share the picture of the same cut. The shared one is dropped at `changed(...)`: after a load the same frame number can come again with another picture.
- Our own recording: `smooth FILE.png --box X,Y,W,H [--small ...] [--limit L] [--holds N] [--json]` runs the same code. A bottom-only file is refused; of a "both" file the upper 400 x 240 is used; side by side stereo is refused. `record` writes `every` into the file from now on; for older files or `every` over 1 the output says that shorter holds cannot be seen. A load during the recording cannot be seen in the file: the guide says so.
- Refused as in `record`: a picture factor other than 1, a `Wireless` link. New and Old 3DS alike.

## 6. The riskiest bet, and step 0
**The bet: on a real 3D scene, tiles compared with themselves give a jump that can be trusted.** A wrong number is worse than none. **Step 0** is `runs/p61/s0/s0_shift.py`, run by lane S0 before any line of part 2; the exact steps and the state's path are in `runs/p61/briefs/S0.md`. About 5,000 emulated frames at most.

| Part | What it measures | How the true shift is known |
|---|---|---|
| A1, flat, no emulator | 60 shifts of a made-up tile map, 0 to 12 px, whole and quarter, one with other light | the map is moved by that much |
| A2, ground plane, no emulator | the same map drawn through a camera with perspective, steep, middle and flat, in sequences: even at 60 and at 30, half a pixel a picture, one jump, one hold of 3, one picture taken a frame late, an animated tile, a still bar | calculated from the camera for the middle of each tile; no matching at all |
| B, the real scene | about 300 frames there and back | a full search of every shift on the raw pixels, per tile, quarter pixels; its own error is first measured on A2. Second check: there and back must add up to 0 |
| C | time per frame without numpy (measured by the review on made-up pictures: 3.4 ms [M]) | - |

**Stop rule:**
| What comes out | What happens |
|---|---|
| Flat (A1): over 5 % of the told tiles more than 1 px off | part 2 is dropped; 1a ships alone |
| A: over 5 % of the told tiles more than 0.5 px off | whole pixels only: speed is taken over 4 pictures, and `check` refuses a limit below 2 |
| A2: a false jump (over 0.5 px a frame) in an even sequence, or a planted jump, hold or late picture missed; or B: over 1 % of the told tiles more than 1 px off | set the tolerance per tile **once** and measure again; if it stays, part 2 ships for flat scrolling only and answers `layers` on a 3D scene |
| B: over 10 % of the rows in motion untold | the same: one change of the tolerance, one new measurement, then flat scrolling only |
| C: over 50 ms a frame | the guide gives the cost |

The second bet, small and in the second release: the averaging is never done twice (T3, T4).

**Step 0's result, 2027-01-01 (runs/p61/s0/report-s0.md): no row of the stop rule triggers, so part 2 is built for flat scrolling and for 3D scenes.** Flat: none of 687 told tiles over 0.5 px off. Made-up ground: 3.1 % over 0.5 px, no false jump (largest 0.28 px a frame), every planted jump and hold found. The real scene: none of 1,490 told tiles over 1 px off, 0 of 142 moving rows untold. 3 ms a picture. **Fixed by it:** `max_shift` 16; a tile is flat under a spread of 1.5 grey levels; cut at 0.5; repeats at 1.5 times + 0.02, further than 2 px; still under 0.25 px; moving from 1.0 px; at least 4 told tiles; rest after 20 frames; one untold row in ten gives `cannot tell`.
**What it showed the guide must say:** a late picture and a hold that catches up have **no** jump; only `holds` finds them, so `check` without `holds` lets them pass and names the holds. A still bar inside the box spoils about one tile in five and leaves a quarter of the rows untold: choose a box without it. An app's own steps can be uneven (that scene: up to 1.0 px a frame), so the limit comes from a good build. **Unproven:** fast 3D motion on a real scene (only up to 1.5 px a picture seen), the rest rule, a cut by a load.

## 7. Lanes (sonnet; no file in two lanes at the same time)
| Lane | Files | When |
|---|---|---|
| **K**, 1a whole | new `P/_stick.py`; `P/_live_steps.py`, `P/library.py`, `P/_speed.py`, `P/emulator.py` (`do` only), `P/_cli.py`, `P/live.py`, `P/_live_proto.py` (18), `P/_live_holder.py`, `P/__init__.py`; `docs/USING.md` (steps); `test_p61_stick.py`, `test_p61_live.py` | now |
| **S0** | `runs/p61/s0/` only | now, beside K |
| **S**, smoothness | new `P/_smooth.py`, `P/_smooth_cli.py`; `P/_apng.py` (a reader for our own files), `P/_record.py`; `testapp/source/` new `scroll.c/.h`, `control.c/.h`, `record.c/.h`, `main.c`; `testapp/tests/host_test.c`; `test_p61_smooth.py` | after S0's verdict |
| **W**, wiring of 2 | `P/emulator.py`, `P/live.py`, `P/_live_holder.py`, `P/_cli.py`, `P/__init__.py`, `docs/USING.md`, `test_p61_live.py` | after K is joined and S has handed over |
| **K2** | new `P/_thumb.py`, `P/_stickrec.py`; `test_p61_thumb.py` | after the first release |
| **W2** | W's files, `P/_live_proto.py` (19), `P/_split.py`, `P/_journal.py`, `P/_rewind.py`, `P/_past.py`, `tests/data/allowed-skips/winlive.txt` | after K2 |

- **Test app, key `scroll=N`** (software drawing, top screen): a background of blocks that do not repeat, moved by the Circle Pad (its units divided by 16, in pixels a picture), a new picture every N frames, every frame while R is held, and a small box of its own colour. One log line per new picture with the true offset and the app's own blank counter: `scroll f= v= x= y= bx= by=`. `scroll` goes into the hook list of the start line (`testapp/source/control.c:307-347`). The Makefile takes `source/*.c`, so nothing to add there. Without the key the app is as before.
- **The app is built from source only.** The released app stays the one of 1.0.0; nothing new goes on the release page.

## 8. Tests
None needs a debugger or numpy; all run on Python 3.10.
| | Behaviour only this test proves | Input | Pass | Must turn red when | Needs |
|---|---|---|---|---|---|
| T1 | a path's frames, ends, meeting points, bad lines; each door reads the file; short text never holds values | a table of steps; `do` on the stand-in worker, `run --steps`, `read_steps` | exact pairs and texts | the line is divided by N in place of N-1 | nothing |
| T2 | library: a changed path file makes its state old; a missing one makes **only** its state old | a library file with two states, no boot | the reasons | only the file's name is compared | nothing |
| T3 | every unit comes back as itself; same seed, same jitter; `reach` is round; **60 = 60 x 1 through `Emulator`'s own run**; `back` gives the same jitter | `Thumb`, and `Emulator` on the stand-in worker | equal records | `_held` keeps the sent value (bent twice) | nothing |
| T4 | **averaged once, in both modes, and in a cut run** | the probe app reads the pad 0, 8 and 15 ms into a frame; a 20-frame path; once more with an `on_frame` hook | exact off: the 15 ms reading is the asked unit; exact on: all three are our mean; equal with the hook | `Thumb` averages in both modes | core, probe app |
| T5 | a recording is read; wrong magic, version, length, CRC refused; over 154 counted; `--every 2` | one file made in the test | exact path text | the CRC is not checked | nothing |
| T6 | each row of the case table; near and far ground at two steady speeds: jump 0; 30 pictures with an animated tile: `held 2`, jump 0; a real stop, a jump and a **late picture** are found; both limits of `check` | pictures made in the test, one short list a case | the number, or the reason and `None` | a tile is compared with the middle of all tiles, not with itself | nothing |
| T7 | the picture's shift is the app's own, live and out of the recording, for both sticks | `scroll=2`, `irrst=1`; one saved state: `path` for 60 frames, `smooth` and `record` on | rows equal the log's lines **in order** (not by frame number); the file gives the same rows; `cx` and the C-stick follow the path | `held` is taken as 1 | core, source app |
| T8 | the computer's speed does not matter; nothing left behind when off | T7's state and steps: once with a 20 ms sleep in a per-frame hook, once without `smooth` | same rows; same log and memory | rows are counted by a clock | shares T7's boot |
| T9 | live: `path @file`; the recipe replays without the path file. From W: `smooth` with limits. From W2: `thumb` with a `wait` in it | one live session on the **released** app (K's part), T7's state (W's part) | equal replay log, exit codes | the recipe holds the step in place of records | core, app |
| T10 | **an even app gives an even list** | T7's state, R held (a new picture every frame), stick steady, 120 frames | the app's own log counts one blank per picture; then every row `held 1`, the same shift, jump 0 | every tenth picture is the one of the frame before (planted in the cutter) | shares T7's boot |

- **Old session told:** a protocol 17 stand-in refuses `path` with the restart message (in T1's file, as `test_p12_live.py:171` does it).
- **Three boots of the source app and probe app in all** (T7 with T8 and T10; T9's smooth part; T4), and one of the released app. The rest runs without an emulator, side by side. **None measures real time,** so none goes on the runs-alone list.
- **By the tree** a changed `_live_steps.py`, `library.py` or `_live_holder.py` calls for the step, library, live and hunt tests; `_record.py` and `_apng.py` for the recording tests. Once each, on the joined tree.

**Where they run, and the skip lists.** T1, T2, T3, T5, T6 need nothing and run everywhere. T9's path part uses the released app and runs on GitHub too. T7, T8, T10 and T9's smooth part call `conftest.need_source_app(hook="scroll", start=...)` first, T4 takes the fixture `probe_app`; they skip on GitHub's Windows and macOS live runs and must run on Linux live (it builds the apps), our Mac and our PC.
| List in `tests/data/allowed-skips/` | Row to add |
|---|---|
| `winlive.txt` | first release: **none**, the general row for a missing source app or hook (line 42) covers T7 to T10. Second: `test_p61_live.py::<T4's name> => ^needs_core: .*testapp-probe\.3dsx is missing .*LAZ_OPTIONAL_INPUTS names probe_app` |
| `fast.txt`, `linux.txt` | none: they allow every `needs_core:` skip and leave slow tests out |
| `w7.txt`, `mac.txt`, `linuxlive.txt` | none on purpose: a skip there is a fault |

**Gate before the version commit, each release:** a dry run like `runs/p60/sim.sh`, as `runs/p61/sim.sh`: a clone with only the fetched core and released app, the same optional inputs, all `test_p61_*.py` slow tests, then `tools/skips_check.py sim.xml --list winlive`. It must name no skip that is not allowed.

**Size.** Ten tests, five without an emulator. Too narrow? No 3D scene is in the suite, as none may be shipped: step 0 is its only proof, and the notes say so. Overkill? T8 is T7's steps again on purpose; T10 shares the boot and is the only one that shows a late picture on the real path. Too edge-heavy? T6 holds the odd cases, at a few made-up pictures each.

## 9. Order
1. K (1a) and S0 side by side. Join K.
2. S0's figures against the stop rule; the marks in 5.4 (tolerance, one in ten) are fixed in this file. Then S, then W. Join, tests, one as-built review, dry run, release.
3. K2, W2, join, the tests named above, dry run, release.

## 10. Open questions, with my answer
1. **Is a halfway picture exactly halfway?** If not, a steady walk reads as a small steady wobble. The asker measures one good build and takes its jump as the limit. Nothing waits for it.
2. **A sitting for the pad's real numbers?** Yes, later and as an item of its own.

## 11. The review's findings
| | Taken? | Where |
|---|---|---|
| F1 bent twice | yes | 5.2 "two values", T3 |
| F2 cut run | yes | 4.2, 5.2 one function, 7 W2, T4 with a hook |
| F3 near and far ground | yes | 5.4 jump per tile, T6 |
| F4 held with animations | yes | 5.4 "Held", T6 |
| F5 uneven holds pass | yes | 5.4 `check`, decision 9 |
| F6 step 0 misses the bet | yes | 6 |
| F7 test app no release file | yes | 7 |
| F8 skip rows | **partly**: only the T4 row is needed; the general row in `winlive.txt:42` and the `needs_core:` rows cover the rest | 8 |
| F9 recipe, F10 jitter after `back`, F11 two modes | yes | 5.2, T3, T9 |
| F12 protocol 19 | yes | 5.2 |
| F13 whole pixels | yes | 6 stop rule |
| F14 resting | yes, but **20** frames, not 8: an Old 3DS holds 8 to 9 while moving [A] | 5.4 |
| F15 file names | yes, by a **refusal**, no quotes: one rule less in the step language | 5.1 |
| F16 short text, F17 compiled twice, F18 bad path file | yes | 5.1, T1, T2 |
| F19 layouts of a recording, F20 one picture for both | yes | 5.4 |
| F21 order, not frame number | yes | T7 |
| F22 only changes, F23 `Thumb(seed=7)` | yes | 5.2 |
| F24 lane S's files, F25 cost | yes | 7, 6 |
