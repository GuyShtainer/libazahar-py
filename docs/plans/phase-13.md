# Phase 13 plan: the core wave (HOME, registers and step, breakpoints and watchpoints, gyro pin, mic size, stereo touch)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-15 night | opus planner (laz-1300) | First draft from a desk check of the pinned core source. Not reviewed. |

Items: laz-1108 HOME button, laz-1111 registers and single step, laz-1112 breakpoints and watchpoints,
laz-1115 pinned gyro scale, plus the two phase 12 core left-overs (docs/plans/phase-12.md section 11): a larger mic
read size and the side-by-side touch fix. Guy approved all four items 2026-12-15 22:49. Every choice made for him is
marked **[NIGHT DEFAULT]**, and each says how to flip it.

Core paths below are relative to the patched tree `dl/azahar-src/build-src/azahar-unified-source-2126.2/` (written
`src/`, `externals/`). Pin Azahar 2126.2 @ 219d743a; our patches 0000-0015 are already applied there, so the line
numbers are post-patch. Phase 13 assumes phase 12 is merged: host ABI 9, live protocol 4 going to 5, golden
`tests/data/p12-golden.json`. Phase 13 moves to **ABI 10, live protocol 6, core `-lazpy.4`**.

## 0. Reading list (for every lane brief)

CLAUDE.md, docs/map/rules.md, docs/map/runners.md (core build, PC lock, worktree links), this plan's section for the
lane, docs/plans/phase-9.md section on dev cores (the recipe this plan copies), core/README.md (export list).

## 1. Exit gate (all lines must hold; each is checked by a named command)

1. **One core per machine, built once:** patch set 0016-0021 applies with `--fuzz 0` on a clean tree; the Mac
   release-style dylib (LTO on) and the PC dev DLL (`LAZ_VARIANT=r4`) both report `2126.2-lazpy.4`;
   `tests/gate_f2.py --only keyblob,symbols` passes, and passes RED with one planted missing `.def` line.
2. **No drift when nothing new is used:** `tests/p11_e2e.py --phase 12` (all phase 12 checks) passes on the new core
   against `tests/data/p12-golden.json`, byte for byte (frames, audio, memory hashes); every kept fixture/state loads
   before and after. `tests/gate_c.py` prints `28 passed, 0 failed` (or its phase 12 count).
3. **HOME (1108):** with `home=reject` the test app logs `home_rejected=1` within 3 frames of a HOME press; with
   `home=allow` it logs `suspend` then `restore` and keeps drawing (frame counter advances 60 frames after). With
   HOME off (default) the press is refused by Python with a plain error and L3 still swaps screens as before.
4. **Registers and step (1111):** `regs()` on the main thread returns 16 GPRs + CPSR + FPSCR + FPEXC + 64 VFP words;
   `step(1)` advances PC by exactly one instruction (4 ARM / 2 Thumb, or to the branch target) on 3 hand-checked
   sites in the test app; `set_reg(r0)` read back equal; same result 3 runs in a row.
5. **Breakpoints (1112):** a breakpoint on the test app's `bp_target` (ARM), `bp_thumb` (Thumb) and a loop body stops
   with stop reason `breakpoint`, PC equal to the address, the instruction not yet run (r0 still the pre-value);
   `step(1)` from a breakpoint runs past it; 16 live breakpoints cost <= 5 % JIT frame time on the PC. Or, if spike
   S1 takes a fallback, the fallback's line from section 5 replaces this one.
6. **Watchpoints (1112):** a write watch on `watch_word` stops with reason `watchpoint`, address and value right,
   within the frame of the store; a read watch on the same word likewise; the run stops at the end of the JIT block,
   and the reported PC is marked approximate (within 64 instructions of the store, measured).
7. **Gyro pin (1115):** with exact inputs on, 600 frames of a fixed gyro input give byte-identical guest gyro
   samples across 3 runs on a loaded Mac (load > 40) and the PC; with exact inputs off, nothing changes from phase 12.
8. **Mic (left-over):** with `mic_feed` at 48 kHz, the guest receives 545 +- 3 samples per frame averaged over 600
   frames (was 87); the phase 12 mic check still passes.
9. **Stereo touch (left-over):** under `crop=sbs_full`, touches at x = 0, 139, 140, 200, 319 are read back by the test
   app as the same x (+-1); Python no longer refuses touch under stereo.
10. **Live:** protocol 6 sessions answer `regs`, `step`, `break`, `watch`, `home`; a protocol 5 client gets the
    restart message; the PC live install is restaged into a new folder and the requester was told first.
11. **PC RSS gate:** 2 copies on the PC, 3000 frames each with 16 breakpoints and 4 watches set, RSS growth <= the
    phase 11 limit. RSS gates skip on the Mac (load 50-140) and say so in the log.
12. **Process:** item files moved with Evidence, hours booked, `tools/status_check.py --strict-handoff` green; one opus
    as-built review R with no open blocker.

## 2. Facts read in the core (desk check, 2026-12-15)

**Breakpoints under the JIT: feasible on paper.** The dynarmic fork Azahar ships has a per-instruction translate hook:
`externals/dynarmic/src/dynarmic/interface/A32/config.h:68-76` `PreCodeReadHook(bool is_thumb, VAddr pc,
A32::IREmitter& ir)`, called before each instruction is translated (`frontend/A32/translate/translate_arm.cpp:33`,
`translate_thumb.cpp:114`); returning false ends the block. The pattern to copy is `RaiseException` in
`frontend/A32/translate/impl/a32_translate_impl.cpp:48-54` (UpdateUpperLocationDescriptor, BranchWritePC,
ExceptionRaised, SetTerm CheckHalt/ReturnToDispatch). The hook is in the frontend, so it covers the arm64 backend
(Mac) and the x64 backend (PC) alike, and guest memory is never written (unlike a planted BKPT).
`src/core/arm/dynarmic/arm_dynarmic.cpp:90-160` holds `ExceptionRaised`; its Breakpoint case (:99-106) only feeds
the GDB stub. Adding or removing a breakpoint must invalidate that address in **every** JIT (`ClearInstructionCache`
loops all JITs; `InvalidateCacheRange` covers only the current one).

**The GDB stub cannot be the route:** `CMakeLists.txt:108-111` lists ENABLE_GDBSTUB in
`_LIBRETRO_INCOMPATIBLE_OPTIONS`; `:165-180` turns it into FATAL_ERROR. `src/core/core.cpp:93-108` keeps the
single-step path under ENABLE_GDBSTUB; `RunLoop` is at :110; `System::SingleStep()` = `RunLoop(false)` at :353.

**Step:** dynarmic `Jit::Step()` exists (`interface/A32/a32.h:35`); `ARM_Dynarmic::Step()` (arm_dynarmic.cpp:203)
returns early when `break_flag` is set. `System::running_core` is private (`src/core/core.h:488`, getter :223) and SVC
handlers use it (`src/core/hle/kernel/svc.cpp:1338`), so stepping a core needs a public setter plus
`kernel.SetRunningCPU` (`kernel.h:327`).

**Run loop:** `retro_run` (`src/citra_libretro/citra_libretro.cpp:236`) loops `while (!HasSubmittedFrame())
RunLoop()` at :306-327. A stop needs a frontend flag that breaks this loop; the host must then count only completed
frames. `ARM_Interface::break_flag` (`arm_interface.h:211-228`) is serialized (:239, :285).

**Watchpoints: feasible on paper.** `MemorySystem::RegisterWatchpoint/UnregisterWatchpoint`
(`src/core/memory.cpp:430-510`) mark the page `PageType::MemoryWatchpoint` (memory.h:40-54) and null its pointer, so
JIT accesses fall to the callbacks (MakeJit, arm_dynarmic.cpp:357-372, sets `page_table` without fastmem). The read
case (memory.cpp:645-666) and write case (:737-751) call the GDB check only under ENABLE_GDBSTUB; our hook sits next
to them. Two upstream bugs to fix in our patch: the default case at :458-461 `continue`s without advancing (an
endless loop on an unmapped page), and `GetPointer` (:856-871 and its const twin) has no MemoryWatchpoint case, so
HLE users of a watched page get nullptr. Block copies (:205, :263) and WriteExclusive (:795) are not seen (stated
as a limit). `watchpoint_pages_map` and `attributes` are serialized (memory.h:136-139).

**HOME:** `src/core/hle/service/apt/applet_manager.cpp:1735` ButtonUpdateEvent; :1745 the gate `if
(GetAppletSlot(AppletSlot::HomeMenu)->registered)`; :1751 `SendNotification(HomeButtonSingle)`; the power button
shares the gate (:1755-1758); poll interval 16666 us (:28), so the host holds HOME 2 frames. A HOME press that the
app allows ends in `PrepareToJumpToHomeMenu` (:978-993) → `EnsureHomeMenuLoaded` (:1609-1627), which needs the NAND
Home Menu we do not ship; `JumpToHomeMenu` :995-1043, `LeaveHomeMenu` :1059-1071. In the frontend HOME has no
button: L3 (id 14) toggles the screen swap in retro_run (:258-289), bound at citra_libretro.cpp:210-211.

**Gyro:** `src/core/hle/service/hid/hid.cpp:387-410` UpdateGyroscopeCallback scales by
`perf_stats->GetLastFrameTimeScale()` (~:403), a wall-clock ratio (`perf_stats.cpp:194-198`): this is the run-to-run
drift on a loaded host. `lazpy_exact_inputs` lives at citra_libretro.cpp:964-977 / environment.cpp:224-237.

**Mic:** `src/audio_core/libretro_input.cpp:72` `read_buffer.resize(128)` caps each poll; ring 4096 (:39); poll
:212-234; resample :237-275. 48 kHz needs >= 803 per frame.

**Stereo touch:** `src/citra_libretro/input/mouse_tracker.cpp:74-81` halves the bottom rect for SideBySide and
SideBySideFull alike; the stale path is :176-188. Measured in phase 12 S2 (docs/reviews/p12-s2-report.md:28-32):
frame 800x960, bottom at (40..360, 480..720); x 140..319 reads back 139.

## 3. Design decisions

- **D1 One debug patch, frontend owned.** Patch 0020 adds `lazpy_debug` state in citra_libretro: up to 64
  breakpoints, 16 watch ranges, a stop record {reason, addr, value, size, pc, core, tid}, and a `stopped` flag that
  `retro_run`'s loop (:306-327) checks after every `RunLoop`. Stop = breakpoint or watch hit → `HaltExecution` on the
  hitting JIT + set `stopped`; retro_run returns with no frame submitted. **[NIGHT DEFAULT]** limits 64/16 (one
  constant each to flip).
- **D2 Breakpoints by the translate hook**, not a planted BKPT: `PreCodeReadHook` returns false and emits
  BranchWritePC(pc), ExceptionRaised(Breakpoint) for a listed pc, unless `ir.current_location.SingleStepping()`;
  that makes "step over a breakpoint" free. Under the interpreter (`citra_use_cpu_jit=disabled`,
  core_settings.cpp:42/:156/:936-940) breakpoints return AZH_E_UNSUPPORTED **[NIGHT DEFAULT]**; registers, step and
  watchpoints work in both modes.
- **D3 Watchpoints by RegisterWatchpoint plus our hook**, with the two upstream fixes. The hit PC is approximate
  (`GetPC()` at callback time, the same caveat as patch 0014's fault PC) **[NIGHT DEFAULT: report it, flagged
  `pc_exact=0`]**. Ranges <= 4 KiB each.
- **D4 State rules:** `save_state` while stopped returns AZH_E_ORDER **[NIGHT DEFAULT]**; the patch clears
  break/watch pages from the page table before serialize and restores them after, so a state never carries them;
  `load_state`/`reset` clear the stop. Python re-applies its breakpoint and watch lists after a load or reset
  **[NIGHT DEFAULT]**, which keeps scripts simple.
- **D5 HOME by core option** `citra_lazpy_home` = off|on (patch 0016, core/options-lazpy.txt, patch 0002 style),
  set at boot. When on: the frontend maps L3 (id 14) to HOME and skips the screen swap; ButtonUpdateEvent sends
  HomeButtonSingle without the HomeMenu-registered gate; with no Home Menu registered, `PrepareToJumpToHomeMenu`
  does a fake round trip (as LeaveHomeMenu does: active slot back to Application, WakeupByPause to the app) so an app
  that allows HOME suspends and resumes instead of hanging. The power button stays gated. **[NIGHT DEFAULT]**
  boot option, not runtime.
- **D6 Gyro pin tied to exact inputs** (`lazpy_exact_inputs(1)` sets a core global read at hid.cpp:~403; stretch =
  1.0) **[NIGHT DEFAULT; flip = its own `lazpy_gyro_pin` export, +1 host call]**.
- **D7 Mic read 1024, unconditional** (patch 0018) **[NIGHT DEFAULT; flip = core option]**. The host pacing in
  host/mic.c (dormant in phase 12) becomes the real limit.
- **D8 Touch fix in the core and the host:** IsWithinTouchscreen tests the full-width bottom rect and its copy at
  +width/2 for SideBySideFull; the host maps under crop `sbs_full` to the 800x960 frame, bottom at (40,480).
- **D9 No release in this phase.** The CI Windows DLL (core-win64.yml) needs a pushed branch, and v1.6 needs Guy's
  word. Phase 13 ends on dev cores plus the local Mac build.

## 4. API (ABI 10, protocol 6)

| Layer | New |
|---|---|
| Core exports | `lazpy_regs(tid, u32 out[83])`, `lazpy_set_reg(tid, idx, val)`, `lazpy_step(n, out_stop)`, `lazpy_break(op, addr)` (add/del/clear), `lazpy_watch(op, addr, len, kind)` (r/w/rw), `lazpy_stop(out)` (read+clear) |
| Host (azhost.h) | `azh_regs`, `azh_set_reg`, `azh_step`, `azh_break`, `azh_watch`; `AZH_STOP_BREAKPOINT = 8`, `AZH_STOP_WATCHPOINT = 9`; `azh_result` gets `stop_addr/stop_value/stop_pc/stop_pc_exact`; `AZH_ABI_VERSION 10`; HOME id 14 accepted when booted with `citra_lazpy_home=on` |
| Python | `Emulator.regs(tid=None) -> Registers`, `set_reg`, `step(n=1) -> StopInfo`, `breakpoints` / `watchpoints` (set-like, `add/remove/clear`, symbol names allowed), `RunResult.stop` gains `breakpoint`/`watchpoint`; `Emulator(home=True)`, `Buttons.HOME`; touch allowed under stereo |
| CLI / live | `lazpy regs`, `lazpy step N`, `lazpy break ADDR|SYM`, `lazpy watch SYM[:LEN][:rw]`; live ops `regs/step/break/watch`; `do` grammar gets `home` |

All new exports join every export list (phase 9 rule): `libretro.osx.def` (inside the patch), `tests/gate_f2.py:255`,
`tools/release_check.py:69`, `.github/workflows/core-win64.yml:280`, `core/README.md`, the runners.md Windows export
line, `tests/python/conftest.py`, `host/azh_pure.h`.

## 5. Spikes first (sonnet, scratch worktree, Mac dev tree, nothing merged)

All three run on one Mac dev tree `runs/p13/devcore-mac` (phase 9 recipe: copy dl/, core/, tools/; one full build
under the Mac lock (~27 min, LTO off), then `cmake --build <tree>/build-core/build --target citra_libretro -j 4`).
The main loop makes the tree once (step M0); the spikes run **in sequence** on it (one build tree, one Mac lock),
each ~60 calls. Each writes /tmp/libazahar-py-p13-sN-report.md and its throwaway patch.

- **S1 breakpoints, step, registers (the feasibility gate, first).** Hook as D2; a minimal `lazpy_break` /
  `lazpy_step` / `lazpy_regs`; drive it from a 30-line ctypes script on the existing test app ELF. Measure: stop is
  before the instruction (r0 pre-value); ARM, Thumb, a conditional (cond-fail lands on the bp pc), mid-block, loop
  (hit 3 times in 3 continues); step over a breakpoint; step over an SVC (`svcSleepThread`) without a hang;
  same frame/registers 3 runs; halt reason cleared after continue; frame time with 0 and 16 breakpoints.
  **Drop rule:** if the hook cannot stop before the instruction, try (b) planted BKPT 0xE1200070 plus
  `InvalidateCacheRange` on all JITs (guest memory changes: reads through `azh_read` must mask it); if (b) fails,
  (c) breakpoints only with `citra_use_cpu_jit=disabled` (interpreter has a per-instruction loop); if all fail,
  laz-1112 breakpoints park with the reason, registers and step still ship. Decided in the S1 report; the main loop
  edits exit line 5 before lane C starts.
- **S2 watchpoints.** RegisterWatchpoint plus hook on heap, stack and .data; read and write hits; a HLE call that
  uses GetPointer on a watched page (e.g. `svcOutputDebugString` on a watched buffer) works after the fix; the
  unmapped-page loop is gone (watch on an unmapped address returns an error at once); save/load with watches set;
  cost with 4 watches. **Drop rule:** if reads break HLE paths, ship write-only; if the stop cannot be raised from
  the memory callback, ship "log hits, stop at frame end"; else park.
- **S3 HOME round trip.** D5 patch only. Test app built from L0 if ready, else a 20-line scratch app:
  `aptSetHomeAllowed(false)` + `aptCheckHomePressRejected()`; and allowed mode with an `aptHook` logging
  suspend/restore. **Drop rule:** if the allowed path hangs or crashes even with the fake round trip, ship
  notify-only: HOME is refused unless the app was started with `home=reject` semantics documented ("apps must call
  aptSetHomeAllowed(false)"); if the notification itself does not arrive, park laz-1108 with the reason.

Gyro, mic and touch need no spike: one line each, proved in lane C's gate.

## 6. Lanes

Common rules: own worktree (`vendor`, `dl` linked from MAIN; MAIN's `build-core/` dylib linked in; never run
build-core.sh in a worktree), storage rows in docs/storage/in-use.tsv, report to /tmp/libazahar-py-p13-<lane>-report.md
plus a ~15-line reply, no commit on main (the main loop merges), item notes updated by the main loop.

| Lane | Items | Calls | Wave | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|
| M0 | Mac dev tree + first full build | main | 0 | phase 12 merged | Mac | (main 0.75) |
| S1 | bp/step/regs spike | 70 | 1 | M0 | Mac | 1.5 |
| S2 | watchpoint spike | 60 | 1 (after S1) | S1 | Mac | 1.25 |
| S3 | HOME spike | 50 | 1 (after S2) | S2, L0 optional | Mac | 1.0 |
| L0 | test app hooks `home`, `bp`, `watch`, `gyro` | 70 | 1 (parallel to S1-S3) | none | Mac/PC devkitARM | 1.25 |
| C1 | patches 0016-0019 (HOME, gyro, mic, touch) + 0021 version | 80 | 2 | S3 | Mac dev tree | 1.5 |
| C2 | patch 0020 debug (regs, step, bp, watch, fixes) + export lists | 100 | 2 (after C1, same tree) | S1, S2, C1 | Mac dev tree | 2.25 |
| B | core rebuild, one per machine | main | 3 | C2 | Mac + PC | (main 1.5) |
| H | host ABI 10 | 100 | 4 | B (Mac dylib) | Mac | 2.0 |
| P | Python + CLI | 100 | 5 | H | Mac | 2.0 |
| LV | live protocol 6 | 70 | 5 (parallel to P after H) | H | Mac | 1.25 |
| E | E2E checks + golden | 80 | 6 | P, LV, D2 | Mac + PC | 1.5 |
| R | opus as-built review | 60 | 7 | E | read-only | (opus 1.5) |
| F | fixes from R | 50 | 8 | R | Mac | 1.0 |

Parallel: L0 runs beside S1-S3. P and LV run in parallel after H (different files: emulator.py/_cli.py vs
live.py/_live_*.py; the `do` grammar line is wired by the main loop at merge). C1 and C2 share one dev tree, so they
are sequential. Everything else is in order.

### Deploys (main loop)

- **D1 test app** after L0: build with devkitARM on the Mac (PC r67.1 at C:\devkitPro-r67.1 as fallback); the new
  .3dsx is copied into the fixtures folder named in runners.md; old fixtures kept.
- **D2 PC core + host** after H merges: `LAZ_VARIANT=r4 sh tools/pc/devcore-win64.sh src|configure|build` under
  /d/lazpy/p8/pc.lock with patch set 0000-0021 → `D:\lazpy\p13\build-dev-r4\azahar_lazpy_dev.dll` (new folder, the
  r3 folder stays). Host DLL with llvm-mingw (`make check` first), `check_layout`, into a NEW
  `D:\lazpy\live\host\<sha>\`. Fixture states load on the PC before and after. Then exit line 11 (RSS) on the PC.
- **D3 final** after F: rebuild host DLL at the final sha into a new folder; restage the PC live install with
  `tools/win/stage_live.py` into a new sub-folder; **tell the requester before the switch**. The Mac live install is
  restaged the same way.

### L0 test app (testapp/source/control.c, main.c)

Anchors: control keys at control.c:53-94 (add `home`, `bp`, `watch`, `gyro`, each `parse_number(...,0..2)` like
`mic`); hooks list control.c:156-157 (add the four names, so `hooks=` in the start line shows them, record.c:46);
main loop main.c:308-339. Hooks:
- `home=1` reject mode: `aptSetHomeAllowed(false)` at start; per frame log `home_rejected=1 frame=N` when
  `aptCheckHomePressRejected()`. `home=2` allow mode: `aptHook` cookie logging `suspend frame=N` / `restore frame=N`
  (APTHOOK_ONSUSPEND / ONRESTORE), keeps drawing.
- `bp=1`: at frame 120 calls `bp_target(u32)` (ARM, `__attribute__((noinline, target("arm")))`, writes r0+1 to a
  global), `bp_thumb` (Thumb), and `bp_loop` (5 iterations of a loop with a conditional); logs each result.
- `watch=1`: at frame 150 stores 0xC0FFEE00+frame into `volatile u32 watch_word` and reads it back once at 160.
- `gyro=1`: logs the raw gyro sample each frame (`hidGyroRead`) for the gyro determinism line.
Symbols must be in the ELF (`_elf.Symbol` reader). **RED:** boot with `bp=1` but `bp_target` marked inline → the
symbol lookup check in the lane's script fails. Gate: app builds; each hook logs its line under the current core
(HOME and bp lines simply never fire there).

### C1 patches 0016-0019, 0021 (Mac dev tree)

- 0016 HOME: applet_manager.cpp:1745 gate → `|| lazpy_home_on`; fake round trip in PrepareToJumpToHomeMenu
  (:978-993) when no HomeMenu slot is registered; citra_libretro.cpp:210-211 and :258-289 map id 14 to HOME and skip
  the swap when on; core/options-lazpy.txt gains `citra_lazpy_home`.
- 0017 gyro: hid.cpp:~403 `stretch = lazpy_gyro_pinned ? 1.0 : ...`; global set in environment.cpp:224-237.
- 0018 mic: libretro_input.cpp:72 → `resize(1024)` with a comment citing the 802.257/frame need.
- 0019 touch: mouse_tracker.cpp:74-81 SideBySideFull uses full width and the +width/2 copy.
- 0021 version: patch 0005 suffix → `-lazpy.4`; `core/PIN` `LAZPY_REV=4`.
**REDs:** (a) 0016 with the gate change reverted → S3's rejected-press check fails; (b) 0018 back to 128 → the mic
rate check reads ~87; (c) 0019 reverted → x=200 reads 139; (d) PIN LAZPY_REV=3 with suffix .4 → build-core.sh's
version check fails. Gate: all patches apply `--fuzz 0` on a fresh tree; incremental build; the four checks above
via a ctypes script; phase 12 smoke (`tests/p11_e2e.py --phase 12 --only boot,mic,stereo`) passes.

### C2 patch 0020 debug (Mac dev tree, after C1)

- `src/citra_libretro/lazpy_debug.{h,cpp}` (new): lists, stop record, exports. `citra_libretro.cpp:306-327` loop
  breaks on `stopped`. arm_dynarmic.cpp: hook in `DynarmicUserCallbacks` (`PreCodeReadHook` override), Breakpoint
  case (:99-106) records the stop and `HaltExecution(UserDefined1)`; an `InvalidateAll(addr)` over the `jits` map.
- core.h:488 public `SetRunningCore`; `lazpy_step` sets running core + `kernel.SetRunningCPU`, calls
  `GetRunningCore().Step()` with break_flag cleared, n times (n <= 10000).
- memory.cpp: hook beside :645-666 and :737-751; fix :458-461 (advance `current`); add MemoryWatchpoint to
  GetPointer :856-871 and the const twin.
- Save: strip watch pages before serialize, restore after; refuse while stopped (D4).
- Export lists (section 4), all eight places.
**REDs:** (a) skip the SingleStepping check → `step(1)` from a breakpoint does not move PC; (b) invalidate only the
current JIT → a breakpoint set on core 1 code after it ran once never hits; (c) remove the :458 fix → watch on an
unmapped page times out (the check has a 5 s limit); (d) one missing `.def` line → gate_f2 symbols RED.
Gate: S1/S2 measurement scripts re-run against the real patch, same numbers; `tests/gate_f2.py --only
keyblob,symbols`; `tests/gate_c.py`; p12 golden on the dev core.

### B core rebuild (main loop, once per machine)

Freeze 0000-0021. Mac: main-tree `sh tools/build-core.sh --build` (LTO on) under the Mac lock, ~30-45 min under load;
fixture states load; `gate_f2`, `gate_c`, p12 golden. PC: D2's core half. A refused state is a stop for Guy (night:
park the phase at B, write it in the handoff).

### H host ABI 10 (host/*.c, host/azhost.h)

Anchors: azhost.h:10 ABI 10, :25-26 stop enums 8/9, `azh_result` stop fields, five prototypes near :128-130;
host/mem.c:55-78 dlsym the six exports (absent → AZH_E_NEEDS_LAZPY_CORE, like `lazpy_fault`); host/watch.c:150-155
refuse lazpy.4-only calls on older cores; host/run.c:141-165 count a frame only when retro_run submitted one,
`stop_after` (~:342) returns 8/9 from `lazpy_stop`, `run_frames` (:398-437) polls it after each retro_run;
host/input.c:107-118 sbs_full mapping (FRAME 800x960, BOT 40,480), :148 and :220 allow id 14 when the HOME option is
on; host/state.c refuses saves while stopped. Pure helpers in `host/azh_pure.h` with host tests
(`make test-host`).
**REDs:** (a) count frames on every retro_run → the abs-frame check after a breakpoint is off by one; (b) touch
mapping left at 400x480 → x=200 test fails; (c) dlsym of `lazpy_break` misspelled → stock-core test expects
NEEDS_LAZPY_CORE and gets a crash-free CORE error instead. Gate: `make check` (llvm-mingw on PC), `make test-host`,
host tests for each call, ABI 9 callers still link (version guard).

### P Python (python/libazahar/)

Anchors: _abi.py (ABI 10 structs, stop codes), _worker.py (ops `regs/set_reg/step/break/watch`), emulator.py: new
methods after `threads()` (:780), re-apply lists in `load_state` (:733), `load_raw_state` (:751), `reset` (:763);
`_result`/`_fault` (:625-646) carry `StopInfo`; `set_input` (:667) accepts HOME only with `home=True`; stereo touch
refusal (phase 12 D3) lifted; results.py `Registers`, `StopInfo`; inputs.py `Buttons.HOME`; _cli.py commands.
**REDs:** (a) no re-apply after load → breakpoint test after load misses; (b) HOME allowed without `home=True` →
the refusal test fails. Gate: `pytest tests/python -q` (Mac), docs strings, `python3 -I tools/map_check.py`.

### LV live protocol 6 (live.py, _live_holder.py, _live_proto.py)

_live_proto.py:17 `LIVE_PROTOCOL = 6`; holder ops regs/step/break/watch/home; `do` grammar `home`; a stopped
session reports `stopped` in `status`. **RED:** a protocol 5 client must get `restart_message` (test with the
version forced back). Gate: live tests, one live session on the Mac start → break → step → continue → close.

### E end-to-end (tests/p11_e2e.py --phase 13)

New checks (each its own `--only` name): `home_reject`, `home_allow`, `regs`, `step`, `bp_arm`, `bp_thumb`,
`bp_loop`, `watch_w`, `watch_r`, `gyro_pin`, `mic_rate`, `stereo_touch`, `live_debug`; plus `--phase 12` unchanged
on the new core. Runs on the Mac (no RSS) and on the PC (with exit line 11 RSS, 2 copies max, free RAM >= 3.2 GB).
Writes `tests/data/p13-golden.json`. **RED:** run with the lazpy.3 core → every new check reports
NEEDS_LAZPY_CORE, none passes.

### R and F

R: one opus as-built review, read-only, of the diff from phase 12's merge to E, against this plan and the rules
(export lists, state rules, frame counting, the two upstream fixes). F fixes R's findings; an opus re-check only if R
found a blocker.

## 7. Risks

| Risk | Sign | Answer |
|---|---|---|
| Hook stops after the instruction, or cond-fail lands wrong | S1 r0 already changed | fallback (b), then (c) |
| Step on a core that is not the running one corrupts SVC state | S1 SVC step hangs | step only the core the stop came from; refuse others |
| Watch on a page HLE uses breaks a service | S2 HLE check | GetPointer fix; else write-only |
| Fake HOME round trip leaves APT in a bad state | S3 second press hangs | notify-only fallback |
| Mic 1024 changes phase 12 golden audio | E `--phase 12` mic hash | golden is mic-off; mic checks compare rates, not hashes |
| Mac build under load 50-140 slow | B > 60 min | build at night load; PC is independent |
| Patch set does not apply on a fresh tree | B fails `--fuzz 0` | C1/C2 gates include a fresh-tree apply |

## 8. Recommended answers to open questions (night defaults, each cheap to flip)

1. Gyro pin tied to exact inputs (flip: separate export). 2. Mic read 1024 for everyone (flip: core option).
3. HOME as a boot core option with a fake round trip (flip: runtime toggle, or notify-only). 4. Saves refused while
stopped; loads clear the stop. 5. Breakpoints refused under the interpreter. 6. Watch hit PC reported as approximate.
7. Python re-applies breakpoints and watches after load/reset. 8. Limits 64 breakpoints, 16 watches, 4 KiB per
watch. 9. No release, no CI DLL this phase (needs Guy's push word).

## 9. Hours

| Part | Agent h | Main h |
|---|---|---|
| Spikes S1-S3 | 3.75 | 0.75 (M0) |
| L0, C1, C2 | 5.0 | 0.5 |
| B rebuild + D2 | - | 2.0 |
| H, P, LV | 5.25 | 0.75 |
| E, F | 2.5 | 1.0 (D3, records) |
| R (opus) | 1.5 | 0.5 |
| **Total** | **18.0** | **5.5** → **~23.5 h** (range 18-30; phase 11 booked 12.1 of 25.5 planned) |

## 10. What stays unproven

Emulator only: no hardware run of any of this (HOME on a real console goes to the real Home Menu, which we never
exercise). The CI-attested Windows DLL is not built (needs a push). Watch hits from HLE block copies and exclusive
stores are not seen. The watch hit PC is approximate. Breakpoints under the interpreter are not offered. Multi-core
stepping (core 1 code) is proved only on the main thread's core 0 code. RSS growth is measured on the PC only.

## 11. Where claims were checked

All core line numbers read 2026-12-15 in the patched tree named at the top; our repo anchors read the same night at
main (phase 12 L0+L2 merged, L1 running). Lines move when phase 12's remaining lanes merge: each lane brief re-greps
its anchors first.
