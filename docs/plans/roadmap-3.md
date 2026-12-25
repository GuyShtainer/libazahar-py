# Roadmap 3: version 1.9.0, five ideas in three phases

First what needs no new core, with one measurement that shapes the lighter states. Then one rebuild of the core with everything that needs it. Then the release.

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-25 | opus planner (laz-2800) | first version, from reading, old logs and two small timings |
| 1 | 2026-12-25 | opus planner (laz-2800) | answers all 23 findings of `docs/reviews/roadmap-3-review.md` (table in section 9) and builds in Guy's three choices (section 7) |

`AZ` is `dl/azahar-src/build-src/azahar-unified-source-2126.2/src/` (in the worktree `core-180` for lazpy.6). **[M]** measured, **[R]** read, **[A]** assumed: a
lane checks each [A] of its part first. Hours are summed from `docs/hours.tsv`; they are not clock time.

## 1. The phases

| Phase | Item | What | Touches | PC | Hours | Basis |
|---|---|---|---|---|---|---|
| 29 | 2900 | Tests on GitHub, slow saves explained, where a save's time goes | tests, tools, docs | one short job | 1.0-2.3 | phase 18 (0.46), phase 19 (2.95, a much wider set of measurements) |
| 30 | 3000 | One new core: call log, lighter states, draw list | core lazpy.7, ABI 13, protocol 10 | yes, builds | 3.5-6.4 | phase 25 (6.15, ten core parts), phase 26 (3.01); three parts here |
| 31 | 3100 | Release 1.9.0 | release files | yes | 2.0-4.0 | phase 27 (2.37, the same route); the high end is a second round of files |

Together 6.5 to 13 hours; the lower half is more likely.

| # | Idea | Answer |
|---|---|---|
| 1 | Log of system calls | Phase 30, **must**. Azahar has a recorder for service calls in our core, switched off; a small part is new |
| 2 | Lighter states | Phase 30, built even for a small gain. If a save is not faster at all, the patch leaves the branch |
| 3 | List of draw calls | Phase 30, same rebuild (it shares the hook header and `host/controls.c`, and alone it would cost a second release). **The first part to drop** |
| 4 | Faster file saves on Windows | **No code**: the delay is gone on an SSD [M]. Phase 29 corrects the texts |
| 5 | The 14 live tests on GitHub | Phase 29, tests only |

## 2. Rules for all three phases
1. The 1.x promise holds: no call changes its meaning, every new thing is off by default, standard library only.
2. **States:** a state of lazpy.5 or lazpy.6 loads on lazpy.7 of the same system. No `serialize` function changes. `AZH_STATE_META_ABI` stays 3. A state holds nothing of the
   call log or the draw list. After a load or a reset the **host** switches them on again (`host/controls.c`, `azh__controls_reapply`); the core only drops its old binding.
3. Proof uses our own test apps. A phase that adds a skip adds its row in `tests/data/allowed-skips/` in the same commit.
4. The review of this file is the plan review of phases 29 and 30. Phase 30 gets one as-built review by one opus.
5. At most one opus and three sonnets at once. No two lanes write one file at the same time; a file outside a lane's list is not touched, but named in its report.
6. The files under the key paths of the Azahar source are never opened.

## 3. Phase 29: what needs no new core (item 2900)

**Goal.** GitHub's live runs end green or with an honest skip. The texts say why saves were slow on the PC. We know what a rewind point spends its time on.

### 3.1 Lanes
| Lane | Work | Files it writes | Hours |
|---|---|---|---|
| T (sonnet) | 3.2, 3.3, 3.5 | `tests/python/test_p26_live.py`, `test_p22_live.py`, `test_p20_live.py`, `tests/p16_e2e_checks.py`, `docs/USING.md` | 0.3-0.8 |
| M (sonnet) | 3.4: the measurement, the compare tool, the Windows fixture | `runs/p29/` (not in git), `tools/state_compare.py`, `tests/python/test_state_compare.py`, `docs/research/phase-19-measurements.md` | 0.4-0.9 |
| main | merge, records, storage rows for `runs/p29`, decisions (a) to (d) into item 3000 | records | 0.3-0.6 |

T and M run side by side. T uses the Mac lock for its two short test runs, M for its measurements (`sh tools/maclock.sh wait <lane>`, then `release`).

### 3.2 The 14 live tests (idea 5)
**Cause [R]:** GitHub's machines have no devkitARM, so they fetch the released test app, without the newer scenes and without `.elf`. The 14 are 12 rows of
`test_p26_live.py` and two of `test_p22_live.py`. Changes:

| File | Change |
|---|---|
| `tests/python/test_p26_live.py:58-62` | `_app`: for `testapp`, call `need_source_app()` (`tests/python/conftest.py:57`) before the file check |
| `tests/python/test_p22_live.py:39-43` | the automatic fixture `_source_app` gets `scope="module"`, so it skips before `gdb_emu` (:147) boots |
| `tests/python/test_p20_live.py:125` | the skip text becomes "the source-built test app: run make testapp-tone (needs devkitARM)"; the lists' wildcard row then matches, no new row |

Not done: building the test app on GitHub. The same tests run on the Mac and the PC with the real app.

### 3.3 Slow saves on the PC (idea 4, laz-1904)
**Measured 2026-12-24** (`docs/status/lazpy/1-in-progress/1904-file-states-slow-on-windows.md`): 28 files, 46 MB, copied five times: 0.61 to 1.44 s on the USB disk, 0.03 to 0.04 s on
the SSD. A file save of the large app: 4.8 s on the USB disk, 0.623 s on the SSD, 0.603 s in memory. So our code adds 0.02 s. Texts:
1. Lane T, `docs/USING.md`, on states: "A file save copies the SD folder. Put the working folder on an SSD: a file save of a large app took 4.8 s on a USB disk and 0.6 s on an SSD."
2. Lane M, `docs/research/phase-19-measurements.md`, M1: "unexplained (laz-1904)" becomes "slow on the USB disk (the disk itself, many small files or the virus scan: not
   separated); gone on the SSD". Main closes item 1904.

### 3.4 Where a rewind point's time goes (shapes idea 2)
**Known [M]:** a point costs 0.39 to 0.54 s, nearly all inside the core; its state is 303 MB unpacked. **Known [R]** (`AZ core/savestate.cpp:245-280`, `common/zstd_compression.cpp`):
the core writes into a growing string, copies the string, fills a packing buffer of about 304 MB with zeros, packs, and copies the result. Not known: how the time divides.

**Steps of lane M, in this order:**
1. `mkdir -p runs/p29`. Copy the unstripped build of the released lazpy.6: `cp -c .claude/worktrees/core-180/build-core/build/bin/Release/azahar_libretro.dylib
   runs/p29/azahar_lazpy_syms.dylib`. It is the same build as the shipped file, before `strip` (same `dwarfdump --uuid`), so shares **and** seconds come from this one core. The
   name must hold "lazpy": the tools judge by it. Check: `nm runs/p29/azahar_lazpy_syms.dylib | grep -c SaveStateBuffer` is not 0.
2. Write `runs/p29/shares.py`: open a scene with `open_scene` of `tools/scenes.py`, call `save_raw_state` in a loop for 20 s, meanwhile run `sample <emu.pid> 10 -file
   runs/p29/sample-<scene>.txt`, and take `ps -o utime=,stime= -p <emu.pid>` before and after the loop. First act: on `testapp-3d`, `SaveStateBuffer` stands in the output.
   Run it for `testapp-3d` and the large scene, `runs/p19/scene/scene.json`.
3. Divide the samples under `SaveStateBuffer`, by the functions named there, into: reading memory out, string growth, string copy, clearing the packing buffer, packing, copying the result, other;
   beside it the GPU flush (`AZ core/core.cpp:982`). Two parts the compiler merged are reported as one, with a note. Write shares and the system-time share to `runs/p29/shares.json`.
4. Baseline, the open row M1 of item 1900: `python3 -I tools/quiet_run.py --log runs/p29/quiet.tsv --max-wait 1800 -- python3 -I tools/state_times.py --scene testapp-3d --scene
   runs/p19/scene/scene.json --rounds 10 --core runs/p29/azahar_lazpy_syms.dylib --out runs/p29/times`.
5. `python3 -I tools/rewind_cost.py testapp-3d --workdir runs/p29/w --frames 1800 --core runs/p29/azahar_lazpy_syms.dylib --json runs/p29/rewind-1800.json`, then the same with 3600.
   The two give the cost per point without the start; more than step 4's save time means that something **after** a save costs time too.
6. Shares, seconds, the word quiet or loaded, and the four decisions go into `docs/research/phase-19-measurements.md` as one new section.

**What holds on a busy Mac:** the shares, the sizes, the system-time share, and a comparison of two cores in turn whose difference is above the spread. **What does not:** seconds
and frames per second. They are marked "loaded" and taken again when the Mac is quiet, at the latest before the release text; phase 30 does not wait for them.

| Decision | Rule |
|---|---|
| (a) which costs 0037 removes | string growth, string copy and the clearing: each with at least 5 % of a save in one scene. Smaller ones stay as they are |
| (b) packing level 1 or 3 | 0037 builds both behind a switch; row S1 of 4.5 decides. Numbers so far [M]: 0.03 s and 0.12 s saved for 8 to 9 % more size |
| (c) keep the buffer between saves while rewind is on | yes if system time (fresh memory) is at least 15 % of the loop's CPU time; else free it after each save |
| (d) what the release text says | seconds before and after from a quiet run; without one, "rewind points are cheaper" and no number |

**The compare tool**, `tools/state_compare.py --old F [F ...] --new F [F ...]`, over `state_times.json` files, standard library only. Per scene and side it joins the rounds of
all files. *Spread* = the larger of the two sides' gaps between the third and the eighth of ten sorted rounds. It prints one line per scene and quantity and PASS (exit 0) only if in **both** scenes:
the median raw save is faster by more than the spread; file save, both loads and the 60 frames after each are not slower by more than the spread; the packed size is at most 1.15
times the old one. No gain gives "EQUAL" and exit 1; fewer than ten rounds a side is an error.

**The Windows fixture of 1.8.0** (needed by row S2). On the PC, in an own folder and under the lock `D:/lazpy/p8/pc.lock`: clone the tag v1.8.0, `sh tools/fetch.sh --lazpy-core --host
--testapp`, `python -I tools/mkfixture.py v1.8.0 --app <the fetched testapp.3dsx>`. Keep it as `D:/lazpy/p29/fixture-v1.8.0` and copy it to `runs/p29/fixture-win-v1.8.0`. Pass:
`fixture.json` has `win32` and core sha256 `6df1bca3...`. PC off: the same job is the first act of the PC build in phase 30, step 3. The one of 1.6.0 exists:
`D:/lazpy/p17/pc/fixture-v1.6.0`, copy in `runs/p17/pc/fixture-win/v1.6.0`.

### 3.5 Small leftover
`check_after_wireless` (`tests/p16_e2e_checks.py:376-377`) deletes the old state but not its `.meta` and `.sd`: delete all three.

### 3.6 Test plan
| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| Without the source-built app every row that needs it skips, none errors | an own worktree on the Mac with the released app (`runs/release/v1.0.0/testapp.3dsx`, or `tools/fetch.sh --testapp`) as `build/testapp.3dsx`, no `.elf`, no tone app; `LAZ_OPTIONAL_INPUTS` as in `test-linux.yml:143` | pytest on `test_p22_live`, `test_p26_live`, `test_p20_live`, then `tools/skips_check.py` with `linuxlive` and with `winlive` | 0 errors, 0 failed, every skip listed (before the change: 14 errors) |
| With it they still run | the normal checkout | the first two files | no skip that was not there before |
| `check_after_wireless` clears all three files | leftover `.meta` and `.sd` placed by hand | the clearing step alone | all gone |
| The compare tool tells faster, equal and slower apart | JSON files the test writes: new 20 % faster; the same file twice; the first pair swapped; size 1.2 times | `test_state_compare.py`, no emulator | exit 0, 1, 1, 1 |

**Size.** Not too narrow: the cause of the 14 errors is reproduced on the Mac, GitHub only confirms it after phase 31's push. No overkill: no full suite, since only test files, a tool and texts
change. Not edge-heavy: a machine without devkitARM is what a stranger has. **Must:** all but 3.5.

## 4. Phase 30: one new core (item 3000): lazpy.7, host ABI 13, live protocol 10

| Patch | Part | New exports | Must |
|---|---|---|---|
| 0005, 0026 | version text; hook pointers in the hook header, dated "Modified by" lines | `lazpy_frame` | yes |
| 0039 | call log: `lazpy/calls.cpp`, hook calls in `svc.cpp`, `recorder.cpp`, `core.cpp` | `lazpy_calls_watch`, `lazpy_calls_waiting` | yes; its svc rows may drop |
| 0037 | lighter states, `core/savestate.cpp` | none | yes, unless S1 shows no gain |
| 0042 | draw list: `lazpy/draws.cpp`, hook calls in `pica_core.cpp`, `gpu.cpp` | `lazpy_draw_watch`, `lazpy_draw_list` | may drop, first |

39 exports become 44. `lazpy_frame(number)` tells both lists that a new frame starts. The host calls it before `retro_run`, only while a list is on, and not while a frame is
still open (`azh__dbg_midframe()`), as `run_with_tex` does (`host/controls.c:86-93`).

### 4.1 The call log (idea 1)
**Goal.** Before a hang or a crash: what did the app ask the system for, what did it get back, and what is it still waiting for?

```python
with Emulator("game.3dsx", "work", calls=True) as emu:     # or emu.calls.watch() later; calls="services" leaves out system calls
    emu.run(600)
    for call in emu.calls.last(20):
        print(call)
    print(emu.calls.waiting())
```
```
frame 598  thread 12  fs:USER   OpenFile             -> 0xC8804478  (not found)
frame 598  thread 12  svc 0x24  WaitSynchronization1  waiting, 2 frames
```
Live session: `set NAME calls=on`, then `calls NAME [--last N]`. Command line: `run --calls`. After a `GuestError`, a fault, `HostTimeout` or `HostCrashed` the last 50 lines
and `waiting()` are written to `<workdir>/calls.txt`; the error text names that file and never quotes it.

**The file.** The host makes `<workdir>/calls.ring`, a mapped file like `host.map` (`host/hostmap.c`), and gives its memory to `lazpy_calls_watch(memory, bytes, mode)`, mode 0 off,
1 services, 2 all. Python reads the file only, so it also works when the worker is dead. It holds a head (frame now, rows written), 4096 rows of 256 bytes and a table of 64 threads.
- A row: sequence number, kind (service, svc, mark), frame, process, thread, status, svc number, result, the first 8 words of request and answer with their true counts, port, function, path (its end, if too long).
- **Whole rows only.** One call changes its row up to three times. The writer makes the sequence number odd before a change and even after it, with release order. Python reads it before and after;
  odd or changed means skip the row and count it. `last()` says how many rows were lost to wrapping and how many were skipped.
- **The thread table** keeps each thread's last call, which a busy thread cannot push out. A new thread takes a free row, then the row of an ended thread; what still does not fit is counted
  and `waiting()` says so. The host calls `lazpy_calls_waiting()` at the end of each batch and after each load or reset: it writes every thread's present status into the table.
  Waiting means one of WaitArb, WaitSleep, WaitIPC, WaitSynchAny, WaitSynchAll, WaitHleEvent (`AZ core/hle/kernel/thread.h:50-61`); an ended thread never waits.

**Service rows.** `lazpy/calls.cpp` binds a callback to Azahar's recorder (`AZ core/hle/kernel/ipc_debugger/recorder.cpp`), which gives process, thread, port, function, words and status. The recorder finds a
name only through the port, so files and folders have none: in `SetRequestInfo`, when the port is empty, take the name from the session's own handler
(`parent->server->hle_handler` as `Service::ServiceFrameworkBase`, `GetFunctionName`), and put the session's name, which is the file's path, into the row.

**System-call rows.** One hook around the call in `SVC::CallSVC` (`svc.cpp`, about :2446): number and r0 to r3 before, r0 and r1 after. A call that blocks says "waiting"; its result is
"not seen" once the thread makes its next call. **`SendSyncRequest` (0x32) makes no row when it succeeds**, but in modes 1 and 2 the hook looks at its result. On an error
it closes the thread's open service row with that result (the other side had closed the session); if there is none it writes an svc row (a bad handle returns before the recorder sees it, `svc.cpp:675`).

**Start, load, reset.** `lazpy_calls_watch` always unbinds first, gives the kernel a **fresh** recorder (`RestoreIPCRecorder` with a new one), empties the thread table, and fills it
from the kernel's thread list: a thread already waiting gets "waiting since before the log, call not known". So nothing is bound twice.
- `retro_reset` and a state load both reach `OnReload`: the core drops its binding, the host's `azh__controls_reapply` calls watch again and writes a mark row "reset" or "state loaded, frame N". The ring keeps its rows.
- An app that restarts itself or starts another goes through `System::Reset()` (`AZ core/core.cpp:823`), which the host does not see and which keeps the old recorder. A hook at the end of that function
  does the same steps inside the core, mark "app restarted".

**Everything is shown.** No list of services, no hiding option. First line of `calls.txt`: "Unhidden log: it can hold a user name, friend key, console number and file paths. Read it before you post it."
The guide says beside `calls=True`:
- the log shows what the app and the system exchange: the profile's user name and friend key, the console's number, content seeds, step counts, title numbers, file paths. They are real only if your emulator holds real
  console data. Text typed on the keyboard and the contents of files are not copied;
- it is in `calls.ring` and `calls.txt` in the work folder (one pair per job folder of a pool), in a live session's folder and its `_ended/` copy, and in what `calls NAME` prints. Look before you
  post; keep the work folder out of git;
- `calls=True` with an app that makes thousands of system calls a frame fills the ring in a few frames: use `calls="services"`.

**Clean-up.** `calls.ring` and `calls.txt` are deleted at the next boot, beside the map (`python/libazahar/_client.py:147`). A live session that ends deletes the ring (`_live_holder.py:1767`, `targets`);
`end.json` gets no tail of the log.
**Not done:** contents of buffers, stopping the app at a call, calls from before `watch()`.
**First act:** after a system call the current thread is still the caller, so its status tells whether it waits [R, seen by the review]; print one row to confirm.

### 4.2 Lighter states (idea 2)
**Goal.** A rewind point costs less. Users type nothing new. In `AZ core/savestate.cpp:245-280` and `:282-325`, as far as decision (a) says:
1. Write into our own buffer that starts at the size of the last state, instead of a growing string. Load straight from the unpacked buffer, without the copy into a string.
2. Our own packing call, in `savestate.cpp`: `ZSTD_compress` in one piece into memory that is **not cleared first**, directly behind the header. Never stream without the size: old cores read it from the frame's head.
   The shared function in `common/zstd_compression.cpp` stays as it is.
3. On a zstd error or a failed allocation free the buffers and throw. `retro_serialize_size` catches that already and the host reports a failed save; today a zstd error would give a "state" that is only a header.
4. The level: 1, and in a dev build 3 while `LAZPY_FAULT` holds `pack_level3`. A second switch, `pack_fail_once`, makes the packer fail one time. First act: `LAZPY_FAULTS` also reaches the `core` library [A].
5. The buffer is freed after each save, or kept while rewind is on: decision (c).

Any zstd reader opens any level, so old states load on the new core and new ones on old cores. File states, which rewind uses, go through the same function.
**Accepted when** `tools/state_compare.py` says PASS for lazpy.6 against lazpy.7. EQUAL or slower: the patch leaves the branch. **The level is judged apart:** level 1 stays only
if it alone saves at least 0.05 s of the median raw save in the large scene; else 3.
**Not done:** leaving out empty pages or saving differences: lazpy.6 could not read that.

### 4.3 The draw list (idea 3)
**Goal.** Something wrong is on the screen: what did the frame draw, where to, and with which textures?
```python
emu.gpu.watch(draws=True)
emu.run(1)
for draw in emu.gpu.draws():                 # number, kind, vertices, target, textures, blend, tests
    print(draw)
```
```
draw 23  strip, 4 vertices  -> colour 0x18000000 240x400 RGBA8  texture 0x1F1A2000 32x16 ETC1  blend off  depth off
copy 31  0x18000000 -> 0x18119400  (top screen)
```
In a live session: `draws NAME`.
- Hooks above all renderers: the top of `PicaCore::DrawArrays` (`AZ video_core/pica/pica_core.cpp:1047`, it contains the fast path), `DrawImmediate` (:1009), and in `video_core/gpu.cpp` the fill (:418) and the copy
  (:457). A row is read from the GPU registers at that moment. `DrawImmediate` runs once per **vertex**: vertices that follow each other become one row.
- 2048 rows of 128 bytes a frame, and a count of what did not fit. `draws()` gives the last full frame. After a load or reset the list is empty and the host switches it on again.
- Host: `azh_draw_watch`, `azh_draw_list`. Python: new `_draws.py`; `Gpu` in `_controls.py` gets `watch(on=True, draws=False)` and `draws()`.
- A frame that draws nothing (an app at 30 frames a second) gives an empty list; the text says "run one more frame". Inside an open frame, `draws()` raises `StateError`.

### 4.4 Steps and lanes
| Step | Who | Work | Files it writes | Hours |
|---|---|---|---|---|
| 1 | sonnet A | **Base first**, as one commit for B and C: version lazpy.7, ABI 13, 44 names with bodies that do nothing, row layouts, operations of the worker, hook pointers. **Then** the kept core lazpy.6 as test input, the curl line, then 0037 with S1 to S4 | list A | 0.7-1.1 |
| 2 | sonnet B | from the base: 4.1 without the live verbs, `busy=`, `hang=`, `badcall=` in the test app, rows C1 to C5; O1's options | list B | 0.6-1.1 |
| 2 | sonnet C | from the base: 4.3 without the live verb, row D1 | list C | 0.4-0.8 |
| 3 | main | join; `calls=` and `calls.txt` in `emulator.py`, texts in `errors.py`; Mac dev build with fault switches; right after it the PC dev build | `python/libazahar/emulator.py`, `errors.py` | 0.5-0.8 |
| 4 | sonnet B | live verbs, `run --calls`, protocol 10, the guide for all three parts, V1 | `_live_proto.py`, `_live_holder.py`, the live client and command-line files, `docs/USING.md`, `tests/python/test_p30_verbs_live.py` | 0.3-0.5 |
| 5 | opus | as-built review of core, host and Python together; one fix round | its review file | 0.4-0.8 |
| 6 | main | O1; licence lines and legal look at the patches **before** the release core (a changed comment makes a new core); Mac release core, gates, full suite once | records | 0.6-1.3 |

- **List A:** `core/patches/` 0005, 0026, 0037 and the empty 0039 and 0042, `core/EXPORTS`, `core/PIN`, `core/PIN-nokeys`, `core/README.md` (also its line on unused numbers), `host/azhost.h`, `pins.h`, `controls.c`,
  `libazhost.exports`, empty `calls.c` and `draws.c`, `Makefile`; `python/libazahar/_abi.py`, `_host.py`, `_worker.py`, `_rewind.py` (`_CONTROLS`, `_UNSET`), the operation table in `errors.py`; `tests/python/fakeemu.py`, `test_abi.py`,
  `conftest.py`, `test_state_cores_live.py`, `test_clone_check.py`, `test_p30_states_live.py`; `tests/data/allowed-skips/linuxlive.txt`, `winlive.txt`; `tools/clone_check.sh`, `tools/release_check.py` (`RELEASE_REV`), `tools/build-core.sh:61`
  (curl's `--retry` can hide a failed download); `docs/CI.md`, workflows `test-linux.yml`, `macos-live.yml`, `test-windows-live.yml`. After the base commit A leaves 0039, 0042, `calls.c` and `draws.c` to B and C.
- **List B:** 0039, `host/calls.c`, `python/libazahar/_calls.py`, `_client.py`, `testapp/source/control.c`, `hooks.c`, `testapp/README.md`, `tools/speed_table.py`, `tests/python/test_p30_calls.py` (no emulator), `test_p30_calls_live.py`.
- **List C:** 0042, `host/draws.c`, `python/libazahar/_draws.py`, `_controls.py`, `tests/python/test_p30_draws_live.py`.

**The kept core lazpy.6 (lane A):** `old5_core` becomes `old6_core`, `LAZ_CORE_OLD5` becomes `LAZ_CORE_OLD6`, `--old5-core` becomes `--old6-core`, and its check of 21 names becomes 39, in: `tests/python/conftest.py:32, 245-260`, `test_state_cores_live.py`,
`test_clone_check.py:116`, `tools/clone_check.sh:27, 180, 238`, both skip lists, `docs/CI.md:54`, `test-linux.yml:143`, `macos-live.yml:52`, `test-windows-live.yml:80`. The file is the shipped one, from `runs/release/v1.8.0/`.

**Leaving a part out:** `core/README.md`, "Leaving a part out". Order: draw list (if it is not green when the others are joined), then the svc rows of the log, then lighter states. The service log with `waiting()` is not
dropped. All drops fall before step 6, so none costs a second release core.

### 4.5 Test plan
A lane runs its own rows; the full suite runs once, in step 6. "Fault" is the planted fault that must turn the row red, through `LAZPY_FAULT` in a dev build unless it says otherwise.

New keys of the test app (lane B): `busy=N`: from frame N a second thread makes a cheap system call every 0.1 ms. `badcall=N`: at frame N one `SendSyncRequest` on handle 0 and one on a session of the app's own whose other
side is closed. `hang=N`: at frame N the main thread waits for an event nobody signals. **C1 to C4 are one boot** of `testapp` with `sys=1 badcall=60 busy=100 hang=100`.

| # | Behaviour | Input | Pass | Fault |
|---|---|---|---|---|
| C1 | service calls are logged with their answers, files by name, failed calls with their error | run to frame 90 | the battery row's word equals the app's own `sys` line of that frame; a file row has function `Write` and the path of `testapp/log.txt`; both bad calls have a row with their error; the main thread is not left "Sent" | reply not copied; 0x32 not looked at |
| C2 | a hang names its call, after the ring has wrapped | run on to frame 400 | lost rows above 0; `waiting()` has the main thread with a wait call and frame 100 | thread table off |
| C3 | load and reset keep the log working | in-memory save at 400, load, 1 frame; then reset, 30 frames | after the load: a mark, and the main thread waits, "call not known"; after the reset: a mark, and exactly one battery row per frame | table not filled from the kernel; old binding kept |
| C4 | the log survives a dead worker | the test kills its own worker (`emu.pid`) | `HostCrashed` names `calls.txt` and holds none of its lines; the file has the warning, then rows of the last batch | ring in private memory |
| C5 | torn, lost and overflowing rows are counted | a ring file the test writes: one odd row, a wrapped ring, 65 threads, one ended and one running thread; no emulator | the exact counts; neither of the two waits | the test runs once with the odd-row check patched out |
| S1 | a save is faster, files hardly larger | `testapp-3d`, `runs/p19/scene/scene.json`; dev cores in the order lazpy.6 (`runs/p25/devcore-mac`), 7, 7, 6, `state_times.py --rounds 5` each; then the same with `pack_level3` | `state_compare.py`: PASS; the level by 4.2's rule | the files swapped: exit 1 |
| S2 | old states load | fixtures v1.6.0 and v1.8.0: Mac `runs/release-fixtures/`, Windows as in 3.4 | `test_release_fixture.py`: loads, runs 300 frames, 0 skipped | a copy of each state cut 100 bytes short: refused |
| S3 | states cross both ways | lazpy.6 (`LAZ_CORE_OLD6`) and lazpy.7 on the Mac | `test_state_cores_live.py`: same frame count and picture digest; the old core refuses a new call with `NeedsLazpyCore`, "needs core lazpy.7" | the state written without its unpacked size |
| S4 | a failed save is an error, not a file | `testapp`, `pack_fail_once` | first save `StateError`, second save loads | `pack_fail_once` is the fault: today's code gives a header only |
| D1 | each draw has its row | `testapp`, `draw=3d view=1` | the 14 textured quads and 2 depth quads (`testapp/README.md`) in that order; addresses equal `gpu.textures()`; after a load and 2 frames the same rows again | every second draw dropped |
| O1 | off costs nothing | `speed_table.py --instances 1 --seconds 20` with the new `--control busy=1`: lazpy.6, lazpy.7 off, lazpy.7 with the new `--calls`; 7 rounds in turn, quiet Mac | median of "off" at most one spread below lazpy.6 (spread: the gap between the second and the sixth of lazpy.6's seven sorted rounds) | "log on" must be slower than that limit; if not, the row is "no result", not a pass |
| V1 | verbs work across versions | one session: `set calls=on`, `do`, `calls`, `draws`; a protocol 9 holder and a protocol 9 client, simulated as in `test_p26_live_verbs.py` | rows come back; the old holder: "needs live protocol 10"; the old client's verbs work; after the end no `calls.ring` in `_ended/` | the protocol check removed |

O1 on a busy Mac is run again, not judged. On the PC: C1 to C4, D1, S2 and S4 on the dev core. S1 and S3 stay on the Mac: the packing code is the same. The PC's one full suite runs in phase 31 on the
shipped file, so S2 needs `D:/lazpy/p29/fixture-v1.8.0` there too.

**Size.** Too narrow? Not proven live: an app that restarts itself (no test app does), calls Azahar does not implement, geometry-shader draws; the guide does not claim them, and the as-built review reads the first. Overkill?
S2 and S3 read different files: real old ones, and new ones on an old core. Too edge-heavy? C4, C5 and S4 are the rare cases; C4 is what "before a crash" means, and C5 needs no emulator.

### 4.6 Risks
The Mac may stay busy: S1 still holds if the gain is above the spread, O1 waits for a quiet hour before step 6. The recorder makes small allocations per call; the cost when on is written down from O1, without a limit. A compiler problem
on one system shows in the PC dev build of step 3. If the PC is off, all up to step 5 goes on; step 6's end and phase 31 wait.

## 5. Phase 31: release 1.9.0 (item 3100)
The route of `docs/plans/phase-27.md`, step for step, with its scripts from `runs/p27/` (`vars.sh` holds the version names) and a short file with the changed numbers (its section 5 lists every place), not a new plan.

1. Version 1.9.0, texts, test apps. Source audit by `release-legal-audit`: new are the patches 0037, 0039, 0042 and the wording. The log is a debugging tool for the user's own app, and the text says only that. The
   privacy lines of 4.1 stand in the release notes too.
2. **Guy's word: push** the branch `release-1.9.0`, not `main`: with a new ABI, `main` would stop working for everyone until the release exists.
3. Windows core and both host packages from GitHub. The Mac core is carried over if `source-check.sh` passes, else built again.
4. First look at the Windows file on the PC; staging, pins, staging again; fresh installs on both machines, with the PC's one full suite; audit of the files.
5. **Guy's word: publish.** Then the tag, 14 files, `main`, the "published" texts, clean-up through ClearCache.

**Lessons of 1.8.0 built in:** `tools/skips_check.py` reads each machine's own result file before staging. `tests/fetch_fallback.sh` runs by hand after the pins, because no suite holds it. GitHub's test machines get
one retry, then "not run". Fixtures of v1.9.0 are made on **both** systems and kept.
**Tests.** Only what belongs to the shipped files: the gates on the core, the full suite once on the PC, the new live files and the old fixtures on the Mac from a fresh clone, quickstart from GitHub on both. Nothing of phase 30
runs again on an unchanged file ("carried when", `phase-27.md` section 2).
**Risks.** A fix in `core/` after the push means new cores and steps 3 to 5 again: the high end of the hours. **Refused:** a release without the audit, or with a red install check.

## 6. Old versions against new ones
| Pair | What must happen | Proof |
|---|---|---|
| state of lazpy.5 or lazpy.6 on lazpy.7, same system | loads | S2 |
| state of lazpy.7 on lazpy.6 | loads; not promised in the guide | S3 |
| state of the other system | refused, as today | `test_release_fixture.py`, unchanged |
| core lazpy.6 with the new host | old calls work; new ones: `NeedsLazpyCore`, "needs core lazpy.7" | S3 |
| ABI 12 host with new Python | `HostError` "host abi 12, Python abi 13" | `test_abi.py` |
| a 1.9.0 client on a 1.8.0 session | old verbs work, new ones name protocol 10 | V1 |
| a 1.8.0 client on a 1.9.0 session | old verbs work | V1 |

## 7. Decided by Guy, 2026-12-25
1. The draw list may wait: 1.9.0 may go out without it.
2. The call log shows everything by default. The guide and the first line of `calls.txt` warn.
3. Lighter states are built even for a gain under 30 %. "Not faster at all" still takes the patch out.

The push and the publishing of 1.9.0 each need their own word, later. Nothing else is open.

## 8. Not in this plan
- `who_drew` and `lazpy_draw_limit` (which draw coloured this point): 3 to 9 s of loads and replays a question, files written again each time, and skipped draws leave traces.
- The raw GPU registers (0033) and code writes that act by themselves (0036): the draw rows and the breakpoint trick replace them.
- Skipping SD files that "look unchanged" in a save: a wrong guess gives a wrong save, to win 0.02 s.
- A new promise for Linux: `test-linux` builds the new core when GitHub runs it. Nothing here runs on a real 3DS.

## 9. The review's findings
| Finding | What changed | Section |
|---|---|---|
| S1 failed 0x32 | the hook looks at its result, closes the open row or writes one; `badcall=` in C1 | 4.1, 4.5 |
| S2 empty after a load | table filled from the kernel's thread list at each start; C3 loads during the hang | 4.1, 4.5 |
| S3 reset | fresh recorder and mark at every reload; C3 resets. One correction: `retro_reset` does not call `System::Reset` (`citra_libretro.cpp:566-572`), only an app's own restart does, so that path gets its own hook | 4.1, 4.5 |
| S4 two ways | the host's way | 2 |
| S5 torn row | sequence number per row, odd and even; C5 | 4.1, 4.5 |
| S6 65th thread | rows of ended threads first, then a count; only real wait statuses | 4.1, 4.5 |
| S7 file names | name from the session's handler, path shown; the wrong sentence is gone | 4.1 |
| S8 hiding | all hiding code gone; guide text, clean-up and error rule written out | 4.1, 5 |
| S9 what the measurement decides | four decisions with a rule each; the 30 % rule and "1000 frames" are gone | 3.4 |
| S10 stripped cores | unstripped file, but not the one named: `core-180` holds lazpy.6's own (same UUID as the shipped file), so its seconds count too | 3.4 |
| S11 cleared buffer | in the list of costs; own call packs into uncleared memory, in one piece | 3.4, 4.2 |
| S12 packing errors | throw and free; row S4 | 4.2, 4.5 |
| S13 acceptance | `tools/state_compare.py`, 1.15 times, level judged apart. The "plus 5 %" fault is not used (a core 30 % faster stays faster); the swap and the equal pair are | 3.4, 4.2 |
| S14 `who_drew` | cut with the limit. 44 exports, not 45: Python reads the log's file, so `lazpy_calls_list` is not needed | 4, 4.3, 8 |
| S15 tests and lanes | Windows fixtures named or made, `old6_core` in lane A, O1 with 7 rounds and a control, ring wraps in C2, own test files, file lists | 3.4, 4.4, 4.5 |
| S16 USB wording | both texts taken over | 3.3 |
| N1 no 3.1 | the lanes stand there | 3.1 |
| N2 tone row | skip text changed, no new list row | 3.2 |
| N3 flipped byte | the state is cut short instead | 4.5 |
| N4 drop order | settled by S14 | 4.4 |
| N5 old client, new session | row added | 6, 4.5 |
| N6 C1 only battery | a file row in the same boot | 4.5 |
| N7 hours | phase 30 is 3.5 to 6.4, the lower half more likely | 1 |
