# Phase 67: show here what real consoles showed first

Written 2027-01-01 by the planner (opus), revised after one review (`review-plan.md`; table in section 11) and a second time after lane L's step 0 (`L/report-L.md`): **E and F are built (branch 67-l at 3b45a77b); A moves into the host and to lazpy.17.** Item laz-6700. Core lazpy.16, host ABI 19, live protocol 21.
Marks: **[M]** measured by us, **[C]** read in code, **[I]** inferred, **[R]** reported by a 3DS port that ran on one real New and one real Old 3DS; not measured by us.
`S/` = `src/` of the patched Azahar source (read in the lazpy.15 tree, without 0081 to 0083), `P/` = `python/libazahar/`, `H/` = `host/`, `T/` = `tests/python/`. Nothing was built or run by the planner.

## 1. What you can do with it
| | New | Today | Release |
|---|---|---|---|
| **E** | Every printed count or speed carries **one fixed sentence**: this is not a console's speed | `speed` and `hot` each had their own | with lazpy.16, **built** |
| **F** | The guide says how to try an app with **less processor** (75, 50, 25 %), what that does not prove, and that `sd` makes small reads cheaper | the option existed, untried | with lazpy.16, **built** |
| **A** | `speed` and a run say how many **new pictures** each screen got, and the longest time a picture stood still | `speed` counts frames with draw calls (`P/_speed.py:89`) [C]: an app that draws the same picture for ever scores full marks | lazpy.17, lane K |
| **C** | **Counts of card work**: opens, reads, writes, bytes, of a run and per frame in `speed` | none. 1,000 small reads look like one large one | lazpy.17, lane K2 |
| **B** | A **warning for a starved thread**: ready for N seconds and got no time; which thread, where, and who had the core | `threads()` shows one moment; nobody looks | lazpy.17, lane K2 |

`read=N` (the caller's own cost of a read, D in the first version) is cut; section 12 says what brings it back.

## 2. Verdict per part of the brief
| Part | Verdict | Reason |
|---|---|---|
| 1 cost of each read | **later:** numbers of ours per model. **Not:** a cost per seek, or the caller's number in a word that names a console's times | 3.1: the reported numbers do not agree with each other |
| 1 Old 3DS writes | **later** | 3.2: two straight lines do not fit our own three rows |
| 2 counts | **lazpy.17** (C) | needs no timing and no console, so no console can prove it wrong |
| 3 pictures shown | **lazpy.17** (A), in the host | taking them through the library costs about 1 ms a frame [M] (4.1) |
| 4 starved thread | **lazpy.17** (B) | exact only with the core's own tick (4.3) |
| 5 Old 3DS in a full scene | **built:** the trial and a guide text (F). **Later:** a model, after console rows. **No fitted number** | 3.4 |
| 6 clear mark | **built** (E) | one constant |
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
### 4.1 A, pictures shown, counted in the host (new `H/pictures.c` and the pure `H/picdiff.c`; lane K)
**Why not simply move the compare.** Lane L measured about 1.0 ms for the shot and 0.03 ms for copy and compare [M]. The shot waits twice until the GPU is idle (`vkDeviceWaitIdle`, `vkQueueWaitIdle`, `H/vk.c`, `azh_vk_readback`) and converts every pixel [C]. A compare in C behind that shot would save almost nothing. **So the host's copy does not wait:** it is handed to the GPU after the frame and looked at one frame later.
- **Two buffers**, 400x480x4 bytes each (768,000; stereo 800x960: four times that), in mapped memory, made at the first start and freed at close. Each with its own command buffer and one fence. One holds the picture before, the other takes the new one; then they swap.
- **After each completed frame** (`run_frames` in `H/run.c`, beside `azh__watch_row`, when `rc == AZH_OK && done`): land the copy before (below), then record barrier, copy, barrier back, and a buffer barrier to `HOST_READ`; submit with the fence under the queue lock `qmx`. No wait.
- **Landing** = wait for the fence, compare, count; does nothing when no copy is under way. It is called: in the host's `cb_wait_sync_index`, which the core calls just before it draws into its one output image or makes a new one (`S/citra_libretro/libretro_vk.cpp`, `GetRenderFrame`) [C], so the image never goes away under a copy; before the next copy; in read, stop, cut and close. A wait over 5 s is `AZH_E_VULKAN`.
- **New** = any pixel of that screen differs in colour from the frame before. Left eye and bottom, rectangles from `azh_crop_rects`. `memcmp` a row first; only a row that differs is looked at again without its alpha byte, which the shot overwrites with 255 and must not count. A frame in which the core delivered nothing new (`cb_null`) is an equal picture without a copy. A software picture (`frame_kind` 2) is compared with a kept copy of itself.
```c
enum { AZH_PICTURES_STOP = 0, AZH_PICTURES_START = 1 };
typedef struct {
    int64_t compared, new_top, new_bottom;                          /* compared = the divisor */
    int64_t still_top, still_top_at, still_bottom, still_bottom_at; /* longest still picture: frames, its first frame */
    int32_t on, cuts;
} azh_pictures_info;                                                /* 64 bytes */
int azh_pictures(int32_t op);               /* START also clears; STOP keeps the numbers */
int azh_pictures_read(azh_pictures_info *out);
```
| Event | What happens |
|---|---|
| start | the picture on the screen now is copied as the base: N frames give N comparisons. None there (right after boot, load, reset) [C]: the first completed frame is the base and is not in `compared`. Start inside an open frame: `AZH_E_ORDER` |
| load, raw load, reset | `azh__frame_forget` (`H/api.c:580`, `H/state.c:555`, `:753`) lands the copy first, so the last frame counts, then cuts: `cuts` + 1, the still picture ends, the next completed frame is a new base. Counting stays on |
| changed picture size | start refuses a factor other than 1 without side-by-side stereo (`AZH_E_UNSUPPORTED`; the library says it earlier, `P/_record.py:85`). A size that changes while counting stops it, and read gives `AZH_E_UNSUPPORTED` |
| stop inside a frame | not a frame, nothing is counted |
| `back()` | its load cuts, and frames run again count again, as in C; the guide says so |
- **Cost.** Off: one test of a flag a frame. On: one submit and one compare of 0.7 MB. Expected under 0.2 ms a frame [I], because the GPU has a whole frame's time for the copy; **not measured**, so it is lane K's step 0 with rule R5 (section 6). Memory 1.5 MB, stereo 6 MB.
- **A gap in today's shots too [C], never seen by us:** the core hands its draw commands to a worker thread (`S/video_core/renderer_vulkan/vk_scheduler.cpp:52`, `:179-197`) and shows the picture without waiting for that thread (`renderer_vulkan.cpp`, `RenderToWindow`). The host may then copy **before** the frame's commands are in the queue, and get the picture before. Waiting for an idle GPU does not help: it only waits for what was submitted.
  Cure in lane K2, patch 0086: an export `lazpy_picture_ready` that waits for that thread (`Scheduler::WaitWorker`), called by the host before every copy and every shot, so it costs nothing when no picture is taken. Without the export all works as today.
- **Library:** `with emu.count_pictures() as shown: emu.run(600)`: `shown.frames`, `top`, `bottom`, `longest_top`, `longest_bottom` as `(frames, first_frame)`, `cuts`. No cutter and no extra requests per frame. Refused: a changed picture factor, inside a callback, a Wireless link, a second one at the same time. Command line: `run --count-pictures`, one line at the end.
- **`speed`:** four keys in `NUMBERS`: `new_top`, `new_bottom` (new pictures per 60 comparisons, direction -1), `still_top`, `still_bottom` (longest still, shown only, 0). `play()` starts the count **only with `count=True`**, after the piece's first frame has run, so that frame is always the base: frames - 1 comparisons, the same with and without `wait`. `compare`'s own plays have `count=False` and pay nothing (`P/_compare_cli.py:145-156`) [C].
- `Scene.pictures`: five numbers (comparisons, new top, new bottom, longest top, longest bottom) or None; older scenes get None (`P/_scene.py:100-109`) [C]. An older `speed` file without the keys: "not judged" and named (`P/_speed.py:126`) [C].
- Judged line and guide: **"fewer new pictures: slower, or stiller on purpose"**. The label of `drawn` becomes "frames with draw calls per 60"; key and value stay.
- The guide says: a still menu reads 0 and that is no fault; a blinking dot or a fade counts as new, so a frozen game with a blinking dot is not found; the right eye is not counted; a picture that is new here may come later on a console.
### 4.2 C, counts of card work (patch 0084; lane K2)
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
### 4.3 B, the starved thread (patch 0085, `P/_starved.py`; lane K2)
- The kernel stores the tick at which a thread last stopped running (`last_running_ticks`, `S/core/hle/kernel/thread.cpp:156`, at creation `:417`) and knows whether it may be scheduled (`CanSchedule()`, `thread.h:368`) [C]. New export `lazpy_thread_runs`: rows of 16 bytes {thread id, flags with bit 0 = may be scheduled, last tick as u64}. `lazpy_threads` stays as it is.
- **The one rule:** a thread of the app is ready and may be scheduled, and its last tick has not changed for N seconds since it was first seen so.
- **What makes it forget a thread:** the tick changed; it may not be scheduled; a load, raw load or reset. **Seeing it wait does not**, when the tick is the same: the limiter of core 1 puts a ready thread to sleep without running it (`thread.cpp:634-658`) [C]. Found while checking the review; with "waiting resets it", a thread starved on core 1 would never be reported.
- `with emu.watch_threads(seconds=2.0) as watch: emu.run(600)`; `watch.found`: `Starved(tid, core, priority, seconds, first_frame, pc, function, running_tid, running_function)`. One look each 30 frames. `run --starved [SECONDS]` prints it as a warning; the exit code stays. Each thread once, until it runs again. Seconds are emulated ones.
- Not reported, rightly: a thread whose better neighbour waits for the GPU between turns. It gets time then; A shows that case. An app that ended and stays (`after_end="stay"`) has ready threads that may not run (`S/citra_libretro/lazpy/app_events.cpp:82-94`) [C]; the flag keeps them out. An app under the HOME Menu waits [I].
### 4.4 E, the sentence: built (90ada994)
"Counted in the emulator, not speed on a real 3DS.": `_pace.NOT_CONSOLE_SPEED`; `_speed.SENTENCE` and `_hot.NOT_CONSOLE_TIME` equal it, `compare`'s report follows. A's line and C's `card:` lines print it too. `smooth` keeps its own.
### 4.5 F, guide text: built (3b45a77b)
"Try it with less processor" and "Many small reads: `sd` hides the fault" in `docs/USING.md`; the wrong `clock=` line is corrected. Lane K2 puts S4's measured numbers in place of 0.2 and 0.9 ms.

## 5. Releases
- **With lazpy.16: E and F only.** No core, host, ABI or protocol change, no new key, no new reason for exit 1. Old `speed` and `hot` files are still read.
- **lazpy.17, ABI 20, live protocol still 21: A, C and B**, and the repair 0086. The release note says that **`speed` can now exit 1 for a new reason** (fewer new pictures). Console rows that arrive first can join.
- A needs no core export: lane K builds and tests it on lazpy.16. It raises the ABI to 20; K2 adds its calls to the same 20.

## 6. Step 0 (no console; our test app)
| | Lane | Measure | Stop rule |
|---|---|---|---|
| **S1** | L, done | both screens taken and compared through the library | **R2 fell** [M]: +0.93 to +1.21 ms a frame in the large scene, +88 to +110 % |
| **S3** | L, done | `load=N` at 100, 75, 50, 25 %, Old | R4 held [M]: busy ticks x1.33, x2.00, x4.00; drawing and card waits stay (up to 7 % and 0.2 % longer) |
| **S1b** | K | the same large scene with A switched on, in 30 pairs (`L/s1b.py`), on the first working draft | **R5:** over 10 % **and** over 0.5 ms a frame: `speed` counts pictures only with a new flag `--pictures`; `count_pictures` and `run` stay as planned |
| **S5** | K2 | a core with faults: the worker thread sleeps 3 ms before each submit, and the host's wait (0086) left out | **R6:** if T1 stays exact there, the gap of 4.1 is not real: leave 0086 out and say why |
| **S2** | K2 | the starved-thread watch over every state the test library has | **R3:** any alarm: explain it from the code before going on |
| **S4** | K2 | with the key `reads=`: 1,000 reads of 2 KB, no word and with `sd` | none; turns 3.1's 0.2 against 0.9 ms from [C] into [M] |

If the copy that does not wait cannot be made exact on one of the three systems, K uses the waiting shot of today behind the same two calls, and R5 then decides about `speed`. Nothing else depends on it.

## 7. Lanes (sonnet; one after the other, never at the same time)
| Lane | Base | Files |
|---|---|---|
| **L**: E, F | done | branch 67-l, 90ada994 and 3b45a77b |
| **K**: A | the branch where 67-l is joined; the main loop names it | new `H/pictures.c`, `H/picdiff.c`, `tests/host/test_pictures.c`, `P/_shown.py`; `H/vk.c`, `run.c`, `azh_internal.h`, `azhost.h` (ABI 20), exports, Makefile; `P/_abi.py`, `_host.py`, `_worker.py`, `_speed.py`, `_speed_cli.py`, `_scene.py`, `emulator.py`, `_cli.py`; fakes; test app key `flip`; tests; guide |
| **K2**: C, B, 0086 | K's last commit | patches `0084` to `0086`, version and pins, host calls, `P/_abi.py`, `_host.py`, `_worker.py`, new `_starved.py`, `_card.py`; `emulator.py`, `_cli.py`, `_speed.py`, `_speed_cli.py`, `_scene.py`; fakes; test app keys `reads`, `starve`, `poll`; tests; guide |

- **Why two:** A is Vulkan and host work that needs no core build; C and B are two core patches with builds on three systems. Together they are too much for one agent, and both write `_speed.py`, `_scene.py`, `emulator.py`, `_cli.py`, `control.c` and the guide: hence one after the other.
- The pins of the ABI are K's: `H/azhost.h:10`, `P/_abi.py`, `T/test_raw_state.py:44`, `T/test_reset_probe.py:39` (19 becomes 20), `docs/HOST-API.md`.
- The pins of the core are K2's: `tests/test_version.c:31-32`, `host/pins.h:15-17`, `core/README.md` (row 0005 and the patch table), `core/PIN`, `core/PIN-nokeys`, patch 0005, `T/test_memory.py:185`, `tools/release_check.py`.
- Briefs: `briefs/K.md`, `briefs/K2.md`. One fresh opus review after K2, of both. First to go if K2 grows: the `speed` keys of C, never the counts.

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
Keys of our test app. **K:** `flip=K`: the top scene changes each K frames, the bottom one each 2K; all draw calls are still made every frame (`testapp/source/scene3d.c:175` and the triangle `:112` take a phase instead of the frame). **K2:** `reads=N:SIZE`: one open file of 2 MB, N reads at scattered places, then the same bytes in one read, and its own counts as words in memory;
`starve=F`: from frame F a thread above main on its core loops in `starve_forever`; `poll=1`: a thread **below** main on its core that sleeps in a loop.

| | Behaviour | Input | Tool and pass | Must fail on |
|---|---|---|---|---|
| **K** T1 | New pictures per screen, the longest still one, and a cut that loses no frame | state at `flip=4` (`draw=3d`), one frame, then 240 counted; then the state loaded again and 8 frames | `count_pictures`: frames 240, top 60, bottom 30, longest 4 and 8 (exact at any phase: 240 divides by both); after the load frames 247, `cuts` 1 | every copy counted as new: 240; base one frame late: 239; no landing before the cut: 246 |
| **K** T7 | `speed` judges them | `flip=4` saved, then `flip=8`, `draw=3d`, `--frames 240` | exit 1, names the new pictures; `drawn` is **60** in both | direction 0 for the two keys: exit 0. This is the reason for A |
| **K** T6a | Units without the emulator. C: compare (a pixel in the top, in the bottom, outside both, alpha only) and counter (base, cut, longest). Python: `NUMBERS` with old and new files; old scene JSON; `count=False` starts no count; the refusals | made-up pictures and frames | `make test-host`, pytest | each rule removed once |
| **K2** T2 | A starved main thread is named, with the function that has the core; the pictures stop | `starve=60`, 300 frames, one model | `watch.found`: one row, main thread, `starve_forever` running, seconds 2 or more; `longest_top` 200 or more | the faults core with a tick that always moves |
| **K2** T3 | No false alarm | (1) `poll=1` with `load=` so high that main crosses frame ends; (2) an app that ended, `after_end="stay"` | `found` is empty in both | (1) the rule on status and pc only; (2) the flag "may be scheduled" ignored |
| **K2** T4 | Card work is counted by group | `reads=1000:2048`, read at the two breakpoints around the step; `testapp-files` for RomFS and save data; a state load between two readings | 1 open, 1,001 reads, 4,096,000 bytes, 0 writes, equal to the app's words; the other two groups as that app does them; the load changes nothing | faults core: bytes asked instead of got; the cached branch of `File::Read` not counted |
| **K2** T8 | A picture is never the one before, however late the core's worker thread is | T1's input on the core with faults: the worker sleeps 3 ms before each submit | T1's numbers, exact | the same with the host's wait left out |
| **K2** T6b | Units: the one rule, with a thread seen waiting with the same tick; the marks per key | made-up rows | pytest | "waiting resets it" |

- **Why breakpoints in T4:** the app reads `control.txt` twice at boot and each log line is a card write (`testapp/source/origin.c:83`, `sdlog.c:33`, `:75`) [C], so totals never fit; only the difference around the step does.
- **Boots:** T1 and T7 are separate boots: `flip` is read at boot and `speed` makes its own states. T8 is T1's file run once more. T2, T3 (1), T3 (2) and T4's two apps one boot each.
- **Run again, once, on the lane's last tree:** K: `test_speed`, `test_scene`, `test_p46_speed_live`, `test_p42_compare_live` (it pins the old label, `:38`), the smooth and film live tests (they share the shot), the ABI's pins; T1 also on Windows and Linux, whose GPU drivers differ. K2: those of speed and scene again, and the core's pins. The full suite once per release.
- **On a fresh install:** nothing newer than Python 3.10; all pass without numpy; live tests skip with a reason without the test app or the core; K2's skip on an older core. No test needs system files, a console or the network.

**Size.** Six live tests and three unit files for the three parts still to build. Not too narrow: each new number has one live proof and each rule one way to fail. Not overkill: one model, one read size, one pair of flip rates, because other values run the same code. Left out on purpose: the cached write branch, which we know no way to reach, the stereo picture, and the app under HOME, whose threads wait. Both cases in T3 are common ones: a false alarm there would make people switch the warning off.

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
| Lane L's step 0: R2 fell | A is counted in the host with a copy that does not wait (4.1); lanes K and K2; E and F are released alone. `_shown.py` is now a thin holder, no cutter |
| Nits | all taken; the scene rates are out of this plan too |

## 12. Not in this phase
- Counting the right eye's pictures; a count that is on by default.
- **`read=` comes back** after console rows 1 to 3 of section 8, and only if the cost of a 2 KB read on one console stays within a factor of 2 over: in order or scattered, a 2 MB or a large file, near its start or its end. If the raw request is cheap and the C library's read is dear, the cost is the processor's and does not belong in `sd` at all.
- A cache model, a percentage called "Old 3DS", a cost per seek, Old write costs, a repair of `sd` that moves stored numbers, a watch for starved threads that is on by default, a warning inside a live session.
