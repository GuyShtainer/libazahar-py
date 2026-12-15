# Feature gap: libmgba-py and mGBA scripting, plus the 3DS, compared with libazahar-py

Written 2026-12-15 for item laz-1010. This is research only: no code changed.

## Summary

We checked 132 features: 58 have, 25 partial, 43 missing, 4 not possible on this core, and 2 that do not apply to a
3DS. The counts come from the verdict column of the tables below. Rows marked n/a are excluded from the gap counts.

- The scripting core is covered: run N frames, buttons, touch, circle pad, C-stick, both screens, audio, file
  savestates, guest memory read and write with a watch list and ELF symbols, many instances, and live sessions.
- The biggest gaps match what libmgba-py and mGBA scripting give and we lack:
  - live sessions cannot read memory (queued as laz-1008)
  - no memory domain list and no value search
  - no reset
  - no in-memory states (so no rewind)
  - no address breakpoints or watchpoints
  - only pc/lr/sp/cpsr are readable, and nothing can be written
- The biggest gaps on the 3DS side:
  - gyro and accelerometer: the core supports them, but our host refuses the sensor interface
  - the HOME button: never pressed, because it shares L3 with screen swap
  - software keyboard text: the default applet fills in fixed text
  - cheats: the core's file loader is reachable, but untested
  - the right-eye image
  - the microphone and camera
  - local wireless between instances: needs core work

How each claim is marked:
- **[M] measured**: checked this session in this repo's code or docs.
- **[C] cited**: read in upstream source or docs.
- **[I] inference**: reasoned, not checked.

How to read the citations:
- **AZ** is the Azahar 2126.2 source tree (`https://github.com/azahar-emu/azahar/tree/2126.2/`). The 2126.2 tag is
  the version our core is built from. Line numbers are from that tag.
- **MG** is mGBA master (`https://github.com/mgba-emu/mgba/tree/master/`). The Python bindings are in
  `src/platform/python/mgba/`. libmgba-py (`https://github.com/hanzi/libmgba-py`) ships the same `mgba` package plus
  `audio.py`.
- **LUA** is the mGBA 0.10.2 scripting API (`https://mgba.io/docs/scripting.html`).
- **LUA11** is the 0.11-dev scripting API (`https://mgba.io/docs/dev/scripting.html`).
- **USING n** is a section of `docs/USING.md`. Bare file:line references are in this repo.
- A name in the mGBA column is the confirmed Python name (`Core.x`) or Lua name (`emu:x`). "unknown" means we could not
  confirm a name.

Cost:
- **S** is under a day, **M** is days, **L** is a week or more.
- **host** means a C change in `host/`. **core** means a new core patch in `core/patches/`. **Py** means Python only.

## 1. Run control and timing

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Run N frames | `Core.run_frame`, `emu:runFrame` [C MG core.py, LUA] | `retro_run` AZ src/citra_libretro/citra_libretro.cpp:287 [C] | `Emulator.run` python/libazahar/emulator.py:360; CLI USING 2a [M] | have | high | - |
| Advance one frame | `Core.run_frame` [C] | Qt `Advance_Frame` AZ src/citra_qt/main.ui [C] | `run_frame` emulator.py:578 [M] | have | high | - |
| Run until a condition | no built-in; scripts poll in `callbacks frame` [C LUA] | - | `run_until` emulator.py:563, stops USING 7 [M] | have | high | - |
| Single instruction step | `Core.step`, `emu:step` [C] | `System::SingleStep` AZ src/core/core.h:154 [C] | no [M] | missing | med | M core+host |
| Reset | `Core.reset`, `emu:reset` [C] | `retro_reset` does Shutdown + reload, citra_libretro.cpp:493-498 [C] | symbol loaded at host/core.c:48 but never called [M] | missing | med | S host+Py |
| Hold between steps | `Thread.pause/unpause` MG thread.py [C] | Qt Pause [C] | batch returns after N frames; a live session holds between `do` calls (USING 2b) [M] | have | med | - |
| Frame counter | `Core.frame_counter`, `emu:currentFrame` [C] | - | `Emulator.frame_total` emulator.py:338 [M] | have | med | - |
| Cycle counter and frequency | `Core.frame_cycles`, `Core.frequency`, `emu:currentCycle` (0.11) [C LUA11] | core timing has ticks [I] | no; tick seed only (USING 14) [M] | missing | low | S core |
| Speed, CPU clock | mCore `setSync` MG include/mgba/core/core.h [C] | `citra_cpu_clock_percentage` AZ src/citra_libretro/core_settings.cpp:163 [C] | runs unpaced; clock through `options=` (USING 14) [M] | have | low | - |
| Wall-clock limit and timeouts | no [C] | - | `wall_limit` stop USING 7, timeouts USING 8 [M] | have | high | - |
| Repeatable runs | mGBA is deterministic by design [I] | deterministic async patch | USING 10a, 14; core/options-lazpy.txt [M] | have | high | - |
| Per-frame callback | `Core.add_frame_callback`, `callbacks frame` [C] | - | none; poll with `run(1)` or the watch list [M] | partial | med | S Py |
| Event callbacks (reset, crashed, start, stop, shutdown, keysRead, sleep, savedataUpdated, alarm) | `CoreCallbacks`, LUA callbacks [C] | - | `fault`, `guest_exited`, `guest_error` stops cover crash and exit (USING 7) [M] | partial | low | S Py |

## 2. Input

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Face, shoulder, D-pad, Start, Select | `Core.set_keys/add_keys/clear_keys`, `emu:setKeys/addKey/clearKey` [C] | input descriptors citra_libretro.cpp:116-131 [C] | `Buttons` python/libazahar/inputs.py, `set_input`/`set_keys` emulator.py:583,596, USING 4 [M] | have | high | - |
| Add, clear and read-back key sugar | `add_keys`, `clear_keys`, `emu:getKeys` [C] | - | `set_keys(raw)` only; no read-back [M] | partial | low | S Py |
| ZL and ZR | n/a | New 3DS model, descriptors [C] | inputs.py:33-34 [M] | have | med | - |
| Exact per-frame input timing | inherent [I] | our patch 0012 | `exact_inputs` USING 4 [M] | have | high | - |
| Input script file | none found [C] | - | `azhost --inputs` USING 4a [M] | have | med | - |
| Touch tap | n/a | pointer and `citra_enable_touch_touchscreen` core_settings.cpp [C] | `Touch` USING 5 [M] | have | high | - |
| Touch drag | n/a | - | one Touch item per frame (USING 5); no live drag step (python/libazahar/_live_steps.py:180) [M] | have | med | - |
| Circle pad | n/a | left analog [C] | USING 6 [M] | have | high | - |
| C-stick | n/a | `citra_analog_function` core_settings.cpp:608 [C] | USING 6a; host/options-default.txt sets `c_stick` [M] | have | med | - |
| Gyro and accelerometer | `mRotationSource` (readTiltX/Y, readGyroZ) MG include/mgba/core/interface.h:215-221; `emu:setRotationCallbacks` (0.11) [C] | `LibRetroMotion` AZ src/citra_libretro/input/input_factory.cpp:99-210 through the sensor interface (environment.cpp:57-62); `citra_enable_motion` core_settings.cpp:679 [C] | host refuses `GET_SENSOR_INTERFACE` host/env.c:230; options-default disables motion [M] | missing | med | M host (sensor interface, per-frame values, ABI bump) |
| Microphone | n/a | AZ src/audio_core/libretro_input.cpp; `citra_input_type` core_settings.cpp:262 (auto, none, static_noise, frontend) [C] | host refuses the mic interface host/env.c:229; default `none`; `static_noise` reachable with `options=`, untested [M] [I] | partial | med | M host (mic interface fed from a WAV) |
| Camera image | `mImageSource` interface.h:233-236 (GB Camera) [C] | libretro has no camera; AZ src/core/frontend/camera/factory.cpp falls back to blank; Qt has `still_image_camera.cpp` [C] | no [M] | missing | low | L core (still-image camera fed by the host) |
| HOME button | n/a | Home is L3, citra_libretro.cpp:192; L3 also toggles swap_screen, :237-270 [C] | id 14 never pressed, host/input.c:174 [M] | missing | med | M core+host (split Home from swap) |
| POWER button | n/a | `PowerButtonClick` AZ src/core/hle/service/apt/applet_manager.h:48,63-64; no libretro input [C] [I] | no [M] | missing | low | M core |
| Shell close, sleep | `callbacks sleep` (GBA) [C] | `shell_open = true` hardcoded AZ src/core/hle/service/ptm/ptm.h:163 [C] | no [M] | missing | low | M core |
| Battery level and charging | n/a | `battery_is_charging = true` hardcoded ptm.h:164 [C] | no [M] | missing | low | S core |
| Circle Pad Pro (Old 3DS) | n/a | AZ src/core/hle/service/ir/extra_hid.cpp [C] | New 3DS default gives ZL/ZR and C-stick natively; Old 3DS with Circle Pad Pro unknown [M] [I] | partial | low | M |
| Software keyboard text | n/a | `DefaultKeyboard::Execute` AZ src/core/frontend/applets/swkbd.cpp:149 fills fixed text; default applets registered citra_libretro.cpp:83 [C] | no way to set the text [M] | missing | med | M core (text from an option or the host) |
| Luminance, rumble, Battle Chip Gate | `mPERIPH_GBA_LUMINANCE`, `mPERIPH_RUMBLE`, `emu:setSolarSensorCallback` [C] | no 3DS equivalent [I] | - | n/a | - | - |

## 3. Video

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Top screen capture | `Core.set_video_buffer` + `Image.save_png`, `emu:screenshot` [C] | Qt `Capture_Screenshot` [C] | `shot`, `screens` emulator.py:601,621; USING 3, 9 [M] | have | high | - |
| Bottom screen capture | same | same | same [M] | have | high | - |
| Pixel arrays in memory | `Image.to_pil`, `emu:screenshotToImage`, `Image:getPixel` (0.11) [C LUA11] | - | `screens()` arrays [M] | have | high | - |
| Compare, digest, diff | `image` API (0.11) [C] | - | python/libazahar/images.py `digest`, compare, `write_diff` [M] | have | high | - |
| Higher-resolution capture | n/a | `citra_resolution_factor` core_settings.cpp:360 [C] | PNG at any factor; raw needs factor 1 (host/run.c:170) [M] | partial | low | S host |
| Other layouts (single, large, side-by-side, swap) | n/a | `citra_layout_option` :456, `swap_screen` :472 [C] | only the default layout is cropped (host/crop.c:9-30); others refused [M] | partial | low | S host |
| 3D slider value seen by the game | n/a | `factor_3d` :560 feeds AZ src/core/hle/service/hid/hid.cpp:315 and src/core/hle/kernel/shared_page.cpp:88 [C] | fixed at boot through `options=`, default 0 [M] | partial | low | M core (change it while running) |
| Right-eye image (stereo) | n/a | `citra_render_3d` :534 includes side-by-side-full; `mono_render_option` AZ src/common/settings.h:618 is not a libretro option [C] | default `off`; the crop refuses stereo geometry [M] | missing | med | M host |
| Depth buffer image | n/a | no API; patch 0010 only fixes depth-stencil barriers (core/README.md) [M]; see docs/research/stencil-readback.md | no [M] | missing | low | L core |
| Video layer toggles | `listVideoLayers`, `enableVideoLayer` (mCore) [C] | the PICA renderer has no layers [I] | - | n/a | - | - |
| Tile, map, sprite and surface viewers | MG tile.py `TileView`, `MapView`, `Sprite`; gba.py `GBAObjs` [C] | Qt Pica surface viewer and graphics debugger (AZ src/citra_qt/debugger/graphics) [C] | no [M] | missing | low | L core |
| Texture dump, custom textures | n/a | `citra_dump_textures` :439, `citra_custom_textures` :425 [C] | reachable with `options=`, untested [M] [I] | partial | low | S test |
| Encoded video recording | MG src/feature/ffmpeg [C] | AZ src/core/dumping/ffmpeg_backend.cpp, Qt `Dump_Video` [C]; whether the libretro build has it is unknown | PNG shots at chosen frames + audio capture [M] | partial | low | S Py (encode a PNG sequence) |
| GPU command log | `startVideoLog`, `endVideoLog` (mCore) [C] | Pica debug context (unknown in the libretro build) | no [M] | missing | low | L core |

## 4. Audio

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Capture samples | libmgba-py `audio.Buffer`, `StereoBuffer`; `Core.set_audio_buffer_size` [C] | libretro audio batch [C] | `run(audio=True)`, int16 stereo, USING 12b; `azh_audio_capture` host/azhost.h [M] | have | med | - |
| Per-channel audio, mute a channel | `Core.get_audio_channel`, `listAudioChannels`, `enableAudioChannel` [C] | the DSP voices are not exposed [I] | no [M] | missing | low | L core |
| HLE or LLE audio | n/a | `citra_audio_emulation` :247 [C] | through `options=` (USING 14) [I] | have | low | - |
| Set the sample rate | `Buffer.set_rate` [C] | fixed core rate [I] | rate reported by `audio_info`, not settable [M] | partial | low | S Py |

## 5. Memory

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Read bytes | `MemoryView` slicing, `emu:readRange`, `MemoryDomain:readRange` [C] | memory exports, our patch 0001 | `emu.memory.read` python/libazahar/memory.py:81; USING 12a [M] | have | high | - |
| Typed reads u8 to u64, s8 to s64 | `memory.u8/u16/u32/s8/s16/s32`, `emu:read8/16/32` [C] | - | memory.py:53 width views [M] | have | high | - |
| Write | `emu:write8/16/32`, view item assignment [C] | - | `write`, `write_u8..u64` memory.py:90-112 [M] | have | high | - |
| Bus read vs raw read | mCore `busRead*` vs `rawRead*` [C] | - | one path: app-process virtual address (patch 0001) [M] [I] | partial | low | M core |
| Per-frame watch list | none built in [C] | - | `run --watch`, at most 32 entries (AZH_MAX_WATCH), `watch_every`, USING 12a [M] | have | high | - |
| Value search and narrowing | `Memory.search(value, type, flags, limit, old_results)`, `MemorySearchResult` MG memory.py [C] | none in libretro [I] | no [M] | missing | high | M Py (after domains) |
| Domain or map list | per-domain `Memory` (gba.py: wram, iwram, vram, ...), `listMemoryBlocks`, `emu.memory`, `MemoryDomain:base/bound/size` [C] | `SET_MEMORY_MAPS` AZ src/citra_libretro/environment.cpp:119 [C]; `retro_get_memory_data` returns NULL citra_libretro.cpp:740-744 [C] | host only logs the count, host/env.c:167 [M] | partial | high | S host+Py |
| ELF symbols | `loadSymbols`, `lookupIdentifier` (mCore) [C] | - | `emu.symbols` emulator.py:308, python/libazahar/elf.py, string addresses [M] | have | high | - |
| Other processes' memory | n/a | RPC `SetGetProcess` AZ src/core/rpc/packet.h:15-24 (refused in libretro) [C] | app process only [I] | missing | low | M core |
| Address breakpoints | `NativeDebugger.set_breakpoint`, `emu:setBreakpoint` (0.11) [C LUA11] | GDB stub only [C] | `guest_break` stop is guest-raised, not host-set (USING 7) [M] | missing | med | L core |
| Watchpoints (read/write/change) | `NativeDebugger.set_watchpoint`, `emu:setWatchpoint`, `setRangeWatchpoint`, `C.WATCHPOINT_TYPE` (0.11) [C] | GDB stub watchpoints [C] | per-frame watch list sees changes at frame granularity only [M] | partial | med | L core |
| Freeze a value each frame | cheats or scripts [C] | cheat engine [C] | write between `run(1)` calls [I] | partial | low | S Py |

## 6. Savestates and rewind

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Save to file | `emu:saveStateFile` [C] | `retro_serialize` citra_libretro.cpp:692-740 [C] | `save_state` emulator.py:629; file + meta + SD snapshot, USING 10 [M] | have | high | - |
| Load from file | `emu:loadStateFile` [C] | `retro_unserialize` [C] | `load_state` emulator.py:638 [M] | have | high | - |
| In-memory state buffer | `Core.save_raw_state/load_raw_state`, `emu:saveStateBuffer/loadStateBuffer` [C] | `LoadStateBuffer` AZ src/core/core.h:398 [C] | file only [M] | missing | med | S-M host+Py |
| Numbered slots | `emu:saveStateSlot/loadStateSlot` [C] | `SaveState(slot)`, `LoadState(slot)` core.h:392-394 [C] | any path does the same job [M] | have | low | - |
| Thumbnail and flags | `C.SAVESTATE` SCREENSHOT, SAVEDATA, CHEATS, RTC, METADATA [C] | - | meta JSON + SD snapshot; no thumbnail (USING 10) [M] | partial | low | S Py |
| Rewind | `mCoreRewindContext` MG include/mgba/core/rewind.h [C] | none found [I] | no [M] | missing | low | M Py (after in-memory states) |
| States portable across hosts | portable [I] | - | states from another OS are refused (USING 15a) [M] | partial | low | M |
| Save state with a big SD | - | - | live save-state times out at 40 s on a 1.1 GB SD (item laz-1009) [M] | partial | med | S Py |

## 7. Saves and SD

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Seed save data | `Core.load_save`, `load_temporary_save`, `autoload_save`, `emu:loadSaveFile(path, temporary)` [C] | user dir under the libretro system dir core_settings.cpp:1055-1078 [C] | `sd_seed`, `sd_files`, `sd_links`, `emu.sd` emulator.py:323; USING 2a, 13 [M] | have | high | - |
| Clone and restore save data | mCore `savedataClone/savedataRestore` [C] | - | SD snapshot in states; `copy_sd` live verb [M] | have | med | - |
| Save-written signal | `callbacks savedataUpdated` [C] | - | `sd_text` stop waits for text in a file (USING 7) [M] | partial | low | S Py |
| NAND, extdata, title saves | n/a | Azahar user dir layout [C] | SD only; NAND use unknown [I] | partial | low | M |
| Install a CIA, NAND titles | n/a | Qt `Install_CIA` [C] | boots `.3dsx`/`.elf` only (USING 2a) [M] | missing | low | M |
| ROM patch, LayeredFS mods | `Core.load_patch`, `autoload_patch` [C] | AZ src/core/file_sys/layered_fs.cpp, patch.cpp [C] | no; a mods folder in the user dir might work [I] | missing | low | S Py |

## 8. Debugging

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| GDB stub | MG src/debugger/gdb-stub.c [C] | `use_gdbstub` settings.h:657, but `ENABLE_GDBSTUB` is refused for libretro (AZ CMakeLists.txt:109-111, fatal at :175-179) [C] | no [M] | missing | med | L core build |
| Read registers | `ARMCore` registers, `emu:readRegister` (r0-r12, sp, lr, pc, cpsr) [C] | - | `threads()` gives pc, lr, sp, cpsr per thread (patch 0009), emulator.py:643 [M] | partial | med | M core |
| Write registers | `emu:writeRegister`, mCore `writeRegister` [C] | - | no [M] | missing | low | M core |
| Disassembly | CLI debugger (MG src/debugger/cli-debugger.c) [C] | - | no [M] | missing | low | S Py (capstone over `memory.read`) |
| Stack trace | MG src/debugger/stack-trace.c [C] | - | fault stop reports pc/lr (patch 0014) [M] | partial | med | M |
| Thread list | n/a | Qt wait tree (AZ src/citra_qt/debugger/wait_tree.cpp) [C] | `threads()` USING 12a [M] | have | med | - |
| Guest log capture | `log.Logger`, LUA `console` [C] | debug output logged by the kernel [C] | `debug_text` stop, host.log, `LAZ_LOG_LEVEL` (USING 7, 15) [M] | have | high | - |
| Per-message log callback in Python | override `Logger.log(category, level, message)` [C] | - | file based [M] | partial | low | S Py |
| Crash detection | `callbacks crashed`, `CoreCallbacks.core_crashed` [C] | - | `fault` stop (patch 0014) USING 7 [M] | have | high | - |
| Instruction trace | unknown | none found [I] | no [M] | missing | low | L core |
| Service call (IPC) log | n/a | IPC recorder AZ src/core/hle/kernel/ipc_debugger [C] | no [M] | missing | med | M core |
| Performance stats | none [C] | RPC `GetPerfStats` [C] | `stats()` emulator.py:656 [M] | have | med | - |

## 9. Cheats

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Cheat file loaded at boot | `Core.autoload_cheats`, mCore `cheatDevice` [C] | at boot `cheat_engine.LoadCheatFile(title_id)` AZ src/core/core.cpp:521-522; Gateway format src/core/cheats/gateway_cheat.cpp [C] | no; a file in the user dir's cheats folder should load [I] | missing | med | S Py (place file, test, document) |
| Cheats through the libretro API | the mGBA libretro core supports it [I] | `retro_cheat_set` is a no-op citra_libretro.cpp:750-752, still a no-op upstream on 2026-12-14 [C] | loaded at host/core.c:53-54, never called [M] | not possible | low | S core patch |
| Toggle cheats while running | - | Qt configure_cheats [C] | no [M] | missing | low | M core |

## 10. Movies and recording

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Record inputs | unknown | `Movie::StartRecording` AZ src/core/movie.h:50-72, Qt `Record_Movie` [C] | own recipe replay (inputs + seeds) USING 10a, input script USING 4a [M] | partial | low | - |
| Play a .ctm movie | n/a | `Movie::StartPlayback` [C] | patch 0006 exported but unused; item laz-833 parked (needs type skipping) [M] | missing | low | M-L core |

## 11. Networking

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Local wireless between instances | link cable `GBA.attach_sio`, `GBASIODriver`, `GBASIOJOYDriver` MG gba.py [C] | AZ src/core/hle/service/nwm/nwm_uds.cpp:82 uses `Network::GetRoomMember`; `ENABLE_ROOM` refused for libretro; `Network::Init` never called in citra_libretro or core.cpp [C] [M grep] | no [M] | missing | med | L core |
| Guest internet (soc, http) | n/a | soc HLE [C] | works, including guest HTTPS CA (USING 15a) [M] | have | med | - |
| Script sockets | LUA `socket` (bind, connect, tcp) [C] | - | Python's socket module [I] | have | low | - |
| Remote control server | n/a | RPC AZ src/core/rpc/packet.h:15-24 (7 packet types; master adds SaveState, LoadState, SetInput); `ENABLE_SCRIPTING` refused for libretro [C] | live sessions + tools/live_remote.py replace it (USING 2b, 15a) [M] | have | med | - |
| Online services | n/a | `ENABLE_WEB_SERVICE` refused for libretro [C] | no | not possible | low | - |

## 12. System

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Fixed RTC | RTC override (Python names unknown); `C.SAVESTATE.RTC` [C] | `init_clock`, `init_time` settings.h:503-505 [C] | FixedTime + init_time in core/options-lazpy.txt; tick seed USING 14 [M] | have | high | - |
| Region | n/a | `citra_region_value` :199 [C] | `options=`, default Auto (host/options-default.txt) [M] | have | med | - |
| System language | n/a | `citra_language_value` :220 [C] | `options=`, default English [M] | have | med | - |
| Old or New 3DS model | n/a | `citra_is_new_3ds` :183 [C] | `options=`, default New 3DS [M] | have | med | - |
| Per-game settings | `Core.load_config`, `Config` [C] | Qt configure_per_game [C] | `options=` per Emulator or run (USING 14) [M] | have | med | - |
| Username, birthday (CFG) | n/a | CFG settings in Qt [C]; no libretro option [I] | no [M] | missing | low | M core |
| Firmware keys, system titles | `Core.load_bios` [C] | Qt `Setup_System_Files` [C] | key loading removed by design (patch 0008) [M] | not possible | low | - |
| Home Menu and LLE applets | n/a | Qt `Boot_Home_Menu` [C] | needs system titles and keys [M] | not possible | low | - |
| NFC, amiibo | n/a | `LoadAmiibo` AZ src/core/hle/service/nfc/nfc.h:46; Qt `Load_Amiibo` [C]; no libretro path [I] | no [M] | missing | low | M core |
| Pedometer | n/a | `steps_per_hour` settings.h:510 [C]; not a libretro option [I] | no [M] | missing | low | S core |
| 3GX plugin loader | n/a | `plugin_loader` settings.h:508 [C] | no [M] | missing | low | S core |
| Title info (id, name, icon) | `Core.game_title`, `game_code`, `crc32`, `emu:getGameTitle/getGameCode/checksum/romSize` [C] | - | app path only, emulator.py:313 [M] | missing | med | S Py (parse SMDH) |

## 13. Multi-instance

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Many copies in parallel | several `Core` objects [I] | - | `Pool` and slots, one process per copy, USING 13 [M] | have | high | - |
| Choose stock core or ours | n/a | - | USING 11, 16 [M] | have | med | - |
| Work on a remote host | n/a | - | tools/live_remote.py over ssh (USING 15a) [M] | have | med | - |
| Linked copies | link cable (above) [C] | UDS (above) [C] | no [M] | missing | med | L core |

## 14. Live sessions

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| Start, stop, status | `Thread` [C] | - | `live.start` python/libazahar/live.py:196; `status`, `last`, `stop` python/libazahar/_live_holder.py:475-476 [M] | have | high | - |
| Step list (press, hold, down, up, touch, circle, cstick, wait, shot) | - | - | _live_steps.py:180 [M] | have | high | - |
| Save and load state, copy SD | - | - | holder verbs, _live_holder.py:475-476 [M] | have | high | - |
| Memory peek and poke | - | - | no verb; `elf=` is passed (live.py:196, _live_holder.py:233) but unused; item laz-1008 [M] | missing | high | S Py |
| Watch list | - | - | no; laz-1008 [M] | missing | high | S Py |
| Wait until text or a stop | - | - | not in the step grammar [M] | missing | med | S Py |
| Drag step | - | - | not in the step grammar [M] | missing | med | S Py |
| Audio capture | - | - | no [M] | missing | low | S Py |
| Threads, registers | - | - | no [M] | missing | low | S Py |

## 15. Python API surface

| Feature | mGBA py / scripting | Azahar or core | libazahar-py today | Verdict | Value | Cost |
|---|---|---|---|---|---|---|
| One object per emulator | `mgba.core.load_path`, `Core` [C] | - | `Emulator` emulator.py [M] | have | high | - |
| libmgba-py names kept | `run_frame`, `set_keys`, `memory.u8/u32` [C] | - | kept on purpose (docs/PLAN.md 2.5) [M] | have | med | - |
| Config object | `Config` [C] | - | `options=` pairs and files (USING 14) [M] | have | med | - |
| Image object | `Image.save_png`, `to_pil` [C] | - | arrays + images.py [M] | have | med | - |
| Typed errors | none [C] | - | python/libazahar/errors.py, USING 8 [M] | have | high | - |
| Command line | none [C] | - | `python -m libazahar` USING 2a [M] | have | high | - |
| Gym environment | none [C] | - | examples/gym_env.py [M] | have | med | - |
| Raw C access | cffi `lib`/`ffi` exposes all of libmgba [C] | - | host ABI 6 (host/azhost.h:100-123) behind `_host.py`, private [M] | partial | low | - |
| Close, cleanup | `Core` deinit [C] | - | `close()` emulator.py:663 [M] | have | high | - |

## Top 15 gaps to build, ranked

1. **Live memory peek, poke and watch** (laz-1008, S Py). The batch API already has it. Live is how a person or an agent
   drives a game by hand, and it is blind to game state today.
2. **Memory domain list from SET_MEMORY_MAPS** (S host+Py). The core already sends the map. Exposing it gives safe read
   bounds and is the base for search.
3. **Memory value search and narrowing** (M Py). This is the mGBA feature for finding game variables in titles with no
   symbols, and it needs only the domain list and `memory.read`.
4. **Reset** (S host+Py). The symbol is loaded but never called. It is a basic mGBA verb and saves a process restart per
   test.
5. **In-memory save and load state** (S-M host+Py). It gives fast branching for search and RL environments, and it is
   the base for rewind.
6. **Gyro and accelerometer** (M host). The core implements motion through the libretro sensor interface. Only our host
   refuses it.
7. **Cheat file at boot** (S Py). The core loads `cheats/<title id>.txt` already. We only need to place, test and
   document the file.
8. **Software keyboard text** (M core). Any game with name entry stalls on fixed text, and an automation user cannot
   type anything.
9. **HOME button** (M core+host). Tests of the app's HOME handling (APT signals) need it. Today Home is tied to the
   screen-swap toggle.
10. **Title info from SMDH** (S Py). This is the mGBA `game_title`/`game_code` equivalent, for reports and pool
    bookkeeping.
11. **Live steps: wait for text, drag, audio, threads** (S Py). This brings live up to batch parity.
12. **Full registers (r0-r12) and single step** (M core). These extend patch 0009, give mGBA-level debugging, and are
    needed before breakpoints are worth adding.
13. **Address breakpoints and watchpoints** (L core). These are the biggest mGBA debugging feature we lack. A JIT core
    makes them costly.
14. **Right-eye image** (M host). Stereo-correctness tests for 3D homebrew need it. The core renders it with
    side-by-side-full, and we only need a new crop.
15. **Microphone from a WAV** (M host). Mic-driven homebrew and games need it, and the core already reads the libretro
    mic interface.

These follow, in order:
- camera still image (L core)
- local wireless between copies (L core)
- GDB stub (L core build)
- .ctm movies (laz-833)
- NFC/amiibo
- disassembly helper (S Py)
- IPC log
