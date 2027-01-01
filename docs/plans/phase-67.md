# Phase 67: show here what real consoles showed first

Written 2027-01-01 by the planner (opus), revised the same day after one review (`review-plan.md`; table in section 11). Item laz-6700. Base: branch 64-x at 00653782 (64-w replayed) (core lazpy.16, host ABI 19, live protocol 21).
Marks: **[M]** measured by us, **[C]** read in code, **[I]** inferred, **[R]** reported by a 3DS port that ran on one real New and one real Old 3DS; not measured by us.
`S/` = `src/` of the patched Azahar source (read in the lazpy.15 tree, without 0081 to 0083), `P/` = `python/libazahar/`, `H/` = `host/`, `T/` = `tests/python/`. Nothing was built or run for this plan.

## 1. What you can do with it
| | New | Today | Release |
|---|---|---|---|
| **A** | `speed` and a run say how many **new pictures** each screen got, and the longest time a picture stood still | `speed` counts frames with draw calls (`P/_speed.py:89`) [C]: an app that draws the same picture for ever scores full marks | with lazpy.16 |
| **E** | Every printed count or speed carries **one fixed sentence**: this is not a console's speed | `speed` and `hot` each have their own | with lazpy.16 |
| **F** | The guide says how to try an app with **less processor** (75, 50, 25 %), what that does not prove, and that `sd` makes small reads cheaper | the option exists, we never tried it | with lazpy.16 |
| **C** | **Counts of card work**: opens, reads, writes, bytes, of a run and per frame in `speed` | none. 1,000 small reads look like one large one | lazpy.17 |
| **B** | A **warning for a starved thread**: ready for N seconds and got no time; which thread, where, and who had the core | `threads()` shows one moment; nobody looks | lazpy.17 |

`read=N` (the caller's own cost of a read, D in the first version) is cut; section 12 says what brings it back.

## 2. Verdict per part of the brief
| Part | Verdict | Reason |
|---|---|---|
| 1 cost of each read | **later:** numbers of ours per model. **Not:** a cost per seek, or the caller's number in a word that names a console's times | 3.1: the reported numbers do not agree with each other |
| 1 Old 3DS writes | **later** | 3.2: two straight lines do not fit our own three rows |
| 2 counts | **lazpy.17** (C) | needs no timing and no console, so no console can prove it wrong |
| 3 pictures shown | **first** (A), library only | the screens are there already |
| 4 starved thread | **lazpy.17** (B) | exact only with the core's own tick (4.3) |
| 5 Old 3DS in a full scene | **first:** the trial and a guide text (F). **Later:** a model, after console rows. **No fitted number** | 3.4 |
| 6 clear mark | **first** (E) | one constant |
| 7 gift box | **not**; section 9 says what a trial needs | nobody knows yet that it was the cause |

## 3. What we know, and what does not fit
### 3.1 Small reads
- Reported: about 1,000 small reads of one 2 MB file took 29.7 s on the Old and 7.8 s on the New, so 29 and 8 ms each; the same data in 14 large reads 2.7 s with other loading [R].
- Also reported, the same Old console: 2 MB from **160 scattered places in 0.78 s** [R]: at most 4.9 ms a read with its bytes, about 2 ms without. **So "29 ms, each with its own seek" is not a fact about every read: two reports of one console differ about 12 times.**
- What could explain it, all [I]: a place deep in a very large file; the processor's share (29 : 8 is 3.6, close to the ratio of the two processors, while the cards differ far less); the app's or the C library's own work around each read.
- The file service has no seek request: each read carries its offset (`S/core/hle/service/fs/file.cpp:61`) [C].
- **With `sd` a small read is cheaper than with no setting.** 2 KB cost 0.2 ms with `sd` (100 ns a byte, `S/core/file_sys/delay_generator.cpp:47-49`) and 0.9 ms without (183 ns a byte and 0.52 ms, `archive_sdmc.cpp:37-41`) [C]. Whoever turns `sd` on to find this fault sees less of it. The guide says so now (F).
- Our own console rows are whole jobs (open, read, close) [M]. They cannot say what one more read in an open file costs.
### 3.2 Old 3DS writes
Whole jobs on our Old one: 4 KB 75 ms, 64 KB 500, 1 MB 924 [M], three tries each: 7 microseconds a byte, then 0.44. The port saw one write of 64 KB take 1.4 s [R]. That looks like long stops of the card itself [I]; a straight line would be wrong at every size.
### 3.3 Starving is real here too
The scheduler gives a core to the best priority and keeps the running thread unless a better one is ready (`S/core/hle/kernel/thread.cpp:194-232`) [C]. So a thread that never sleeps starves every equal or lower one on its core, here as on a console. The port's case ran in the emulator and showed it [R];
its test counted the game's own frames, so nobody saw it. **The fault was shown, not reported.** A and B report it.
### 3.4 The Old 3DS's speed
The port's full scene ran here at about twice the console's rate [R]; plain arithmetic agrees within 1 % [M]. What is left: **memory outside the cache** (about 15 times too fast here in a pointer chase [M]; a true model needs a cache table on every load and store, not planned); **the GPU** (the word `draw` models it from 84 console rows
within 15 % [M]; whether the report used `draw,calls,cpu` is not known); **core 1** (the system's own work there is not modelled); **sound** (one of the reported pairs was without it).
**Less clock as a stand-in:** `citra_cpu_clock_percentage` takes steps of 25 (`S/citra_libretro/core_settings.cpp:203`) and makes every instruction dearer by the same factor (`S/core/core_timing.cpp:52-55`) [C]. Arithmetic, right today, would then be wrong, and memory still too cheap. **We print no percentage as "the Old 3DS".**

## 4. Design
### 4.1 A, pictures shown (new file `P/_shown.py`; lane L)
- A picture is **new** when any pixel of that screen differs from the frame before. Left eye and bottom. Compared as bytes, so numpy is not needed.
- **Base and divisor.** When counting starts, the picture on the screen now is the base: N frames give N comparisons. Right after a boot, reset or load there is none until a frame ran (`P/_pictures.py:59-67`, USING section on waits) [C]; then that first frame is the base. `frames` is the number of **comparisons**, and every figure "per 60" is divided by it.
- `with emu.count_pictures() as shown: emu.run(600)`: `shown.frames`, `top`, `bottom` (new pictures), `longest_top`, `longest_bottom` (the longest still picture as `(frames, first_frame)`; its first frame counts). A cutter (`P/_split.py`) built as `SmoothCutter` is (`P/_smooth.py:491`): it cuts at load, raw load and reset, and refuses a changed picture factor,
  a callback and a Wireless link (`P/_smooth.py:547-555`) [C]. Off by default. Command line: `run --count-pictures`, one line at the end.
- **`speed`:** four keys in `NUMBERS`: `new_top`, `new_bottom` (new pictures per 60, direction -1), `still_top`, `still_bottom` (longest still, shown only, 0). `play()` takes both screens each frame **only when it counts** (`count=True`). `compare`'s own plays have `count=False` (`P/_compare_cli.py:145-156`) and pay nothing; the work numbers in its report come from `_speed.measure` and get the new keys too [C].
  In `play()` the first frame of the piece is always the base: frames - 1 comparisons, the same in all three plays.
- `Scene.pictures`: five numbers (comparisons, new top, new bottom, longest top, longest bottom) or None. `from_json` skips names it does not know and older scenes get None (`P/_scene.py:100-109`) [C].
- An older `speed` file of the same core has no such keys: "not judged" and named (`P/_speed.py:126`) [C]. A file of another core is refused before that (`P/_speed_cli.py:20`) [C].
- Judged line and guide: **"fewer new pictures: slower, or stiller on purpose"**. The label of `drawn` becomes "frames with draw calls per 60"; key and value stay.
- The guide says: a still menu reads 0 and that is no fault; a blinking dot or a fade counts as new, so a frozen game with a blinking dot is not found; the right eye is not counted; a picture that is new here may come later on a console.
### 4.2 C, counts of card work (patch 0084; lane K)
- New file `lazpy/card_work.cpp` in the style of `busy.cpp` (patch 0044): always on, never in a state, 0 at boot, a load does not change it. Only differences mean something. Frames that `back()` runs again count again. It counts requests of **any** program to the file service, not only the app's.
- **The group** comes from a new virtual `Kind()` on the delay generator, with an accessor on the file backend beside `GetReadDoneDelayNs`:
  | Group | Generators |
  |---|---|
  | SD card | both of the card: `archive_sdmc.cpp:26`, the write-only one `archive_sdmcwriteonly.cpp:23` |
  | RomFS | `ivfc_archive.h:44`: the app's own files and its update's, but also another title's RomFS and system data (`archive_ncch.cpp:128`, `:209`) |
  | the rest | ExeFS, IVFC, save data, extra save data, and a backend without a generator (`file_backend.h:51-63`) |
- Each group: opens, read requests, bytes read, write requests, bytes written: 15 numbers of 64 bits. **Opens** are counted in one place, `ArchiveManager::OpenFileFromArchive` (`S/core/hle/service/fs/archive.cpp:114-131`), which serves all four callers (`fs_user.cpp:75, 113, 181, 232`) [C], good ones only.
- Reads in `File::Read` (`file.cpp:61`), **both** branches: `:86` (SD card and save data) and the cached one from `:142` (RomFS: only these backends allow it, `file_backend.h:112`) [C]. Writes in `File::Write`, `:211` and the cached `:259`, which hardly anything reaches. Bytes are those really moved; a refused read is a request with 0 bytes.
- Atomic numbers, because `RunAsync` uses another thread when deterministic async is **off** (`S/core/hle/kernel/hle_ipc.h:303-329`); our profile has it on (`core/options-lazpy.txt:1`) [C].
- **Not counted**, and the guide says so: folder listing, create, delete, rename, size changes, flush, and links or sub-files of an open file.
- Library: `emu.card_work` (read on demand, as `emu.busy`), with `-` between two readings; `run` prints `card: 2 opens, 1,000 reads (2.0 MB, 2 KB each), 0 writes`. `speed`: card opens, card reads, card KB read and RomFS reads per frame (1), reads in the worst frame (0). Older core: None with the mark "needs core lazpy.17" (the mark's text, one constant today, `P/_speed.py:38`, becomes one per key).
- The guide: **multiply the reads by your own console's milliseconds.** That gives what `read=N` would have given.
### 4.3 B, the starved thread (patch 0085, `P/_starved.py`; lane K)
- The kernel stores the tick at which a thread last stopped running (`last_running_ticks`, `S/core/hle/kernel/thread.cpp:156`, at creation `:417`) and knows whether it may be scheduled (`CanSchedule()`, `thread.h:368`) [C]. New export `lazpy_thread_runs`: rows of 16 bytes {thread id, flags with bit 0 = may be scheduled, last tick as u64}. `lazpy_threads` stays as it is.
- **The one rule:** a thread of the app is ready and may be scheduled, and its last tick has not changed for N seconds since it was first seen so.
- **What makes it forget a thread:** the tick changed; it may not be scheduled; a load, raw load or reset. **Seeing it wait does not**, when the tick is the same: the limiter of core 1 puts a ready thread to sleep without running it (`thread.cpp:634-658`) [C]. Found while checking the review; with "waiting resets it", a thread starved on core 1 would never be reported.
- `with emu.watch_threads(seconds=2.0) as watch: emu.run(600)`; `watch.found`: `Starved(tid, core, priority, seconds, first_frame, pc, function, running_tid, running_function)`. One look each 30 frames. `run --starved [SECONDS]` prints it as a warning; the exit code stays. Each thread once, until it runs again. Seconds are emulated ones.
- Not reported, rightly: a thread whose better neighbour waits for the GPU between turns. It gets time then; A shows that case. An app that ended and stays (`after_end="stay"`) has ready threads that may not run (`S/citra_libretro/lazpy/app_events.cpp:82-94`) [C]; the flag keeps them out. An app under the HOME Menu waits [I].
### 4.4 E, the sentence (lane L)
"Counted in the emulator, not speed on a real 3DS." One constant in `P/_pace.py`; `_speed.SENTENCE` and `_hot.NOT_CONSOLE_TIME` become that constant, so `compare`'s report follows by itself. Printed only where a count or a speed is printed: `speed`, `hot`, `compare`, `--count-pictures`, later `card:`. Not in every `run` summary. `smooth` keeps its own sentence, which fits it better (`P/_smooth_cli.py:15`).
### 4.5 F, guide text (lane L)
"Try it with less processor": `options={"citra_cpu_clock_percentage": "50"}`, what slows down and what does not (by step 0), and that no percentage is an Old 3DS. The warning on small reads (3.1) with the reported 29 and 8 ms and the 160-places row, as "reported, one console of each kind"; **no scene rates**, they describe one recognisable app.
It also corrects "with a `clock=` other than 100" (`docs/USING.md:4149`): there is no such argument [C].

## 5. Releases
- **With lazpy.16: A, E, F.** Library, guide and test app only: no core, host, ABI or protocol change, and no stored number moves. New keys in `speed` files and the new `Scene` field are additions.
  The release note says it, and that **`speed` can now exit 1 for a new reason** (fewer new pictures).
- **lazpy.17, ABI 20, live protocol still 21: C and B.** Console rows that arrive first can join.
- **If R2 falls** (section 6), A moves into the host and so to ABI 20; then the first release holds only E and F. The main loop says it to lane K.

## 6. Step 0 (no console; our test app)
| | Lane | Measure | Stop rule |
|---|---|---|---|
| **S1** | L | 3 plays of 600 frames with and without taking and comparing both screens each frame: the largest scene of the test app and the small one, with and without numpy | **R2 falls** when the large scene takes over 10 % longer **and** over 1 ms a frame more |
| **S3** | L | `load=N` at 100, 75, 50 and 25 %, Old: `emu.busy` and frames per app frame; the same with `sdtime=1` and `gputime=1` | **R4:** busy ticks not within 2 % of 100/p, or the run is not equal twice: F only says "not supported" |
| **S2** | K | the starved-thread watch over every state the test library has | **R3:** any alarm: explain it from the code before going on |
| **S4** | K | with the key `reads=`: 1,000 reads of 2 KB, no word and with `sd` | none; turns 3.1's 0.2 against 0.9 ms from [C] into [M] |

R2 got its second half in this revision: the guide already says a look costs about 0.7 ms (`docs/USING.md:3323`) [M]. `speed` cuts at every frame today, so this is all that A adds. On our small test scenes that is easily over 10 %, and yet half a second for three plays of 240 frames: no reason to wait for a core.

## 7. Lanes (sonnet; L and K never run at the same time)
| Lane | Base | Files |
|---|---|---|
| **L**: A, E, F | 64-x at 00653782 (64-w replayed), starts at once | new `P/_shown.py`; `P/_speed.py`, `_speed_cli.py`, `_scene.py`, `_pace.py`, `_hot.py`, `_hot_cli.py`, `_cli.py`, `emulator.py`, `results.py`, `__init__.py`; test app key `flip`; tests; `docs/USING.md`, `docs/AGENTS.md` and its copy in `P/data/` |
| **K**: C, B | main after the release that carries lazpy.16 and L | patches `0084`, `0085`, version and pins, host ABI 20, `P/_abi.py`, `_host.py`, `_worker.py`, new `_starved.py`, `_card.py`; `emulator.py`, `_cli.py`, `_speed.py`, `_speed_cli.py`, `_scene.py`; fakes; test app keys `reads`, `starve`, `poll`; tests; guide |

- Both write `_speed.py`, `_scene.py`, `emulator.py`, `_cli.py`, the test app's `control.c` and the guide. That is safe only because **K starts from a tree in which L is merged and released.** There is no third lane: each writes its own tests and guide text.
- The pins of the core and the ABI are K's: `tests/test_version.c:31-32`, `host/pins.h:15-17`, `host/azhost.h:10`, `core/README.md` (row 0005 and the patch table), `core/PIN`, `core/PIN-nokeys`, patch 0005, `T/test_memory.py:185`, `T/test_abi.py`, `test_raw_state.py`, `test_reset_probe.py`, `tools/release_check.py`.
- Briefs: `briefs/L.md`, `briefs/K.md`. One fresh opus review after each. First to go if K grows: the `speed` keys of C, never the counts.

## 8. What only a console can settle (joins the measuring sitting of laz-5600)
New rows in our measuring app, the same build on both consoles and here; 15 tries each, the New at 268 and 804 MHz. They need a new build of that app: today it has no row for a read in an open file.
1. **Small reads in one open file**, 100 a row, raw file service: 16 B, 2 KB, 12 KB; in order, scattered, backwards; in a file of 2 MB, and in one of 200 MB near its start and near its end.
2. The row "2 KB scattered" again **through the C library**, once with its buffer and once without.
3. The same 2 KB reads **from the app's own files (RomFS)** as an installed title.
4. **Writes** of 4, 64 and 256 KB, into a new file and over an old one; the median and the longest single write; the card's name and size noted by hand.
5. **A full scene of our own**, at a fixed frame, on both consoles and here with `draw,calls,cpu`: a walk over 1 MB of memory each frame, `bigdraw`, arithmetic; each alone and all at once. This says **which** part of the gap is memory; only then is a model worth a plan.
6. Core 1: the same arithmetic there at the limits 30 and 80, alone and beside the system's own work.
Rows 1 to 4 write up to 200 MB once; the sitting's sheet must say so.

## 9. The gift box of a new title (not built)
Nobody has proven that the title's logo froze the real HOME Menu; it is likely [R]. A trial would need: a HOME Menu that runs here from the user's **own** system files; a title of our own, freshly installed, with a 3D logo that is good and one that is broken on purpose; the key presses to its box; and a check that the menu still answers
(A's longest still picture does that). Half a day with no promise, and no test that others can run. It waits until someone needs it.

## 10. Test plan
Keys of our test app. **L:** `flip=K`: the top scene changes each K frames, the bottom one each 2K; all draw calls are still made every frame (`testapp/source/scene3d.c:175` and the triangle `:112` take a phase instead of the frame). **K:** `reads=N:SIZE`: one open file of 2 MB, N reads at scattered places, then the same bytes in one read, and its own counts as words in memory;
`starve=F`: from frame F a thread above main on its core loops in `starve_forever`; `poll=1`: a thread **below** main on its core that sleeps in a loop.

| | Behaviour | Input | Tool and pass | Must fail on |
|---|---|---|---|---|
| **L** T1 | New pictures per screen, and the longest still one | state at `flip=4` (`draw=3d`), one frame, then 240 counted | `count_pictures`: frames 240, top 60, bottom 30, longest 4 and 8 (exact at any phase: 240 divides by both) | a count that takes frames with draw calls: 240; a base taken one frame late: 239 |
| **L** T7 | `speed` judges them | `flip=4` saved, then `flip=8`, `draw=3d`, `--frames 240` | exit 1, names the new pictures; `drawn` is **60** in both | direction 0 for the two keys: exit 0. This is the reason for A |
| **L** T6a | Units, no emulator: base, cut and divisor of the counter; `NUMBERS` with old and new files; old scene JSON; `count=False` takes no screens; the one sentence | made-up frames | pytest | each rule removed once |
| **K** T2 | A starved main thread is named, with the function that has the core; the pictures stop | `starve=60`, 300 frames, one model | `watch.found`: one row, main thread, `starve_forever` running, seconds 2 or more; `longest_top` 200 or more | the faults core with a tick that always moves |
| **K** T3 | No false alarm | (1) `poll=1` with `load=` so high that main crosses frame ends; (2) an app that ended, `after_end="stay"` | `found` is empty in both | (1) the rule on status and pc only; (2) the flag "may be scheduled" ignored |
| **K** T4 | Card work is counted by group | `reads=1000:2048`, read at the two breakpoints around the step; `testapp-files` for RomFS and save data; a state load between two readings | 1 open, 1,001 reads, 4,096,000 bytes, 0 writes, equal to the app's words; the other two groups as that app does them; the load changes nothing | faults core: bytes asked instead of got; the cached branch of `File::Read` not counted |
| **K** T6b | Units: the one rule, with a thread seen waiting with the same tick; the marks per key | made-up rows | pytest | "waiting resets it" |

- **Why breakpoints in T4:** the app reads `control.txt` twice at boot and each log line is a card write (`testapp/source/origin.c:83`, `sdlog.c:33`, `:75`) [C], so totals never fit; only the difference around the step does.
- **Boots:** T1 and T7 are separate boots: `flip` is read at boot and `speed` makes its own states. T2, T3 (1), T3 (2) and T4's two apps one boot each.
- **Run again, once, on the lane's last tree:** L: `test_speed`, `test_scene`, `test_p46_speed_live`, `test_p42_compare_live` (it pins the old label, `:38`), the hot and smooth live tests. K: those of speed and scene again, and the pins' tests. The full suite once per release.
- **On a fresh install:** nothing newer than Python 3.10; all pass without numpy; live tests skip with a reason without the test app or the core; K's skip on an older core. No test needs system files, a console or the network.

**Size.** Five live tests and two unit files for five parts. Not too narrow: each new number has one live proof and each rule one way to fail. Not overkill: one model, one read size, one pair of flip rates, because other values run the same code. Left out on purpose: the cached write branch, which we know no way to reach, the stereo picture, and the app under HOME, whose threads wait. Both cases in T3 are common ones: a false alarm there would make people switch the warning off.

## 11. The review's findings
| Finding | Taken? |
|---|---|
| B1 registers are no proof; use the tick | yes, 4.3. Its reason "a thread cannot go from ready to waiting without running" is wrong for core 1 (`thread.cpp:634-658`), so the rule has one more line |
| B2 T3 cannot fail | yes: `poll=1` and `after_end="stay"`; `spin` and HOME dropped |
| S1 cut `read=N` | yes, with patch, test, protocol 22 and the files only it touched |
| S2 counts around the step | yes, at two breakpoints |
| S3 use `testapp-files` | yes |
| S4 one place for opens, a named group, the async reason | yes, 4.2; added: the RomFS generator also serves other titles and system data |
| S5 base before the first frame | yes, **except** right after a boot, reset or load: no picture exists there (`P/_pictures.py:59-67`), so that frame is the base and leaves the divisor |
| S6 only with `count=True`; `smooth`'s refusals | yes |
| S7 `draw=3d`, 60 in both · S8 boots · S9 "or stiller on purpose" | yes |
| S10 pins, fakes, one test file per release | yes, section 7 |
| Nits | all taken; the scene rates are out of this plan too |

## 12. Not in this phase
- **`read=` comes back** after console rows 1 to 3 of section 8, and only if the cost of a 2 KB read on one console stays within a factor of 2 over: in order or scattered, a 2 MB or a large file, near its start or its end. If the raw request is cheap and the C library's read is dear, the cost is the processor's and does not belong in `sd` at all.
- A cache model, a percentage called "Old 3DS", a cost per seek, Old write costs, a repair of `sd` that moves stored numbers, a watch for starved threads that is on by default, a warning inside a live session.
