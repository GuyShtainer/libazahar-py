# Phase 25 plan: one core rebuild (lazpy.6), ABI 12

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan, before its review |

Item laz-2500. Source: `docs/plans/roadmap-2.md` (phase 25 and 26 entries), `docs/research/option-and-texture-facts.md`. Build briefs are written after the review and its one revision.
**[C]** = read in the source this planning, **[I]** = concluded, not yet proven. `AZ` = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`, the source with our lazpy.5 patches in; line numbers are from there.
Host and Python line numbers are from branch `p20` at 62bd80b9; go by the function's name when they have moved.

**Exit gate:** every shipped row of section 1 passes its section 5 row on both machines; the full suite is green on both; with every control unused, lazpy.6 gives the same pictures, sound and frame counts as lazpy.5, and its speed lies inside lazpy.5's own spread; a lazpy.5 state loads on lazpy.6.
**Out:** a truly suspended console, fixed random bytes (roadmap), a POWER menu, the battery in percent (`mcu::HWC`), the lid notices of `srv:`.

## 1. What is in the rebuild
One patch file per part, in `core/patches/`. A part = its own new file `AZ/citra_libretro/lazpy/<part>.cpp` plus small marked edits. Leaving a part out = deleting its patch file; no other patch changes.

| Patch | Part | Rank | Patch point in `AZ` [C] | What the app sees through libctru |
|---|---|---|---|---|
| 0026 | base | must | `citra_libretro/CMakeLists.txt` (one glob for `lazpy/*.cpp`), `libretro.osx.def` (one line `_lazpy_*`) | nothing |
| 0027 | lid state, battery, charging | must | `core/hle/service/ptm/ptm.cpp`: `GetAdapterState` :31, `GetShellState` :41, `GetBatteryLevel` :49 (always full today), `GetBatteryChargeState` :59, `InstallInterfaces` :296 (no way in from outside today); `core/hle/kernel/shared_page.cpp`: `Handler::Handler` :67 | `PTMU_GetShellState`, `PTMU_GetBatteryLevel`, `PTMU_GetBatteryChargeState`, `PTMU_GetAdapterState`, battery byte of the shared page |
| 0028 | POWER | must | `core/hle/service/apt/applet_manager.cpp`: `InquireNotification` :533, `SendNotification` :547 | `aptMainLoop()` returns false; the app leaves by its own code |
| 0029 | voices | must | `audio_core/hle/hle.cpp`: `GenerateCurrentFrame` :421-427; getter in `audio_core/hle/source.h` | nothing: status, position and volume run on |
| 0030 | textures, physical memory | must | `video_core/rasterizer_cache/rasterizer_cache.h`: `GetTextureSurface` :564, `GetTextureCube` :628 (its six addresses, **before** the "new cube" test); `core/memory.cpp`: `GetPhysMemRegionInfo` :950, `GetPhysicalPointer` :996 | nothing |
| 0031 | drain without a save | must | `citra_libretro/citra_libretro.cpp`: `DrainAsyncOperations` :738 (static, so this export stays in that file) | nothing |
| 0032 | 3D slider while running | must | `core/hle/service/hid/hid.cpp`: `UpdatePadCallback` :154-156 reads `Settings::values.factor_3d` at each pad tick | `osGet3DSliderState` |
| 0033 | GPU registers | may drop | read only: `video_core/pica/regs_internal.h:19,41` (0x300 words) through `system.GPU().PicaCore()` | nothing |
| 0034 | steps | may drop | `ptm.cpp`: `GetPedometerState` :69, `GetStepHistory` :79, `GetTotalStepCount` :101 (always 0) | `PTMU_GetTotalStepCount`, step history, "counting" |
| 0035 | cycle counter | may drop | read only: `core/core_timing.h:277` `GetGlobalTicks` | nothing |
| 0036 | code writes take effect | may drop (phase 19 M6: a breakpoint added and removed does it today) | `citra_libretro.cpp`: `lazpy_write_memory` :915, then `System::InvalidateCacheRange` (`core/core.h:245`) only when the range lies in executable memory | the new instruction runs |
| 0037 | lighter in-memory states | may drop | `core/savestate.cpp`: `System::SaveStateBuffer` (compression level) | nothing |
| 0038 | cheats on and off | may drop | `core/cheats/cheats.h`: `GetCheats`, `SetEnabled` | the cheat stops writing |
| 0039 | service call log | may drop | `core/hle/kernel/ipc_debugger/recorder.h` through `kernel.h:347` | nothing |
| 0040 | sleep messages | may drop, **last** (Guy's own wish) | `apt.cpp`: `AppletUtility` :724, `ReplySleepQuery` :998, `ReplySleepNotificationComplete` :1010 (all stubs today) | `APTHOOK_ONSLEEP`, `APTHOOK_ONWAKEUP`, `aptSetSleepAllowed` |

**Drop order, first out first:** 0039, 0038, 0037, 0036, 0035, 0034, 0033, 0040. A part is dropped when its lane has used twice its hours, or its live row is still red after one fix round. A dropped part ships **no public name**, gets its own item in `4-not-started/`, and phase 26 loses only its reader. A must-have holds the build.
Host only, no patch: `azhost --help` (`host/azhost_main.c`, exit 0) and the sentence on encrypted files. The core's sentence comes out through `host/api.c:443`. The host replaces it with phase 23's text ("`<file>` is encrypted. libazahar runs unencrypted homebrew only."), so old cores are covered too.

### Calls
Export codes: 0 ok, -1 not running, -3 bad value, -4 a message still waits (POWER); count calls return the count. `row_words` is the caller's row length, so a later row may grow without a rebuild.

| Part | Core export (host wrapper = `azh_` + the same name) | Python | Errors besides `NeedsLazpyCore` |
|---|---|---|---|
| lid | `lazpy_lid_set(int open)`, `lazpy_lid_get()` | `emu.close_lid()`, `emu.open_lid()`, `emu.lid` → `"open"`/`"closed"` | `StateError` not running; a second close or open does nothing |
| battery | `lazpy_battery_set(int level, int charging, int adapter)` (-1 = the core's own), `lazpy_battery_get(int out[3])` | `emu.set_battery(level=None, *, charging=None, adapter=None)`; `emu.battery` → `Battery(level, charging, adapter)` | `ValueError`: level not 0..5 |
| POWER | `lazpy_power_press()` | `emu.press_power()` | `StateError`: lid closed, a press not yet answered, or the app has not reached `aptInit` |
| voices | `lazpy_voice_mask(uint32_t muted)`, `lazpy_voice_table(uint32_t *out, uint32_t row_words, uint32_t rows)` | `emu.voices.mute(*ids)`, `.unmute(*ids)` (none = all), `.solo(id)`, `.muted`, `.table()` → 24 `Voice` rows | `ValueError`: id not 0..23 |
| textures | `lazpy_tex_watch(int on)`, `lazpy_tex_frame()`, `lazpy_tex_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)` | `emu.gpu.watch(on=True)`, `emu.gpu.textures()` → tuple of `Texture` | `StateError`: not watched |
| physical read | `lazpy_read_phys(uint32_t addr, void *out, uint32_t len)` | `emu.gpu.read(addr, size)` | `ValueError`: range not inside one memory region |
| drain | `lazpy_drain()` (-2 = not finished in 5 s) | none; used inside the host | |
| slider | `lazpy_slider(int percent)` (-1 = the option's value) | `emu.set_slider(value)`, `emu.slider`, 0.0..1.0 | `ValueError` |
| registers | `lazpy_gpu_regs(uint32_t *out, uint32_t first, uint32_t count)` | `emu.gpu.registers()` → 768 ints | |
| steps | `lazpy_steps(int32_t total, int32_t per_hour)` (-1 = the core's own) | `emu.set_steps(total, *, per_hour=0)` | `ValueError`: negative |
| cycles | `lazpy_cycles(uint64_t *out)` | `emu.cycles` → int; 268,111,856 a second | |
| code writes | none, the old write call | none; `emu.memory` writes | |
| lighter states | `lazpy_state_level(int level)` | none; the host sets it for in-memory states only | |
| cheats | `lazpy_cheat_count()`, `lazpy_cheat_get(int i, char *name, uint32_t max, int *on)`, `lazpy_cheat_set(int i, int on)` | `emu.cheats` → names; `emu.cheats[name].enabled = False` | `KeyError` |
| call log | `lazpy_calls_watch(int on)`, `lazpy_calls_take(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)` | `emu.ipc_log(start=True)` or `stop=True`; `emu.ipc_log()` → the rows since the last call | `StateError`: not started |
| sleep | none; the lid calls send the messages | none | |

### Rules that decide the hard cases
- **Sleep keeps no data of its own**; all of it follows from two things that states already save: the lid flag and the app's message slot [C].
  Close: lid flag off, `SleepQuery` into the app's slot. The app accepts: `SleepAccepted`. It refuses: nothing. `AppletUtility` command 4 with the lid closed (this is what `aptSetSleepAllowed(true)` calls): `SleepQuery` again.
  Open: a query still unread becomes `SleepCancelledByOpen`, else `SleepAwake`. A waiting POWER or closing message is never overwritten. So a state saved asleep wakes in a fresh instance by `open_lid()` [I].
- Frames go on while the app sleeps, because only the app waits. USING says that a console stops there.
- **POWER:** started with `home=True`: `PowerButtonClick`; when the app reads it and no real HOME Menu is registered, the patch puts `OrderToClose` behind it, since libctru answers a click by asking for HOME and would hang [C]. Without `home`: `OrderToClose` only. The run ends as a guest exit.
- **A muted voice** is mixed into a scratch buffer, not skipped: `Source::MixInto` (`source.cpp:28-62`) also moves the volume ramp, so skipping it would change the sound after an unmute [C].
- **Texture rows** (kind, cube face, address, width, height, format, levels, stride, uses) are kept once each, at most 1024 per frame, with a count of the dropped ones. The hook is one null-pointer test when off. While on, the host calls `lazpy_tex_frame()` before each `retro_run`; a frame that drew nothing keeps the last list. `read` first flushes the GPU's copy of that range; it gives the memory **now**, not at draw time.
- **After a load** (file or in-memory) lid, POWER and sleep have the state's value; battery, charging, adapter, steps, slider, voice mask, cheats and both watches keep the caller's value; a control never used has the state's. **After `reset()`** the lid is open and no message waits; the rest as after a load.
  The host keeps the caller's values and sends them again (`azh__controls_reapply()`) after a good load or reset, before the next frame. Cheats need nothing: the core keeps its list [C].

## 2. ABI 12 and the patch stack
- `AZH_ABI_VERSION` 11 → 12 (`host/azhost.h:10`, `python/libazahar/_abi.py`, layout rows in `host/api.c`). Host and Python of different ABI refuse each other as today.
- New `host/controls.c` (binding, kept values, re-send) and `host/controlsev.c` (pure: range checks, row decoding, value table). Each part is bound on its own, as in `host/core.c:106-120`: none / all / half exported (= refuse the core). The bind sends every value once as "not set".

| Core | Host + Python | Result |
|---|---|---|
| lazpy.5 or stock | new | all works as before; only the new calls raise `NeedsLazpyCore` "... needs core lazpy.6". Decided by exports, never by the version text |
| lazpy.6 | old | an old host does not know the suffix and refuses with its version text; `any_core` lets it run, extra exports are ignored [C `host/version.c`] |
| lazpy.6 without a dropped part | new | that part has no Python name |

- **Old states:** nothing is added to what a state holds, the Azahar revision stays, `AZH_STATE_META_ABI` stays 3. So lazpy.5 states should load on lazpy.6 and back [I; row L6 proves it]. If they do not, USING says so.
- **Drain:** `host/state.c:499` and `:700` call `lazpy_drain()` where they call `retro_serialize_size` today; without the export they stay as they are. `:282` and `:638` (saves) do not change. Gain measured in step H3.
- **Version:** patch 0005 `-lazpy.6`, `LAZPY_REV=6` in `core/PIN` and `core/PIN-nokeys`, `host/pins.h:10-12`, `core/README.md:10,23`. Each patch puts its "Modified by libazahar-py, 2026: patch 00NN" line into every file it touches first.
- The live protocol stays 8; live verbs and command line flags come in phase 26 in one change.

**What phase 26 gets, so that it needs no second rebuild:**
- save textures as pictures, cube faces too: `lazpy_tex_list` + `lazpy_read_phys`;
- depth picture: `lazpy_gpu_regs` (address, format, size) + `lazpy_read_phys`; lost only if 0033 is dropped;
- voice table, and one sound file per voice: `lazpy_voice_table`; in-memory state + `solo` + one replay per voice;
- live verbs for lid, battery, POWER, slider, steps, cheats, voices: the ABI 12 calls; call log and cycle count: 0039, 0035 if shipped.

The review should test this list first: a wrong row here is the one mistake that costs another rebuild.

## 3. Steps
Core steps edit their own copy of the patched source and hand in one patch file each. **Fault patch:** `core/patches-dev/9999-faults.patch` (dev builds only, outside the folder the release build reads) turns on one planted fault by `LAZPY_FAULT=<step>`, so all core faults need one extra build. The release check refuses a core that contains the text `LAZPY_FAULT`.

| Step | Work and anchors | Test | Planted fault → red |
|---|---|---|---|
| K0 | 0026, version bump, one empty export; the `LAZPY_FAULT` check in `tests/gate_f2.py`; full dev build. Proves the glob and the wildcard [I] | `nm` lists the export; core reports `-lazpy.6` | remove the wildcard: the export is missing |
| K1 | 0027, 0028: getter for the PTM module, own values, POWER messages | L1, L2, L3 | battery fixed at full; no `OrderToClose` after the click |
| K2 | 0029: scratch mix, table row of 24 words (fields of `Source::state`) | L4 | a muted voice skips `MixInto` |
| K3 | 0030, 0033: hook, lists, region check, flush | L5 | the cube hook sits inside `if (new_surface)` |
| K4 | 0031, 0032, 0034, 0035, 0036: five small patches | L1; H3 for the drain | no cache call after a code write |
| K5 | 0040 | L1, L2 | command 4 stays a stub |
| K6 | 0037, 0038, 0039. 0037 starts with a measurement at levels 1, -1, -3: kept only if a save is at least 30 % faster and at most 1.5 times as large | L1 | the cheat switch does nothing |
| H1 | `controlsev.c` and its host tests | H rows | level 6 accepted; row decoding off by one word |
| H2 | `controls.c`, `core.c` binding, ABI rows, re-send after load and reset, `--help`, encrypted text | H rows, L1, L6 | no re-send after a load |
| H3 | drain in `state.c`; measure 20 in-memory loads before and after | existing `test_raw_state_live.py` | drain returns at once without draining |
| P1 | new `python/libazahar/_controls.py` (Battery, Voice, Texture, `voices`, `gpu`, `cheats`, `ipc_log`) | P rows | battery `None` sent as 0 |
| P2 | wiring in `emulator.py` (`_boot` :593, `load_state` :1196, `load_raw_state` :1220, `reset` :1238). Each control calls `_split.changed("<kind>", args)`, refuses inside callbacks and in a wireless group as `set_camera` :1281 does | P rows | `changed` left out for the lid |
| P3 | rewind (phase 21): the kinds join its poke list, and `back()` first sets each control to its value at the point. Waits until phase 21 is merged | P3 | the slider kind is left out |
| T1 | test apps, section 4 | host tests of the app | row format changed |

### Lanes
| Lane | Steps | Model | May touch | Starts after |
|---|---|---|---|---|
| A | K0 | sonnet | `core/`, `host/pins.h`, `tests/gate_f2.py` | revision |
| B | K1, then K5 | sonnet | patches 0027, 0028, 0040 | A |
| C | K2 | sonnet | 0029 | A |
| D | K3 | sonnet | 0030, 0033 | A |
| E | K4, then K6 | sonnet | 0031, 0032, 0034-0039 | A |
| F | H1, H2, H3 | sonnet | `host/`, `tests/host/`, `tests/hostfake/`, `_abi.py` | revision (signatures are fixed above) |
| G | P1, then P2 | sonnet | `_controls.py`, its tests | F's header |
| H | T1 | sonnet | `testapp/`, `testapp-tone/` | revision |
| I | live rows L1-L5, written against section 1 | sonnet | `tests/python/test_p25_live.py` | G, H |

- B to E run side by side, each about 100 calls or fewer. They do not build a core: each checks its files with the compiler's syntax-only run, with the flags of A's build tree [I]. Patches that touch the same file (`ptm.cpp`: 0027, 0034; `citra_libretro.cpp`: 0031, 0036) must not share context lines; A marks a place for each.
- **Main session wires:** `emulator.py`, `__init__.py`, `Makefile`, `core/README.md`, the joined patch stack (`patch --fuzz 0` in name order, then once more with each may-drop patch left out: seconds, no build), docs, records.
- **Core builds:** 1 full dev build on the Mac (lane A; up to 27 min, about 1 GB); 1 incremental after the join, 1 with the fault patch, 1 per fix round; then **2 release builds**: Mac `tools/build-core.sh --detach`, and Windows on the PC (`tools/pc/devcore-win64.sh`; under 30 min by the record of 2026-12-22). Which of the two Windows builds a release ships (PC or the hosted recipe, limit 240 min) is the release's question, not this phase's. The Linux recipe gets only the version bump.
- Order: review → revision → A, F, H → B, C, D, E → join → G → I → fault run → Mac release build and gates → PC build and gates → as-built review.

## 4. Test apps
| App | Change | Default behaviour |
|---|---|---|
| `testapp` | `source/control.c`: key `sys=N`: log every N frames shell, battery, charging, adapter, steps, slider, shared-page battery; key `sys_refuse=1`: `aptSetSleepAllowed(false)`. `source/hooks.c` `on_apt` :134: also log sleep, wake, exit, and hook it for `sys=N` too (today only with `home=2`). One function `sys_answer()` returning a constant, called and logged each N frames (code write) | unchanged without the keys |
| `testapp/source/scene3d.c` | key `cube=1`: one cube-mapped quad, six 8×8 faces of one colour each, drawn every frame | unchanged |
| `testapp-tone` | control file `sdmc:/tone/control.txt` with `voices=2`: channel 1 plays 880 Hz, channel 0 changes its volume at a fixed frame | one voice, as `test_audio_live.py` needs |

No new app, no picture or sound from outside.

## 5. Test plan
Quickest state: each boot saves one in-memory state when the app is ready, and every later line of the row starts from it. States that a row reaches are kept with their recipe (`runs/p25/states/`, one map file).

**Without an emulator** (`tests/host/`, `tests/hostfake/` and fast Python tests, seconds)

| Row | Behaviour | Input | Tool and pass |
|---|---|---|---|
| H1 | bad values never reach the core | one value past each end per control | host test: error code, no core call counted |
| H2 | old core and half-exported core | a table of found names: none, all, one missing | host test of the bind rule: needs lazpy.6 / ok / core refused |
| H3 | values are sent again after a load, unused ones are not | battery and slider set, then `reapply` on a recording stub | host test: exactly those two calls |
| H4 | encrypted file text | the core's sentence as input | host test: our sentence, without the core's words |
| P1 | each Python call sends the right request; `None` means "leave" | fake emulator, one call each | pytest: request list equal |
| P2 | refusals inside a callback, in a group, after close | one control for each of the three gates | pytest: the named error |
| P3 | rewind repeats a control at its frame, and `back()` past it undoes it | fake emulator: lid at frame 10, slider at 20, `back(15)` | pytest: replay order; slider at its old value |

**Live**, one new file `test_p25_live.py`, each row one boot

| Row | Behaviour | Input | Pass |
|---|---|---|---|
| L1 | the app sees every system value; code write; cheat off; call log; cycles; close lid, app accepts, a state is saved asleep, open lid wakes it | `testapp`, `sys=2`; one value each, different from the core's own; a load of the ready state; a reset | the app's log rows equal the values; after the load, battery and slider stay and the lid is open; `ONSLEEP` then `ONWAKEUP` in the log; `sys_answer` logs the new constant; cycles grow by one frame's worth per frame, ±1 % |
| L2 | a state saved asleep wakes in a fresh instance; an app that refuses; POWER without `home` | L1's state; `open_lid()`; then `sys_refuse=1` + `reset()`, close, open; then `press_power()` | `ONWAKEUP`; no `ONSLEEP` in the refusing run and it goes on; guest exit |
| L3 | POWER with `home=True` | `testapp`, `press_power()` | guest exit within 60 frames, no hang |
| L4 | mute one of two voices; mute, volume change, unmute | `testapp-tone`, `voices=2`, three replays of 60 frames from one in-memory state | muted run: 880 Hz gone, 440 Hz there (Goertzel over the recording); third run: samples after the unmute equal the never-muted run's; table shows two voices on |
| L5 | textures, cube map, physical read, registers | `testapp` 3D scene with `cube=1`, watch on, frames N and N+5 | both lists hold the 2D texture and six cube faces with their sizes; the bytes read of one face are its colour; the registers name the drawn size |
| L6 | old states, old core, same run | existing `test_state_cores_live.py` with lazpy.5 as the old core, plus one line: `close_lid()` there raises `NeedsLazpyCore` and the run goes on | same digest in both directions |

Then, not new: `test_exact_inputs_live.py`, the full suite, `tools/speed_table.py` lazpy.5 against lazpy.6 (quiet machine, 5 rounds, all controls off; a moving scene). Faults: L1-L5 once more on the fault build, each must be red (Mac only; L1 serves K4, K5 and K6, L2 and L3 serve K1).
**Emulator boots:** 5 new per machine (L1-L5); 7 on the Mac for the core faults (K1 has two, K2 to K6 one each); L6 and the full suite boot what they boot today. No time measured.

**Size.** Too narrow? Every shipped part has one live row through a real app (the drain and the lighter states: the existing in-memory state test), and the two rows most likely to break (asleep in a state, volume ramp) are proven by comparison, not by looking. Not covered: apps that do not use libctru, shadow textures, a list over 1024 rows (host test only). Overkill? L1 packs nine parts into one boot instead of nine boots; no part has a second input; no screenshot is taken, because log rows and bytes say more. Too edge-heavy? The refusing app and the state saved asleep are rare but run other code and are asked for by the roadmap; they share one boot.
**Only a real console proves:** that a closed lid suspends everything and when, what POWER really shows, how the battery bars fall, how soon the messages arrive. The docs call these controls "what the app is told", not "what a console does".

## 6. Docs, gates, hours, risks
**Docs.** `docs/USING.md`: new section "System controls" (lid, battery, POWER, slider, steps, what survives a load), new section "Voices, textures, GPU memory"; 12a and 12d (a code write now takes effect on lazpy.6; add and remove a breakpoint on older cores); 11 and 16 (two cores); 14a (cheats on and off); 17; 20 (API). `STATUS.md`, `README.md` feature lines, `core/README.md` (patch list, how to leave one out), `docs/research/option-and-texture-facts.md` (what the build proved).
**Gates, Mac:** `make check && make && make test-version`; `make test-host`; `make "build/mic-gate"`; under `sh tools/maclock.sh wait p25`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`; `tests/gate_c.py`; `tests/gate_f2.py --ours ... --stock ...`.
**Gates, PC:** the native build's own checks; the fast tests; `test_p25_live.py`; the full suite with `tools/skips_check.py`.
**Records:** `python3 -I tools/docs_check.py`, `mkmap.py`, `mkprogress.py`, `status_check.py --strict-handoff`, `map_check.py`.

**Hours** (basis `docs/hours.tsv`, agent and main hours added up, not clock time): core lanes A-E 3.5-8 (earlier patch lanes 0.46-2.34 each); host, Python, test apps, live rows F-I 2-6 (lanes of phases 16 and 19-23); reviews and revision 0.4-0.8 (0.13-0.17 per review); builds, joins, gates, PC, records 2-5 (core rehearsal 0.62, PC blocks 0.34-0.50). **Sum 8-20; only the must-haves 5-13** [I].
The roadmap's 37-67 h came from phases 13 and 16 (22.8 h and 33.6 h for four or five patches). If lanes A and B together pass 5 h, use the roadmap's number again and start dropping.

**Risks**
1. The glob or the export wildcard does not work: lane A finds it first; then each patch adds its own lines, and dropping a part means fixing the lists by hand.
2. Two patches meet in one file: the join tries every "one left out" stack before a build is spent.
3. The hooks cost speed when off: `speed_table.py` decides; the texture hook is the first suspect.
4. `lazpy_read_phys` flushes the GPU: the call comes between frames on the core's thread, never inside a callback.
5. Sleep hangs an app that polls the lid by itself: `open_lid()` always sends a message; L1 and L2 watch the frame count of the app's log.
6. Phases 20-23 are still merging into `emulator.py`: only the main session edits it, after they are in.

**Upstream Azahar might take:** the sleep and POWER messages, lid and battery values, cache clearing after a debugger's code write. Each would be a separate small change under their rules; nothing is sent without Guy.

**Choices Guy may flip** (the recommended one is planned)
1. Sleep is only "the app is told": frames go on. Other way: `run()` stops while the lid is closed; closer to a console, but scripts would hang.
2. POWER closes the app directly. Other way: imitate the POWER menu; no source to copy its behaviour from.
3. Battery, steps and slider keep the caller's value after a load. Other way: the state's value; then a test must set them again after every load.
4. `emu.gpu.watch()` must be switched on. Other way: always on; costs a little speed for everybody.
5. The six small parts (0034-0039) are in. Leaving them out now saves about 1.5-4 h; adding one later costs a new core.
