# Roadmap 2: every remaining gap, in nine phases

The order: measure first, then four phases that only touch Python, a release, one rebuild of the core with everything that needs it, the viewers on
top, a last release. The list of gaps and where each goes is `docs/research/feature-gap-2.md`.

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-1800) | first version; nothing was built or run for it |

`AZ` is `dl/azahar-src/unpacked/azahar-unified-source-2126.2/`. **[I]** marks an inference; names of new calls are proposals that each phase's own
plan may change. Hours are agent hours plus main-session hours summed from `docs/hours.tsv`, not clock time.

## 1. The phases

| Phase | Item | What | Touches | PC | Hours, with the basis |
|---|---|---|---|---|---|
| 19 | 1900 | Measure first, and the private side test | docs, help text | yes | no basis, no number |
| 20 | 2000 | Everyday scripting: callbacks, freeze, keys, video, small signals | Python | Windows pass | 5-10: between phase 15 (4.75, small Python) and 11 (15.08, wide Python) |
| 21 | 2100 | Rewind | Python | Windows pass | about 5: phase 15 |
| 22 | 2200 | Debugger: disassembly, call stack, GDB | Python | Windows pass | about 11: phase 10 (11.14, a server and its protocol) |
| 23 | 2300 | Game patches, unencrypted `.cia`, title saves | Python | Windows pass | about 5: phase 15 |
| 24 | 2400 | Release 1.7.0, same core (lazpy.5) | release files | yes | about 6: phase 17 (6.14) |
| 25 | 2500 | One core rebuild: lid, battery, POWER, voices, GPU state and more | core lazpy.6, host ABI 12, Python | yes, builds | 23-34: phases 13 (22.83) and 16 (33.63) |
| 26 | 2600 | Viewers, and the new features in live sessions | Python | Windows pass | 11-15: phases 10 and 11 |
| 27 | 2700 | Release 1.8.0 | release files | yes | 6-13: phases 17 (6.14) and 14 (12.96) |

Why this order:
- Phases 20-23 need no new core, so each is useful the day it lands. Phase 20 goes first because it builds the batch splitter (3.1) that 21 and 22
  reuse. 23 shares nothing with 21 and 22 and can move freely.
- Everything that needs the core is in **one** rebuild, phase 25: a rebuild costs a build, the full gates and new pins on two machines.
- Viewers come after it because they read what it exports.

**What phase 19 can change:**
- a fault that Python or the host can fix: a fix phase goes in before 20;
- a fault that needs the core: phase 25 moves forward to where the fix is needed and takes the fix along, so it stays one rebuild;
- states much larger or slower than on record (3.3): rewind moves behind phase 25, which makes states cheaper;
- nothing found: the order stands.

## 2. Rules for every phase

1. **The 1.x promise holds** (`docs/USING.md:8-20`). New Python arguments have defaults that keep today's behaviour; new C functions raise the ABI
   number and change none; script and profile formats only gain fields; new `stopped_by` values may appear. Nothing here needs a 2.0.
2. **Old states keep loading.** New core state stays out of Azahar's saved data; the host puts it back after a load, as breakpoints are today
   (`emulator.py:1219`). Phase 25's gate loads a lazpy.5 state on lazpy.6. The promise only covers states on the same core revision, so if it
   cannot, USING says so.
3. **Repeatable runs stay repeatable.** Each new feature is off by default, and one test shows that a run without it is unchanged.
4. **Every behaviour is proven on our own test apps**, on the Mac and on Windows.
5. Python and host work follow `docs/map/rules.md`; no new required dependency (the package stays standard library only).
6. Each phase: own plan, one opus review, revision, build, one as-built review. Command line and live verbs for new features wait for phase 26, so
   the live protocol (8 today) changes once.
7. **Needed from Guy:** only the word to push and to publish (24 and 27), and the PC switched on where section 1 says so.

## 3. The hard questions, settled

### 3.1 Callbacks when the emulator is another process
Callbacks run in the caller's process and thread, between batches. The worker never runs user code, so nothing is pickled. A callback may read and
write memory, set keys and take pictures; starting another run, a rewind or a state load from inside one raises an error. `run(600)` with a
callback becomes several smaller runs whose results are merged into one `RunResult`. This **batch splitter** is one shared piece, also used by
freeze, video, rewind and GDB. `wireless.py:398-432` already steps copies in short runs. Cost: 0.114 ms per extra call (600 single frames take
1.069 ms a frame against 0.955 in one batch, `docs/research/speed-table-e.md:17`). A callback cannot stop in the middle of a frame; breakpoints do that.

### 3.2 Video without shipping an encoder
Raw frames go through a pipe to **the user's own `ffmpeg`** (from `PATH` or a setting), a separate program that we neither ship nor download, so its
licence never touches ours. Without it, recording still works: an animated PNG plus a WAV, written with the standard library.

### 3.3 Rewind: where states live and what they cost
- **What a state is:** the core packs the whole machine and compresses it (AZ src/core/savestate.cpp:245-262). On record: 160-550 KB for the test
  app, 3,922,150 bytes for a real 3D scene.
- **What it costs** (all `host.log` files in `runs/`, mostly on a busy Mac): save median 1,335 ms, lowest 260 (n=52); load median 2,202 ms, lowest
  445, plus a drain of median 1,233 ms (n=151). An idle machine is not measured yet.
- **So states must be rare.** One every 60 frames would make a run take about 6 to 24 times as long (57 ms of running, 260-1,335 ms of saving).
  Default: one every 600 frames, about 10 guest seconds; that adds 45% to 230% to a run at full speed. At the guest's own 60 frames a second it is
  3-13% of the time.
- **Where:** `bytes` in the caller's process, in a ring limited by count and by MB. They survive a crash of the worker.
- **Exact frame:** load the state before it and replay the recorded inputs. Our core repeats runs exactly, so frame N comes back as frame N.
- **What ends the window:** memory writes, camera and tag changes are recorded and replayed; anything else done from outside (registers, microphone,
  reset, loading a state, wireless) starts a new window. In-memory states hold no SD card, so if the SD changed since the state, `back()` refuses
  with a clear error unless the caller chose the slower states that carry it.
- **Later, in phase 25:** a load now pays for a full extra save, because the host calls `serialize_size()` only to drain (`host/state.c:499`,
  `:700`; AZ src/citra_libretro/citra_libretro.cpp:692-710). A small drain export should save about a third of a load [I].

### 3.4 Call stack without frame pointers
The apps' ELF files carry unwind tables in `.debug_frame` (853 entries in our test app, built `-g -O2`); `.ARM.exidx` is empty in them. So:
1. with `elf=`: our own small reader of `.debug_frame`, standard library only; each frame is marked `how="cfi"`;
2. for code without an entry (assembly stubs): the `lr` register for the first step;
3. without an ELF: scan the stack for addresses that follow a call instruction, marked `how="scan"`, which means a guess.

`.ARM.exidx` is added only if a C++ app shows it filled (measured in 19).

### 3.5 GDB: our own server, not Azahar's
Azahar's stub is forced off in libretro builds (AZ CMakeLists.txt:109-111, 184-186) and hooks the same places as our debug patch 0020 (AZ
src/core/arm/dynarmic/arm_dynarmic.cpp:18, 101, 138, 355). Turning it on means a core patch and two owners of one hook. Our server is Python over
calls that exist: registers, memory, step, 64 breakpoints, 16 watchpoints. It listens on 127.0.0.1 only, for one client. "Continue" runs small
batches so that Ctrl-C works.

### 3.6 Disassembler
**capstone**, as an optional extra: `pip install libazahar[disasm]`, like numpy today (`pyproject.toml:13-14`). BSD licence, 5.0.9 on PyPI, wheels
for macOS arm64, Windows x64 and Linux. Without it the call raises an error that names the extra. GDB brings its own disassembler.

### 3.7 What a "sprite and tile viewer" is on this console
The 3DS GPU has no tiles and no sprite table: a sprite is a textured rectangle. So the viewer shows **the textures a frame used**, decoded to
pictures with address, size and format, plus the colour and depth buffers. Every texture the Vulkan renderer binds passes one function (AZ
src/video_core/rasterizer_cache/rasterizer_cache.h:564); the core notes them in a bounded list. Decoding is in Python from guest memory: 14 formats
(AZ src/video_core/pica/regs_texturing.h:85-100). Which rectangle drew which texture is out.

### 3.8 Muting one sound channel
Possible with the default HLE sound: the core mixes 24 voices in one loop (AZ src/audio_core/hle/hle.cpp:421-427). A mask skips a voice in the mix
while the voice itself keeps playing, so its timing does not move. One side effect: the core writes the final mix back to guest memory
(`hle.cpp:438`), so an app that reads it sees the muted mix; USING will say so. Not possible with LLE sound, which we do not use. "Channel" means
DSP voice; which voice is music is the app's choice.

## 4. The phases, one by one

### Phase 19 (laz-1900): measure first
- **Goal:** know the facts the later plans rest on, before anything is built. It also holds a private side test, details kept outside the repo. No
  new feature. It corrects the three wrong statements listed in `feature-gap-2.md` (docs and help text).

| Measure | How | For |
|---|---|---|
| Save and load time, idle Mac and PC | the timings in `host.log`, 20 saves and loads of the test app at two scenes | 21, 25 |
| Does saving change the run? The save flushes the GPU caches (AZ src/core/core.cpp:968-969) | same script with and without a save every 600 frames; compare picture and sound hashes | 21 |
| Cost of one raw picture per frame | 600 frames, with and without; both machines, a moving scene | 20 |
| Does our core boot an unencrypted `.cxi`? | pack our test app with `makerom`, boot, compare the picture with the `.3dsx` run | 23 |
| Which functions have unwind entries; is `.ARM.exidx` filled in a C++ app | `readelf` on our ELFs and one small C++ app | 22 |
| Does a write to code memory take effect | poke one instruction in a loop that has run, see if behaviour changes | 22, 23 |
| Texture address to guest address | read libctru's mapping rules, then read back one known texture of the test app | 26 |
| What libctru does with POWER, sleep and wake messages | read its `apt` source | 25 |
| Side effects of re-reading the options while running (AZ src/core/core.cpp:840-885) | read the code, list what is reloaded | 25 |

- **Exit gate:** each row has a number or an answer with its log in `docs/research/`; the order in section 1 is confirmed or changed in this file.
- **Lanes:** Mac measurements; PC measurements; source reading; doc fixes. **Risk:** the test finds a fault with no quick cause; then it becomes its
  own item and does not hold phase 20 unless phase 20 builds on the faulty part.

### Phase 20 (laz-2000): everyday scripting
```python
emu.on_frame(lambda f: ..., every=10)          # also on_stop, on_log, on_save_written
emu.freeze("player_hp", 100)                   # rewritten before every batch
emu.press("A"); emu.release("A"); emu.keys     # beside set_keys
with emu.record("clip.mp4", screens="both"):   # needs ffmpeg; "clip.png" does not
    emu.run(600)
```
Also: `Emulator(username=, birthday=)` (same file as `keyboard_text`, `_cfg.py`), `save_state(thumbnail=True)`, and the process id in `doctor` on
Windows.
- **Out:** callbacks inside a frame, playback, shipping or fetching an encoder.
- **Touches:** Python only. The save signal compares the SD folder after each batch; log messages come from the tail of `host.log`.
- **Measure before its plan:** picture cost per frame (19). In the plan: how freeze and breakpoints meet when a write lands between batches.
- **Test idea:** a split run equals an unsplit run (picture and sound hashes, test app); callback order and frame numbers; an exception in a
  callback leaves the emulator usable; freeze holds against an app that writes the value; the video has the right frame count, size and sound length
  (read with `ffprobe` where present; the PNG and WAV with our own reader).
- **Exit gate:** those pass on both machines, and a run with no callback costs the same as in 1.6.0.
- **Lanes:** splitter and callbacks first; then recording, freeze with keys, and the small signals in parallel.
- **Risks:** a slow encoder blocks the pipe (bounded queue, clear error); freeze is per batch, not per instruction, and must say so.

### Phase 21 (laz-2100): rewind
```python
emu = Emulator(app, rewind=Rewind(every=600, keep=20, max_mb=200))
emu.run(5000)
emu.back(120)              # frame 4880, exactly; emu.rewind_range tells how far back it can go
emu.recorded_inputs()      # the inputs of the window, to replay elsewhere
```
- **Out:** rewind across a wireless link; running backwards smoothly (one step back costs a load and a replay).
- **Touches:** Python only (`save_raw_state`, `load_raw_state`, the splitter).
- **Measure before its plan:** times on idle machines, and whether saving changes the run (19). If it does, the promise is "exact against a run with
  the same rewind setting", and USING says so.
- **Test idea:** `back(n)` gives the same picture and memory hash as the first pass, at a state, between two, and at the oldest; a poke in the
  window is replayed; an SD write in the window is refused; the ring keeps its limits; off means no cost.
- **Exit gate:** those on both machines, with the measured cost per setting in USING.
- **Lanes:** the journal; the ring and `back()`; then tests and docs. **Risk:** the cost disappoints; then larger spacing is the default until phase
  25.

### Phase 22 (laz-2200): debugger
```python
emu.disasm("update_player", count=12)     # needs libazahar[disasm]
emu.backtrace()                           # Frame(pc, function, line, how="cfi")
server = emu.gdb_server(port=0)           # then: arm-none-eabi-gdb app.elf, target remote 127.0.0.1:<port>
```
- **Out:** a full instruction trace, Azahar's own stub, connections from another machine, debugging over live sessions.
- **Measure before its plan:** unwind coverage and code writes (19); what GDB 14.1 of devkitARM asks for at connect (its remote log against a dummy
  server); batch size for "continue" against Ctrl-C delay.
- **Test idea:** backtrace at a breakpoint in a known call chain of the test app equals the chain in the source, also inside a library call and
  without an ELF (marked as guesses); disassembly of a function matches `objdump`; a scripted GDB session breaks, steps, reads a variable, sets a
  watchpoint, interrupts and detaches; a second client is refused.
- **Exit gate:** those on the Mac; on Windows too, with GDB where devkitARM is installed and the protocol test everywhere.
- **Lanes:** disassembly; backtrace; GDB server (independent). **Risks:** a stop is not always on a frame boundary, so rewind and GDB together need
  a rule (proposed: refuse); optimised code hides frames.

### Phase 23 (laz-2300): game patches
```python
Emulator("app.3dsx", patch="fix.ips")                # .bps too; applied to a copy, the original is never changed
Emulator("app.cxi", mods="my_mod/")                  # code patch and replaced files, by the core
```
Also: an unencrypted homebrew `.cia` boots by unpacking its first program in Python; saves outside the SD folder are found and documented.
- **Out:** encrypted files of any kind (refused with a clear message), installing titles, replacing files inside a `.3dsx`, plugins.
- **Touches:** Python only. For `.cxi` files the core already reads patches and replaced files from its `load/mods` folder (AZ
  src/core/file_sys/ncch_container.cpp:509-552, 576, 641); the `.3dsx` loader has nothing, so Python patches the copy.
- **Measure before its plan:** does an unencrypted `.cxi` boot (19). If not, `mods=` and `.cia` need the core and move to phase 25.
- **Test idea:** our test app packed as `.cxi` and `.cia` with `makerom`, and an IPS and a BPS that change one visible text; the picture changes and
  the original file's hash does not; a bad patch, a wrong source hash and an encrypted header are each refused; one replaced file is read by the app
  (the test app must gain one file in its RomFS).
- **Exit gate:** those on both machines, and the help text names only file types that boot.
- **Lanes:** patch readers; the `mods` folder and `.cia`; the test app's packing. **Risk:** states and saves of a patched app must not be mixed with
  the unpatched one; the state's app hash must cover the patch.

### Phase 24 (laz-2400): release 1.7.0
- **Goal:** phases 20-23 reach users before the long core phase. Same route as `docs/plans/phase-17.md`; the core stays lazpy.5.
- **Out:** any feature. **Exit gate:** that plan's, with the new version. **Risk:** the audit finds something in new dependencies; capstone is only
  named, never shipped. **From Guy:** the word to push and the word to publish, each on its own. Without them phase 25 starts anyway and one release
  follows at 27.

### Phase 25 (laz-2500): one core rebuild
- **Goal:** everything that needs the core, once. Core lazpy.6, host ABI 12.
```python
emu.close_lid(); emu.open_lid(); emu.set_battery(level=1, charging=False); emu.press_power(); emu.set_steps(1200)
emu.voices.mute(3); emu.voices.solo(5); emu.set_slider(0.5); emu.cheats["Max HP"].enabled = False
emu.cycles; emu.gpu.textures(); emu.gpu.registers(); emu.ipc_log(start=True)
```

| Patch | Azahar files checked |
|---|---|
| Lid, battery, charging, steps | src/core/hle/service/ptm/ptm.h:163-165, ptm.cpp:36-101; src/core/hle/kernel/shared_page.cpp:75-79 |
| POWER, sleep and wake messages | src/core/hle/service/apt/applet_manager.cpp:1747-1759 (sent only with a HOME Menu), apt.cpp:998-1018 (stubs) |
| Voice mask and voice list | src/audio_core/hle/hle.cpp:421-427, source.cpp:28-62 |
| Texture list and GPU registers | src/video_core/rasterizer_cache/rasterizer_cache.h:564, src/video_core/gpu.h:82 |
| Cheats on and off | src/core/cheats/cheats.h:36-48, cheat_base.h:20-21 |
| Cycle counter | src/core/core_timing.h:275-277 |
| Service call log | src/core/hle/kernel/ipc_debugger/recorder.h:109-111 |
| Drain without a save; lighter compression for in-memory states | src/citra_libretro/citra_libretro.cpp:665-710, src/core/savestate.cpp:245-262 |

Host only: the slider while running (the host answers "nothing changed" today, `host/env.c:187-189`), and `azhost --help`.
- **Out:** a truly suspended guest. Closing the lid sets the shell state and sends the messages; the app reacts as it is written to, the clock keeps
  running. Real sleep timing needs a console.
- **Measure before its plan:** libctru's reactions and the option re-read (19); the cost of the texture list per frame when off and on; which
  compression level pays.
- **Test idea:** the test app shows lid, battery, charging, steps and slider values, and logs each system message (it has a hook for them,
  `testapp/source/hooks.c:30`); POWER ends the app the way libctru does; the tone app plays two voices, and muting one leaves the other's frequency
  only; the texture list holds the textures the app is known to bind; a cheat toggles a value; a lazpy.5 state loads; a run using none of it equals
  lazpy.5, frame for frame.
- **Exit gate:** all of that on both machines, the full suite on both, and speed within the spread of lazpy.5 with everything off.
- **Lanes:** patches grouped by area (power; sound; GPU; cheats, counters and log; states), written in parallel, joined into one stack by the main
  session, **then one build per machine**. Host and Python follow, then tests.
- **Risks:** the largest phase; a patch that does not work is dropped from the stack rather than causing a second full round. Sleep messages are the
  least certain part, because Azahar never sends them; if apps misbehave, lid state ships without them.

### Phase 26 (laz-2600): viewers and live sessions
```python
emu.gpu.save_textures("sheet.png")       # every texture of the last frame, labelled
emu.gpu.depth_image()                    # and emu.voices.table(), emu.voices.stems("out/", frames=600)
```
Live sessions and the command line gain the features of 20-23 and 25 in one protocol change (8 to 9). Azahar's own texture dump and custom textures
are tested and documented, or listed as not working.
- **Out:** a window, a list of draw calls, editing textures in place.
- **Measure before its plan:** texture addresses (19); how many textures a real scene binds per frame; decode time without numpy.
- **Test idea:** each format decodes to the picture it was made from (the test app must gain one small texture per format); the depth image of the
  3D scene orders near and far correctly; stems of two voices add up to the full mix within rounding; each new live verb has one test, and an old
  client against a new holder gives a clear error.
- **Exit gate:** those on both machines, and USING has one section per viewer.
- **Lanes:** texture decoding; sound views; live verbs and command line. **Risks:** a texture may be overwritten after its use in the frame, so the
  picture is of the end of the frame; pure-Python decoding may be slow (numpy stays optional).

### Phase 27 (laz-2700): release 1.8.0
- **Goal:** a new core and host for both systems, by the route of `docs/plans/phase-14.md` with phase 17's changes. **Out:** any feature.
- **Exit gate:** those plans' gates. **Risk:** new pins and the full audit for a new core. **From Guy:** the word to push and to publish.

## 5. What Guy may want to change
1. **Two releases** (24 and 27) or only the last one.
2. **ffmpeg from the user's machine** for MP4, against shipping an encoder.
3. **The GDB server on this machine only.**
4. **Closing the lid sends the messages but does not freeze the app.**
5. **Unencrypted homebrew `.cia` files** come in; `STATUS.md` had put `.cia` out of scope.

## 6. Open rows that stay out

Each has its reason in `feature-gap-2.md`: Circle Pad Pro on the Old 3DS, high-resolution raw pixels, other screen layouts, the GPU command log,
setting the sample rate, a second memory path, other processes' memory, states between systems, a full instruction trace, `.ctm` movies, 3GX
plugins, a promised `ctypes` layer, wireless from the command line (`docs/USING.md:69`), and the platform and wireless lines of `STATUS.md`. Any of them comes back when
somebody asks.

## 7. What this project cannot do
The four "not possible" rows were checked again:

| What | Reason |
|---|---|
| Console keys, encrypted titles | out by this project's rules: the core loads no key (patch 0008), and the repo never handles keys |
| HOME Menu, system applets and apps | they need Nintendo's system files, which the project never uses; Azahar also refuses states with system modules loaded (AZ src/core/core.cpp:947-949) |
| Online services | off in libretro builds (AZ CMakeLists.txt:109-111), and they need real accounts and console keys |
| Cheats through libretro's own call | still an empty function (AZ src/citra_libretro/citra_libretro.cpp:750-752), but **no longer a limit**: phase 25 reaches the cheat engine directly |

And one that no emulator gives: real hardware timing. Frame budgets, core contention and sleep behaviour are proven on a console.
