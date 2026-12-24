# Phase 25 plan: one core rebuild (lazpy.6), ABI 12

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan |
| 2 | 2026-12-24 | planner (opus) | after `docs/reviews/p25-review.md`: one export list, four parts cut, sleep rule rewritten, rows defined, early PC build |

Item laz-2500. Source: `docs/plans/roadmap-2.md` (phases 25 and 26), `docs/research/option-and-texture-facts.md`. Lane briefs: `docs/briefs/p25-lanes.md`.
**[C]** = read in the source, **[I]** = concluded, not run. `AZ` = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src` (Azahar with our lazpy.5 patches). `apt.c` = libctru `source/services/apt.c`.

**Exit gate:** every shipped part passes its section 5 row on both machines; the full suite is green on both; with every control unused, lazpy.6 gives the same pictures, sound and frame counts as lazpy.5 and its speed lies inside lazpy.5's own spread; a lazpy.5 state loads on lazpy.6.
**Out:** a truly suspended console, a POWER menu, the battery in percent (`mcu::HWC`), the lid notices of `srv:`, and the cut parts:
- 0033 GPU registers: the render target rows of 0030 serve the depth picture; the registers alone show only the last draw.
- 0036 code writes in the core: the host does it (step H4), on lazpy.4 and lazpy.5 too.
- 0037 lighter in-memory states: no phase waits for it, and its gain is not measured.
- 0039 service call log: own row format, own reader, and no viewer of phase 26 uses it.

## 1. What is in the rebuild
One patch file per part in `core/patches/`; the gaps in the numbers stay. A part = its own `AZ/citra_libretro/lazpy/<part>.cpp` plus small edits.

| Patch | Part | Rank | Edits in `AZ` [C] | The app sees it through |
|---|---|---|---|---|
| 0026 | base | must | `citra_libretro/CMakeLists.txt` :18-24 (glob `lazpy/*.cpp`, `CONFIGURE_DEPENDS`); `libretro.osx.def` (lines made from `core/EXPORTS`); `lazpy/hooks.h`, `hooks.cpp`, `fault.h`; `applet_manager.cpp/.h` (hook after `InquireNotification` :532, access to the Application slot); the "Modified by" lines of **all** parts | nothing |
| 0027 | lid, battery, charging, adapter | must | `core/hle/service/ptm/ptm.cpp` :31, :41, :49, :59; `ptm.h` accessor | `PTMU_GetShellState`, `GetBatteryLevel`, `GetBatteryChargeState`, `GetAdapterState`; shared page |
| 0028 | POWER | must | none (fills a hook of 0026) | `aptMainLoop()` returns false |
| 0029 | voices | must | `audio_core/hle/hle.cpp` :417-427; `source.h/.cpp` (`MixInto` :28) | nothing: position and volume run on |
| 0030 | textures, targets, physical read | must | `video_core/rasterizer_cache/rasterizer_cache.h` :555, :628, :712; `BindShadowCube` in `vk_rasterizer.cpp` :740 and `gl_rasterizer.cpp` :754 | nothing |
| 0031 | drain without a save | must | `citra_libretro/citra_libretro.cpp` after :761 | nothing |
| 0032 | 3D slider while running | must | none (sets `Settings::values.factor_3d`, read at each pad tick) | `osGet3DSliderState` |
| 0034 | steps | may drop | `ptm.cpp` :69, :79, :101 | `PTMU_GetTotalStepCount`, history, "counting" |
| 0035 | cycle counter | may drop | none (reads `core/core_timing.h:277`) | nothing |
| 0038 | cheats on and off | may drop | none (`core/cheats/cheats.h`) | the cheat stops writing |
| 0040 | sleep messages | may drop, **last** (Guy's own wish) | `apt.cpp` :724, :998, :1010 (stubs today); `applet_manager.cpp` :1772 (HOME) | `APTHOOK_ONSLEEP`, `APTHOOK_ONWAKEUP`, `aptSetSleepAllowed` |

**One export list:** `core/EXPORTS`, one `part name` per line: the 21 old names (part `old`) and 18 new ones, 39 in all. `tools/core_exports.py --patch` writes the `.def` lines of 0026 from it, `--check` compares. The three build scripts, `devcore-win64.sh`, `gate_f2.py`, `gate_f2_pe.py` and `release_check.py` take names and count from it. No wildcard: a Windows `.def` takes names only.

**Drop order, first out first:** 0038, 0035, 0034, 0040. A part goes when its lane has used twice its hours or its live test is still red after one fix round. It then ships no public name and gets an item in `4-not-started/`. A must-have holds the build. To drop:

| Part | Patch file and `core/EXPORTS` lines | Host row in `controls.c` | Python name | Tests | USING paragraph |
|---|---|---|---|---|---|
| cheats | 0038, `cheat` (3) | cheat | `emu.cheats` | `test_l1_cheat` | 14a |
| cycles | 0035, `cycles` (1) | cycles | `emu.cycles` | `test_l1_cycles` | Cycle count |
| steps | 0034, `steps` (1) | steps | `emu.set_steps` | `test_l1_steps` | Steps |
| sleep | 0040, none | none | none (`close_lid` then only sets the flag) | `test_l1_sleep`, `test_l2_asleep_state`, `test_l2_allow_again`, `test_l4_after_sleep` | Sleep |

Each patch carries its own planted fault as one line, `LAZPY_FAULT("name")`: plain `false` unless `lazpy/fault.h` is switched to 1, which only the fault build does. The gates refuse a core that contains the text `LAZPY_FAULT`.

### Calls
Codes: 0 ok, -1 not running (or no such data), -2 drain not finished in 5 s, -3 bad value, -4 a message still waits, -5 stopped by the debugger, -6 software renderer. Count calls return the count. `row_words` lets an old host read a newer core's longer row; new columns need a new core.

| Part | Core export `lazpy_...` (host: `azh_...`) | Python | Errors besides `NeedsLazpyCore` |
|---|---|---|---|
| lid | `lid_set(int open)`, `lid_get()` | `emu.close_lid()`, `emu.open_lid()`, `emu.lid` → `"open"`/`"closed"` | `StateError` not running; a second close or open does nothing |
| battery | `battery_set(int level, int charging, int adapter)` (-1 = leave), `battery_get(int out[3])` | `emu.set_battery(level=None, *, charging=None, adapter=None)`; `emu.battery` → `Battery(level, charging, adapter)` | `ValueError`: level not 0..5 |
| POWER | `power_press()` | `emu.press_power()` | `StateError`: lid closed, an unread message, or the app has not reached `aptInit` |
| voices | `voice_mask(uint32_t muted)`, `voice_table(uint32_t *out, uint32_t row_words, uint32_t rows)` | `emu.voices.mute(*ids)`, `.unmute(*ids)` (none = all), `.solo(id)`, `.muted`, `.table()` → 24 `Voice` | `ValueError`: id not 0..23; `StateError`: not the HLE sound |
| textures | `tex_watch(int on)`, `tex_frame()`, `tex_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)` | `emu.gpu.watch(on=True)`, `emu.gpu.textures()` and `emu.gpu.targets()` → tuples of `Texture`, `Target` | `StateError`: not watched, or the software renderer |
| physical read | `read_phys(uint32_t addr, void *out, uint32_t len)` | `emu.gpu.read(addr, size)` | `ValueError`: not inside one memory region |
| drain | `drain()` | none | |
| slider | `slider(int percent)` (-1 = the option's value) | `emu.set_slider(value)`, `emu.slider`, 0.0..1.0 | `ValueError` |
| steps | `steps(int32_t total, int32_t per_hour)` (-1 = the core's own) | `emu.set_steps(total, *, per_hour=0)` | `ValueError`: negative |
| cycles | `cycles(uint64_t *out)` | `emu.cycles` → int; 268,111,856 a second | |
| cheats | `cheat_count()`, `cheat_get(int i, char *name, uint32_t max, int *on)`, `cheat_set(int i, int on)` | `emu.cheats` → names; `emu.cheats[name or index].enabled = False` (first of that name) | `KeyError`, `IndexError` |

**Voice row, 40 words** (`Source::state`, `source.h:123-170`): 0 enabled, 1 sync count, 2 format, 3 mono/stereo, 4 looping, 5-16 gains (3 mixes of 4, float bits), 17 rate (float bits), 18 interpolation, 19 sample number, 20 buffer address, 21 buffer length, 22 buffer id, 23 queue length, 24-31 the 16 ADPCM coefficients (two per word, first one low), 32 the ADPCM decoder's `yn1` (low) and `yn2`, 33 last buffer id, 34-39 zero. The start values `adpcm_ps`/`adpcm_yn` are not kept for the current buffer [C]; a reader starts from 0 and takes the scale from the data's first byte.

**Texture row, 16 words:** 0 kind (0 2D, 1 cube face, 2 shadow, 3 colour target, 4 depth target), 1 cube face 1..6 (+X −X +Y −Y +Z −Z) or 0, 2 physical address, 3 width, 4 height, 5 format (numbering of its kind), 6 levels, 7 stride in pixels, 8 uses, 9 bit 0 = flipped, 10 viewport left | bottom << 16, 11 viewport width | height << 16 (targets, last draw), 12-15 zero.

### Rules that decide the hard cases
- **Sleep is one pure function** (lid, unread message, event → new message) on the Application slot. Nothing new is saved: lid flag and slot are in states already [C].

| Event | Lid | Unread message | New message |
|---|---|---|---|
| lid closes, or `AppletUtility` command 4 | closed | none | `SleepQuery` |
| lid opens | open | none, `SleepQuery`, `SleepAccepted` | `SleepAwake` |
| app replies ACCEPT | closed | none, `SleepQuery` | `SleepAccepted` |
| `ReplySleepNotificationComplete` | open | any | `SleepAwake` |
| app has read a message other than `None`, `SleepQuery`, `SleepAccepted` | closed | none | `SleepQuery` |
| anything else (ACCEPT with the lid open, REJECT, LATER) | | | unchanged |

- `SleepCancelledByOpen` is never sent: libctru only clears a flag on it (`apt.c:577-580`) and does not wake an app that already sleeps; `SleepAwake` does both (`apt.c:591-603`).
- An unread `SleepAwake` is not replaced: HOME is tried again at the next button tick, `press_power()` returns -4. HOME with the lid closed waits for the lid.
- Lid, POWER and sleep messages go to the **Application slot**, not to the active one: an open software keyboard would swallow them.
- Frames go on while the app sleeps, because only the app waits. USING says that a console stops there.
- **POWER:** with `home=True` `PowerButtonClick`; when the app has read it and no real HOME Menu is registered, `OrderToClose` follows, since libctru answers a click by asking for HOME and would hang [C]. Without `home`: `OrderToClose` only. The run ends as a guest exit.
- **Battery has one store, the shared page** (saved in states): the setter writes the page, PTM reads it. Defaults equal today's (full, charging, adapter) [C].
- **A muted voice** is mixed into a scratch buffer, not skipped: `MixInto` also moves the volume ramp.
- **Lists:** one null test per hook when off; a small hash; at most 1024 rows a frame plus a count of the dropped ones; order = first use. While on, the host calls `tex_frame()` before each `retro_run`; a frame that drew nothing keeps the last list. `read` flushes the GPU's copy first and gives the memory **now**, not at draw time.
- **After a load** lid and messages have the state's value; battery, slider, steps, voice mask, cheats and watch keep the caller's. Never set: battery is the state's; steps are in no state. **After `reset()`** the lid is open and no message waits; the rest as after a load. The host keeps the caller's values and sends them again (`azh__controls_reapply()`) before the next frame. Options cannot change while running (`host/env.c:187`, `host/api.c:420`), so nothing else overwrites the slider.
- **No part registers a CoreTiming event:** event names are part of a state.

## 2. ABI 12 and old versions
- `AZH_ABI_VERSION` 11 → 12 (`host/azhost.h:10`, `host/api.c`, `_abi.py`). New `host/controls.c` (binding, kept values, re-send) and `host/controlsev.c` (pure: ranges, row decoding, code range). Each part binds alone: all names / none / half (= core refused), as `host/core.c:106-120` does.

| Core | Host + Python | Result |
|---|---|---|
| lazpy.5 or stock | new | all works as before; only the new calls raise `NeedsLazpyCore` "... needs core lazpy.6". Decided by exports, never by the version text |
| lazpy.6 | old | refused by its version text; `any_core` lets it run, extra exports are ignored [C `host/version.c`] |

- **States:** nothing is added, `AZH_STATE_META_ABI` stays 3, so they should pass both ways [I; L6]. USING: a state saved asleep and loaded on lazpy.5 cannot be woken.
- **Drain:** `host/state.c:499` and `:700` call `lazpy_drain()` instead of `retro_serialize_size`; -5 gives "the guest is stopped: run on first". Without the export they stay as they are; the saves (`:282`, `:638`) do not change.
- **Version:** patch 0005 `-lazpy.6`, `LAZPY_REV=6` in both PIN files, `host/pins.h`, `RELEASE_REV`. The live protocol stays 8; live verbs come in phase 26.

**What phase 26 gets, so that it needs no second rebuild:** textures as pictures: `tex_list` + `read_phys`. Depth picture: the depth-target rows of `tex_list` + `read_phys`. Voice table and samples: `voice_table` + `read_phys`; one sound file per voice: in-memory state + `solo` + one replay each. Live verbs: the ABI 12 calls.

## 3. Steps

| Step | Work | Test | Planted fault → red |
|---|---|---|---|
| K0 | 0026, `core/EXPORTS` and its readers, version, full Mac dev build | `nm`: exactly the listed names; core says `-lazpy.6` | one name missing from `core/EXPORTS` |
| K1 | 0027, 0028 | L1, L2, L3 | `battery`: always full → `test_l1_battery`; `power`: no `OrderToClose` after the click → L3 |
| K2 | 0029 | L4 | `mix`: a muted voice skips `MixInto` → `test_l4_ramp` |
| K3 | 0030 | L5 | `cube`: faces of a known cube are not listed → `test_l5_list` |
| K4 | 0031, 0032, 0034, 0035, 0038 | L1; drain: `test_raw_state_live.py` | `slider`: stays at the option's value → `test_l1_slider`; `cheat`: switch ignored → `test_l1_cheat` |
| K5 | 0040 and its table test | H5, L1, L2 | `accept`: reply ignored → `test_l1_sleep`; `allow`: command 4 stays a stub → `test_l2_allow_again` |
| H1 | `controlsev.c` | H1, H4, H6 | level 6 accepted; row decoding off by one word |
| H2 | `controls.c`, binding, re-send, ABI rows, `azhost --help` (exit 0), encrypted text (`host/api.c:443`: "`<file>` is encrypted. libazahar runs unencrypted homebrew only.") | H2, H3, H4 | no re-send after a load |
| H3 | drain in `state.c`; 20 in-memory loads timed before and after (lane I) | `test_raw_state_live.py` | drain returns at once without draining |
| H4 | **code writes take effect:** after a good `azh_write` that touches the program's code, one `lazpy_break(2, 0xFFFFFFFC)`: removing an address that is not listed still clears the translated code of every core, and leaves the user's breakpoints [C `lazpy_debug.cpp:236-261`]. Code range from the app file's header; data writes clear nothing | H6, `test_l1_code_write` | the range test always says no → `test_l1_code_write` |
| P1 | `python/libazahar/_controls.py` and the worker's requests | P1 | battery `None` sent as 0 |
| P2 | `emulator.py`: names, `_split.changed`, refusals in callbacks and groups | P2 | `changed` left out for the lid |
| P3 | rewind (phase 21): the kinds join its list; `back()` first sets each control to its value at that point | P3 | the slider kind left out |
| T1 | test apps, section 4 | host tests of the app | a log row's format changed |

| Lane | Steps | Files | Starts |
|---|---|---|---|
| A | K0 | `core/`, `tools/` build scripts, `gate_f2*.py`, `release_check.py`, `conftest.py` | now, from main |
| F | H1-H4 | `host/` (with `pins.h`), `tests/host/`, `tests/hostfake/`, `_abi.py` | now, from main |
| H | T1 | `testapp/`, `testapp-tone/` | now, from main |
| B / C / D / E | K1+K5 / K2 / K3 / K4 | their patch files | after A, side by side |
| G | P1 | `_controls.py`, `_worker.py`, its test | after F, on phases 20+22+23 joined |
| I | L1-L6 | `test_p25_live.py`, `test_state_cores_live.py` | after G, H and the join |
| main | join, P2, P3, `__init__.py`, docs, builds, gates | | |

All lanes sonnet, about 100 calls or fewer. Phases 20, 22 and 23 touch neither `core/`, `host/` nor the test apps [C], so A to F and H run beside their merges.
**Order:** A, F, H → B, C, D, E → **join** (add the new names to `core/EXPORTS`, `core_exports.py --patch`, all patches at `--fuzz 0`, then once more without each may-drop part: seconds) → Mac incremental build and **PC dev build** → G and P2 (may start earlier) → I → fault run (Mac) → Mac release build and gates → PC release build and gates → P3 when phase 21 is in → as-built review.
**Builds:** Mac 1 full dev (up to 27 min, about 1 GB), 1 incremental after the join, 1 for the faults, 1 per fix round, 1 release; PC 1 dev, 1 release (under 30 min each). The Linux recipe gets the export list and the version; it is built when a release needs it.

## 4. Test apps
| App | Change; without the keys nothing changes |
|---|---|
| `testapp` | `sys=N`: every N frames log shell, battery, charging, adapter, steps, slider, the page's battery and `sys_answer()` (`noinline`, returns a constant); also log sleep, wake, exit. `sys_refuse=1`: `aptSetSleepAllowed(false)`; `sys_allow_at=N`: true again at frame N. `cube=1`: one cube-mapped quad, six 8×8 faces of one colour each |
| `testapp-tone` | `sdmc:/tone/control.txt` with `voices=2`: channel 1 plays 880 Hz, channel 0 changes its volume at a fixed frame |

## 5. Test plan
Each boot saves one in-memory state when the app is ready; every later part starts from it. The state saved asleep is kept with its recipe in `runs/p25/states/`.

**Without an emulator** (seconds)

| Row | Behaviour | Input | Tool and pass |
|---|---|---|---|
| H1 | bad values never reach the core | one value past the end per kind of check: number range, id mask, negative, row size | host test: error code, no core call |
| H2 | old and half-exported cores | fake cores: all names, none, one missing | hostfake: ok / needs lazpy.6 / refused |
| H3 | kept values are sent again, unused ones are not | battery and slider set, then `reapply` on a recorder | host test: exactly those two calls |
| H4 | encrypted file text | the core's sentence | host test: our sentence only |
| H5 | no order of messages leaves an app asleep with the lid open | the table of section 1, and three orders: lid opened between query and reply; two accepts in one closing; HOME or POWER right after the lid opens | C++ table test of the pure function: last message is `SleepAwake` |
| H6 | which writes touch code | a `.3dsx` and a `.cxi` header made in the test; a write before, across and after the end | host test: no / yes / no |
| P1 | each call sends the right request; `None` means "leave" | fake emulator, one call each | pytest: request list equal |
| P2 | refused inside a callback, in a group, after close | one control for each | pytest: the named error |
| P3 | rewind repeats a control at its frame, and `back()` past it undoes it | fake emulator: lid at 10, slider at 20, `back(15)` | pytest: replay order; slider at its old value |

**Live**, `test_p25_live.py`: one boot per row in a module fixture that collects the log, one small test function per part

| Row | Input | Pass |
|---|---|---|
| L1 | `testapp`, `sys=2`, a one-line cheat file; one value per control, each different from the core's own; load of the ready state; code write; close, 30 frames, state saved asleep, open; reset | `battery`, `slider`, `steps`: log rows equal the values, also after the load and the reset, lid open; `cheat`: word stops changing; `cycles`: one frame's worth per frame, ±1 %; `code_write`: new constant logged; `sleep`: `ONSLEEP`, then `ONWAKEUP` |
| L2 | fresh instance loads L1's asleep state, battery never set; `open_lid()`; then `sys_refuse=1`, `sys_allow_at=N`, `reset()`, close; open; `press_power()` | page and PTM say the same battery; `ONWAKEUP`; no `ONSLEEP` and frames go on before N, `ONSLEEP` after it, `ONWAKEUP`; guest exit |
| L3 | `testapp` with `home=True`, `press_power()` | guest exit within 60 frames |
| L4 | `testapp-tone`, `voices=2`; from one in-memory state 60 frames: all on / voice 1 muted / voice 0 muted, volume change, unmuted; then close, 30 frames, open, 60 frames | `mute`: 880 Hz gone, 440 Hz there; `ramp`: samples after the unmute equal the first run's; table shows two voices; `after_sleep`: 440 Hz is back |
| L5 | `testapp` 3D scene, `cube=1`, watch on, frames N and N+5; `read` of one face, of a region's last byte, one past it, and a length that wraps | `list`: the **whole** list equal at both, with one row per cube face; `depth`: a depth target whose viewport is the 3D scene's; `read`: the face's bytes are its colour; last byte ok, the other two `ValueError` |
| L6 | `test_state_cores_live.py` with lazpy.5 as the old core (instead of lazpy.2) and one line `close_lid()` there | same digest both ways, which also shows "unused = unchanged"; `NeedsLazpyCore`, and the run goes on |

Then, not new: `test_exact_inputs_live.py`, the full suite, `tools/speed_table.py` lazpy.5 against lazpy.6 (quiet machine, 5 rounds, controls off, a moving scene).
**Faults:** L1 to L5 once on the fault build with that row's faults on together; each named function red, the others green.
**Boots:** 5 new per machine, 5 more on the Mac for the faults. L6 adds none.

**Size.** Too narrow? Every shipped part has a test through a real app, and the three places most likely to break (asleep in a state, the volume ramp, the lists) are compared, not looked at. Not covered: apps without libctru, shadow textures, a list over 1024 rows, code that an app loads itself. Overkill? L1 packs seven parts into one boot; no part has a second input; no screenshot is taken. Too edge-heavy? The refusing app and the asleep state are rare but run other code, and share one boot.
**Only a real console proves** that a closed lid suspends everything and when, what POWER shows, how the battery bars fall, how soon messages arrive. The docs call these controls "what the app is told".

## 6. Docs, gates, hours, risks
**Docs:** `docs/USING.md`: new "System controls" and "Voices, textures, GPU memory"; 12a and 12d (code writes work at once; only for code the app loads itself add and remove a breakpoint); 11, 14a, 16, 17, 20. `STATUS.md`, `README.md`, `core/README.md` (patch list, how to drop a part), `docs/map/runners.md`, `docs/research/option-and-texture-facts.md`.
**Gates, Mac:** `make check && make && make test-version`; `make test-host`; `make "build/mic-gate"`; under `sh tools/maclock.sh wait p25`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`; `tests/gate_c.py`; `tests/gate_f2.py --ours ... --stock ...`. **PC:** the native build's checks; the fast tests; `test_p25_live.py`; the full suite with `tools/skips_check.py`.
**Records:** `docs_check.py`, `mkmap.py`, `mkprogress.py`, `status_check.py --strict-handoff`, `map_check.py`.

**Hours** (basis `docs/hours.tsv`, agents and main added up, not clock time) [I]: core lanes 2-5.5 (earlier patch lanes 0.46-2.34 each); F to I 1.5-4; reviews and revision 0.5-0.8; main 3-7.5, planned at 45 % because phases 13 and 16 took 45 % and 43 %. **Sum 7-18, upper half likelier.** Alarm: lanes A and B together over 2 h → say so and start dropping.

**Risks**
1. The glob does not link: lane A finds it first. The Windows list: the PC dev build finds it before the live rows are written.
2. Two patches meet in one file (`ptm.cpp`: 0027, 0034; `applet_manager.cpp`: 0026, 0040): the join tries every "one left out" stack.
3. Hooks cost speed when off: `speed_table.py` decides; the list hooks are the first suspect.
4. `read_phys` flushes the GPU: only between frames, on the core's thread.
5. An app that polls the lid by itself, without libctru, may behave differently; not tested.

**Upstream:** the sleep, POWER, lid and battery changes might interest Azahar; nothing is sent.

**Choices Guy may flip** (the recommended one is planned)
1. Sleep is only "the app is told": frames go on. Other way: `run()` stops while the lid is closed; scripts would hang.
2. POWER closes the app. Other way: imitate the POWER menu; there is no source to copy it from.
3. With `home=True` the app first gets the click, then the close order. Other way: only the order; saves a rule and boot L3, but a click is then never seen.
4. Battery, steps and slider keep the caller's value after a load. Other way: the state's.
5. `emu.gpu.watch()` must be switched on. Other way: always on; costs everybody a little speed.
6. The fault lines stand in the public patches, compiled to nothing. Other way: a private fault patch; one more file to keep fitting.
