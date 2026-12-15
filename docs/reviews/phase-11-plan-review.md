# Phase 11 plan review (adversarial, read-only, opus)

Date: 2026-12-15. Reviewed: `docs/plans/phase-11.md` (508 lines), with `docs/research/feature-gap.md`,
`docs/map/rules.md`, `docs/map/runners.md`, items 1101-1114 and the phase item 1100. Claims were checked against
`host/`, `python/libazahar/`, `testapp/`, the root `Makefile`, CI workflows and the core source under
`dl/azahar-src/build-src/azahar-unified-source-2126.2/src/` (written `core:` below; paths after it are relative to
`src/`).

## Verdict: go-with-fixes

The plan is well researched and most core facts check out: retro_reset is bound, the cheat loader reads
`cheats/{title_id:016X}.txt` at boot, there is a sensor callback path in `LibRetroMotion`, the swkbd default applet
answers with the CFG username, and `ENABLE_GDBSTUB` cannot build for libretro, so breakpoints rightly need a core
patch. But one gate cannot pass (gyro is scaled by wall-clock time), several gates cannot prove what they claim, and
the staging has no step that deploys the rebuilt DLL to the PC live install the requester actually uses. All of
this can be fixed in the plan text without changing the phase's scope. Rev 1 should fix every blocker and major
before any lane starts.

Counts: 1 blocker, 11 major, 22 minor.

---

## Blocker

### B1. Gyro readings depend on the wall clock, so the L5 gate, E2E step 6 and motion replay cannot pass

- Plan: D6 (lines 118-130), the L5 gate (lines 346-366, "logs the values within rounding"), E2E step 6 (line 414).
- Evidence: `core: core/hle/service/hid/hid.cpp:403-409` computes `gyro *= gyroscope_coef * stretch`, where
  `stretch = system.perf_stats->GetLastFrameTimeScale()`. `core: core/perf_stats.cpp:194-198` and `:104-106` take
  that from `Clock::now()` (`previous_frame_length / FRAME_LENGTH`), and `EndSystemFrame` is called from
  `core: video_core/renderer_base.cpp:46`. A headless host runs frames much faster or slower than 60 Hz, and under
  load 90 the speed varies from frame to frame, so the gyro value the guest sees changes from run to run. Accel is
  not scaled this way: `hid.cpp:86` coef 512, cast to s16 at `:351-360`.
- Fix: (a) Gate accel exactly: input milli-g times 512 / 1000, cast to s16, logged by the test app, must match
  exactly. (b) Gate gyro by sign and non-zero only, plus an order-of-magnitude band that still catches the planted
  "57 times too big" (degrees passed as radians) fault. (c) Write in USING and in D6 that gyro values are scaled by
  host frame time and are not deterministic. Motion recipes replay accel exactly and gyro only roughly. (d) Add a
  deferred item for the core wave: a patch that pins `stretch` to 1.0 when exact inputs are on. (e) Change E2E
  step 6 to check accel exactly and gyro by sign.

---

## Major

### M1. "Narrows to one address" is impossible with the test app

- Plan: L1 gate (line 268), E2E step 3 (line 411, "check one address left").
- Evidence: `testapp/source/main.c:25-26` keeps the frame counter in `g_record` and a heap copy `g_heap_record`
  ("same values, same frame"), copied with memcpy at about `:153`. Every value search therefore ends with at least
  two hits, and frame and vblank counters can be equal too.
- Fix: the gate expects exactly the set {`&g_record.<field>` from the ELF symbol, the heap copy at the address the
  test app logs in its start line}. Or search for the unique word L3 adds (a value no other field ever holds) and
  then expect one hit.

### M2. A page-by-page probe writes about 150k ERROR lines per search

- Plan: D2 (lines 81-88), L1 commit 1.
- Evidence: every unmapped read goes through `mem_fail` (`host/mem.c:142-157`) to `azh_fail`
  (`host/api.c:24-35`), which logs at AZH_LOG_ERROR. Probing the regions of `core: core/memory.h:188-255` page by
  page (including the 256 MiB NEW_LINEAR window and the unmapped parts of HEAP and LINEAR) means tens of thousands
  of unmapped pages, so roughly 9 MB of host.log per probe. That also makes the search slow on a loaded Mac.
- Fix: add a quiet host probe to L2's ABI 7 (`azh_mem_probe(addr, len, uint8_t *bitmap)` that uses
  `IsValidVirtualAddress` the way `LazpyCheckRange` does at `core: citra_libretro.cpp:785-812`, with no log), or
  pass a quiet flag. Add a test that a search adds fewer than N lines to host.log.

### M3. A size call followed by a save call serializes and drains twice

- Plan: D5 (lines 108-116), L2 commit 2 (the 3-call API `azh_state_mem_size` / `save(buf, len)` / `load`).
- Evidence: `core: citra_libretro.cpp:724-742`. `retro_serialize_size` drains async work, runs VBlanks, serializes
  and caches the result. `host/state.c:255` (save_core) relies on this. With two host calls the guest can run on
  between them, the size can change, and guest time advances twice, unlike the file route.
- Fix: one call that serializes once into a host-owned buffer, for example
  `azh_state_mem_save(void **buf, size_t *len, int32_t *frames_run)` plus `azh_state_mem_free(void *)`, or keep
  the size-then-copy pattern but take the bytes from the core's cached buffer from the size call. Report the
  VBlanks the drain ran, and document that a save drains.

### M4. After reset the host still holds a dangling VkImage

- Plan: D4 (lines 98-106), L2, L7 `live reset --shot`.
- Evidence: `host/vk.c:108-121` (`cb_set_image`) stores `s->vk.img` and sets `img_valid = 1`
  (`host/azh_internal.h:137-142`). `retro_reset` (`core: citra_libretro.cpp:525-530`) calls Shutdown, which
  destroys the renderer, and then loads again. A shot taken before the next frame reads a freed image.
- Fix: `azh_reset` clears `img_valid` and the readback state. A shot before the next frame returns AZH_E_ORDER,
  or the reset runs one frame before it returns. Add a test that takes a shot right after reset.

### M5. Cheats and the patched console name persist in the reused workdir

- Plan: D7 (lines 132-143), D8 (lines 145-157), L3 and L6 gates.
- Evidence: `python/libazahar/emulator.py:219-231` keeps `<workdir>/sys/` between runs (for the warm shader
  cache; fresh_sd clears only the SD). The cheat file goes to `sys/.../cheats/0000000000000000.txt`
  (`core: core/core.cpp:515-522`, `core: core/cheats/cheats.cpp:81-104`, `CheatsDir` from
  `core: common/file_util.cpp:1028`), and every .3dsx has title id 0. The CFG config file is written once and
  read on every boot (`core: core/hle/service/cfg/cfg.cpp:967-1023`, `:1049`). A later run with no `cheats=` or
  `keyboard_text=` in the same workdir, pool slot or live slot silently gets the old cheats or name. That changes
  default output, which exit gate 4 forbids.
- Fix: when `cheats=None`, delete the cheat file if it carries our marker line (refuse to touch a foreign one).
  When `keyboard_text=None`, restore the saved original username block. Add one gate per feature: run with the
  feature, then run again in the same workdir without it, and the log and PNG hashes must equal a clean run.

### M6. keyboard_text with state=, and the CFG buffer inside savestates

- Plan: L6 (lines 368-384), D8.
- Evidence: the plan patches the CFG and then resets. A reset reboots from scratch (`citra_libretro.cpp:525-530`),
  so a state passed with `state=` is lost. `cfg.cpp:45-52` (`Module::serialize`) saves `cfg_config_file_buffer`
  in every state, so loading a state restores the old name anyway.
- Fix: refuse `keyboard_text` together with `state=` with a clear error, or document that the state's name wins.
  When the config file already exists, patch it before boot (no reset needed, which also removes L6's dependency
  on L2's reset). Use reset or a second boot only for a fresh workdir where the file does not exist yet. Patch the
  username block in place: never delete the file to regenerate it, because `FormatConfig` (`cfg.cpp:927-960`)
  draws a new random console unique id.

### M7. Exit gate 4 compares against something the test does not compare against

- Plan: exit gate 4 (line 31).
- Evidence: `tests/python/test_determinism.py` compares two runs of the same build. It has no phase 10 baseline.
  L3 also changes the test app (it logs a word every 30 frames), so log and PNG hashes cannot equal phase 10
  outputs.
- Fix: make the new test-app hooks opt-in (through the control file), so the default test-app run is unchanged.
  Before wave 1, record golden digests from the phase 10 build with the phase 10 test app (or use
  `runs/release-fixtures`), and add a test that compares a default run of the new build against them.

### M8. Merging is not deploying: no DLL rebuild or PC deploy step, and the test app is not in git

- Plan: staging (lines 417-424), R3.
- Evidence: the requester runs live sessions on the PC live install (`HANDOFF.md`: host DLL under
  `D:\lazpy\live\host\fadead6103`). Phase 10 needed its own PC DLL lane (laz-1009, brief p10-D). After L2 (ABI 7),
  L5 (ABI 8) and F, nothing rebuilds the DLL from merged main or puts it in the live install, and the L6 and L7 PC
  smokes need DLLs built from main. `.gitignore` ignores `build/` and `*.3dsx`, so "merge L3 first so later lanes
  get the new test app" (line 422) delivers no binary. CI fetches the released test app
  (`.github/workflows/macos-live.yml:32`, `test-windows-live.yml:50`, `tools/fetch.sh --testapp`), which lacks
  the hooks.
- Fix: add a main-loop step (or a p11-D lane) after each host-changing merge. It rebuilds the DLL from main on the
  PC, runs the layout check (`check_layout`, `python/libazahar/_abi.py:241`) as its gate, deploys it to the live
  install, and tells the requester. After L3 merges, build the test app on main and copy `testapp.3dsx` and its
  ELF to `build/` on the Mac and to the PC lane folders. The tests that need the new hooks must skip with a clear
  reason on the released test app, or the fetch pin must be bumped after a test-app release.

### M9. A recipe cannot replay cheats, keyboard text, motion or a reset segment

- Plan: L7 (lines 386-403).
- Evidence: `python/libazahar/_live_holder.py:305` (`_new_segment`) writes header keys for app, elf, seed, watch,
  sd-file, sd-link, state, exact-inputs, stop-on-fault and core, and the column line ends at the C-stick.
  `python/libazahar/_live_recipe.py` builds replay argv from those keys only. A reset segment would replay as a
  boot with no seed, while the live SD at reset time holds the files the app wrote. The gate "the recipe replays
  to the same PNG hashes" is unsound.
- Fix: add header keys and argv for `--cheats`, `--keyboard-text` and `--motion`. Widen the columns to the 15-field
  record. At reset, snapshot the SD the way a state segment does, or mark the segment "not replayable" in its
  header and in the drain note. With B1, gyro rows replay only roughly.

### M10. No load policy for timing and RSS gates on a Mac at load 90

- Plan: L2 gates (reset and raw-state RSS loops), reset waits, R7 (5 s wall threshold), all Mac gates.
- Evidence: `docs/map/rules.md` rule 7 and `docs/map/runners.md` ("wait for load under 10 before timing runs").
  `tools/maclock.sh take` exits 1 when the lock is held (no blocking wait). The reset op runs a full boot, but the
  plan names no timeout for it. The live heartbeat is 30 s, while boots under load take longer.
- Fix: give the reset op a boot_timeout-sized wait. Scale every timeout by a load factor. Run timing and RSS gates
  only when load is under 10, or on the PC. Base R7 on bytes scanned per call, not seconds. Add a small blocking
  wrapper around `maclock.sh take`, so four wave 1 lanes queue instead of failing.

### M11. L2 and L5 are too big for about 100 tool calls

- Plan: lanes table (lines 230-240), L2 (lines 272-299), L5 (lines 346-366).
- Evidence: L2 holds host reset, raw states, exports, `.def`, Python API, live op, docs, PC DLL build and four
  gates. L5 grows the C record (`host/input.c:108`, `:174`, `:257-279`, `azhost_main.c`, the api.c constant rows,
  `run.c`) and the Python side (`_abi.py:58`, `inputs.py:77,140,158,189`, `_cli.py:52`, `emulator.py`,
  `_live_steps.py` positional `Held`), plus the PC DLL.
- Fix: take the PC DLL build and test out of every lane into the deploy step of M8. Split L2 into L2a (reset) and
  L2b (raw states), run in sequence in the same worktree with fresh briefs. Split L5 into C record growth and
  Python plus CLI.

---

## Minor

1. **D5 names a code that does not exist.** `AZH_E_STATE` is not defined. The code is `AZH_E_SAVESTATE = -10`
   (`host/azhost.h:13-16`). Fix the name.
2. **Wrong Makefile path** (files list, lines 192-213). The `.def` rule is in the root `Makefile:102-104`, not
   `host/Makefile:101-104`.
3. **D1 ranks are off by one** (lines 48-58). Research rank 1 is live memory (laz-1008, done), domains is 2,
   motion is 6 (`docs/research/feature-gap.md:256-286`, item 1105). Use the research ranks.
4. **D4's reason is wrong.** "The first loop recreates the renderer" is false. `first_run_loop` only registers the
   core thread id (`citra_libretro.cpp:301-303`). `do_load_game` and `System::Load` recreate it
   (`citra_libretro.cpp:395-453`). Fix the text. The M4 fix still applies.
5. **D6's C-stick precedent is wrong** ("as phase 9 did for the C-stick"). The C script reader takes 7 fields only
   (`host/azhost.h:31`, `host/input.c:257-279`). Python takes 7 or 9 (`_cli.py:52`). Specify both readers for 15
   fields. Make neutral accel z = -1000 mg in Python `Held`, the C script reader and the host's initial held
   record, because a zeroed record (`input.c:108` memset) means 0 g, not resting.
6. **Exact inputs do not cover motion.** The latch in `core: environment.cpp:220-280` covers joypad, analog and
   pointer only. Latch sensor values in the host at input_poll, or document the gap.
7. **The raw header uses AZH_ABI_VERSION.** L5's bump to 8 would make L2's persisted raw bytes refuse to load.
   Give the raw header its own version, like `AZH_STATE_META_ABI` (`azhost.h:11`).
8. **Hash the app once at boot.** `write_meta` (`host/state.c:296`) hashes the app on every save. Raw saves in a
   loop on a large .3ds would rehash every time. Cache the hash at boot.
9. **test_abi7.c cannot link api.c or state.c.** `TEST_SRC` (`Makefile:56`) holds pure modules only. Put the raw
   header codec in a pure module and add it to `TEST_SRC` and `WIN_TEST_SRC`.
10. **The live protocol has no version.** `_dispatch` (`_live_holder.py:490`) answers "unknown op" to a new verb
    sent to a holder started by older code. Write a protocol number in session.json and status. On a mismatch,
    tell the user to restart the session.
11. **Domains need care.** Name each run when one window holds several (heap and stack share the HEAP window).
    Remove the LINEAR and NEW_LINEAR alias duplicates (`memory.h:188-255`). Leave IO, VRAM and DSP out of the
    default search (a VRAM read flushes the rasterizer). Search needs the lazpy core, so skip it on the stock
    core (`memory.py:45`).
12. **L1 cannot wire the cache drop on reset**, because reset is L2's API. Assign it to the main loop at merge.
13. **L5 and L6 touch the same hunks.** Both add a boot argument (`motion=`, `keyboard_text=`) to
    `Emulator.__init__` (`emulator.py:238`), `_boot` (`:302`) and the `_cli` run parser. "Different hunks" is not
    true. Run them in sequence, or have the main loop take the signature edit.
14. **A failed reset needs a state.** If `do_load_game` fails, `game_loaded` is false. The host must set phase
    DEAD, and every later call must return AZH_E_ORDER.
15. **Cheats with state= and reset.** A reset keeps the loaded title id, so `LoadCheatFile` returns early
    (`cheats.cpp:81-104`) and does not reread an edited file. A state load reconnects the engine
    (`core.cpp:996`). Gate both cases. The cheat address must come from the ELF, never be hard-coded.
16. **The test app motion hook must enable the sensors.** HID updates accel and gyro only after the app calls
    `HIDUSER_EnableAccelerometer` and `HIDUSER_EnableGyroscope`. Put this in the L3 brief.
17. **The HOME deferral reason is overstated** (deferred table, lines 62-68). HOME is mapped to L3, and screen
    swap is on L3 (`citra_libretro.cpp:210-211`, `:258-290`, options `citra_swap_screen_mode=Toggle` at
    `host/options-default.txt:23`). A host-only route (swap mode Hold, plus a one-frame press) may work without a
    core patch, though the HLE behavior of HOME is still unknown. Make it a host-wave spike, not a core-wave item.
18. **Silent drops from the phase item.** The title of `1100-phase-11-feature-parity.md` still promises mic, 3D
    eye and HOME. Its list after rank 15 (camera, local wireless, GDB stub, .ctm movies laz-833, NFC/amiibo,
    disassembly helper, IPC log) does not appear in plan section 10. Name them as deferred in section 10, retitle
    the item, and add the deferral to the handoff's "Waiting on Guy" so he sees it.
19. **The deferred item files do not hold their reasons yet.** The plan says "their item files keep these
    reasons", but item 1108 and the others still say "Exit gate: set by the phase 11 plan". Write each reason into
    its item in the same commit as rev 1.
20. **The main-loop estimate is low** (hours, lines 483-494). 3 h does not cover 3 PC deploys (M8), the test-app
    copy, four merges and E2E on two machines. Budget 5-6 h.
21. **Wave 1 queues on one Mac lock.** All four wave 1 lanes need the Mac emulator. With the Mac at load 90,
    move the PC-able gates to the PC (at most two copies, one job at a time, `runners.md`) and expect wave 1 to run
    mostly in sequence.
22. **E2E outputs need storage map rows.** `runs/p11-e2e/` must get a row in the storage map (with size and keep
    rule) in the commit that creates it.

## Checked and fine

- Rules: no private project names of the owner appear in the plan, items 1101-1114 or the research (grep for the
  owner's other project names and his name returned nothing). The plan commits no core, dylib, ROM, key or game
  screenshot. Test-app screenshots only.
- Core facts that check out: `retro_reset` is bound (`host/core.c:48`). The `retro_cheat_set` no-op
  (`citra_libretro.cpp`, pristine `:750-752`) justifies the file route. The cheat run interval is 50M ticks
  (`cheats.cpp:18`). `*citra_enabled` marks an enabled cheat (`gateway_cheat.cpp:470`). The libretro build
  registers the default swkbd (`citra_libretro.cpp:95`, `core: frontend/applets/swkbd.cpp:149-168`). Motion is
  `port:0` through `LibRetroMotion` (`core: input/input_factory.cpp:99-210`, `core_settings.cpp:1115-1126`).
  GET_SENSOR_INTERFACE is refused today (`host/env.c:230`), which matches the plan.
- R1 (breakpoints need a core patch) is right: `ENABLE_GDBSTUB` is in the libretro-incompatible list
  (`CMakeLists.txt:109-111`), and `arm_dynarmic.cpp:99-106` serves breakpoints only under it.
- Two ABI bumps (7 then 8) in sequence are fine if L2 merges before L5 starts. The plan orders it that way. Note
  minor 7 for the raw header.
