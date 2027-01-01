# core/: our patched Azahar libretro core

libazahar-py runs Nintendo 3DS software headlessly through a libretro core. The stock Azahar core does not expose
guest memory, repeatable-run options or a movie hook, so we build the pinned stock source plus a short patch stack
into our own `azahar_lazpy_libretro.dylib`.

## Pin

`core/PIN` (plain `KEY=value` lines, read with `sed`, never sourced): Azahar tag 2126.2, commit
`219d743a1e698101fe1ab8bef43e6563126c3c27`, the unified source tarball URL, its size and sha256, and `LAZPY_REV=17`.
`core/PIN-nokeys` (the build's default) is the same pin with our stripped source asset as the tarball.
The tarball is verified (size and sha256) before anything is unpacked; a present file that fails is refused and kept.
At a core update, check that `RendererVulkan::SwapBuffers` still ends in `rasterizer.TickFrame()` and that
`TickFrame` still calls `scheduler.WaitWorker()`: the host's picture copy and shot count on it (`azh_vk_pic_copy`, `host/vk.c`).

## Patches (`core/patches/`, applied in name order with `patch -p1 --fuzz 0`; each assumes the ones before it)

| Patch | What it does |
|---|---|
| `0000-lazpy-notices.patch` | one "Modified by libazahar-py" notice per touched file |
| `0001-lazpy-memory-exports.patch` | `lazpy_read_memory` / `lazpy_write_memory` by guest virtual address, every page checked |
| `0002-lazpy-options.patch` | seven core options: deterministic async operations, async FS operations, instant debug log, init clock, init time, init ticks type, init ticks override (0 to 4294967295; defaults equal stock) |
| `0003-lazpy-run-returns-on-error.patch` | `retro_run` returns after a fatal-error message instead of looping |
| `0004-lazpy-log-filter.patch` | log level Info, with the emulated program's debug output (`Debug_Emulated`) at Debug |
| `0005-lazpy-version.patch` | library version string gets the suffix `-lazpy.17` (`build-core.sh` checks it equals the pin's `LAZPY_REV`) |
| `0006-lazpy-movie-play.patch` | `lazpy_movie_play(path)` plays a `.ctm` movie from the next boot |
| `0007-lazpy-no-default-clcert.patch` | the HTTP service no longer falls back to a built-in ClCertA certificate and key; a missing console file is an error |
| `0008-lazpy-no-key-loading.patch` | `GetKeysStream()` returns an empty stream: no AES, RSA or ECC keys are ever loaded (Azahar's `sysdata/keys.txt` is never read, and there is no built-in blob). |
| `0009-lazpy-thread-regs.patch` | `lazpy_threads(out, max, count)`: every guest thread's tid, pid, status, core, priority, pc, lr, sp and cpsr (the current thread of a core from the live CPU) |
| `0010-lazpy-ds-barriers.patch` | Depth and stencil surfaces always carry attachment stages and access in their barriers, and the depth-stencil readback waits for transfer writes (exact stencil readback on MoltenVK) |
| `0011-lazpy-shader-cache-switch.patch` | The Vulkan shader-cache switch also runs when no cache is selected yet, so a state load (or a boot with the disk shader cache off) of a program with id 0 no longer crashes on its first draw; the driver cache is saved only from a selected cache |
| `0012-lazpy-exact-inputs.patch` | `lazpy_exact_inputs(on)`: a VBlank hook (`g_vblank_hook`) latches the host's input and writes one HID and (once the app has initialised it) one IR_RST entry before PDC0, so every guest read in a frame sees that frame's record; refused while a movie plays or records; off = stock |
| `0013-lazpy-vma-srw-lock.patch` | On Windows with libstdc++ the Vulkan memory allocator's read-write locks are SRW locks instead of `std::shared_mutex` (whose winpthreads rwlock keeps two semaphores per renderer, one renderer per state load: the laz-906 leak) |
| `0014-lazpy-fault-hook.patch` | `lazpy_fault(arm, out)`: the first unmapped CPU load or store (never a code fetch) since the last call, and a count; the access itself behaves as stock |
| `0015-lazpy-svc-0x11.patch` | svc 0x11 `GetCurrentProcessorNumber` returns the running core's id (0 for the app core) |
| `0016-lazpy-home-option.patch` | Boot option `citra_lazpy_home` (off by default): an option-gated HOME button that needs no Home Menu; id 14 is HOME and never swaps the screens |
| `0017-lazpy-gyro-exact.patch` | No gyroscope time-scale stretch while exact inputs are on |
| `0018-lazpy-mic-read-1024.patch` | The microphone is read 1024 samples per frame instead of 128 |
| `0019-lazpy-stereo-touch.patch` | Touch under side-by-side full stereo uses the full-width bottom-screen rect and its right-eye copy |
| `0020-lazpy-debug.patch` | Debugger exports: `lazpy_regs`, `lazpy_set_reg`, `lazpy_step`, `lazpy_break`, `lazpy_watch` (exact-range read/write watchpoints; boot option `citra_lazpy_exact_watch=on` makes the stop PC exact), `lazpy_stop` (the stop record); with the exact option a watch stop restores the registers of the accessing instruction (a pre-access snapshot) and the resume re-runs it once with the watch hook muted; `lazpy_regs` also reports the tid it read (84 words); `save_state` is refused while stopped and watch pages are stripped around a save |
| `0021-lazpy-camera.patch` | Camera: export `lazpy_camera_frame(cam, rgb, w, h)` (cam 0 outer right, 1 inner, 2 outer left; 0 ok, -3 bad argument; NULL clears); a "lazpy" camera factory (new file `citra_libretro/lazpy_camera.cpp`) fits the picture to the guest's size (fill, centred crop, nearest pixel, whole numbers), applies the guest's flip, converts to RGB565 or YUV422 (Rec.601); the CAM service reads the frame at the completion event on the emulation thread (deferred, not async), tolerates an empty capture after a state load, and `LoadCameraImplementation` uses the active context. No serialize change |
| `0022-lazpy-nfc.patch` | NFC tag: exports `lazpy_nfc_place(tag, 540)`, `lazpy_nfc_remove()`, `lazpy_nfc_state(out[2])` (device state 0..6, tag on), `lazpy_nfc_read(tag, 540)` in the new file `citra_libretro/lazpy_nfc.cpp` (0 ok, -1 not running, -2 not a plain tag, -3 null or wrong size, -4 a tag is on, -5 none on). The bytes live in the string the device already saves, so a state carries the tag; plain layout only, no file and no key is read, a flush writes back into the bytes; a tag may be placed before the guest searches and stays on until removed (no 3 s timer); unused areas are filled with zeros, not random bytes. No serialize change |
| `0023-lazpy-net.patch` | Local wireless through the host: exports `lazpy_net_enable`, `lazpy_net_take`, `lazpy_net_put`, `lazpy_net_state` in the new file `citra_libretro/lazpy_net.cpp`. What the app's wireless service sends waits in an outbox (512 packets or 1 MiB) and the host hands in what other copies sent. While enabled, a client learns that its host left or ejected it, the other clients learn who left, a spectator hears every node, an ejected client can join again at once, and clients that join together get their own node ids. `lazpy_net_put` refuses app data that names a size outside 14 to 1492 bytes and beacons outside 12 to 1024 bytes. Off until enabled; Download Play never uses it; the state format is unchanged |
| `0025-lazpy-state-paths.patch` | On a state load, the SD, NAND, save-data and ext-data folder paths are moved into this process's own user folder (`src/common/lazpy_rebase.h`), so a restored guest opens new files in its own workdir. The save side and the state format are unchanged: a state file still holds the saver's full workdir path |
| `0026-lazpy-base.patch` | The base of lazpy.6 to lazpy.9: every `.cpp` in `citra_libretro/lazpy/` is part of the build; `lazpy/fault.h` (fault switch, off in a released core) and `lazpy/hooks.h` (what the parts share); reading and writing the Application slot of the applet manager; the `.def` gains the names of `core/EXPORTS` that are newer than lazpy.5; lazpy.7: the hooks of the call log and the draw list, their reload calls and the export `lazpy_frame` |
| `0027-lazpy-lid-battery.patch` | Lid and battery: exports `lazpy_lid_set`, `lazpy_lid_get`, `lazpy_battery_set`, `lazpy_battery_get`. The battery is written to the shared page, which PTM reads too. |
| `0028-lazpy-power.patch` | POWER button: export `lazpy_power_press`, which sends the button notice and then the order to close. |
| `0029-lazpy-voices.patch` | Sound channels: exports `lazpy_voice_mask` (muted voices stay out of the mix) and `lazpy_voice_table`. |
| `0030-lazpy-textures.patch` | The textures and render targets that a frame's draws use (`lazpy_tex_watch`, `lazpy_tex_frame`, `lazpy_tex_list`) and a read of guest memory by physical address (`lazpy_read_phys`). |
| `0031-lazpy-drain.patch` | `lazpy_drain`: finishes pending work before a state is loaded, without a save. |
| `0032-lazpy-slider.patch` | `lazpy_slider`: the 3D slider while the program runs. |
| `0034-lazpy-steps.patch` | `lazpy_steps`: the step counter and its history. |
| `0035-lazpy-cycles.patch` | `lazpy_cycles`: the emulated cycle counter. |
| `0037-lazpy-states.patch` | lighter states: a save writes into our own uncleared buffers and packs in one zstd call at level 1, a load reads from the unpacked buffer; no new export; the state file format is unchanged; in a dev build the faults `pack_level3` and `pack_fail_once` |
| `0038-lazpy-cheats.patch` | `lazpy_cheat_count`, `lazpy_cheat_get`, `lazpy_cheat_set`: cheats on and off while running. |
| `0039-lazpy-calls.patch` | the call log, new file `citra_libretro/lazpy/calls.cpp`: exports `lazpy_calls_watch`, `lazpy_calls_waiting` (rules in `host/azhost.h`); in a dev build the faults `calls_*` break one part each |
| `0040-lazpy-sleep.patch` | Sleep messages to the program when the lid closes and opens; no new export. The rule is in `sleep_rule.h`, tested by `make test-sleep-rule AZ_SRC=<patched source>`. |
| `0041-lazpy-connect.patch` | a repeated non-blocking TCP connect: on a Windows host EINPROGRESS, EALREADY, then EISCONN or the reason it failed (before: EAGAIN and EINVAL); on a Mac host a failed connect no longer reads as EISCONN: the reason once, then ECONNABORTED; Linux hosts are left as they are; no new export; the state format is unchanged |
| `0042-lazpy-draws.patch` | the draw list, new file `citra_libretro/lazpy/draws.cpp`: exports `lazpy_draw_watch`, `lazpy_draw_list` (rules in `host/azhost.h`); in a dev build the fault `draw_drop` drops every second draw |
| `0043-lazpy-cover.patch` | which code ran, new files `citra_libretro/lazpy/cover.h` and `cover.cpp`: export `lazpy_cover_watch` (one bit per 4 bytes of code, set where a translated block starts); in a dev build the faults `cover_every` (every instruction is marked) and `cover_keep` (switching on keeps the translated code) |
| `0044-lazpy-busy.patch` | `lazpy_busy`: the ticks each processor core was busy (run minus idled); starts again at a state load |
| `0045-lazpy-speedup.patch` | the 804 MHz mode, only with the boot option `citra_lazpy_speedup` (off by default): the clock runs three times as fast while a New 3DS app has the mode on; a run of one or two ticks still takes one off the time slice, so such a loop does not hang; no new export; in a dev build the fault `speed_load` (a state load forgets the clock) |
| `0046-lazpy-old-cores.patch` | an Old 3DS refuses a thread for core 2 or 3 (0xD8E007FD) and a title whose header names one; no new export; in a dev build the fault `core_check` |
| `0047-lazpy-vram.patch` | HOME in an app that maps no video memory no longer crashes; no new export |
| `0048-lazpy-cube-sampler.patch` | the first draw after a state load no longer reads past the list of samplers (a crash on a Mac when a cube map was drawn before); no new export |
| `0049-lazpy-exports-options.patch` | the options and exports of lazpy.10 before their code: `citra_lazpy_stay`, the `hold` value of `citra_lazpy_home`, new files in `citra_libretro/lazpy/` |
| `0050-lazpy-jit-prelude.patch` | only the JIT's prelude is flushed at a start, not the whole code area (1 GB less memory a copy on a Mac); no new export |
| `0051-lazpy-upload-buffer.patch` | the texture upload buffer is 64 MB (before: larger, and most of it never used); custom textures keep the old size; no new export |
| `0053-lazpy-guest-pages.patch` | guest memory comes from mmap or VirtualAlloc, and a state load leaves all-zero pages unwritten; no new export |
| `0054-lazpy-net-mode.patch` | the network switch: `lazpy_net_mode` (on, off, loopback only) |
| `0055-lazpy-old3ds.patch` | the Old 3DS model: no ZL, ZR or C-stick through ir:rst, `citra_lazpy_3dsx_memory` holds, no New-3DS-only memory |
| `0056-lazpy-app-events.patch` | what the program does: exports `lazpy_app_events` (start, end, jump, suspend, resume, crash; 64 rows, not in a state) and `lazpy_running` |
| `0057-lazpy-stay.patch` | a crash is logged once, not thousands of times; with `citra_lazpy_stay` an end or a crash stops the program's threads and the machine goes on, memory and registers readable |
| `0058-lazpy-home-hold.patch` | with `citra_lazpy_home=hold` HOME keeps the program suspended until `lazpy_home_resume` or `lazpy_home_close`; the state format grows by one flag, older states still load |
| `0059-lazpy-strict-limits.patch` | boot option `citra_lazpy_strict` (off by default): an application is refused past a console's limits of threads, events, mutexes, semaphores and timers; core 1 starts without a processor limit, a thread there is refused until one is set, and the limit does not go back to 0; without the option too, a thread or semaphore that was not made gives its place back; no new export; in a dev build the faults `limit_leak` and `strict_on` |
| `0060-lazpy-strict-services.patch` | with `citra_lazpy_strict`: an Old 3DS has no `qtm:` services, `srv:IsServiceRegistered` answers, and `svcGetSystemInfo(0x10001)` gives a console's answers; no new export |
| `0061-lazpy-sd-card-times.patch` | boot option `citra_lazpy_sd_times` (off by default): opening, reading and writing files of the SD card's own archives take a console's times, on the calling thread; a write now waits; no new field in a state |
| `0064-lazpy-timed-wait.patch` | with `citra_lazpy_strict`: an address arbiter wait with a timeout that a Signal ends answers success, as on a console; a real timeout is unchanged; no new export, no new field in a state |
| `0065-lazpy-file-reads.patch` | no host time in the wait of a read or an open with deterministic async (no option needed); with `citra_lazpy_sd_times` a card read costs the bytes it got; a failed open with no cost returns |
| `0066-lazpy-l2-answer.patch` | with `citra_lazpy_strict` on a New 3DS at 804 MHz: `svcGetSystemInfo(0x10001)` answers "L2 cache on" at parameter 2 too, as a console did; no new export, no new field in a state |
| `0067-lazpy-call-times.patch` | boot option `citra_lazpy_call_times` (off by default): SleepThread, SignalEvent, WaitSynchronization1 and GetSystemTick take a console's ticks; no new export, no new field in a state |
| `0069-lazpy-cpu-waits.patch` | boot option `citra_lazpy_cpu_times` (off by default): an instruction waits for a result that is not ready yet, and the data memory barrier takes a console's time; no new export, no new field in a state |
| `0070-lazpy-draw-order.patch` | the finished signals of drawing commands queue up: with a cost set, one is due that long after the last drawing signal still pending; no cost set, nothing changes; no new field in a state |
| `0071-lazpy-draw-times.patch` | boot option `citra_lazpy_draw_times` (off by default): fills, screen copies, tiling copies and command lists take about a New 3DS's measured time, at both clocks; DMA and texture copies cost nothing; with it on, a timed wait that a Signal ends answers success (patch 0064's answer); no new export |
| `0072-lazpy-draw-program-wait.patch` | with `citra_lazpy_draw_times`: a fill costs 111 (268 MHz) or 80 (804) thousandths of a tick per byte, a screen copy on an Old 3DS 8,000 ticks less, and a cache clean of a whole linear memory block of 1 MiB or more makes the caller wait 16,000 ticks longer; no new field in a state, no new export |
| `0073-lazpy-draw-pixels.patch` | with `citra_lazpy_draw_times`: a command list's triangle costs more the more pixels it covers, counted by running its vertex shader a second time, decoded once and 8 vertices side by side, under a budget per list, at most 171 triangles of a draw, a shader's cost per vertex remembered for the list; equal on every machine; the picture is not touched; nothing new is saved; no new export |
| `0074-lazpy-past.patch` | counting for going backwards (`lazpy_past_set` / `lazpy_past_read`, off by default): breakpoints and watched accesses are counted and noted, the run stops at the N-th hit or at a time slice; slices of every core are numbered; needs the JIT and `citra_lazpy_exact_watch`; no new field in a state |
| `0075-lazpy-gpu-load.patch` | with the draw list kept: the words of every command list as far as they are read, and with the pixel count also on the area of every draw from a list of vertices (row words 30 and 31 and the frame's total; `lazpy_gpu_load`); the count charges the guest clock nothing; off, no work is done |
| `0076-keyboard-answers.patch` | scripted answers for the software keyboard (`lazpy_keyboard_answer` / `lazpy_keyboard_rows` / `lazpy_keyboard_used`): up to 64 wait in line; a refused answer leaves the keyboard open with nothing pressed; with none given the keyboard is as before |
| `0077-sd-card-failures.patch` | SD card failures on request (`lazpy_sd_fault` / `lazpy_sd_fault_left`): full, a write failing half way, locked, out; SD archives and their files only; the result codes are guesses |
| `0078-lazpy-hot.patch` | time by function (`lazpy_hot` / `lazpy_hot_read`): every guest tick handed to the clock is booked to the block of code, thread and processor core that used it, at the scale the clock takes it at (a system call's ticks are in the total and in no row), by a probe in the translated code at each block's start (no call) that only reads the cycle counters; off, no block has a probe |
| `0079-net-off-accept.patch` | with the network off, `accept` refuses as the other socket calls do |
| `0080-lazpy-state-set.patch` | a saved state holds only values the core set: a fixed start value (what fresh zeroed memory gives) for every field that was saved unset, among them the sound processor's status (copied to memory the guest reads), the shader constants and the graphics registers past the named struct, which a program could also read unset. No new saved field, format unchanged |
| `0081-lazpy-align.patch` | 64-bit atomics (`ldrexd`, `strexd`) at an address that does not divide by 8, where an Old 3DS was reported to take a data abort (not measured here): counted with the first address, kind and thread (`lazpy_align`), and with the boot option `citra_lazpy_align_stop` the run ends before the access, registers as they were. The exclusive write no longer crashes the host there |
| `0082-lazpy-call-stops.patch` | a stop before a chosen system call is made (`lazpy_break_call`): by call number, port, port and command word, or command word; at most 8 filters; JIT only |
| `0083-lazpy-cover-ran.patch` | a second table beside 0043's, for lines (`lazpy_cover_ran`): a bit for every translated ARM instruction without a condition of its own, and for conditional branches; other conditional ones and Thumb are left out |
| `0084-lazpy-card-work.patch` | `lazpy_card_work`: opens, reads, writes and bytes the file service was asked for since the boot, for the SD card, the RomFS and the rest |
| `0085-lazpy-thread-runs.patch` | `lazpy_thread_runs`: for every guest thread, whether it may be scheduled and the tick it last ran |

The numbers 0024, 0033, 0036, 0052, 0062, 0063 and 0068 are unused, on purpose: no patch is missing.

### Leaving a part of lazpy.6 out

Four parts may be left out: cheats (0038), cycle counter (0035), steps (0034) and sleep (0040, last). For cheats,
cycles and steps remove the patch file, its "Modified by" lines in patch 0026, its lines in `core/EXPORTS`, its row in `host/controls.c`, the Python name, its
test and its paragraph in `docs/USING.md`, then run `python3 -I tools/core_exports.py --patch` and `--check`. Sleep has
no export: remove the patch, its "Modified by" lines in patch 0026, its tests and its paragraph; `close_lid()` then only sets the lid flag. The other parts
belong together with the base (0026) and stay.

## Dropped from the tree

No console keys and no Nintendo certificate. `tools/build-core.sh` deletes the files on the pin's `LAZ_CORE_DROP`
list (`default_keys.h`, `ctr-common-1-cert.h`, `ctr-common-1-key.h`, and the bundled `externals/libressl`) right
after the unpack, configures with
`-DENABLE_BUILTIN_KEYBLOB=OFF`, and after the compile fails if any object still read a dropped file. Build paths are
stripped with `-ffile-prefix-map`. Homebrew needs none of these.

## OpenSSL

Azahar bundles LibreSSL for its HTTP client. We link a static OpenSSL of the pinned version instead
(`OPENSSL_VERSION` and `OPENSSL_PREFIX` in the pin: static 3.6.5 from Homebrew's `openssl@3` keg, resolved to its
real path; `LAZ_OPENSSL_PREFIX` overrides; `brew install openssl@3` is a prerequisite). The script refuses another
version (from `opensslv.h` and `libcrypto.a`), checks that configure picked the keg's static `.a` files and that the
link line names them, and fails if the core links an SSL dylib or still carries LibreSSL. `build-core/build.inputs` records the tarball, pin, script, every patch, the
drop list, the OpenSSL archives (sha256 each), the repo head and whether the tree was clean.

`core/EXPORTS` is the one list of the `lazpy_` names the core exports. The build scripts, the gates and the release
check read it through `tools/core_exports.py`; `--patch` writes the `.def` hunk of patch 0026 from it and `--check`
fails when the two differ.

`core/options-lazpy.txt` holds the option lines our core's runs add on top of the default profile.

## Licenses

Azahar is GPLv2 or later. Every patch hunk has the licence of the file it patches: GPLv2 or later for
most, GPLv3 or later for `src/core/core.cpp`, 0BSD for dynarmic; the class copied from VMA in 0013 is MIT. OpenSSL 3 is Apache-2.0, which is
compatible with GPLv3 but not GPLv2, so a published binary of this core is distributed under GPLv3 (Azahar's "or
later" allows it).

The release carries the complete corresponding source of the binary, as separate assets (`SOURCE.md` in the release
lists them with their sha256):

- the Azahar source asset, `azahar-unified-source-2126.2-lazpy-nokeys.tar.xz`: Azahar's tarball minus the drop list
  (the key data header, the two certificate headers and `externals/libressl/`), plus a note member
  `LIBAZAHAR-PY-REMOVED.txt`; the binary is built from this tree plus `core/patches/`;
- OpenSSL's own `openssl-3.6.5.tar.gz`, the source of the statically linked OpenSSL (`core/OPENSSL.md` says how those
  libraries were built);
- `citra_system_archives-f470e0c.tar.gz`, a snapshot of the generator behind the compiled-in system archives;
- the build files (`core/`, `tools/build-core.sh`, `tools/untar_checked.py`, `tools/core_exports.py`).

`core/PIN-nokeys` is the pin for rebuilding from the source asset (`LAZ_CORE_PIN=core/PIN-nokeys`); `core/PIN` pins
Azahar's original tarball, which this project does not redistribute. `NOTICES.md` (generated by `tools/mknotices.py`)
holds the licence texts of everything the core links or includes.

## Build

```
nice -n 10 tools/build-core.sh --configure-only   # fetch/verify, unpack, patch, configure; no compile
nice -n 10 tools/build-core.sh --detach           # compile in its own session; see the script header
```

The result is `build-core/azahar_lazpy_libretro.dylib`. `build-core/` and `dl/` are git-ignored.
