# Phase 54: refuse what a real 3DS refuses, and its real SD card and drawing times as settings (release 1.17.0, core lazpy.11)

Rev 2, 2026-12-30, opus planner, after the review `runs/p54/review.md` (answers in section 15). **This revision is the go to build.** Built in three steps, each complete by itself: **`strict` first, SD card times second, drawing times last**; the last can be dropped (section 8).
Marks: **[M]** measured on a real New 3DS and a real Old 3DS with the same app that ran here (`runs/p53/measured/`), **[C]** read in the code by the planner, **[L]** read in Luma3DS's process manager
(`sysmodules/pm/source/reslimit.c`, commit e2778a45), **[I]** inferred. `py/` = `python/libazahar/`; `S/` = the core's `src/` with our patches up to 0058. 1 tick = 1 / 268,111,856 s.

## 1. What and why
The emulator lets a program do things the console refuses, so a test passes here and the program fails there. New settings, all off unless asked for:
- **`strict=True`**: the console's limits and refusals, for the model that is chosen.
- **`times="sd"`, `"draw"` or `"sd,draw"`**: SD card work, drawing, or both take roughly as long as on a console, instead of almost nothing.

| [M] | New 3DS | Old 3DS | here |
|---|---|---|---|
| threads an app can add; then the error | 27 (5 were in use); 0xC860180C | the same | 200, no error (4 in use) |
| events, mutexes, semaphores, timers until refused | 31 (1 in use), 32, 8, 8; 0xC860180F, 180D, 180E, 1810 | the same | 2048 of each, no error |
| processor limit for core 1 at the start; a thread there without one | 0; 0xE0A01839 | the same | 25; it runs |
| that limit put back to its start value after 80 | 0 gives 0xE0E01BF4 | the same | 25 is accepted; so is 0 [C] |
| `svcGetSystemInfo(0x10001)`, parameters 0 and 1 | clock 268 or 804; L2 cache 0 or 1 | 0xF8C007F4 | New: 0 and 0; Old: 0xD8E007ED |
| `qtm:u` registered | yes | no | always |
| a frame: clear only / 20,000 triangles / 16 full-screen layers | 0.74 / 3.73 / 9.94 ms (804 MHz: 0.54 / 3.49 / 9.54) | 0.66 / 3.69 / 9.86 | 0.17 / 0.25 / 0.25 |
| 5 KB file: open, write, close / stat | 100 / 57 ms (804 MHz: 67 / 46) | 75 / 50 | 0.52 / 0.45 |

## 2. Scope
**In:** the five measured limits; core 1; the clock call; `qtm` on an Old 3DS; `srv:IsServiceRegistered`; SD and drawing times; the settings in Python, the command line, `live` and the library; the guide.

| Left out | Why |
|---|---|
| Processor cache and memory speed | random reads of 256 KB take 230 ns on the console at 268 MHz, 34 at 804, here 4.7 [M]. A cache model is work at every memory access; the JIT would lose its speed |
| Cost of single instructions, system calls, thread switches | errors go both ways: multiplications too cheap, a thread hand-over 1.5 to 14 times too slow [M]. One factor cannot fix that |
| Time per drawn pixel | the pixel count is not known, see 5.6 |
| Limits of memory (Commit), shared memory, address arbiters | the table has them; no console has confirmed the count or the error |
| `nfc:u` hidden | registered on neither console, although the app had the permission. Probable cause: a module runs only if the app's list of modules to start names it. **To measure first** (12.1); a wrong guess would break good programs. `mvd:STD` needs nothing: Azahar registers it as `mvd:std`, so the real name is refused already [C] |
| Times of installed titles' own files, save data, card games; making, renaming, deleting and listing files | not measured; they stay as they are, and the guide says so |

## 3. Decisions
1. **Opt-in through all of 1.x; nothing changes without a setting.** `docs/USING.md:14-20` promises only compatible changes until 2.0. With `strict` on, a script that passes today can fail; with `times`, every tick and most pictures move. Default on is a question for 2.0.
2. **One word `strict`**, not a switch per refusal. It holds what was measured, **plus three inferences**: `qtm:` names other than `qtm:u` are hidden on Old (same module); a request for a hidden name gets 0xD0406401, Azahar's code for an unknown name; the core 1 rules also hold for a `.3dsx`, and 0 is refused
   only after another value. The guide names them and says that `strict` may change in a later 1.x when a console has answered.
3. **`times` is separate from `strict`, and its two parts from each other.** `strict` is a yes or no from a console; `times` is a rough model.
4. **`speedup` stays off by default** on the New model, for the reason in 1. Before a release of a New 3DS program the guide recommends a check with `strict=True, speedup=True`.
5. **All are fixed at boot**, like `speedup`. A state does not record them (as `speedup` today); a library recipe does.
6. **No new state format, host ABI stays 15.** `live` gets new start words: protocol 14.
7. **The strict clock call tells the clock that really runs here**: 804 only with `speedup=True` and after the program asked for it, else 268. L2 is told as 1 together with 804: Azahar keeps the clock request but only logs the cache request [C], so a program that asks for the clock alone hears 1 too.

## 4. Facts from the source
**Limits.** Azahar already has the right table (`S/core/hle/kernel/resource_limit.cpp:177-186`, the same as [L]). It does not bite because `Reserve` (`:54-65`) logs and always returns **true**. The callers already return the measured codes when it says false: `S/core/hle/kernel/svc.cpp:1328` (threads), `:1400`, `:1466`, `:1564`,
`:1608`. A process's first thread reserves too, and `Process::Run` returns silently if refused (`process.cpp:228-230`).
**Freeing.** Objects give their place back when the last handle closes (`event.cpp:22`, `mutex.cpp:35`, `semaphore.cpp:23`, `timer.cpp:29`), a thread when it **ends** (`thread.cpp:138`). Counts and the links to them are in states (`resource_limit.cpp:159-165`).
**A leak that would now matter.** Semaphores and threads reserve first and create second. A bad count (`svc.cpp:1466`, `:1472`), a bad entry address (`:1328`, then `thread.cpp:399-404`) and no room for thread storage (`thread.cpp:424`) never give the place back. A bad priority is refused before (`svc.cpp:1287-1293`).
**Core 1.** `CreateThread` lets it through (`svc.cpp:1309-1317`). The limit starts at 25 when a title's header names none (`resource_limit.cpp:127-128`); the console starts at 0 [M], except a list of titles [L] that Azahar has too (`:84-117`). `.3dsx` and `.elf` start at 0 here
(`loader/3dsx.cpp:319`, `loader/elf.cpp:396`). A value over the maximum is ignored with success (`service/pm/pm_app.cpp:47-52`); [L] answers 0xD8E05BF4.
**Services.** All are registered on both models and that list is **in the state**, so the lookup must hide `qtm` (`service/sm/srv.cpp:143-196`). `IsServiceRegistered` has no code (`:309`); a program then reads its own request back: every name longer than four letters is "registered", every shorter one is not [C].
**Drawing.** Azahar's own estimate is **off** (`S/common/settings.h:560`; `S/core/hle/service/gsp/gsp_gpu.cpp:504-510` puts the wait to 0). What is left is the call itself: 23,243 ticks per command, 12,557 with `speedup` running [M]. **The "400 ns per triangle" at `docs/USING.md:1382-1383` is wrong and is corrected
whatever happens to step 3.** Switching the estimate on is no answer: about 0.29 µs per triangle against 0.147 measured, and 0.3 ms added to every command.
**SD card.** Opening (0.27 ms) and reading (183 ns per byte) take time (`S/core/file_sys/archive_sdmc.cpp:22-44`, `service/fs/fs_user.cpp:83`, `file.cpp:102-103`); writing and closing do not (`file.cpp:199-218`, `:317-322`).

## 5. Design
### 5.1 Limits and core 1 (patch 0059, with the option `citra_lazpy_strict`)
`Reserve` returns false and does **not** count, when all hold: `strict`; the application's group; a thread, event, mutex, semaphore or timer; the new sum is over the limit. A failed creation gives its place back **once**, also without `strict` (only a number in a log changes). On the thread-storage path the
half-made thread is already in the thread list and would give it back again at the end (`thread.cpp:408`, `:253-269`): it is taken out of the list first. A refused first thread is logged as an error. A state already over the limit keeps its objects; the next creation is refused.
With `strict`: the start value is 0 where Azahar guesses 25 (its title list stays); a new thread on core 1 while the value is 0 gives 0xE0A01839, checked before `Reserve`, never for a process without thread restrictions; 0 after another value gives 0xE0E01BF4; a value over the maximum keeps answering success.
A state made without `strict` keeps its 25.
Not solved: before it starts, the same app has 5 threads in use there and 4 here, so 28 can be made here and 27 there. The guide says so; 12.2 looks for the cause.

### 5.2 Services and the clock call (patch 0060)
With `strict` on Old, names starting with `qtm:` are "not registered" in `GetServiceHandle`: 0xD0406401 without waiting, else the thread waits for ever, as for any unknown name. With `strict`, `IsServiceRegistered` gets real code that uses the same lookup; **without it the entry stays empty and answers as today.**
`GetSystemInfo(0x10001)` with `strict` (`svc.cpp:1884-1889`): Old 0xF8C007F4, New as in decision 7.

### 5.3 SD card times (patch 0061, with the option `citra_lazpy_sd_times`)
Only for the SD card's own archives (`sdmc:` and its write-only form). Whole nanoseconds, turned into whole ticks by the integer step every guest wait uses (`S/core/core_timing.h:99-121`).
Cost: open to read, or `stat` (its one open) 50 ms; open to write 95 ms, with making the file, the first write and closing inside, as only their sum is measured; read 100 ns per byte; write 160 ns per byte.

| Whole job | model, ms | New 268 [M] | error | New 804 [M] | error | Old [M] | error |
|---|---|---|---|---|---|---|---|
| write 4 KB | 96 | 118 | -19 % | 91 | +5 % | 75 | +27 % |
| write 64 KB | 105 | 126 | -16 % | 111 | -5 % | 500 | **-79 %** |
| write 1 MB | 263 | 276 | -5 % | 252 | +4 % | 924 | **-72 %** |
| read 4 KB | 50 | 74 | -32 % | 40 | +26 % | 51 | -1 % |
| read 64 KB | 57 | 76 | -25 % | 46 | +24 % | 75 | -25 % |
| read 1 MB | 155 | 149 | +4 % | 130 | +19 % | 126 | +23 % |
| 5 KB open, write, close / `stat` | 96 / 50 | 100 / 57 | -4 / -12 % | 67 / 46 | +43 / +8 % | 75 / 50 | +28 / 0 % |

**Claim:** the order of size, on two cards. Not the numbers of your card: the consoles had different ones. A 1 MB read gets **faster** than today's 193 ms. Opening an existing file to change four bytes also costs 95 ms; that case is not measured.
**How.** The delay class gets two functions, no saved field: the cost of opening for a mode (today's knows none: `archive_backend.h:217`, `archive.cpp:119`), and of writing, 0 for all other archives. `OpenFileDirectly` (`fs_user.cpp:170-182`) goes the same way. A failed open costs as much as a good one, as today; a failed write nothing.
A write waits by `SleepClientThread`, never `RunAsync`, whose callback cannot be saved (`hle_ipc.h:277-279`). **It waits only if the time is above 0**: with 0 no wake-up is ever scheduled (`hle_ipc.cpp:122-123`) and the thread would hang. Only the calling thread waits.

### 5.4 The order of drawing commands (patch 0062)
The picture is made at once, as today; only the "finished" signal comes later, through the delayed signal that exists and is saved (`gsp_gpu.cpp:517-525`, `:1069`). libctru sends up to three commands without waiting, and here each would run from "now", so a frame would last as long as its longest command and a copy would
finish before the draw it follows. The console works **one after another**: a clear is a fill (0.18 ms) and a copy (0.53); measured 0.738 ms at 268 MHz and 0.535 at 804 (0.12 and 0.37), the sum both times, not the longest [M]. The rule:
- **a signal is pending:** due = the latest due time of a pending drawing signal + cost;
- **none is pending:** due = now + cost - the call time, never before now. (Built with 7,731 and 2,574 ticks, a GX call to its signal as the test app measures it, not the 23,243 and 12,557 above: with those a clear came out 15.2 % short.) The call time is taken off **once per chain**: commands sent while another runs hide theirs in the wait.

The latest due time is read from the timing queue, which is saved: a small reader beside our `IsEventScheduled` (`S/core/core_timing.cpp:126-135`), over all timers. Nothing new is stored.

### 5.5 The cost of drawing (patch 0063, with the option `citra_lazpy_draw_times`)
Costs in whole thousandths of a tick, 64-bit integers, one rounding down to whole ticks per command, no floating point. The column is chosen by the clock that really runs:

| Work | 268 MHz | 804 MHz (`speedup`) |
|---|---|---|
| fill, per byte; two buffers in one command: the larger one counts | 127 | 87 |
| copy to the screen, per pixel; fixed | 1,127; 34,300,000 | 969; 5,100,000 |
| copy into tiled form, per pixel | 4,200 | 3,660 |
| command list, fixed; per triangle; per draw call | 12,000,000; 39,300; 91,000 | 9,000,000; 39,300; 91,000 |
| memory copy by DMA, texture copy: **not measured** | 0, but they keep their place in the line | the same |

With two fill buffers only the second fill signals (`S/video_core/gpu.cpp:199-213`), so it carries the larger size. Azahar's extra 0.3 ms is not added; its 1 ms for one title's texture copies stays; the screen's own signals are untouched. Triangles are counted before the renderer is chosen (`S/video_core/pica/pica_core.cpp:1088`);
the new count of draw calls goes back to 0 at the same place as they do (`:587`). Vertices sent one by one (`:1011-1051`) and triangles made by geometry shaders are not counted: named as free in the guide.

| Frame or command, error of the table (paper) | New 268 | New 804 | Old |
|---|---|---|---|
| clear only (**not** used to make the table) | -3 % | -8 % | +8 % |
| 1,000 / 5,000 / 20,000 triangles; 1,000 calls | -3 / -2 / -1; -2 % | -6 / -4 / -1; -5 % | 0 / -1 / 0; +3 % |
| fill of 1 MB in video memory / in normal memory | 0 / +7 % | 0 / +10 % | +5 / +11 % |
| screen copy, 400 x 240 / 512 x 256 | 0 / 0 % | 0 / 0 % | +1 / +9 % |
| tiled copy, 400 x 240 / 512 x 256 | +2 / -2 % | +2 / -2 % | -2 / -3 % |
| **1 / 4 / 16 full-screen textured layers** | **-45 / -76 / -92 %** | **-54 / -81 / -94 %** | **-43 / -75 / -92 %** |

### 5.6 What drawing times can claim
"Within about 11 % for the kinds of work in the table, without pixels", with the table itself, and with the numbers K-D measures in place of the paper ones. **Not a lower bound:** Old and normal memory are up to 11 % too slow here. Layers, big sprites, blending and long shaders take far longer on the console: the core draws on the
computer's graphics chip and never learns how many pixels a triangle covers (`pica_core.cpp:1078-1094`); asking the chip would differ from computer to computer. "Fast enough here" proves nothing for them.

### 5.7 Python, repeatable runs, states
`Emulator(strict=False, times=None)`; `--strict` and `--times sd,draw` for `run` and `live start`; option profiles, library keys and command lines, wherever `speedup` is today (`py/emulator.py:67`, `:569`, `:1038`; `library.py:43`, `:395-396`; `_library_cli.py`, `_scene.py`, `_speed_cli.py`, `_compare_cli.py`, `hunt.py`, `_hunt_cli.py`; `live.py:364-372`, `:1751`;
`_live_proto.py:38-49`; `_live_recipe.py:167-182`). `live start` also gets `--speedup`. Recipes get a line only when a setting is on. The new keys get their own "needs core lazpy.11 or later" in `_worker.py:75-87`; an unknown key says "lazpy.4".
Every cost comes from what the guest asked and the emulated clock, none from the computer: two runs with the same settings are equal to the tick. A state loads under any setting; a wait that ran when it was saved ends when it was due. Guide: make a state again with the settings of its test.

## 6. Old and New 3DS
Limits, core 1 and SD times are the same on both. The clock call and `qtm:` differ (5.2). Drawing on Old uses the 268 column. Cores 2 and 3 and memory sizes are right since patches 0046 and 0055.

## 7. Lanes
Two sonnet builders, each in its own worktree from `release-1.16.0` (1.16.0 itself). They commit there, never push, and write `runs/p54/report-<lane>.md`.

| Lane | Owns (nobody else edits these) | Accepted when |
|---|---|---|
| **K core** | `core/patches/0059` to `0063`, `0005` (version), `core/README.md`, `core/options-lazpy.txt`, `core/PIN*` | batches K-S, K-C, and K-D or its drop |
| **L library, test app, tests, guide** | `py/*`, `py/data/`, `testapp/`, `tests/python/test_p54_*.py`, **`tests/python/test_state_cores_live.py` (its new lazpy.10 to lazpy.11 row)**, `tools/mkpins.py`, `docs/USING.md`, `docs/AGENTS.md` | batch L on lazpy.11 |
| **Main loop** | **`NOTICES.md`** (`tools/mknotices.py`, after the patches are frozen), **the release notes** (`STATUS.md`), `README.md`, version files, `tools/fetch.sh` and the pins, `docs/map/*`, `docs/status/*`, `docs/storage/in-use.tsv`, `docs/hours.tsv` | the release gate |

Each option lives in the patch of its own step, so leaving out 0062 and 0063 leaves nothing behind. L puts everything about `draw` into **one last commit of its own**, for the same reason.

**Test app keys** (new files `testapp/source/limits.c`, `times.c`; boot about 1 s; results as words in memory):
- `limits=1`: each of the five kinds until refused (at most 64), count and code, close all; 300 times create and close each kind, start and end a thread; 40 semaphores with a bad count, 40 threads with a bad **entry address**; then count again.
- `core1=1`: the start value; a thread on core 1 without a limit; after 30, again; then 0. `svcinfo=1`: `qtm:u`, `ac:u` and `laz:none` (longer than four letters) through both `srv` calls; the clock call with 0 and 1, before and after asking for speed.
- `sdtime=1`: ticks of the rows of 5.3, a write of 0 bytes, a refused write. `gputime=1`: ticks of the rows of 5.5; one fill with two unequal buffers, the larger first; fill, 20,000 triangles and copy sent at once, with the order of the signals. The app's SD log is silent while these measure.
- `mix=F`: at frame F send a draw of 200,000 triangles (about 29 ms, so it crosses a frame's end) without waiting, then write a file; a word tells which of the two are still running.
- `bp=2` starts a thread on core 1: it asks for a limit first, only when a new word `limit=30` is there.

**Order**
1. Main loop: keep the released lazpy.10 as `runs/p54/cores/lazpy10.dylib`; one test app state of it, with its recipe, in `runs/p54/states/`.
2. L commits the keys. K builds step 1 (0059, 0060) on the dev core `runs/p54/devcore-k`: batch K-S. Then step 2 (0061): K-C. **After each step the core is complete and could be released as it is.** L works beside it against its stand-in worker.
3. K builds step 3 (0062, 0063): batch K-D, then the rule of section 8.
4. Freeze; `NOTICES.md`; **one release build** of lazpy.11 for Mac, Windows and Linux. L joins, with or without its `draw` commit: batch L.
5. One opus as-built review, fixes, the full suite once per system, the release steps as for 1.16.0.

Core builds and emulator runs only under `tools/maclock.sh`, one lane at a time, at most two copies; never into the main checkout's `build-core/`.

## 8. Stop rule for drawing times
Step 3 gets **one dev core build and one fix round** (a second build of the same two patches). It stays only if then, at **268 and at 804 MHz**, against the **console's** numbers: clear, triangle and call rows are within 15 %, signals come in order, the queued row is within 15 % of its sum, and D3 to D5 are green. If not, 0062, 0063, the option
`draw` and its tests leave this phase. The guide then says: "drawing takes about 0.08 ms per command here, whatever is drawn; a console took 0.5 to 9.9 ms per frame; a setting was tried and did not match", with the layer row. The rest ships unchanged.

## 9. The guide
`docs/USING.md` section 10d: the table "refused with `strict`" with its inferences marked; the error tables of 5.3 and 5.5 as they are; new text for `:1382-1383` (400 ns) and `:1386-1388` (limits only logged, core 1, QTM on Old); what is still not refused. In `docs/AGENTS.md` five lines at most. Only numbers are copied from
`runs/p53/measured/`, never the header line of a file there.

## 10. Test plan
**Shortest way there:** the test app measures at boot, so a row is one boot of about a second; only C3, D4, D5 and L5 load a state. Results are read with `emu.memory`. **Red:** each row fails once on lazpy.10, or on the dev core with the named fault (`LAZPY_FAULT`, test builds only).

| # | Behaviour | Input | Pass | Red on |
|---|---|---|---|---|
| **K-S** | **`test_p54_strict.py`, 4 boots; needs no other step** | | | |
| S1 | limits refuse with the console's codes; closing and ending give back; failed creations cost nothing; core 1 refused, then allowed; 0 refused; services; clock | `.3dsx`, `limits=1 core1=1 svcinfo=1`, strict, New | 31, 32, 8, 8 and threads up to 32 in all, the same at the second count; codes of section 1; `qtm:u`, `ac:u` yes, `laz:none` no; 268 and 0 | lazpy.10; fault: one `Release` left out |
| S2 | the Old model's answers | the same, Old | as S1, but `qtm:u` no and 0xD0406401; clock call 0xF8C007F4 | lazpy.10 |
| S3 | an installed program starts at 0, not 25; the fast clock is told | the test app packed as a title (as `test_p53_core2_events.py` does), `core1=1 svcinfo=1`, strict, speedup | 0; after asking 804 and 1 | lazpy.10 |
| S4 | without `strict` all answers are today's | S1's input, no setting | every word equal to lazpy.10's but the two of the leak that 5.1 always fixes: threads in use 3 (was 43), semaphores 0 (was 40) | fault: `strict` on by default |
| **K-C** | **`test_p54_sd.py`, 4 boots** | | | |
| C1 | SD times; a 0-byte write returns; a refused write costs nothing; `stat` pays once | `sdtime=1`, `times="sd"` | each row within 5 % of the model in 5.3; the app gets to its end | lazpy.10; fault: wait of 0 |
| C2 | two runs are equal | C1 again | all words equal | fault: host time added |
| C3 | a state saved inside an SD wait goes on right | `sdtime=1`, save while the word says "writing"; load in a **new process** | the same words as C1 | fault: wake-up dropped at load |
| **K-D** | **`test_p54_draw.py`, 5 boots** | | | |
| D1 | drawing times at 268 MHz | `gputime=1`, `times="draw"` | within 15 % of the **console's** New 268 numbers, written into the test; unequal fill = its larger half | lazpy.10 |
| D2 | the same at 804 MHz | `gputime=1 fast=1`, speedup | the same against New 804 | lazpy.10; the 268 column |
| D3 | commands sent at once run one after another (in D1's and D2's boots) | the queued part of `gputime` | signals in order; total within 15 % of the sum | fault: each timed from now |
| D4 | a state saved while a draw **and** an SD wait run, loaded in a new process | `mix=30`, `times="sd,draw"`, save when the word says both | same words and picture 60 frames later as the run without a save | fault: pending signals not read after a load |
| D5 | a heavy frame loop runs on, two runs equal | `draw=3d cube=1 uploads=2`, 600 frames, twice | frame count and picture equal | fault: host time added to a cost |
| **K-N** | **once on the frozen core** | | | |
| N1 | nothing changes for others | `draw=3d cube=1`, 3,600 frames, no setting | pictures and ticks equal lazpy.10's | fault: `times` on by default |
| **L** | **`test_p54_lib.py`, stand-in worker; then live** | | | |
| L1 | the settings reach the core from `Emulator`, `run`, a profile and `live start`; wrong words are refused | one table of calls | the option lines the worker got | today's library |
| L2 | an older core gives a clear error | the stand-in says lazpy.10 | the text "needs core lazpy.11 or later", for each new key | the fallback "lazpy.4" |
| L3 | a recipe names the settings when on; an old recipe keeps text and key | one with, one without | text and key | key left out |
| L4 | `live start --strict --times sd --speedup` and its replay | `limits=1 sdtime=1`, 2 boots | S1's counts, C1's times; the replay's words are equal | lazpy.10 |
| L5 | a lazpy.10 state loads on lazpy.11, plain and with all settings | `test_state_cores_live.py`, the state of order 1 | plain: same frame count and picture as on lazpy.10; with settings: 60 frames run | fault: one more saved field |

**By hand, main loop:** the measuring app of phase 53 with the settings on, New and Old, compared by `tools/measure_compare.py`. `strict` rows are "same"; SD rows within 5 % of the model; drawing rows within 15 % of the console, without the layers; no other row moves by more than 2 %. For drawing this runs **before** the
release build: it is the same program the consoles ran, so it decides section 8 together with D1 to D3.
**Systems:** Mac everything once on lazpy.11; Windows and Linux S1, S2, C1, D1, D2 and N1. Words of C1, D1 and D2 must be **equal** on all three.

**Size.** Too narrow? Left on purpose: real games with `strict` (none may be in the tests; the core 1 title list is only read), a waiting request for a hidden name (the path of any unknown name), and the failed thread storage, which needs all memory used up; the review reads it. Overkill? The five limits share a boot because they
share one line of code; Old has its own because three answers differ. S4 and N1 both prove "nothing changes": S4 the answers, N1 a long run's timing. C3 and D4 both load inside a wait, but C3 must stand alone if drawing is dropped. Too edge-heavy? The 0-byte write and the failed creations are rare, but one
hangs a program and the other turns an old leak into a refusal; the rest is what every program meets.

## 11. Exit gate
1. K-S, K-C, K-N and L green on lazpy.11, each row seen red once; K-D green, or drawing dropped by section 8 and the guide says so.
2. The comparison by hand for both models; the guide holds the measured errors, no larger claim.
3. The full suite once per system; `NOTICES.md` lists the new patches; `release-legal-audit` before the push.

## 12. What a real console must still confirm (same test app, New and Old; not part of the gate)
| # | Question | How | What it decides |
|---|---|---|---|
| 1 | Are `nfc:u` (0004013000004002) and, on New, `mvd:STD` (0004013020004102) registered when the app's list of modules to start names them? | the app packed with and without; `svcinfo` | hiding `nfc:u` later |
| 2 | Is an ended thread still counted while its handle is open? | `limits=1` plus one line | 5 threads in use there, 4 here |
| 3 | Core 1: 81 when the maximum is 80; 0 when it is 0; 0 after 30 without a thread there; all of it as a `.3dsx` | `core1=1` | the exact rules; 0xD8E05BF4 is expected for 81 |
| 4 | The code for `qtm:u` on Old without waiting | `svcinfo=1` | whether 0xD0406401 is right |
| 5 | The 17th shared memory block, the 3rd address arbiter | two lines more in `limits` | adding them to `strict` |
| 6 | Open, write and close one by one; four bytes changed in an old file; two cards | `sdtime=1` | splitting the 95 ms |
| 7 | A fill and an unrelated copy sent at once: sum or longest? A DMA copy and a texture copy: how long? | `gputime=1` | 5.4 for unrelated work; two costs that are 0 now |

## 13. Risks and stop rules
| Risk | Answer |
|---|---|
| A later signal makes a program hang or shows a race | only with `draw`; D3 to D5; the console may show the same race; the guide says: try without `draw` |
| 512 delayed signals wait | the core then signals at once, as today [C], out of order; libctru sends three |
| `strict` refuses what a console allows | three named inferences (decision 2); one word turns it off; a correction comes in the next 1.x |
| Counts drift in a long run | S1 counts again after 300 rounds; the as-built review reads every `Reserve` and `Release` |

**Stop and ask the main loop when:** a patch needs a new saved field or a host function; N1 or S4 is not equal after one fix; a patch needs a file outside its list. K-S red after one fix stops the phase: `strict` is the part that must ship.

## 14. Cost
Agent runs: opus 4 in all (Rev 1, review, this revision, as-built), one at a time; sonnet 2, side by side. An opus re-check only if the as-built review finds a blocker. Core builds: one dev core, updated for each step, at most one extra for section 8; one release build per system.

## 15. Answers to the review
Every finding was checked in the source or the measured rows. Taken as written: S1, S2 (cost 0, named), S4 to S12, N1 to N10 (S8 and S10 as the main loop decided). Not taken, or changed:

| Finding | Answer |
|---|---|
| B1, the rule | taken, but the call time comes off **once per chain**, not per command. Per command a clear would come out at about 0.63 ms against 0.738 (-15 %) |
| B1, "seems to work one after another" [I] | stronger: the clear row shows it at both clocks (5.4). For unrelated commands it stays open (12.7) |
| B2, the numbers | two columns taken; values fitted again in ticks, with a fixed part per command list, which halves the error of small draws. "About 15 %" is replaced by the error per row |
| B2, rounding down to the slowest or fastest console | rejected: it would add up to 10 % error to rows that now fit, to save a claim nobody needs; "lower bound" is gone instead |
| S3, count vertices sent one by one too | rejected for now: no measured row; named as free |
| S7, the count over a jump | taken: dropped from S3; the 300 rounds in S1 replace it |
