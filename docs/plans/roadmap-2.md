# Roadmap 2: every remaining gap, in nine phases

The order: measure first, then four phases that leave the core alone, a release, one rebuild of the core with everything that needs it, the viewers on
top, a last release. The list of gaps and where each goes is `docs/research/feature-gap-2.md`.

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-1800) | first version; nothing was built or run for it |
| 1.1 | 2026-12-24 | main session | 3.4 follows the measured unwind tables (phase 19): a prologue reader instead of `.ARM.exidx` |
| 1 | 2026-12-24 | same planner | after `docs/reviews/roadmap-2-review.md` (go after fixes): all 18 findings taken, listed in section 8 |

`AZ` is `dl/azahar-src/unpacked/azahar-unified-source-2126.2/`. `apt.c` is libctru's `source/services/apt.c`, commit 9b55eda (the toolkit's reference
copy). **[I]** marks an inference; names of new calls are proposals that each phase's own plan may change. Hours are agent hours plus main-session
hours summed from `docs/hours.tsv`, not clock time.

## 1. The phases

| Phase | Item | What | Touches | PC | Hours, with the basis |
|---|---|---|---|---|---|
| 19 | 1900 | Measure first, and the private side test | docs, help text | yes | no basis, no number |
| 20 | 2000 | Everyday scripting: callbacks, freeze, keys, video, small signals | Python | Windows pass | 11-15: phases 10 (11.14) and 11 (15.08, wide Python) |
| 21 | 2100 | Rewind | Python | Windows pass | 5-11: phases 15 (4.75, one step and one fix) and 10 |
| 22 | 2200 | Debugger: disassembly, call stack, GDB | Python | Windows pass | 11-15: phases 10 (one server and its protocol) and 11 (several parts) |
| 23 | 2300 | Patches and replaced files for homebrew, unencrypted `.cia`, title saves | Python only | no | 5-8: its plan, rev 2 |
| 24 | 2400 | Release 1.7.0: same core (lazpy.5), new host | release files | yes | about 6: phase 17 (6.14) |
| 25 | 2500 | One core rebuild: lid, battery, POWER, voices, GPU state and more | core lazpy.6, host ABI 12, Python | yes, builds | 37-67: eight patches at the rates of phases 13 (22.83 h for five) and 16 (33.63 h for four); 23-42 if only the five must-have ones make it |
| 26 | 2600 | Viewers, and the new features in live sessions | Python | Windows pass | 11-15: phases 10 and 11 |
| 27 | 2700 | Release 1.8.0 | release files | yes | 6-13: phases 17 (6.14) and 14 (12.96) |

Why this order:
- Phases 20-23 need no new core, so each is useful the day it lands. Only 23 touches the host. Phase 20 goes first because it builds the batch
  splitter (3.1) that 21 and 22 reuse. 23 shares nothing with 21 and 22 and can move freely.
- Everything that needs the core is in **one** rebuild, phase 25: a rebuild costs a build, the full gates and new pins on two machines.
- Viewers come after it because they read what it exports.

**What phase 19 can change:**
- a fault that Python or the host can fix: a fix phase goes in before 20;
- a fault that needs the core: phase 25 moves forward to where the fix is needed and takes the fix along, so it stays one rebuild;
- states slower than the limits in phase 19's first row: rewind gets a larger spacing, or moves behind phase 25, which makes states cheaper;
- no unencrypted `.cxi` boots: `mods=` and `.cia` leave phase 23 and join phase 25;
- nothing found: the order stands.

## 2. Rules for every phase

1. **The 1.x promise holds** (`docs/USING.md:8-20`). New Python arguments have defaults that keep today's behaviour; new C functions raise the ABI
   number and change none; script and profile formats only gain fields; new `stopped_by` values may appear. Nothing here needs a 2.0.
2. **Old states keep loading.** We add no field to Azahar's saved data. What Azahar saves already (the lid, for one) comes from the state; what it
   does not save, the host puts back after a load, as breakpoints are today (`emulator.py:1219`). The table in phase 25 says which rule each control
   follows. Phase 25's gate loads a lazpy.5 state on lazpy.6. The promise only covers states on the same core revision, so if it cannot, USING says so.
3. **Repeatable runs stay repeatable.** Each new feature is off by default, and one test shows that a run without it is unchanged.
4. **Every behaviour is proven on our own test apps**, on the Mac and on Windows.
5. Python and host work follow `docs/map/rules.md`; no new required dependency (the package stays standard library only).
6. Each phase: own plan, one opus review, revision, build, one as-built review. Command line and live verbs for new features wait for phase 26, so
   the live protocol (8 today) changes once.
7. **Needed from Guy:** a decision only if the legal consult of phase 23 asks for one, the word to push and to publish (24 and 27), and the PC
   switched on where section 1 says so.

## 3. The hard questions, settled

### 3.1 Callbacks when the emulator is another process
Callbacks run in the caller's process and thread, between batches. The worker never runs user code, so nothing is pickled. A callback may read and
write memory, set keys and take pictures; starting another run, a rewind or a state load from inside one raises an error. `run(600)` with a callback
becomes several smaller runs whose results are merged into one `RunResult`. This **batch splitter** is one shared piece, also used by freeze, video,
rewind and GDB. `wireless.py:398-432` already steps copies in short runs. Cost: 0.114 ms per extra call (600 single frames take 1.069 ms a frame
against 0.955 in one batch, `docs/research/speed-table-e.md:17`). A callback cannot stop in the middle of a frame; breakpoints do that.

**Merge rules** (`results.py:96-122`): `frames`, `vblanks` and `wall_s` are added up; `first_frame` comes from the first part; `last_frame`,
`frame_total`, `stopped_by`, `message`, `fault`, `stop` and `frame_open` come from the last part; the frame numbers of `shots` and `watch` are moved to
count from the start of the whole run; `audio` is joined in order. A part that stops early ends the whole run.

### 3.2 Video without shipping an encoder
Raw frames go through a pipe to **the user's own `ffmpeg`** (from `PATH` or a setting), a separate program that we neither ship nor download, so its
licence never touches ours. Without it, recording still works: an animated PNG plus a WAV, written with the standard library.

### 3.3 Rewind: where states live and what they cost
- **What a state is:** the core packs the whole machine and compresses it (AZ src/core/savestate.cpp:245-262). On record: 161-556 KB for the test
  app, 3,922,150 bytes for a real 3D scene (laz-660).
- **What it costs.** Counted again on 2026-12-24 from all 712 `host.log` files under `runs/`, mostly test-app runs under differing load:

| Step | Runs | Lowest, ms | Median, ms | Highest, ms |
|---|---|---|---|---|
| Save: pack and compress | 69 | 260 | 873 | 2,550 |
| Load: drain first | 237 | 154 | 971 | 3,861 |
| Load: unpack | 237 | 445 | 1,658 | 4,458 |
| Load: both together | 237 | 621 | 2,625 | 7,222 |
| SD part of a save / of a load | 69 / 237 | - | 0.5 / 0.7 | 6.7 / 133.6 |

  These are file states. In-memory states write no time to `host.log` (`host/state.c:667`, `:710`); phase 19 times them.
- **So states must be rare.** In the light test scene (0.955 ms a frame), one state every 60 frames would make a run take about 6 to 16 times as long
  (lowest to median save). Default: one every 600 frames, about 10 guest seconds; in that light scene it adds 45-152%. At the guest's own 60 frames a
  second it is 3-9% of the time. A heavier scene has larger states but also runs slower, so its share can go either way; phase 19 measures one.
- **Where:** by default a file state **with the SD folder**, in a ring in the working folder, limited by count and by MB. The SD part costs almost
  nothing with small folders. The option `sd=False` keeps in-memory states without the SD, for apps with a big SD folder; there `back()` refuses with
  a clear error when the SD changed since the state. That cannot be the default: our own test app writes to its SD log every frame
  (`testapp/source/main.c:321`).
- **Going back:** load the state before the wanted frame and replay the recorded inputs. The buttons, touch and circle pad held at the state are
  stored with it, because a load does not restore them (`docs/USING.md:638`).
- **How exact:** the frame comes back the same, except where the app uses random bytes from the process or SSL services, which are not fixed
  (`docs/USING.md:633`). USING will say so; a fixed seed is not planned.
- **Frame numbers:** a save may run `k` guest frames while it drains. `k` was 0 in all 833 saves on record. If it is not, those frames belong to the
  run: the state counts as frame N + k, and callbacks and recording see a gap of `k` frames that is reported, not hidden.
- **What ends the window:** memory writes, camera and tag changes are recorded and replayed. Anything else done from outside (registers, microphone,
  reset, loading a state, wireless) starts a new window. Phase 25 adds its own controls to the recorded ones.
- **When a load fails:** a state refused before the load (cut, another app) leaves the emulator as it was. A failure inside the core ends the
  instance (`host/state.c:590-592`, `:703-706`); `back()` then raises `StateError`, says that the emulator is closed, and leaves the ring on disk.
- **Later, in phase 25:** a load now pays for a full extra save, because the host calls `serialize_size()` only to drain (`host/state.c:499`, `:700`;
  AZ src/citra_libretro/citra_libretro.cpp:692-710). The drain is about a third of a load on record; a small drain export should save most of it [I].

### 3.4 Call stack without frame pointers
Measured in phase 19 (`docs/research/unwind-tables.md`): our own compiled code and libctru have entries in `.debug_frame` (435 live ones in the test app),
the C library (newlib) and libstdc++ have none, and `.ARM.exidx` would add almost nothing. So:
1. with `elf=`: our own small reader of `.debug_frame`, standard library only; each frame is marked `how="cfi"`;
2. for code without an entry (the C library, assembly stubs) or with an empty one that pushes (some libctru system-call stubs): read the start of the
   function (`push`, `sub sp`) to find the saved `lr`, marked `how="prologue"`; plain `lr` only where nothing was pushed;
3. without an ELF: scan the stack for addresses that follow a call instruction, marked `how="scan"`, which means a guess.

`.ARM.exidx` is not read.

### 3.5 GDB: our own server, not Azahar's
Azahar's stub is forced off in libretro builds (AZ CMakeLists.txt:109-111, 184-186) and hooks the same places as our debug patch 0020 (AZ
src/core/arm/dynarmic/arm_dynarmic.cpp:18, 101, 138, 355). Turning it on means a core patch and two owners of one hook. Our server is Python over
calls that exist: registers, memory, step, 64 breakpoints, 16 watchpoints. It listens on 127.0.0.1 only, for one client. "Continue" runs small
batches so that Ctrl-C works.

It stops only through our breakpoint commands and never by writing a stop instruction into the code. A code write may not take effect at once, because
our write export does not clear translated code (patch 0001) [I]. Any change of the breakpoint list clears it on every core (patch 0020,
`ClearCaches`), so after a write into code the server makes such a change.

### 3.6 Disassembler
**capstone**, as an optional extra: `pip install libazahar[disasm]`, like numpy today (`pyproject.toml:13-14`). BSD licence, 5.0.9 on PyPI, wheels
for macOS arm64, Windows x64 and Linux. Without it the call raises an error that names the extra. GDB brings its own disassembler.

### 3.7 What a "sprite and tile viewer" is on this console
The 3DS GPU has no tiles and no sprite table: a sprite is a textured rectangle. So the viewer shows **the textures a frame used**, decoded to
pictures with address, size and format, plus the colour and depth buffers. The core notes them in a bounded list, in two places: the
function every flat texture passes (AZ src/video_core/rasterizer_cache/rasterizer_cache.h:564) and `GetTextureCube` (`:628-655`), which calls the
first one only when a cube map is new. Decoding is in Python from guest memory: 14 formats
(AZ src/video_core/pica/regs_texturing.h:85-100). Which rectangle drew which texture is out.

### 3.8 Muting one sound channel
Possible with the default HLE sound: the core mixes 24 voices in one loop (AZ src/audio_core/hle/hle.cpp:421-427). A muted voice is still mixed, but
into a scratch buffer that is thrown away: `MixInto` also moves the voice's volume ramp on (AZ src/audio_core/hle/source.cpp:28-62), so skipping it
would change the sound after unmuting. One side effect: the core writes both the intermediate mixes and the final mix back to guest memory
(`hle.cpp:430-431`, `:438`), so an app that reads them sees the muted mix; USING will name both. Not possible with LLE sound, which we do not use.
"Channel" means DSP voice; which voice is music is the app's choice.

## 4. The phases, one by one

### Phase 19 (laz-1900): measure first
- **Goal:** know the facts the later plans rest on, before anything is built. It also holds a private side test, details kept outside the repo. No
  new feature. It corrects the three wrong statements listed in `feature-gap-2.md` (docs and help text). The limits below are proposals.

| Measure | Decision it can change | Input | Tool | What a pass looks like |
|---|---|---|---|---|
| Time of `save_raw_state`, `load_raw_state`, `save_state`, `load_state`, with size and `k` | rewind's spacing, its default kind of state, and whether 21 comes before 25 | the test app (2D and 3D scene) and one real 3D scene, that of `docs/research/real-scene-v3.md` (its files stay outside the repo) | a Python timer around each call, 20 times each, on an idle Mac and an idle PC; `host.log` for the parts | save median at most 1 s (test app) and 2 s (real scene): 600 frames stays. Slower: larger spacing. A load over 10 s: 21 moves behind 25. `k` is 0, or the number rule of 3.3 gets a test |
| Does saving change the run? A save flushes the GPU caches (AZ src/core/core.cpp:968-969) | the promise of `back()` | the same two scenes, one input script of 1,800 frames | the script with a save every 600 frames, with one of each kind, and without; compare picture, memory and sound hashes | all hashes equal. Else the promise is "equal to a run with the same rewind setting" |
| Cost of one raw picture per frame | does video take every frame by default | the test app's 3D scene, 600 frames | `run()` with and without a shot in every frame, 5 times, both machines | the run with pictures stays above the guest's 60 frames a second. Else the default is every second frame |
| Does our core boot an unencrypted `.cxi`? | are `mods=` and `.cia` in 23 or in 25 | our test app packed with `makerom` | boot it and the `.3dsx`; compare the pictures at frame 600 | both boot and the pictures match. Else both parts move to 25 |
| Which functions have unwind entries; is `.ARM.exidx` filled in a C++ app? | does 22 need a second table reader | `build/testapp.elf`, `build/testapp-tone.elf`, one small C++ app built with devkitARM | `readelf`: functions against entries, and the size of `.ARM.exidx` | every C function has an entry in `.debug_frame`, the C++ app too. Else 22 reads `.ARM.exidx` as well |
| Does a write to code memory take effect? | is the route of 3.5 needed, and is the fix in the write export worth a patch in 25 | one instruction of a test-app loop that has run already | `emu.memory` write, 60 frames, read the loop's result; again with a breakpoint added and removed after the write | the second way takes effect. If the first does too, the detour is dropped. If neither does, the fix in 25 becomes a must-have |

- **Exit gate:** each row has its answer and log in `docs/research/`, and section 1 is confirmed or changed in this file.
- **Lanes:** Mac measurements; PC measurements; ELF reading; doc fixes. **Risk:** the test finds a fault with no quick cause; then it becomes its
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
- **Test idea:** a split run equals an unsplit run in every `RunResult` field and in the joined audio (one test-app script with shots, watch rows,
  audio and a stop text; only `wall_s` may differ); callback order and frame numbers; an exception in a
  callback leaves the emulator usable; freeze holds against an app that writes the value; the video has the right frame count, size and sound length
  (read with `ffprobe` where present; the PNG and WAV with our own reader).
- **Exit gate:** those pass on both machines, and a run with no callback costs the same as in 1.6.0.
- **Lanes:** splitter and callbacks first; then recording, freeze with keys, and the small signals in parallel.
- **Risks:** a slow encoder blocks the pipe (bounded queue, clear error); freeze is per batch, not per instruction, and must say so.

### Phase 21 (laz-2100): rewind
```python
emu = Emulator(app, rewind=Rewind(every=600, keep=20, max_mb=200))     # sd=False: states in memory, without the SD
emu.run(5000)
emu.back(120)              # frame 4880; emu.rewind_range tells how far back it can go
emu.recorded_inputs()      # the inputs of the window, to replay elsewhere
```
- **Out:** rewind across a wireless link; running backwards smoothly (one step back costs a load and a replay).
- **Touches:** Python only (`save_state`, `load_state`, the in-memory pair for `sd=False`, the splitter).
- **Measure before its plan:** state times and whether saving changes the run (19).
- **Test idea:** `back(n)` gives the same picture and memory hash as the first pass, at a state, between two, and at the oldest; buttons held across a
  state are held again; a poke in the window is replayed; with the SD on, the test app's log file is back at its old length; with `sd=False`, an SD
  write is refused; the ring keeps its limits; a damaged state raises and the message says whether the emulator lives; off means no cost.
- **Exit gate:** those on both machines. USING has the measured cost per setting, the random-bytes limit and what a failed load does.
- **Lanes:** the journal; the ring and `back()`; then tests and docs. **Risks:** the cost disappoints; then larger spacing is the default until phase
  25. A big SD folder fills the disk; `max_mb` counts it.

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
  watchpoint, writes one instruction and sees it run, interrupts and detaches; a second client is refused.
- **Exit gate:** those on the Mac; on Windows too, with GDB where devkitARM is installed and the protocol test everywhere.
- **Lanes:** disassembly; backtrace; GDB server (independent). **Risks:** a stop is not always on a frame boundary, so rewind and GDB together need
  a rule (proposed: refuse); optimised code hides frames.

### Phase 23 (laz-2300): patches and replaced files for homebrew
```python
Emulator("app.3dsx", patch="fix.ips")                # .bps too; applied to a copy, the original is never changed
Emulator("app.cxi", mods="my_mod/")                  # code patch and replaced files, by the core
```
Also: an unencrypted homebrew `.cia` boots by unpacking its first program in Python; saves outside the SD folder are found and documented.
- **First step, before its plan is final: an `ip-legal` consult**, which covers phase 26's texture dump and custom textures too. It reads the features,
  examples, help and error texts against the release conditions (`docs/reviews/release-ip-legal.md:77-82`: nothing about running commercial titles,
  no NAND features). What it rejects is dropped or goes to Guy; "saves outside the SD folder" is the likeliest. All examples use homebrew. If patch
  code is copied from Azahar, its header and notice come along.
- **Out:** encrypted files, installing titles, replacing files inside a `.3dsx`, plugins.
- **Touches:** Python only (its plan, rev 2: a changed copy of the program boots, the host stays as it is). For `.cxi` files the core already reads patches and replaced files from its `load/mods` folder
  (AZ src/core/file_sys/ncch_container.cpp:509-552, 576, 641); the `.3dsx` loader has nothing, so Python patches the copy.
- **States and patches:** with `patch=` the patched copy is the booted file, so the state's app check covers it. With `mods=` it does not: the host
  hashes only the booted file (`host/state.c:62`, `:397-415`). So Python hashes the mods folder and hands the hash to the host in a new call before
  boot; the host mixes it into the app hash of file states and in-memory states. Without mods the hash is what it is today, so old states load.
- **Measure before its plan:** does an unencrypted `.cxi` boot (19). If not, `mods=` and `.cia` move to phase 25.
- **Test idea:** our test app packed as `.cxi` and `.cia` with `makerom`, and an IPS and a BPS that change one visible text; the picture changes and
  the original file's hash does not; a bad patch, a wrong source hash and an encrypted header are each refused; one replaced file is read by the app
  (the test app must gain one file in its RomFS); a state of either kind made with mods is refused without them, and the other way round.
- **Exit gate:** those on both machines, the consult's conditions met, and the help text names only file types that boot.
- **Lanes:** the consult; then patch readers; the `mods` folder, its hash and `.cia`; the test app's packing. **Risk:** the consult cuts a part; the
  parts are independent, so the rest goes on.

### Phase 24 (laz-2400): release 1.7.0
- **Goal:** phases 20-23 reach users before the long core phase. Same route as `docs/plans/phase-17.md`; the core stays lazpy.5, the host library is
  new (laz-1903: faster pictures; the ABI stays 11. Phase 23 itself changes no host code).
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

| Patch | Must have | May drop | Azahar files checked |
|---|---|---|---|
| 1 Power | lid state, battery, charging | steps | src/core/hle/service/ptm/ptm.h:163-165, ptm.cpp:36-101; src/core/hle/kernel/shared_page.cpp:75-79 |
| 2 System messages | POWER | sleep and wake messages | src/core/hle/service/apt/applet_manager.cpp:1747-1759, apt.cpp:998-1018 (stubs) |
| 3 Voices | mask and voice list | - | src/audio_core/hle/hle.cpp:421-438, source.cpp:28-62 |
| 4 GPU | texture list, cube maps too | registers | src/video_core/rasterizer_cache/rasterizer_cache.h:564, `:628-655`; src/video_core/gpu.h:82 |
| 5 States | drain without a save | lighter compression for in-memory states | src/citra_libretro/citra_libretro.cpp:665-710, src/core/savestate.cpp:245-262 |
| 6 Cheats | - | on and off while running | src/core/cheats/cheats.h:36-48, cheat_base.h:20-21 |
| 7 Counters and log | - | cycle counter, service call log | src/core/core_timing.h:275-277; src/core/hle/kernel/ipc_debugger/recorder.h:109-111 |
| 8 Code writes | - (a must-have if 19 says so) | our write export clears translated code | patch 0001 and `ClearCaches` in patch 0020 |

**Rule for a dropped row.** The two lists are fixed before the build. A may-drop row that fails its own check when the stack is joined is taken out;
the build does not wait for it. It then ships no public name, gets its own item in `4-not-started/`, and phase 26 loses only the part that reads it
(no registers: no depth image). A must-have row holds the build until it works. Guy named sleep, so that row is dropped last, and Guy is told.

**POWER.** libctru takes the click as "jump to HOME", not "close" (`apt.c:296-298`, `:607-608`); the app ends only on a close or shutdown order
(`apt.c:604-605`, `:624-625`). The jump waits for a HOME Menu for ever (`aptScreenTransfer`, `apt.c:739` on), and the core answers for one only
with `home=True` (patch 0016). So `press_power()` is the click followed by the close order with `home=True`, and the close order alone without
it, because a click would hang the app there.

**Lid.** With the messages, closing the lid asks the app first (`apt.c:560-575`); it may refuse. The patch waits for that reply and sends the sleep
message only after an accept. The app then stops itself in `aptMainLoop()` until the wake message (`aptHandleSleep`, `apt.c:835-849`), while
emulated time and frames go on. Without the messages (dropped), closing the lid only changes the state an app can read.

**After a state load, and in rewind.** A control the caller never used stays as the state has it.

| Control | After a load | Rewind |
|---|---|---|
| Lid | the state wins: Azahar saves it (AZ src/core/hle/service/ptm/ptm.cpp:273-278), and a sleeping app is in the state too; `emu.lid` reads it back | replayed |
| POWER, sleep and wake messages | the state wins: one-time events, never sent again by a load | replayed |
| Battery, charging | the host wins: the last setting is written again, in the shared page too | replayed |
| Steps | the host wins | replayed |
| Slider | the host wins: the core copies the setting at every pad update (AZ src/core/hle/service/hid/hid.cpp:315-317) | replayed |
| Voice mute | the host wins: it is in no state | replayed, because the muted mix reaches guest memory |
| Cheats on and off | the host wins: the state holds only the process id (AZ src/core/core.cpp:992-996) | replayed |

"Replayed" means that `back()` first sets each control to its value at the state it loads, then repeats the later changes at their frames.

Host only: the slider while running (the host answers "nothing changed" today, `host/env.c:187-189`), and `azhost --help`.
- **Out:** a truly suspended console; real sleep timing needs one. Fixed random bytes.
- **Measure before its plan:** what re-reading the options reloads while sound, camera or microphone are in use (AZ src/core/core.cpp:840-885: read the
  code, then change the slider in a running test app and compare sound and picture hashes); if it disturbs a run, the slider gets its own
  small export. The cost of the texture list per frame, off and on. Which compression level pays.
- **Test idea:** the test app shows lid, battery, charging, steps and slider values, and logs each system message (it has a hook for them,
  `testapp/source/hooks.c:30`). After `press_power()` its main loop ends, with and without `home=True`. Lid: accept, refuse, wake, and a state
  saved while asleep. The tone app plays two voices: muting one leaves only the other's frequency; and mute, change the volume, unmute sounds the
  same as a run never muted. The texture list holds the textures the app is known to bind, with one cube map kept for several frames. A cheat
  toggles a value. Each row of the table above holds. A lazpy.5 state loads. A run using none of it equals lazpy.5, frame for frame.
- **Exit gate:** all of that for the rows that ship, on both machines, the full suite on both, and speed within the spread of lazpy.5 with everything
  off.
- **Lanes:** one per patch, written in parallel, joined into one stack by the main session, **then one build per machine**. Host and Python follow,
  then tests. **Risks:** the largest phase by far; the may-drop list is its brake. Sleep messages are the least certain part, because Azahar never
  sends them.

### Phase 26 (laz-2600): viewers and live sessions
```python
emu.gpu.save_textures("sheet.png")       # every texture of the last frame, labelled
emu.gpu.depth_image()                    # and emu.voices.table(), emu.voices.stems("out/", frames=600)
```
Live sessions and the command line gain the features of 20-23 and 25 in one protocol change (8 to 9). Azahar's own texture dump and custom textures
are tested and documented, or listed as not working, within what phase 23's consult allows.
- **Out:** parts whose core row was dropped in 25, a window, a list of draw calls, editing textures in place.
- **Measure before its plan:** the rule from texture address to guest address (read libctru's memory mapping, then read back one known texture of the
  test app and compare its bytes); how many textures a real scene binds per frame; decode time without numpy.
- **Test idea:** each format decodes to the picture it was made from (the test app must gain one small texture per format); the depth image of the
  3D scene orders near and far correctly; stems of two voices add up to the full mix within rounding; each new live verb has one test; an old
  client works on a new session; a new verb on a protocol 8 session gives the restart text (`python/libazahar/_live_proto.py:43-50`).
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
4. **Closing the lid: the app stops itself until the lid opens, while the emulator keeps running.** So time and frames go on during the "sleep".
5. **Rewind keeps the SD folder with each state** by default, on disk in the working folder; leaving it out is the option for big SD folders.
6. **Unencrypted homebrew `.cia` files** come in, if the legal consult agrees; `STATUS.md` had put `.cia` out of scope.
7. **What phase 25 may drop** so that one core rebuild is enough: sleep messages, steps, GPU registers (and the depth image), lighter compression,
   cheats on and off, cycle counter, service call log.

## 6. Open rows that stay out

Each has its reason in `feature-gap-2.md`: Circle Pad Pro on the Old 3DS, high-resolution raw pixels, other screen layouts, the GPU command log,
setting the sample rate, a second memory path, other processes' memory, states between systems, a full instruction trace, `.ctm` movies, 3GX
plugins, a promised `ctypes` layer, wireless from the command line (`docs/USING.md:69`), and the platform and wireless lines of `STATUS.md`. Any of
them comes back when somebody asks.

## 7. What this project cannot do
The four "not possible" rows were checked again:

| What | Reason |
|---|---|
| Console keys, encrypted titles | Azahar refuses encrypted files, and this project never handles keys. |
| HOME Menu, system applets and apps | they need Nintendo's system files, which the project never uses; Azahar also refuses states with system modules loaded (AZ src/core/core.cpp:947-949) |
| Online services | off in libretro builds (AZ CMakeLists.txt:109-111), and they need real accounts |
| Cheats through libretro's own call | still an empty function (AZ src/citra_libretro/citra_libretro.cpp:750-752), but **no longer a limit**: phase 25 reaches the cheat engine directly |

And one that no emulator gives: real hardware timing. Frame budgets, core contention and sleep behaviour are proven on a console.

## 8. Revision 1: what each review finding changed

| Finding | What changed |
|---|---|
| 1 rewind refuses on our test app | the state with the SD is the default, `sd=False` the option, both tested (3.3, 21) |
| 2 POWER does not close an app | click plus close order, or the close order alone without `home=True`; test: the main loop ends (25) |
| 3 a closed lid stops the app | reworded (section 5, 25); the patch waits for the reply; tests for accept, refuse, wake |
| 4 muting by skipping changes the sound | mixed into a scratch buffer; both write-backs named; the unmute test added (3.8, 25) |
| 5 "frame N" promised too widely | random-bytes limit stated, held input stored, frame number with `k` above 0 defined (3.3, 21) |
| 6 rule 2 clashes with saved state | rule 2 reworded; table per control for loads and rewind (25) |
| 7 `mods=` escapes the app check | the host mixes a mods hash into both kinds of state; 23 is Python only again by its plan, rev 2; ABI 12 comes in 25 |
| 8 cube maps missed | noted in `GetTextureCube` too; a cube map in the test (3.7, 25) |
| 9 wrong state timings | recounted from every `host.log`; "light scene" named; in-memory states timed in 19 |
| 10 no legal consult | first step of 23, covers 26 |
| 11 phase 25 too big | one rebuild kept; must-have and may-drop lists, a rule for a dropped row, 37-67 h. Cheats on and off and the code-write fix, which the review did not place, are may-drop |
| 12 wording on encrypted files | section 7 and the recount changed |
| 13 libctru row already answered | removed; the rows on texture addresses and re-reading options moved to 26 and 25 |
| 14 no branch for "a code write does nothing" | the route through the breakpoint list (3.5, 22), a row in 25 |
| 15 protocol test the wrong way round | both directions tested (26) |
| 16 hours too low | 23 about 15, 22 now 11-15. The same basis was too thin for 20 and 21, so they rose too: 11-15 and 5-11 |
| 17 a failed load ends the emulator | said in 3.3, tested in 21 |
| 18 merge rules missing | written in 3.1; the test compares every field and the joined audio (20) |

Refused: none.
