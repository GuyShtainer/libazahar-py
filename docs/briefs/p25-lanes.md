# laz-2500: the lanes of phase 25 (A, F, H, then B, C, D, E, then G, I)
**Goal:** one new core, lazpy.6, with its host and Python side: lid, battery, POWER, sleep, voices, texture lists, slider, steps, cycles, cheats.
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Read `~/.claude/c-golden-rules.md` before C or C++, `~/.claude/python-golden-rules.md` before Python, `~/.claude/shell-golden-rules.md` before shell.
**The plan is `docs/plans/phase-25.md` (rev 2); its text wins over this page.** Read only the parts your section names. Item: laz-2500. A lane is a sonnet agent, about 100 calls or fewer.

**Which branch.** Phases 20, 22 and 23 may still be unmerged: they change nothing under `core/`, `host/`, `tests/host/`, `tests/hostfake/`, `testapp/`, `testapp-tone/`, `_abi.py` or `conftest.py`.

| Lane | Branch from | May start | Beside |
|---|---|---|---|
| A, F, H | `main` (branch `p25` made from it) | now | each other, and the merges of 20, 22, 23 |
| B, C, D, E | `p25` with A merged | after A's dev build is green | each other, F, H, G |
| G | `p25` with F merged, and with phases 20, 22 and 23 all in (from `main`, or merged into `p25`) | after F | B to E |
| I | `p25` with everything merged and the joined dev core built | last | nothing else that boots an emulator |

**Main session.** Before: branch `p25`, one worktree per lane at `.claude/worktrees/p25-<lane>` with `vendor` and `dl` linked, rows in `docs/storage/in-use.tsv` for worktrees, `runs/p25/` and reports. Copy the PC's lazpy.5 core to `runs/p25/core-lazpy5/` there before any PC build. At the join: add the 18 new names to `core/EXPORTS`, run `core_exports.py --patch`, try all patches and every "one may-drop part left out" stack at `--fuzz 0`, Mac incremental build, PC dev build. Main also does P2 (`emulator.py`), P3, `__init__.py`, `docs/`, the fault run and all release builds.

**All lanes**
- `MAIN` = the main checkout, read-only for you except `MAIN/runs/p25/<lane>/`. `AZ` = `MAIN/dl/azahar-src/build-src/azahar-unified-source-2126.2/src`: read it, never change it. Its line numbers are the anchors here.
- Work in your worktree, by absolute paths. Touch only the files your section lists. Commit there per step, exact paths, identity and trailer by rule 4. No push, no agents, never a bare `git stash`.
- Names, signatures, codes, row layouts and error texts of plan section 1 are final. If the code contradicts an anchor or makes one impossible, stop and report.
- **Guy's rule for tests: each one is necessary, the set is minimal, and it starts from the quickest state.** Build your rows of plan section 5, no others.
- Run only your own tests, in the foreground, `timeout: 600000`. Never the whole suite. Only lane I boots an emulator.
- Each planted fault: seen RED in the test it names, undone, green again. Quote both lines. If it SURVIVES, say so and strengthen the test, not the fault. A hand-planted fault never stays in a commit (the `LAZPY_FAULT` lines of B to E do).
- No local path and no other project's name in a tracked file or commit message. Before the last commit: `python3 -I tools/docs_check.py`, `python3 -I tools/status_check.py --strict-handoff`.
- Report: `/tmp/libazahar-py-p25-<lane>-report.md` (commits, test lines word for word, each fault RED or SURVIVED, what stays unproven, text for the docs). Hand back in about 15 lines.

**Core lanes B, C, D, E: how to work without a build**
1. A's patched source is `SRC` = `MAIN/runs/p25/devcore-mac/dl/azahar-src/build-src/azahar-unified-source-2126.2`. Make two copies without cost: `cp -cR SRC MAIN/runs/p25/<lane>/a` and the same to `.../b`. Edit only `b`. Delete both at the end.
2. Your code goes into `b/src/citra_libretro/lazpy/<part>.cpp` (header `<part>.h` if a hook needs it); the glob finds it. Head: Azahar's licence lines and "Modified by libazahar-py, 2026: new file (patch 00NN). Exports: ...", as in `AZ/citra_libretro/lazpy_nfc.cpp:1-10`. Do not add "Modified by" lines to Azahar's files: 0026 has them.
3. Every export: `extern "C"`, `try`/`catch (...)` → -1, `IsPoweredOn()` else -1, then the HLE lock `system.Kernel().GetHLELock()`; model `WithReader`, `lazpy_nfc.cpp:30-47`. `LazPy::AppUnread` and `AppSend` take no lock themselves: the export holds it, a hook already runs inside a service call. Register no CoreTiming event and change no `serialize` function.
4. Fault line, in the code it breaks: `if (LAZPY_FAULT(name)) { ... }` (a bare word, no quotes; it is read from `LAZPY_FAULT=name,other`) with `#include "citra_libretro/lazpy/fault.h"`. It is plain `false` in a normal build.
   The host reads every `lazpy_` export as returning `int`, `lazpy_tex_frame` and `lazpy_drain` too; `lazpy_lid_get` returns 1 or 0 (typedefs: `host/controls.c` on `p25`).
5. Check by compiling your changed files with `-fsyntax-only`, with the defines, includes and flags of `MAIN/runs/p25/devcore-mac/build-core/build/src/<citra_libretro/CMakeFiles/citra_libretro_common.dir | core/CMakeFiles/citra_core.dir | video_core/CMakeFiles/video_core.dir | audio_core/CMakeFiles/audio_core.dir>/flags.make`, A's source path replaced by yours, precompiled-header options left out (the flags variable is `CXX_FLAGSarm64`). Once with `LAZPY_FAULTS` 0, once with 1. If the flags do not work this way, report it; do not start a build.
6. Patch file: from the folder above `a` and `b`, `diff -u` per file (`-N` for new ones), time stamps removed, paths `a/src/...` and `b/src/...`; a short text on top as in `core/patches/0022-lazpy-nfc.patch`. Prove it: `patch -p1 --forward --batch --fuzz 0` on a fresh copy of `SRC`, for each of your patches **alone** and for all of yours in name order.
7. Do not edit `core/EXPORTS` or `libretro.osx.def` (only 0026 may touch it; the join adds the names); list your names in the report.

## A: base patch, export list, version, dev build (about 90 calls)
**Waits for:** nothing. **Read:** plan section 1 down to "Calls", section 2 "Version", step K0.
**Files:** `core/EXPORTS`, `core/patches/0026-lazpy-base.patch`, `core/patches/0005-lazpy-version.patch`, `core/PIN`, `core/PIN-nokeys`, `core/README.md`, `tools/core_exports.py`, `tools/build-core.sh`, `tools/build-core-win64.sh`, `tools/build-core-linux.sh`, `tools/pc/devcore-win64.sh`, `tools/mkrelease.sh`, `tools/release_check.py`, `.github/workflows/core-win64.yml`, `.github/workflows/test-linux.yml`, `tests/gate_f2.py`, `tests/gate_f2_pe.py`, `tests/python/conftest.py`, `tests/python/test_build_core_linux.py`, and the tests of the tools above if they quote a name, count or version. **Not** `host/pins.h` (F).
1. **First:** copy `MAIN/build-core/azahar_lazpy_libretro.dylib` to `MAIN/runs/p25/core-lazpy5/` (`cp -c`); check that it reports `-lazpy.5` and has 21 `lazpy_` names (`nm -gU`).
2. `core/EXPORTS`: lines `part name`, `#` comments. Now only the 21 old names, part `old`, in the order of `AZ/citra_libretro/libretro.osx.def`. `tools/core_exports.py` (standard library, `-I`): `--names` prints them, `--patch` rewrites the `.def` hunk of 0026, `--check` fails when hunk and list differ. The hunk appends at the end of the file (0023 already lists the old 21, so it may be empty of names now) and adds its own "Modified by" line below line 3.
3. Readers take names and count from the file, none keeps a number: `build-core-win64.sh:181-182`, `devcore-win64.sh:73-74` (today `-gt 0`: make it the exact set), `build-core-linux.sh:262-276` (keep the exclusion of `lazpy_home_on` and `lazpy_exact_inputs_flag`), `gate_f2.py:268-272`, `gate_f2_pe.py`, `release_check.py:73-77`, `:82` (`RELEASE_REV = "6"`) and `win_def_count_findings` ~:310 (it looks for `-eq <number>`), `test_build_core_linux.py:27, :155, :181, :217`. A reader compares the **set** and names what is missing or extra. `core/EXPORTS` must be in the released source package if the build scripts are.
4. Patch 0026 in `AZ` terms:
   - `citra_libretro/CMakeLists.txt:18-24`: `file(GLOB ... CONFIGURE_DEPENDS lazpy/*.cpp)`, added to `add_library(citra_libretro_common OBJECT ...)`.
   - `citra_libretro/lazpy/fault.h`: `#define LAZPY_FAULTS 0`; with 0 `LAZPY_FAULT(name)` is `false`; with 1 it is true when `name` stands in the comma list of the environment variable `LAZPY_FAULT`.
   - `citra_libretro/lazpy/hooks.h` and `hooks.cpp`, exactly:
     ```cpp
     namespace LazPy {
     enum class SleepEvent { Closed, Opened, Allow, Accept, Complete, Read };
     extern void (*sleep_hook)(SleepEvent event, uint32_t read); // patch 0040; null = no sleep messages
     extern void (*power_after_read)(uint32_t read);             // patch 0028
     int AppUnread();            // the Application slot's message, 0 = none, -1 = not registered
     bool AppSend(uint32_t msg); // to the Application slot, whatever slot is active; false = not registered
     }
     ```
     Both functions go through `Service::APT::GetModule(system)` (`apt.h:1108`) and `GetAppletManager()` (`apt.h:52`).
   - `core/hle/service/apt/applet_manager.h`: public `LazpyAppUnread()`, `LazpyAppSend(Notification)`, both on `GetAppletSlot(AppletSlot::Application)`; send = set `notification`, signal `notification_event`, as `SendNotification` :547 does. `SendNotification` itself stays as it is.
   - `applet_manager.cpp` `InquireNotification` :532: when the slot is Application and the message read is not `None`, after clearing it call `power_after_read`, then `sleep_hook(SleepEvent::Read, message)`, each only if not null.
   - "Modified by libazahar-py, 2026: patch 00NN (...)" lines for **all** parts, in the files of the plan's table: `ptm.cpp`, `ptm.h` (0027, 0034), `apt.cpp` (0040), `applet_manager.cpp`/`.h` (0026, 0040), `hle.cpp`, `hle.h`, `source.h`, `source.cpp` (0029), `rasterizer_cache.h`, `vk_rasterizer.cpp`, `gl_rasterizer.cpp` (0030), `citra_libretro.cpp` (0031), `CMakeLists.txt` (0026).
5. Version: 0005 says `-lazpy.6`; `LAZPY_REV=6` in both PIN files; `core/README.md:10, :23` and its patch list.
6. `gate_f2.py` and `release_check.py` refuse a core that contains the bytes `LAZPY_FAULT`.
7. `conftest.py`: fixture `old5_core` after the model of `old4_core` :215: `LAZ_CORE_OLD5`, else `runs/p25/core-lazpy5/`; must export `lazpy_net_state` and hold exactly 21 names. Enter it in `CORE_FIXTURES` :31. `test_build_core_linux.py:101` copies the files a build needs: add `core/EXPORTS`.
8. Dev tree and build, once: `MAIN/runs/p25/devcore-mac` set up as `docs/map/runners.md` describes for `runs/p9/devcore-mac`; `df -h` first, stop below 8 GB; under `sh tools/maclock.sh wait p25-a`; `nice -n 10`; in the background, and end your turn until it is done (up to 27 minutes). **Keep the tree:** lanes B to E and the join use it.

**Check:** `nm -gU` of the built core: exactly the names of `core/EXPORTS` and 25 `retro_`; the core reports `-lazpy.6`; `hooks.cpp`'s object is in the link (this proves the glob); `core_exports.py --check`; the tools' own tests. **Fault:** take one old name out of `core/EXPORTS`: `gate_f2.py`'s symbol check and `core_exports.py --check` go red.

## B: lid, battery, POWER, then sleep (about 100 calls)
**Waits for:** A. **Files:** `core/patches/0027-lazpy-lid-battery.patch`, `0028-lazpy-power.patch`, `0040-lazpy-sleep.patch`, `tests/host/lazpy_sleep_rule_test.cpp`. **Read:** plan section 1 (Calls: lid, battery, POWER; all of "Rules that decide the hard cases"), rows H5, L1 to L3.
1. **0027**, `lazpy/system.cpp`. Reach PTM with `system.ServiceManager().GetService<...Interface>("ptm:u")` and a small public accessor in `ptm.h` (`ptm` is protected there; `shell_open` ~:163 is private). `lid_set`: write `shell_open`; if it changed, call `sleep_hook(Closed or Opened, 0)` when not null; same value = 0 and nothing else. `lid_get`: 1 open, 0 closed.
   Battery: the shared page is the only store. `battery_state` (`core/hle/kernel/shared_page.h:41-46, :82`): adapter bit 0, charging bit 1, level bits 2 to 4. `battery_set` writes the fields that are not -1 (level 0..5, others 0 or 1, else -3 and nothing written). The PTM getters read the page: `GetAdapterState` :31 (adapter; today it returns the charging flag), `GetBatteryLevel` :49, `GetBatteryChargeState` :59. Defaults must stay full, charging, adapter (`shared_page.cpp:67-78`; no edit there). Fault `battery`: `GetBatteryLevel` always says full.
2. **0028**, `lazpy/power.cpp`. `power_press`: lid closed → -3; `AppUnread()` -1 → -1, not 0 → -4. HOME option on (`lazpy_home_on`, `applet_manager.cpp:28`): send `PowerButtonClick` (8); else `OrderToClose` (11). `power_after_read(8)`: when no real HOME Menu is registered, send `OrderToClose`. Fault `power`: this second message is not sent. Read the lid with `lazpy_lid_get()` (0027, declared `extern "C"`; both are must-haves), before you take the HLE lock.
3. **0040**, `lazpy/sleep_rule.h` (pure, only `<cstdint>`) and `lazpy/sleep.cpp` (fills `sleep_hook` at static initialisation).
   `uint32_t NextMessage(bool lid_open, uint32_t unread, SleepEvent event, uint32_t read)`: 0 = leave the slot alone, else the message to send. It is the plan's table, row by row; `Read` with `read` = `None`, `SleepQuery` or `SleepAccepted` gives 0. Numbers: `SleepQuery` 3, `SleepAccepted` 5, `SleepAwake` 6 (`applet_manager.h:54-67`). **`SleepCancelledByOpen` (4) is never sent.**
   `apt.cpp`: `AppletUtility` :724, command 4 → `Allow`; `ReplySleepQuery` :998, reply 1 → `Accept`, others nothing; `ReplySleepNotificationComplete` :1010 → `Complete`. Only for the Application's id. The replies to the program stay as they are.
   HOME, `applet_manager.cpp:1772-1777`: when the button goes down but the lid is closed or `SleepAwake` is unread, send nothing **and** do not update `last_home_button_state`, so that the next tick tries again. If neither is the case the code does what it does today.
   Faults: `accept`: the ACCEPT reply is ignored; `allow`: command 4 is ignored.
4. H5, `tests/host/lazpy_sleep_rule_test.cpp`: compile `sleep_rule.h` alone (`c++ -std=c++20 -Wall -Wextra -Werror`), a small simulated slot, one line per table row, and the three orders of row H5; after each order with the lid open, the last message is `SleepAwake`. The header lives inside the patch: the test takes the path of the patched source as an argument. Give the main session the one Makefile rule in your report.

**Hand-planted fault for H5:** ACCEPT with the lid open sends `SleepAccepted`: the first order goes red.
**Do not touch:** `ptm.cpp` from :69 on (lane E's 0034), `SendNotification`, any `serialize`.

## C: voices (about 40 calls)
**Waits for:** A. **Files:** `core/patches/0029-lazpy-voices.patch`. **Read:** plan section 1: Calls (voices), "Voice row", the rule on a muted voice; row L4.
1. `lazpy/voices.cpp`, `voices.h`: `extern uint32_t voice_muted` (bit i = voice i, 24 bits; more bits → -3). It is not reset by a load: the host sends it again anyway.
2. `audio_core/hle/hle.cpp:417-427`: a muted voice is mixed into a scratch `QuadFrame32` made once per frame, never skipped: `MixInto` (`source.cpp:28-62`) also moves the volume ramp. `Tick` is unchanged. Fault `mix`: a muted voice skips `MixInto`.
3. `voice_table(out, row_words, rows)`: at most 24 rows and `min(row_words, 40)` words each, the rest of the caller's row zero; returns the rows written. Null pointer, 0 words or 0 rows → -3. Fields from `Source::state` (`source.h:123-170`) by a const accessor in `source.h`, filled in `source.cpp`; `DspHle::Impl` is private, so `DspHle` gets one public const function. `dynamic_cast` of `system.DSP()` fails (not the HLE sound) → -1. Looping = `current_buffer_is_looping`. Word 32 = `adpcm_state` `yn1` in the low half, `yn2` in the high half: the decoder's state after the buffer was decoded; say so in the header. Word 33 = `last_buffer_id` (`source.h:155`): a sound that starts and ends inside one frame shows "off, buffer 0" at the frame's end, and only this word tells that it played.

**Check:** compile both ways; patch alone at fuzz 0; a `static_assert` that the row has 40 words. L4 proves it later.
**Do not touch:** the final mix, `Source::state`, any `serialize`.

## D: texture and target lists, physical read (about 80 calls)
**Waits for:** A. **Files:** `core/patches/0030-lazpy-textures.patch`. **Read:** plan section 1: Calls (textures, physical read), "Texture row", the rule on lists; row L5.
1. `lazpy/textures.h`: the 16-word row as a struct with a `static_assert`, and `extern TexWatch* tex_watch` (null = off). Word 7 (`stride`) is in **pixels**, for textures and targets, and the header says so: `TextureInfo::stride` holds bytes per tile row and must be converted, `SurfaceParams::stride` holds pixels already. Each hook is `if (LazPy::tex_watch) [[unlikely]] { ... }` and nothing else when off.
2. Hooks in `video_core/rasterizer_cache/rasterizer_cache.h`:
   - `GetTextureSurface(const FullTextureConfig&)` :555, after `info` is made, when its address is not 0: kind 0, or 2 when `info.is_shadow_source`. **Not** in the `info` overload below it: new cube faces go through that one and would be listed twice.
   - `GetTextureCube` :628, after the `width == 0` test and **before** `if (new_surface)`: one row per address that is not 0, faces 1 to 6 in the order px nx py ny pz nz, kind 1. Fault `cube`: list them only when `new_surface`.
   - `GetFramebufferSurfaces` :712, after `depth_params.UpdateParams()`: kind 3 when `using_color_fb`, kind 4 when `using_depth_fb`; address, width, height and format from `color_params`/`depth_params` in the PICA's own numbers (`config.color_format`, `config.depth_format`); viewport from `viewport_clamped`; flipped from `config.IsFlipped()`.
   - `BindShadowCube` in `vk_rasterizer.cpp:740` and `gl_rasterizer.cpp:754`: one line per face, kind 2 with the face number.
3. `lazpy/textures.cpp`: building list and shown list, 1024 rows each, allocated by `tex_watch(1)` and freed by `tex_watch(0)`. `tex_watch(1)` while on empties both lists and allocates nothing (the host sends it again after every load and reset). Key = kind, face, address, width, height, format; a small open hash, no search through all rows; a repeat adds to `uses` and takes the newer viewport. Row 1025 only raises `dropped`. `tex_frame()`: if the building list has rows it becomes the shown one, then building starts empty; if it has none, the shown list stays. `tex_list` copies `min(row_words, 16)` words per row in order of first use. `Settings::values.graphics_api` is software → `tex_watch` gives -6.
4. `read_phys(addr, out, len)`: `GetPhysMemRegionInfo` (`core/memory.cpp:950`) accepts the address one past the end, so check with 64-bit sums `addr >= start && addr + len <= end`; `len` 0 or null → -3. Then `system.GPU().FlushRegion(addr, len)` (`video_core/gpu.h:59`), then copy from `GetPhysicalPointer` :996. Say in the header: only between frames.

**Check:** compile `video_core` and `citra_libretro` files both ways; patch alone at fuzz 0.
**Do not touch:** `GetSurface`, `ValidateSurface`, the return values, `memory.cpp`.

## E: drain, slider, steps, cycles, cheats (about 70 calls)
**Waits for:** A. **Files:** `core/patches/0031-lazpy-drain.patch`, `0032-lazpy-slider.patch`, `0034-lazpy-steps.patch`, `0035-lazpy-cycles.patch`, `0038-lazpy-cheats.patch`. **Read:** plan section 1, Calls; step K4.
1. **0031**, in `citra_libretro.cpp` right after `DrainAsyncOperations` (:738-761, static): `lazpy_drain`: not powered on → -1; `Core::LazDbg::g.stopped` → -5 (as `retro_serialize_size` :771, since draining runs the guest); drained → 0; else -2. No lock around it: it runs the guest loop.
2. **0032**, `lazpy/slider.cpp`: 0..100 → `Settings::values.factor_3d`; -1 → the value the option gave (`core_settings.cpp:1171`), kept at the first call; else -3. `hid.cpp` needs no edit: `UpdatePadCallback` :148-156 copies the setting at each pad tick. Fault `slider`: nothing is written.
3. **0034**, `lazpy/steps.cpp` plus `ptm.cpp`: globals `total`, `per_hour`, -1 = not set. `GetPedometerState` :69 says counting when `total` is set; `GetStepHistory` :79 uses `per_hour` when set (today `Settings::values.steps_per_hour`); `GetTotalStepCount` :101 gives `total` (0 when not set). Keep at least four unchanged lines between your edits and `GetBatteryChargeState` (:59-67, lane B).
4. **0035**, `lazpy/cycles.cpp`: `system.CoreTiming().GetGlobalTicks()` (`core/core_timing.h:277`).
5. **0038**, `lazpy/cheats.cpp`: `system.CheatEngine().GetCheats()`; index out of range → -3; the name is cut to `max` and always ends with 0; `cheat_set` uses `SetEnabled`. Fault `cheat`: `cheat_set` returns 0 and does nothing.

**Check:** compile both ways; each patch alone, and all five in order, at fuzz 0.
**Do not touch:** `retro_serialize_size`, `hid.cpp`, `cheats.cpp`.

## F: host, ABI 12 (about 100 calls)
**Waits for:** nothing: the signatures are fixed in the plan. **Files:** `host/controls.c`, `host/controlsev.c`, `host/controls.h`, `host/azhost.h`, `host/api.c`, `host/core.c`, `host/state.c`, `host/mem.c`, `host/pins.h`, `host/azhost_main.c`, `python/libazahar/_abi.py`, `tests/host/`, `tests/hostfake/`, and in `Makefile` only the `TEST_SRC` line and rules for your fake cores (phase 23 changes other lines of it). **Read:** plan section 1 "Calls" and "Rules" (after a load), section 2, steps H1 to H4, rows H1 to H4 and H6.
1. **`controlsev.c`, pure (H1, H6):** range checks; decoding of the 40-word and 16-word rows into structs; `azh__code_range(header bytes, length, &start, &end)`: `.3dsx`: code segment size at 0x10, loaded at 0x00100000; `.cxi`: text address and size from the exheader; anything else or a short header: 0x00100000 to 0x04000000. Every offset and length is checked before use.
2. **`controls.c` (H2, H3):** one table row per part: names, pointers, count. All / none / half as `azh__guest_bind` (`host/guestdev.c:43-79`) does it; called in `azh_core_open` after `azh__net_bind` (`host/core.c:116-119`) with the same kind of message. A part that is not there: `AZH_E_NEEDS_LAZPY_CORE`, "`<call>` needs core lazpy.6". Order test as `gate()` `guestdev.c:82`.
   Public calls: `azh_lid_set/get`, `azh_battery_set/get`, `azh_power_press`, `azh_voice_mask`, `azh_voice_table`, `azh_tex_watch`, `azh_tex_list`, `azh_read_phys`, `azh_slider`, `azh_steps`, `azh_cycles`, `azh_cheat_count/get/set`. Internal: `tex_frame` before each `retro_run` while watching, `drain`. The core's codes become errors with a sentence: -3 of `azh_power_press` "the lid is closed" and its -1 "the app has not started its applet service yet", -4 "a message to the app is still unread", -5 "the guest is stopped: run on first", -6 "the software renderer keeps no texture list".
   Kept values: battery (each of the three alone), slider, steps, voice mask, cheat switches by index, watch. `azh__controls_reapply()` sends only what the caller has set, after a good `azh_load_state`, `azh_state_mem_load` and `azh_reset`, beside `azh__dbg_clear()` in `host/api.c`; `azh_close` forgets them. Lid and POWER are never sent again.
3. **ABI:** 11 → 12 in `host/azhost.h:10`, the layout rows in `host/api.c:220, :278`, `_abi.py:68` and its declarations. `AZH_STATE_META_ABI` stays 3. `host/pins.h:10-12`: add `-lazpy.6` to the list, the text and the comment.
4. **Drain (H3):** `host/state.c:499` and `:700` use a bound `lazpy_drain`: 0 goes on; -5 → "the guest is stopped: run on first"; else today's text. Not bound: as today. `:282` and `:638` stay.
5. **Code writes (H4):** at boot keep the code range of the app file. After a good `azh_write` whose range overlaps it, call the bound break export once with op 2 and address 0xFFFFFFFC; ignore its result. Reason: `lazpy_break` clears the translated code of all cores for every operation, also for an address that is not in its list, and leaves the list alone. Put this in a comment. Not bound: nothing.
6. **Texts (H4 row):** `azhost --help` and `-h` print the usage and exit 0. `host/api.c:443`: when the core's message says the file is encrypted: "`<file>` is encrypted. libazahar runs unencrypted homebrew only.", the file's name without its folder.

**Tests:** plan rows H1, H2, H3, H4, H6 in `tests/host/` and `tests/hostfake/` (model: `fakecore_guest.c` built with `-DFAKE_ALL`, `-DFAKE_THREE`, `-DFAKE_NONE`). One value past the end per **kind** of check, not per call. Run `make check && make && make test-version` and `make test-host`.
**Faults by hand:** level 6 accepted (H1); row decoding off by one word (H1); no `reapply` after a load (H3); the range test always no (H6). Leave a note for the main session how to plant the last one in the host for L1.
**Do not touch:** `emulator.py`, `_worker.py`, other lines of the `Makefile`.

## G: Python (about 70 calls)
**Waits for:** F, and phases 20, 22 and 23 joined. **Files:** `python/libazahar/_controls.py`, `python/libazahar/_worker.py`, `tests/python/test_p25_controls.py`. **Read:** plan section 1 "Calls", steps P1 and P2, row P1; `_worker.py` `_op_camera` and `_OPS`.
1. `_worker.py`: one `_op_...` per host call after the model of `_op_camera`, each entered in `_OPS`. Rows travel as bytes. No other change in the file.
2. `_controls.py`: frozen `Battery`, `Voice` (fields named after the plan's voice row), `Texture`, `Target`; classes `Voices`, `Gpu`, `Cheats`, `Cheat`, each given a `request(op, *args)` function and a `changed(kind, args)` function, so that they know nothing of `Emulator`. Values are checked here first, with the plan's errors. `None` in `set_battery` is sent as -1. `emu.cheats[key]`: a name takes the first cheat of that name, an int is an index. `solo(id)` = mask of all others.
   `textures()` gives kinds 0 to 2, `targets()` kinds 3 and 4; format as a name, unknown numbers as `"0x.."`.
3. Report for P2 (main session): the exact lines for `emulator.py`: `close_lid`, `open_lid`, `lid`, `set_battery`, `battery`, `press_power`, `set_slider`, `slider`, `set_steps`, `cycles`, `voices`, `gpu`, `cheats`; which call `_split.changed`, and the two refusals as in `set_camera`.

4. **For phase 26** (its plan needs this and nothing more): every column of a texture row reaches Python (`stride`, `kind`, `face`, `flipped`, `viewport` too); `emu.gpu.read` allows at least 4 MiB per call; `voices.muted` returns the kept mask; the "refused in a callback" check is NOT in `_controls.py`: P2 puts it into the public methods of `emulator.py`, because phase 26 calls the request functions from inside a run.
5. The host's calls, codes and error rules are in `docs/reviews/p25-f-report.md`, "Lane G (Python) must know".

**Test:** row P1 on a fake `request`: the list of requests is equal, one call each. **Fault:** `None` sent as 0.
**Do not touch:** `emulator.py`, `_split.py`, `__init__.py`, `_abi.py`.

## H: test apps (about 60 calls)
**Waits for:** nothing. **Files:** `testapp/` and `testapp-tone/`. **Read:** plan section 4, rows L1, L2, L4, L5; `testapp/source/control.c:53-100, :165-167`, `hooks.c` `on_apt` ~:134, `record.c`, `scene3d.c`, `testapp/tests/host_test.c`.
1. Keys in `control.c`, parsed like the others: `sys=N`, `sys_refuse=1`, `sys_allow_at=N`, `cube=1`. Unknown or bad values as today.
2. `sys=N`, every N frames one line by a new `record_fmt_sys`: shell, battery level, charging, adapter (PTM), step total, counting, slider (thousandths), the shared page's battery byte, `sys_answer()`. `ptmuInit` only when `sys` is set. `sys_answer()`: `__attribute__((noinline))`, returns 0x51; its address is logged once at the start, so that a test can change the constant. The APT hook also runs with `sys`, and logs sleep, wake, exit (today it logs only with `home=2`); hooks write the log between frames, not from the hook, if the existing code does so.
3. `sys_refuse=1`: `aptSetSleepAllowed(false)` at start; `sys_allow_at=N`: `true` at frame N.
4. `cube=1` in `scene3d.c`: six 8×8 faces, one plain colour each, `C3D_TexInitCube`, one quad drawn **every** frame in the 3D scene. The face addresses need no logging: the list gives them.
5. `testapp-tone/source/main.c`: reads `sdmc:/tone/control.txt`; `voices=2`: channel 1 plays 880 Hz from the same start frame, channel 0 changes its volume once at a fixed frame (write it into the README). No file: exactly today's sound.

**Check:** the app's host tests (`record_fmt_sys`, the new keys); `make testapp testapp-tone` with devkitARM's PATH from `docs/map/runners.md`. **Fault:** swap two fields of `record_fmt_sys`: host test red. Both READMEs get the new keys.
**Do not touch:** the default log lines: other tests compare them.

## I: live rows (about 90 calls)
**Waits for:** G, H, the join and main's P2. **Files:** `tests/python/test_p25_live.py`, `tests/python/test_state_cores_live.py`. **Read:** plan section 5 (Live), `tests/python/test_audio_live.py` (tone analysis), `docs/map/rules.md` rule 5.
1. Core: the joined dev core by `LAZ_CORE`. All runs under `sh tools/maclock.sh wait p25-i`, one emulator at a time, `runs/p25/i/`.
2. One module fixture per row boots once, does the whole input, keeps the log and closes. Then one small function per part, which only reads: `test_l1_battery`, `_slider`, `_steps`, `_cheat`, `_cycles`, `_code_write`, `_sleep`; `test_l2_asleep_state`, `_allow_again`, `_power`; `test_l3_power_home`; `test_l4_mute`, `_ramp`, `_after_sleep`; `test_l5_list`, `_depth`, `_read`. L2's fixture takes L1's asleep state, or the file named by `LAZ_P25_ASLEEP` (the fault run needs a good one, since its own L1 makes none).
3. L1's order: boot with `sys=2` and the one-line cheat file → ready → in-memory state → the core's own values → set battery, slider, steps → load the ready state → cheat off → cycles over 60 frames → code write at `sys_answer` → `close_lid()`, 30 frames, save a state file → `open_lid()` → `reset()`.
4. L4: the volume change must fall **inside** the muted part of the third replay. Compare samples after the unmute byte for byte with the first replay.
5. L5: compare the whole list, order included, between frames N and N+5. If it differs for a good reason of the app, report it; do not loosen the test.
6. L6: in `test_state_cores_live.py` `old5_core` replaces `old_core`; one line `close_lid()` on lazpy.5 raises `NeedsLazpyCore`, then the run goes on. Same number of boots. Update the file's head.
7. Time 20 in-memory loads on lazpy.5 and on lazpy.6 in boots that run anyway; give both medians. Keep L1's asleep state with its recipe in `runs/p25/states/`.

**Faults:** the main session builds the fault core and runs your file row by row (`-k`), once each, with `LAZPY_FAULT=battery,slider,cheat,accept` for L1 (together with F's host fault), `allow` for L2, `power` for L3, `mix` for L4, `cube` for L5. State in your report which function must go red for each. A fault run may crash: rule 5's signal handler goes into the process that loads the core.
**Do not:** add a boot, take a screenshot, or raise a limit to make a row pass.
