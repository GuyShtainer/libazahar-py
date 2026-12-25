# Roadmap 3: version 1.9.0, five ideas in three phases

First what needs no new core, with the one measurement that decides the riskiest part. Then one rebuild of the core with everything that needs it. Then
the release.

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-25 | opus planner (laz-2800) | first version, from reading, old logs and two small timings; no core was built and no emulator was run |

`AZ` is `dl/azahar-src/build-src/azahar-unified-source-2126.2/src/`. **[M]** measured, **[R]** read in the code or a record, **[A]** assumed: each [A] that a
step rests on is checked as that step's first act. New names are proposals. Hours are summed from `docs/hours.tsv`; they are not clock time.

## 1. The phases

| Phase | Item | What | Touches | PC | Hours | Basis |
|---|---|---|---|---|---|---|
| 29 | 2900 | Tests on GitHub, slow saves explained, where a save's time goes | tests, docs | no | 1.0-2.5 | phase 18 (0.46, small fixes), phase 19 (2.95, a much wider set of measurements) |
| 30 | 3000 | One new core: call log, lighter states, draw list | core lazpy.7, ABI 13, protocol 10 | yes, builds | 4.0-7.5 | phase 25 (6.15, ten core parts) and 26 (3.01, viewers and live verbs); three parts here, but each is bigger |
| 31 | 3100 | Release 1.9.0 | release files | yes | 2.0-4.0 | phase 27 (2.37, the same route); the high end is a second round of files |

Together 7 to 14 hours.

### What becomes of the five ideas
| # | Idea | Answer |
|---|---|---|
| 1 | Log of system calls | Phase 30, **must**. Azahar already has a recorder for service calls in our core, switched off, so only a small part is new |
| 2 | Lighter states | Phase 30, **only if** phase 29's measurement says a save gets at least 30 % faster. The packed size is not the problem: a small app's state is 209 KB packed and 303 MB unpacked [M] |
| 3 | List of draw calls | Phase 30, same rebuild, **the first part to drop** |
| 4 | Faster file saves on Windows | **No code.** The cause is the slow USB disk of the test PC, not Windows and not our code [M]. Phase 29 corrects the records |
| 5 | The 14 live tests on GitHub | Phase 29, tests only |

### Why the draw list goes into the same rebuild
- It shares files with the call log: the hook header, `core/EXPORTS`, `host/controls.c`, the state-load path.
- Alone it would cost a second round of core gates on two machines and a second release: about 2.4 hours (phase 27) and two more words from Guy.
- It comes last on the branch and has its own patch, so it can be left out without touching the other two.

## 2. Rules for all three phases
1. The 1.x promise holds: no call changes its meaning, every new thing is off by default, standard library only.
2. **States:** a state written by lazpy.5 or lazpy.6 loads on lazpy.7 of the same system. No `serialize` function changes. `AZH_STATE_META_ABI` stays 3.
   A state holds nothing of the call log or the draw list. After a load the host switches them on again, as `host/controls.c:450-479` does for the
   texture list [R].
3. Proof uses our own test apps. A phase that adds a skip adds its row in `tests/data/allowed-skips/` in the same commit.
4. One plan review and one as-built review per phase, by one opus. The review of this file is the plan review of phases 29 and 30.
5. The files under the key paths of the Azahar source are never opened.

## 3. Phase 29: what needs no new core (item 2900)

**Goal.** GitHub's live runs end green or with an honest skip. The records say why saves were slow on the PC. We know what a rewind point spends its time on.

### 3.2 The 14 live tests (idea 5)
**Cause [R]:** GitHub's machines have no devkitARM, so they fetch the released test app. That app has none of the newer test scenes and comes without its
`.elf`. Two files do not notice this in time:

| File | Problem | Change |
|---|---|---|
| `tests/python/test_p26_live.py:58-62` | `_app` accepts any `build/testapp.3dsx`, so the released app passes | for `testapp`, call `need_source_app()` (`tests/python/conftest.py:57`) first |
| `tests/python/test_p22_live.py:39-43` | the check runs per test, but `gdb_emu` (:147) boots once per module, before it | make the check `scope="module"`; pytest runs such an automatic fixture before the others of its scope |
| `tests/python/test_p20_live.py:125` | its skip text "run make testapp-tone" is in no list | one row each in `linuxlive.txt` and `winlive.txt` |

**Refused:** building the test app on GitHub. It needs a devkitARM container and a file passed between jobs; these machines are
optional, and the same tests run on the Mac and on the PC with the real app.

### 3.3 Slow saves on the PC (idea 4, laz-1904)
**Measured on 2026-12-24** (`docs/status/lazpy/1-in-progress/1904-file-states-slow-on-windows.md`):

| What | USB disk | SSD |
|---|---|---|
| the same 28 files, 46 MB, copied five times | 0.61 to 1.44 s | 0.03 to 0.04 s |
| file save of the large app, quiet PC | (4.8 s in the old run) | 0.623 s, against 0.603 s in memory |

So the disk explains it, and our code adds 0.02 s. There is nothing to speed up. The work is texts. In `docs/research/phase-19-measurements.md`, M1's "unexplained
(laz-1904)" becomes the result above. `docs/USING.md`, on states, gets: "A file save copies the SD folder. Put the working folder on an SSD: on a USB disk a 46 MB
folder took up to 1.4 s instead of 0.04 s." Rewind already warns once when a point takes over 2 s (`python/libazahar/_rewind.py:347-350`) [R]. Item 1904 is closed.

**Refused:** skipping SD files that "look unchanged". A wrong guess gives a state with the wrong save data, to win 0.02 s.

### 3.4 Where a rewind point's time goes (decides idea 2)
- A point costs 0.39 to 0.54 s on the Mac and 0.48 s on the PC [M] (`docs/research/phase-19-measurements.md`, the last two sections).
- Writing the state takes 0.3 to 2.4 ms and the SD folder 0.4 to 3.6 ms; all the rest is inside the core [M, `serialize_ms`, `write_ms`, `sd_ms` in old
  `host.log` files of small apps].
- Inside, the core writes 303 MB into a growing string, copies the string, packs it, and copies the result (`AZ core/savestate.cpp:245-280`) [R].
- One copy of 303 MB takes about 0.05 s [M].

| Packing alone (the zstd tool, CPU time, busy Mac) [M] | level 3 (today) | level 1 |
|---|---|---|
| small app | 0.17 s, 209 KB | 0.14 s, 227 KB |
| large scene | 0.35 s, 12.7 MB | 0.23 s, 13.7 MB |

So a lower level alone saves 0.03 s of about 0.45 s for a small app. It cannot reach 30 %; the copies must go too. How the rest of the time divides is
**not known** [A: string growth and copies are 0.1 to 0.2 s].

**The measurement**, no rebuild, on a quiet Mac (`tools/quiet_run.py`):
1. A loop of `save_raw_state` on `testapp-3d` and on the large scene with the released lazpy.6 core, while macOS `sample` watches our own worker process
   for 10 s. First act: see whether the released core still has function names. If not, use a dev core kept from phase 25.
2. Divide the time into: reading out memory, string growth, string copy, packing, the GPU flush (`AZ core/core.cpp:982`), other.
3. `tools/rewind_cost.py` once with `--frames 1800` and once with 3600. The 1800 frames lose 1.9 s; if that is three points, each costs 0.64 s, more than its
   0.39 to 0.54 s, so something after a save may cost time too [A: the GPU caches fill again].

**Rule:** the sum of growth, copies and the level 3 to level 1 difference is the most we can win. If that is **at least 30 % of a save** in both scenes,
0037 is built. If not, it is cut before any code is written, and item 2590 gets the numbers.

**What Guy can expect:** with points 40 % cheaper, the rewind run goes from 697 to roughly 1000 frames a second, not to 2692 (inference). Going
further means fewer points: `every=` already does that.

### 3.5 Small leftovers, same phase
`check_after_wireless` (`tests/p16_e2e_checks.py:376-377`) deletes the old state but not its `.meta` and `.sd`: delete all three. Item 1900's M1, state times on a quiet
Mac, comes out of 3.4's run. `tools/build-core.sh:61`: with macOS's curl, `--retry` can hide a failed download; that fix waits for phase 30, because a change there
voids a core.

### 3.6 Test plan
| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| Without the source-built app every row of `test_p22_live`, `test_p26_live` skips, none errors | on the Mac, an own worktree with the released app as `build/testapp.3dsx` and no `.elf`; the runner's `LAZ_OPTIONAL_INPUTS` | pytest on both and `test_p20_live.py`, then `tools/skips_check.py --list linuxlive` and `--list winlive` | 0 errors, 0 failed, every skip listed |
| With it they still run | the normal checkout | the same two files | as today: 14 passed in `test_p26_live`, no skip that was not there before |
| The tone row's skip is listed | no `testapp-tone.3dsx` | in the first run | listed |
| `check_after_wireless` clears all three files | leftover `.meta` and `.sd` placed by hand | the check alone | gone before the first boot |
| GitHub agrees | `test-linux`, `test-windows-live`, after the push of phase 31 | GitHub | green, or "not run" after one retry |

**Size.** Too narrow? Both causes of the 14 errors are reproduced on the Mac, so GitHub only confirms. Overkill? No full suite here: only test files and texts
change. Too edge-heavy? No, a machine without devkitARM is the common case for a stranger's clone.

**Work and risks.** One sonnet does 3.2, 3.3 and 3.5 (0.3-0.8 h). One sonnet measures 3.4 (0.3-0.8 h). Review, merge and records take 0.4-0.9 h. **Must:** 3.2, 3.3, 3.4.
**May drop:** 3.5. **Risk:** the Mac is not quiet; then the shares of `sample` still hold, the seconds do not, and the result says so.

## 4. Phase 30: one new core (item 3000): lazpy.7, host ABI 13, live protocol 10

| Patch | Part | New exports | Must |
|---|---|---|---|
| 0005, 0026 | version text; hook header, dated "Modified by" lines | `lazpy_frame` | yes |
| 0039 | call log, `lazpy/calls.cpp` | `lazpy_calls_watch`, `lazpy_calls_list`, `lazpy_calls_waiting` | yes; its svc half may drop |
| 0037 | lighter states, `core/savestate.cpp` | none | only if 3.4 says so |
| 0042 | draw list, `lazpy/draws.cpp` | `lazpy_draw_watch`, `lazpy_draw_list`, `lazpy_draw_limit` | may drop, first |

39 exports become 46. `lazpy_frame(number)` tells both lists that a new frame starts; the host calls it before each `retro_run`, as it does today for the
texture list (`host/controls.c:86-93`) [R], and only while a list is on. The curl line of 3.5 is fixed before the first release build.

### 4.1 The call log (idea 1)

**Goal.** Before a hang or a crash: what did the app ask the system for, what did it get back, and what is it still waiting for?

**What a user types:**
```python
with Emulator("game.3dsx", "work", calls=True) as emu:     # or emu.calls.watch() later; calls="services" without svc
    emu.run(600)
    for call in emu.calls.last(20):
        print(call)
    print(emu.calls.waiting())
```
```
frame 598  thread 12  fs:USER   OpenFile             -> 0xC8804478  (not found)
frame 598  thread 12  svc 0x24  WaitSynchronization1  waiting, 2 frames
```
In a live session: `set NAME calls=on`, then `calls NAME [--last N]`. On the command line: `run --calls`.
After a `GuestError`, a fault, `HostTimeout` or `HostCrashed`, the last 50 lines are written to `<workdir>/calls.txt` and the error text names that file.
**What exists [R].** `AZ core/hle/kernel/ipc_debugger/recorder.cpp` records each service request: process, thread, port, function name, command words, and a
status Sent, Handling or Handled. A call that never gets its answer stays unanswered, and that is the hang. The core tests its on/off switch at every service
call already (`svc.cpp:675`, `hle_ipc.cpp:171, 233`, and at the reply).

**What is new:**
- `lazpy/calls.cpp` binds a callback to that recorder and copies each record into a ring of rows with a fixed size.
- One hook in `SVC::CallSVC` (`AZ core/hle/kernel/svc.cpp:2446`) for system calls: number, r0 to r3 before, r0 and r1 after. A call that blocks gets its
  result later, when the thread wakes, so its row says "waiting" until the same thread makes its next call; its result is then shown as "not seen".
  `SendSyncRequest` (0x32) is left out of the svc rows, because the service row says more.
- Host: `azh_calls_*` in a new `host/calls.c`, one row in the table `parts` of `host/controls.c`. Python: new `python/libazahar/_calls.py`.
- **The ring's memory comes from the host**: a mapped file `<workdir>/calls.ring`, like `host.map` (`host/hostmap.c:60`) [R]. So it outlives a dead worker
  process, and Python can read it after `HostCrashed`.

**Size limits.** 4096 rows of 256 bytes, 1 MB; the first 8 words of a request and of its answer, with the true count. Beside the ring a table of the last call
of each of up to 64 threads: a busy sound thread can push a hung thread's last call out of the ring, but not out of this table. `last()` says how many older
rows were lost.

**Off:** service calls cost nothing new, because the test is there today; system calls get one null test. Shown in 4.5.

**State load and rewind.** A load makes a new kernel and with it a new recorder that is switched off (`AZ core/hle/kernel/kernel.cpp:43`) [R]. The part binds again
in the place where the breakpoints are put back (patch 0020, `OnReload`). The ring keeps its rows and gets one row "state loaded, frame N"; the thread table is
emptied, because the threads are others. Frames that `back()` plays again are logged again, after that row.

**Private data.** By default a row shows service, function, result code and sizes for every service. The **words** are shown only for services on a short list
without personal data: `srv:`, `fs:USER` and its files and folders, `gsp::Gpu`, `gsp::Lcd`, `APT:*`, `dsp::DSP`, `hid:*`, `ptm:*`, `ndm:u`, `y2r:u`, `csnd:SND`, `mic:u`,
`err:f`. Everything else shows "words hidden": the friend service returns the user's name and friend key in its words (`AZ core/hle/service/frd/frd.cpp:93, 109`)
[R], and nearby consoles, cards and accounts are alike. Within `fs:USER` the content seed (`fs_user.cpp:1374`) is hidden too. `last(private=True)` shows all;
`calls.txt` and live sessions never do. File names and typed text are not in the words but in buffers and shared memory (`AZ core/hle/applets/swkbd.cpp:116-118`),
which the log does not copy [R]. Because `calls.ring` holds the raw words, a normal close deletes it, and after a crash Python deletes it once `calls.txt` is written. If Python itself is killed the file stays; the guide says so.

**Refused:** the contents of buffers; an on/off per service in the core (Python filters); stopping the app at a call (breakpoints do that); logging before
`watch()`.

**First acts (minutes each):**
1. Files and folders opened through `fs:USER` have no port of their own [A]: see what name their rows get, and use the session's name if it is empty.
2. Switched on in the middle of a call, the recorder logs "No request is associated with the thread" once per waiting thread [R]. Give it a new recorder at each
   switching on, so that nothing old is left.
3. After a system call the current thread is still the caller [A], so its status tells whether it waits.

**Risks.** An app with thousands of system calls a frame fills the ring in a few frames: `calls="services"` is the answer, and the guide says so. The recorder makes
several small allocations a call; its cost when on is measured and written down, without a limit.

### 4.2 Lighter states (idea 2)

**Goal.** A rewind point costs at least 30 % less. Users type nothing new.

**Change**, all in `AZ core/savestate.cpp:245-280` and `:309-315`:
- Write into our own buffer, which starts at the size of the last state, instead of a growing string. This removes the growth and the string copy.
- Load straight from the unpacked buffer, without the copy into a string.
- Pack with level 1 instead of 3. Our own call in `savestate.cpp`; the shared function in `common/zstd_compression.cpp` stays as it is for other users.

**The format does not change.** The packed data is still one zstd frame with its size in the header, which the reader needs (`zstd_compression.cpp`,
`GetDecompressedSize`) [R], and any zstd reader opens any level. So old states load on the new core, and new states on old cores.
**File states get it too**, through the same function. That matters because rewind uses file states (`python/libazahar/_rewind.py`) [R].
**Accepted when** `save_raw_state` is at least 30 % faster in **both** scenes and the packed state at most 1.5 times as large. Otherwise the patch leaves the
branch, and the core is built without it.

**Refused:** leaving out empty memory pages or saving only differences: a new format that lazpy.6 could not read, and rewind points that depend on each
other. Keeping the 303 MB buffer between saves by default: that is memory for every emulator copy. If 3.4 shows that fresh memory is the cost, the buffer is
kept only while rewind is on.

### 4.3 The draw list (idea 3)

**Goal.** Something wrong is on the screen: which draw step put it there?

**What a user types:**
```python
emu.gpu.watch(draws=True)
emu.run(1)
for draw in emu.gpu.draws():                 # number, kind, vertices, target, textures, blend, tests
    print(draw)
draw = emu.gpu.who_drew(300, 110)            # the draw that gave this point of the top screen its colour, or None
```
```
draw 23  strip, 4 vertices  -> colour 0x18000000 240x400 RGBA8  texture 0x1F1A2000 32x16 ETC1  blend off  depth off
copy 31  0x18000000 -> 0x18119400  (top screen)
```
In a live session: `draws NAME [--at X,Y]`.

**What is new:**
- Hooks above all renderers, so one place serves each of them: `PicaCore::DrawArrays` (`AZ video_core/pica/pica_core.cpp:1047`), `DrawImmediate` (:1009), and in
  `video_core/gpu.cpp` the fill (:418) and the copy (:457). A row is read from the GPU registers at that moment. Unlike the register export cut in phase
  25 (0033, "only the last draw"), it describes every draw.
- `DrawImmediate` runs once per **vertex** [R], so vertices that follow each other become one row.
- `lazpy_draw_limit(n)`: in the frames that follow, draws after number `n` are skipped. The app does not notice: the time a draw takes is still counted
  (`pica_core.cpp:1077-1079`) [R]. The limit is off at boot and after every load.
- `who_drew` is Python only: save in memory, then repeat the frame with different limits and halve the range until the draw is found; at the end load the state
  again. About 8 repeats for 200 draws, each with a load of 0.3 to 1.1 s: 3 to 9 s. It looks at the **render target** that the copy row says was copied to the
  screen, not at the screen itself, which may show it one frame later.
- Host: `azh_draw_*`; Python: `_draws.py`, and `Gpu` in `_controls.py:250` gets the calls.

**Size limits.** 2048 rows of 128 bytes per frame and a count of what did not fit. The list holds the last full frame.
**Off:** one null test per draw. **State load and rewind:** the list is emptied; the host switches it on again.
**Refused:** changing draws, shaders or vertices; a picture per draw stored in the core (`limit` plus `emu.gpu.picture` gives it); the stereo right eye in `who_drew`;
use while a film is recorded, during rewind's own replay, or stopped inside a frame (`StateError`).

**First acts:** the same frame, repeated from an in-memory state without a limit, gives the same target picture [A]; without that, `who_drew` is cut and only the
list stays. And: skipping a draw inside an unfinished strip leaves nothing behind for the next frame [A].

**Risks.** A pixel that changes colour and back can name an earlier draw; the guide says "a draw that changed this point". A frame that draws nothing (an app at 30
frames a second) gives an empty list; the text says "run one more frame".

### 4.4 Steps and lanes
At most one opus and three sonnets at once. Each lane is a whole part: core patch, host, Python, its own test script.

| Step | Who | Work | Hours |
|---|---|---|---|
| 0 | opus | review of this plan, one revision; both before phase 29 starts | 0.3-0.5 |
| 1 | sonnet A | base: 0005, 0026 with all hook pointers, all 46 names in `core/EXPORTS`, `lazpy_frame`, ABI 13, empty parts; then 0037 with its timing | 0.6-1.0 |
| 2 | sonnet B | from step 1's base: 0039, `host/calls.c`, `_calls.py`, `hang=N` in the test app | 0.6-1.2 |
| 2 | sonnet C | from the same base: 0042, `host/draws.c`, `_draws.py` | 0.6-1.2 |
| 3 | main | join; `emulator.py`, `errors.py` texts; Mac dev build with fault switches, PC dev build right after it | 0.6-0.9 |
| 4 | sonnet B | live verbs, `run --calls`, protocol 10, guide | 0.3-0.6 |
| 5 | opus | as-built review of core and host together; a fix round | 0.4-0.8 |
| 6 | main | licence lines, legal look at the new patches, Mac release core, gates, full suite once | 0.6-1.3 |

No two lanes write one file: A alone changes 0026, `EXPORTS` and the ABI files, main alone `emulator.py`. The licence look comes **before** the release core (lesson
of 1.8.0: a changed comment in a patch makes a new core).

**Leaving a part out:** remove its patch, its lines in 0026 and `core/EXPORTS`, its host and Python file and its guide paragraph (`core/README.md:58-65`). Order: draw
list, then `who_drew` alone if only that fails, then the svc half of the log, then lighter states. The service log with `waiting()` is not dropped.

### 4.5 Test plan
Each script runs in its lane; the full suite runs once, on the final joined tree with the release core. New rows are in `tests/python/test_p30_live.py`, one boot per
group. "Fault" is the planted fault that must turn the row red.

| # | Behaviour | Input | Tool | Pass | Fault |
|---|---|---|---|---|---|
| C1 | a service call is logged with its answer | `testapp`, `sys=1`: asks for the battery every frame and logs what it got | live test | the row's reply word equals the app's own log line of that frame | reply not copied |
| C2 | a hang names its call | `testapp`, new key `hang=N`: waits at frame N for an event nobody signals | live test | `waiting()` has that thread with svc 0x24 and frame N, 300 frames later | thread table off |
| C3 | a load keeps the log working | C1's boot: raw save, load, 10 frames | live test | mark row, then new rows | no binding after a load |
| C4 | the ring survives a dead worker | C1's boot: the test kills its own worker | live test | `calls.txt` has rows up to the last batch; `calls.ring` is gone | ring in private memory |
| C5 | private words are hidden, lost rows are counted | made-up rows: friend service, `fs:USER` seed, `ptm:u`; a ring that has wrapped | unit test of `_calls.py` | hidden, hidden, shown; the exact count | friend service on the open list |
| S1 | a save is 30 % faster, at most 1.5 times as large | `testapp-3d` and the large scene, lazpy.6 and lazpy.7 in turn, 10 rounds, quiet Mac | `tools/state_times.py`, `rewind_cost.py` once | both limits hold | `--plant slow` |
| S2 | old states load | v1.6.0 fixture (lazpy.5) and v1.8.0 fixture (lazpy.6), Mac and Windows files | `test_release_fixture.py` | loads and runs 300 frames, 0 skipped | one byte of the fixture flipped, 100 before its end |
| S3 | states cross both ways | lazpy.6 and lazpy.7 on one machine | `test_state_cores_live.py`, now with lazpy.6 as the older core | same frame count, same picture digest | the new state written without its unpacked size |
| D1 | each draw has its row | `testapp`, `draw=3d view=1`: 14 textured quads and 2 depth quads in a known order | live test | among the frame's rows these 16, in that order; texture addresses equal `gpu.textures()` | the hook drops every second draw |
| D2 | the right draw is named | the same frame, the middle of the ETC1 quad, and an empty corner | live test | the ETC1 row; the clear or `None` | the limit counts from the wrong end |
| D3 | nothing is left behind | the same boot after D2, 60 frames | live test | same picture digest as a run that never used it | the limit stays on after a load |
| O1 | off costs nothing | `testapp-3d`, lists off, lazpy.6 and lazpy.7 in turn, 3 rounds of 20 s | the speed script of phase 25 | the middle within 3 %; if the machine is loaded, "no result", not a pass | none: a comparison |
| V1 | verbs work, an old session refuses them | one session: `set calls=on`, `do`, `calls`, `draws --at`; a protocol 9 holder | one test each | rows come back; "needs live protocol 10" | the protocol check removed |

On the PC: `test_p30_live.py` and S2 on the dev core. S3's second direction and S1 stay on the Mac, because the packing code is the same on both. The full suite on the
PC runs once, in phase 31, with the shipped file.

**Size.** Too narrow? The service calls that Azahar does not implement, and geometry-shader and vertex-by-vertex draws, have no live row. The first is one status
value that Azahar sets itself; the other two pass the same two hooks, and no test app of ours draws that way, so the guide does not claim them as tested. Overkill? S2 and
S3 look alike but read different files: real old ones, and new ones on an old core. Too edge-heavy? C4 is the only rare case, and it is what "before a crash" means.
Lazpy.5 is not crossed by hand again: its fixture covers the reader.

### 4.6 Risks of the phase
Lighter states may miss 30 %: phase 29 says so before any code, and nothing else depends on them. The draw list may grow: it is last, has its own patch, and is cut
if it is not green when the other two are joined. A compiler problem on one system: the PC dev build runs right after the join, not at the end. The PC may be off:
everything up to step 5 goes on without it; step 6 and phase 31 wait.

## 5. Phase 31: release 1.9.0 (item 3100)
The route of `docs/plans/phase-27.md`, step for step, with its scripts copied from `runs/p27/`. That release needs a short file of its own with the changed numbers
(its section 5 lists every place), not a new plan.

1. Version 1.9.0, texts, test apps. Source audit by `release-legal-audit`: new are the three patches, the private-data list and the wording. The log is a debugging tool for
   the user's own app, and the text says only that.
2. **Guy's word: push** the branch `release-1.9.0`, not `main`: with a new ABI, `main` would stop working for everyone until the release exists.
3. Windows core and both host packages from GitHub. The Mac core is carried over if `source-check.sh` passes, else built again.
4. First look at the Windows file on the PC; staging, pins, staging again; fresh installs on both machines, with the PC's one full suite; audit of the files.
5. **Guy's word: publish.** Then the tag, 14 files, `main`, the "published" texts, clean-up through ClearCache.

**Lessons of 1.8.0 built in:** `tools/skips_check.py` reads each machine's own result file before staging. `tests/fetch_fallback.sh` runs by hand after the pins,
because no suite holds it. The missing developer tool on the PC has its row in `w7.txt` since 1.8.0, so the install check can be green. GitHub's test machines get
one retry, then "not run". Fixtures of v1.9.0 are kept for the next version.
**Tests.** Only what belongs to the shipped files: the gates on the core, the full suite once on the PC, the new live file and the old fixtures on the Mac from a fresh
clone, quickstart from GitHub on both. A state of 1.6.0 and one of 1.8.0 load on both systems. **Size:** nothing of phase 30 is run again on an unchanged file; the
"carried when" table of `phase-27.md` section 2 decides that.
**Risks.** A fix in `core/` after the push means new cores and all of steps 3 to 5 again: that is the high end of the hours. **Must:** all of it. **Refused:** a release
without the audit, or with a red install check.

## 6. Old versions against new ones
| Pair | What must happen | Proof |
|---|---|---|
| state of lazpy.5 or lazpy.6 on lazpy.7, same system | loads | S2 |
| state of lazpy.7 on lazpy.6 | loads; not promised in the guide | S3 |
| state of the other system | refused, as today | the same test file |
| core lazpy.6 with the new host | old calls work; new ones: `NeedsLazpyCore`, "needs core lazpy.7" | one row in `test_p30_live.py` |
| ABI 12 host with new Python | `HostError` "host abi 12, Python abi 13" | `test_abi.py` |
| a 1.9.0 client on a 1.8.0 session | old verbs work, new ones name protocol 10 | V1 |

## 7. What only Guy can decide
1. **May the draw list wait if it holds up the rest?** Recommended: yes. It is in 1.9.0 when it is green with the others; if not, 1.9.0 goes out without it.
2. **Hide private values in the call log by default?** Recommended: yes. Names, friend codes and the like show as "words hidden"; a user can switch them on for himself.
3. **If lighter states gain less than 30 %, leave them out?** Recommended: yes. Then rewind stays as it is and `every=` is the way to make it cheaper.

The push and the publishing of 1.9.0 each need his own word, later.

## 8. Not in this plan
The raw GPU registers (0033) and code writes that act by themselves (0036): the draw rows and the breakpoint trick replace them. No new promise for Linux:
`test-linux` builds the new core when GitHub runs it. Nothing here runs on a real 3DS.
