# Phase 13 plan: the core wave (HOME, registers and step, breakpoints and watchpoints, gyro pin, mic size, stereo touch)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-15 night | opus planner (laz-1300) | First draft from a desk check of the pinned core source. |
| 1 | 2026-12-15 night | opus planner (laz-1300) | Takes every finding of docs/reviews/phase-13-plan-review.md (APPROVE WITH CHANGES, 4 B, 8 M, 14 m); see "Rev 1 changes". Green light to execute, no second review. |

Items: laz-1108 HOME button, laz-1111 registers and single step, laz-1112 breakpoints and watchpoints,
laz-1115 pinned gyro scale, plus the two phase 12 core left-overs (docs/plans/phase-12.md section 11): a larger mic
read size and the side-by-side touch fix. Guy approved all four items 2026-12-15 22:49. Every choice made for him is
marked **[NIGHT DEFAULT]**, and each says how to flip it.

Core paths are relative to the patched tree `dl/azahar-src/build-src/azahar-unified-source-2126.2/` (`src/`,
`externals/`; `dyn/` = `externals/dynarmic/src/dynarmic/`). Pin Azahar 2126.2 @ 219d743a; patches 0000-0015 are
applied there, so line numbers are post-patch. Phase 13 starts after phase 12 is merged (host ABI 9, live protocol 5,
`tests/data/p12-golden.json` written by phase 12's E lane). Phase 13 moves to **ABI 10, live protocol 6, core
`-lazpy.4`**.

## Rev 1 changes

| Finding | Where it changed | Taken? |
|---|---|---|
| B1 stale zero-length block hang | D2 (full cache clear on every list change, load, reset), C2a, S1 RED, exit line 5b | yes |
| B2 continue re-hits | D1 (`resume_from_bp`: step once, then run, in the core), S1, exit line 5c | yes |
| B3 raw Step skips the scheduler | D1 step route (ExecuteCore's single-step branch, un-ifdefed), C2a, S1 RED, exit line 4b | yes |
| B4 HOME round trip in the wrong function; power ungated | D5, C1 0016, S3 (two presses, APT state), exit line 3 | yes |
| M1 watch stop timing | D3 (S2 measures exact route behind a boot option; else slice-end wording), exit line 6 | yes |
| M2 first stop wins, other cores halt | D1 (write-once record, RunLoop skips cores), exit line 4 | yes |
| M3 frame/clock accounting on early return | D1 `frame_done`, H (mic tick, input index, shots, heartbeat on completed frames), H RED | yes |
| M4 p12 golden not there yet | M0 precondition, D7 conditional, exit line 2 | yes |
| M5 REDs that cannot go RED | L0 core-1 thread, C2a RED (b), E RED per check, exit line 5 method | yes |
| M6 missing exit lines a-f | exit lines 4b, 5b, 5c, 6b, 2b, 10b | yes |
| M7 watch hook details | D3, C2b (code-fetch skip, exact range, MapPages documented) | yes |
| M8 breakpoint emission shape, LogException fall-through | D2, C2a, S1 (IT block) | yes |
| m1 Thumb-2 size | exit line 4 | yes |
| m2 hook comment backwards | section 2 | yes |
| m3 host/libazhost.exports | section 4 export lists (now nine places), H | yes |
| m4 reuse `motion=1` for gyro | L0 (gyro hook dropped), exit line 7 | yes |
| m5 parse_number min 1 | L0 (values 1..2, absent = off) | yes |
| m6 hid.cpp:405 | section 2, C1 0017 | yes |
| m7 right-eye copy subtracts width/2 | C1 0019, exit line 9 | yes |
| m8 guest-rate wording | exit line 8 | yes |
| m9 PC core in B | B builds both cores; D2 is host DLL only; exit line 1 | yes |
| m10 second HOME press | exit line 3 | yes |
| m11 step under the interpreter | S1 | yes |
| m12 no equality with no-bp runs | exit line 5 note | yes |
| m13 hook lookup structure, measure clear cost | D2, S1 | yes |
| m14 storage row for the review file | main loop, at M0 (no plan change) | yes (main loop) |
| Hours | C2 split C2a/C2b, H +0.5, section 9 (~27 h) | yes |

## 0. Reading list (for every lane brief)

CLAUDE.md, docs/map/rules.md, docs/map/runners.md (core build, PC lock, worktree links), this plan's section for the
lane, docs/plans/phase-9.md section on dev cores (the recipe copied here), core/README.md (export list),
docs/reviews/phase-13-plan-review.md (the finding the lane carries).

## 1. Exit gate (all lines must hold; each names its check)

1. **One patch set, one build per machine:** 0016-0021 apply with `--fuzz 0` on a fresh tree; in step B the Mac
   dylib (LTO on) and the PC dev DLL (`LAZ_VARIANT=r4`) both report `2126.2-lazpy.4`;
   `tests/gate_f2.py --only keyblob,symbols` passes, and goes RED with one planted missing `.def` line.
2. **No drift when nothing new is used:** `tests/p11_e2e.py --phase 12` passes on the new core against
   `tests/data/p12-golden.json` byte for byte, for every entry M0 lists as hash-checked (mic-on entries that hash
   guest audio are compared as rates if D7 stays unconditional, see M0); every kept fixture state loads before and
   after; `tests/gate_c.py` prints `28 passed, 0 failed` (M0 re-reads the count at phase 12 close and fixes this
   number in the plan if phase 12 changed it).
   2b. **Hook costs nothing at rest:** with 0 breakpoints and 0 watches, median frame time over 600 frames (PC,
   3 runs interleaved with the lazpy.3 core) is within 2 % of lazpy.3.
3. **HOME (1108):** booted with `citra_lazpy_home=on`: `home=1` logs `home_rejected=1` within 3 frames of each of two
   HOME presses; `home=2` logs `suspend` then `restore` for each of two presses and keeps drawing (frame counter +60
   after the second). With the option off (default) Python refuses HOME with a plain error, L3 swaps screens as
   before, and the power button stays gated.
   *(Rev 1.1, S3: with the option on, `AppletManager::IsRegistered(HomeMenu)` answers true, or libctru's
   post-Prepare poll hangs the app; host/input.c lets id 14 through; `citra_lazpy_home` is in the option list.)*
4. **Registers and step (1111):** `regs()` returns 16 GPRs + CPSR + FPSCR + FPEXC + 64 VFP words. After a stop,
   `regs()` with no tid returns the **stopped** thread (the record's tid), else the current thread of core 0.
   `step(1)` advances PC by the instruction's size (or to the branch target) on 3 hand-checked sites (ARM, Thumb
   16-bit, Thumb BL); `set_reg(0, v)` reads back v; same result 3 runs in a row.
   4b. **Step over an SVC keeps the kernel sane:** `step` over `svcSleepThread(1 ms)` ends with a `thread_switch`
   stop or a changed tid in `regs()`, and 600 frames afterwards still render (frame digest changes).
5. **Breakpoints (1112):** breakpoints on `bp_target` (ARM), `bp_thumb` (Thumb), inside an IT block, `bp_core1`
   (core 1 thread) stop with reason `breakpoint`, PC = the address, the instruction not run (r0 = pre-value).
   Cost: 16 live breakpoints add <= 5 % median frame time (PC, 600 frames, median of 3, interleaved 0/16 runs).
   A breakpoint-hit run is repeatable run to run but is never claimed equal to a no-breakpoint run.
   5b. **Removal does not hang:** hit a breakpoint that starts a block, remove it, run 600 frames: done within the
   wall limit. Same after `load_state` and `reset` with a different list.
   5c. **Continue progresses:** the loop-body breakpoint hits 5 times in 5 continues, the loop counter advancing by
   one each time. If S1 takes a fallback, section 5's fallback line replaces lines 5-5c.
   *(Rev 1.1, S1 SHIP (a): the interpreter (`citra_use_cpu_jit=disabled`) never fires breakpoints, so breakpoint
   calls there return AZH_E_UNSUPPORTED while step works; a guest BKPT at an unlisted pc reaches the guest as before
   while breakpoints are listed (C2a uses a distinct marker); RED (a) for 5b survives on arm64, so 5b's guard is the
   PC (x64) run. Mac cost 16 bps 1.11x is within noise; the 5 % line is measured on the PC in B.)*
6. **Watchpoints (1112):** a write watch on `watch_word` stops with reason `watchpoint`, right address, value and
   size, in the frame of the store; a read watch likewise. With the exact route (D3a) PC = the accessing
   instruction (`pc_exact=1`); with the approximate route (D3b) the stop lands before the current slice ends, in the
   same frame, `pc_exact=0` (no instruction-count claim).
   *(Rev 1.1, S2 SHIP (a), `pc_exact=1`, behind a boot option off by default: watches cost in proportion to
   accesses on the watched pages (~11x with 4 hot-page watches, ~0 cold or with 0 watches); USING says so.)*
   6b. **States carry no debug data:** `save_state` with 4 breakpoints and 4 watches set (not stopped) is byte
   identical to the same state with none set, and loads on a session with none set.
   *(Rev 1.1, S2: FAILS today (+3281 bytes with 4 watches, +3 after add and clear). NIGHT DECISION (00:46): C2b
   finds and removes the residue; if it cannot within its lane, 6b narrows to "loads on a session with none set and
   the guest RAM after load equals" with the residue named in USING. Flip: keep byte identity as a blocker.)*
7. **Gyro pin (1115):** with exact inputs on, 600 frames of fixed gyro input give byte-identical guest gyro logs
   (`motion=1`) across 3 runs on a loaded Mac (load > 40) and on the PC; exact inputs off: unchanged from phase 12.
8. **Mic (left-over):** with `mic_feed` at 48 kHz, the guest receives 545 +- 3 samples per frame (the guest's
   32728 Hz rate) averaged over 600 frames (was 87); the phase 12 mic check passes.
   *(Rev 1.1, mic desk check 01:20: the guest gets 546.25 per frame; the test app's 98302-sample ring wraps near f=185 and the
   300-frame WAV ends near f=249, so the slope is read over frames 60-170, not 600 frames (docs/reviews/p13-mic-report.md).
   C1's 158.01 was the wrapped offset.)*
9. **Stereo touch (left-over):** under `crop=sbs_full`, touches at x = 0, 139, 140, 200, 319 (left-eye coordinates,
   the only ones the host sends) read back as the same x (+-1); Python no longer refuses touch under stereo.
10. **Live:** protocol 6 sessions answer `regs`, `step`, `break`, `watch` and the `do` step `home`; a protocol 5
    client gets the restart message; the PC live install is restaged into a new folder, requester told first.
    10b. **A stopped live session does not spin:** the holder pauses its frame loop on `stopped` (CPU of the holder
    under 5 % for 30 s while stopped) and resumes on `continue`.
11. **PC RSS gate:** 2 copies on the PC, 3000 frames each with 16 breakpoints set and 4 watches, adds/removes every
    100 frames, RSS growth <= the phase 11 limit. RSS gates skip on the Mac (load 50-140) and say so.
12. **Process:** item files moved with Evidence, hours booked, `tools/status_check.py --strict-handoff` green; one opus
    as-built review R with no open blocker.

## 2. Facts read in the core (desk check 2026-12-15, corrected by the review)

**Breakpoints under the JIT: feasible on paper.** `dyn/interface/A32/config.h:72` `PreCodeReadHook(bool is_thumb,
VAddr pc, A32::IREmitter& ir)` runs before each instruction is translated (`translate_arm.cpp:33`,
`translate_thumb.cpp:114`). Returning **false** ends the block (the comment at config.h:68-71 says the opposite; do
not copy it). Pattern: `RaiseException` in `dyn/frontend/A32/translate/impl/a32_translate_impl.cpp:48-54`, which
writes `pc + size`; ours writes `pc`. Frontend, so both backends; guest memory never written.
A breakpoint at a block start makes a zero-length block whose cache range is empty (x64
`dyn/backend/x64/a32_emit_x64.cpp:173-176`, arm64 `dyn/backend/arm64/a32_address_space.cpp:419-421`), so range
invalidation never drops it: only `ClearInstructionCache` does. `ARM_Dynarmic::ClearInstructionCache`
(arm_dynarmic.cpp:316-320) covers one core's `jits` map; `InvalidateCacheRange` (:322-324) only the current JIT.
Upstream gdbstub clears every core (`src/core/gdbstub/gdbstub.cpp:361-366`, :555-575). `ExceptionRaised`'s
Breakpoint case (arm_dynarmic.cpp:100-108) falls through to SetPC + `Core::LogException` (exception_handler.cpp:108).

**The GDB stub cannot be enabled:** `CMakeLists.txt:108-111`, `:165-180` (FATAL_ERROR for libretro). But its
single-step branch in `ExecuteCore` (`src/core/core.cpp:93-108`: `core.Step()` then `OnSingleStepComplete`, inside
RunLoop's timing and Reschedule) is the step route we reuse, un-ifdefed. `RunLoop` :110, all cores' slices in one
call :286-307 (delayed-core path :233-272), `PrepareReschedule` :544, `Reschedule` :562-569, `SingleStep` :353.
`ARM_Dynarmic::Step` :202-208 alone does no reschedule.

**Run loop:** `retro_run` (`src/citra_libretro/citra_libretro.cpp:236`): PollMicrophone :254-256, L3 swap edge
:258-289, `while (!HasSubmittedFrame()) RunLoop()` :306-327; `HasSubmittedFrame` consumes the flag
(libretro_window.cpp:335-339). `break_flag` is serialized (`arm_interface.h:239`, :285).

**Watchpoints: feasible on paper.** `MemorySystem::RegisterWatchpoint/UnregisterWatchpoint`
(`src/core/memory.cpp:430-510`) set `PageType::MemoryWatchpoint` and null the pointer; MakeJit (arm_dynarmic.cpp:
360-374) has no fastmem. Read case :645-666 (also reached by JIT code fetch through `Read32OrNullopt`), write case
:737-751. Upstream bugs: :458-461 endless loop on an unmapped page; `GetPointer` :856-871 (and const twin) lacks the
case. `MapPages` (:512+) overwrites attributes on remap. Block paths :205/:263 and WriteExclusive :795 unhooked.
Halt from a memory callback is seen only at CheckHalt terminals and dispatch (LinkBlockFast skips the check: x64
a32_emit_x64.cpp:1157-1246, arm64 emit_arm64_a32.cpp:61-94); `check_halt_on_memory_access` (config.h:225) returns
right after the access (x64 a32_emit_x64_memory.cpp:238-256, arm64 emit_arm64_a32.cpp:167) at the cost of
GetSetElimination (x64 a32_interface.cpp:219).

**HOME:** `src/core/hle/service/apt/applet_manager.cpp:1735` ButtonUpdateEvent; :1745-1758 one `if` gating both
HomeButtonSingle (:1751) and the power button; interval 16666 us (:28). libctru's allowed path: Prepare
(:978-993, calls `EnsureHomeMenuLoaded` :1609-1627) → `JumpToHomeMenu` (:995-1043; Application case sets
`active_slot = HomeMenu`, sends WakeupByPause to HomeMenu) → wait. `LeaveHomeMenu` :1059-1071 is the return shape.
Frontend: L3 (id 14) toggles the swap (:258-289, bound :210-211).

**Gyro:** `src/core/hle/service/hid/hid.cpp:405` `stretch = perf_stats->GetLastFrameTimeScale()` (wall clock,
perf_stats.cpp:194-198); `lazpy_exact_inputs` at citra_libretro.cpp:964-977 / environment.cpp:224-237.
**Mic:** `src/audio_core/libretro_input.cpp:72` `resize(128)`; ring 4096 (:39); resample :237-275.
**Touch:** `src/citra_libretro/input/mouse_tracker.cpp:74-81` halves the rect for SideBySideFull; :176-188 clamps
to the left-eye rect and subtracts `left`. S2 phase 12 (docs/reviews/p12-s2-report.md:28-32): 800x960, bottom
(40..360, 480..720); x 140..319 read 139.

## 3. Design decisions

- **D1 Debug state in the frontend, one stop at a time.** Patch 0020 adds `lazpy_debug` in citra_libretro: up to
  64 breakpoints (sorted array, binary search at translate time), 16 watch ranges, a stop record {reason, addr,
  value, size, pc, pc_exact, core, tid, frame_done} that is **write-once until `lazpy_stop` reads it**, and flags
  `stopped`, `resume_from_bp`. A hit sets the record and `stopped`, halts the hitting JIT; `RunLoop` (core.cpp:
  286-307 and the delayed path) skips the remaining cores once `stopped` is set; retro_run's loop (:306-327) breaks.
  None of this is serialized. **Continue:** the first `retro_run` after a breakpoint stop single-steps the stopped
  thread once (route below, hook skipped) and then runs normally, so host, CLI and live all get it. **Step:** patch
  0020 un-ifdefs ExecuteCore's single-step branch (core.cpp:93-108) and replaces `OnSingleStepComplete` with a lazpy
  hook; `lazpy_step(n)` drives `RunLoop` with that flag n times (n <= 10000), so timing and Reschedule run as
  upstream. Steps follow the stopped thread: if it blocks or exits, stop early with reason `thread_switch`.
  Breakpoints are skipped during steps. If the stop came mid-frame, `frame_done=0`, and the resumed call skips
  PollMicrophone and the L3 edge check. **[NIGHT DEFAULT]** 64/16 limits (one constant each).
- **D2 Breakpoints by the translate hook.** For a listed pc, unless `ir.current_location.SingleStepping()`: return
  false after emitting `UpdateUpperLocationDescriptor(); BranchWritePC(Imm32(pc)); ExceptionRaised(Breakpoint);
  SetTerm(CheckHalt{ReturnToDispatch})`. The handler: if pc is listed, record and halt, and `return` before
  SetPC/LogException; if pc is not listed (stale), set PC = pc and return without halting. **Every list change**
  (add, del, clear, and the core's own clear on load/reset) calls `ClearInstructionCache()` on every core
  (`system.GetNumCores()` loop). Under the interpreter (`citra_use_cpu_jit=disabled`) breakpoints return
  AZH_E_UNSUPPORTED **[NIGHT DEFAULT]**; registers, step and watches work in both modes.
- **D3 Watchpoints** = RegisterWatchpoint + our hook, plus the :458 and GetPointer fixes. The hook skips the
  code-fetch path (`if constexpr (!is_optional)`, as patch 0014) and filters by the real range, not the page. A
  remap (`MapPages`) drops the watch: documented, Python re-applies on its next call if the range is mapped. Stop
  timing, decided by S2: **(a) exact** = `check_halt_on_memory_access=true` behind boot core option
  `citra_lazpy_exact_watch` (off by default so phase 12 code generation is unchanged), `HaltExecution(MemoryAbort)`,
  a "suppress next hit at pc" flag for resume; **(b) approximate** = current halt, slice-end wording.
  **[NIGHT DEFAULT: ship (a) if S2 measures <= 5 % cost with watches on and no HLE break, else (b)]**. Ranges <= 4 KiB.
- **D4 State rules:** `save_state` while stopped returns AZH_E_ORDER **[NIGHT DEFAULT]**; watch pages are stripped
  before serialize and restored after (exit line 6b); load/reset clear the stop and the core lists and clear every
  core's instruction cache; Python re-applies its lists after load/reset **[NIGHT DEFAULT]**.
- **D5 HOME by boot core option** `citra_lazpy_home` = off|on (patch 0016, core/options-lazpy.txt). When on: id 14
  is HOME and the L3 swap is skipped; the :1745 `if` is split so only the home branch gets `|| lazpy_home_on` (power
  stays gated); with no HomeMenu slot registered, `PrepareToJumpToHomeMenu` skips `EnsureHomeMenuLoaded`, and
  `JumpToHomeMenu`'s Application case keeps `active_slot = Application` and sends {HomeMenu → Application,
  WakeupByPause}, the LeaveHomeMenu shape. **[NIGHT DEFAULT]** boot option, not runtime.
- **D6 Gyro pin tied to exact inputs** (hid.cpp:405 stretch = 1.0 when on) **[NIGHT DEFAULT; flip = own export]**.
- **D7 Mic read 1024** (patch 0018). **[NIGHT DEFAULT: unconditional, if M0 finds no p12 golden entry that hashes
  guest mic audio; else a core option `citra_lazpy_mic_read` default 128, Python sets 1024 when `mic_feed` is used]**.
- **D8 Touch fix:** IsWithinTouchscreen uses the full-width rect plus the +width/2 copy for SideBySideFull, and the
  mapping (:176-188) subtracts width/2 for a right-eye touch; the host maps sbs_full to 800x960, bottom (40,480) and
  sends left-eye coordinates only.
- **D9 No release this phase** (CI DLL and v1.6 need Guy's push word).

## 4. API (ABI 10, protocol 6)

| Layer | New |
|---|---|
| Core exports | `lazpy_regs(tid, u32 out[83])`, `lazpy_set_reg(tid, idx, val)`, `lazpy_step(n, out_stop)`, `lazpy_break(op, addr)`, `lazpy_watch(op, addr, len, kind)`, `lazpy_stop(out)` (read+clear) |
| Host | `azh_regs`, `azh_set_reg`, `azh_step`, `azh_break`, `azh_watch`; `AZH_STOP_BREAKPOINT 8`, `AZH_STOP_WATCHPOINT 9`, `AZH_STOP_THREAD_SWITCH 10`; `azh_result` gains `stop_addr/value/size/pc/pc_exact/tid`; `AZH_ABI_VERSION 10`; id 14 accepted with `citra_lazpy_home=on` |
| Python | `regs(tid=None)`, `set_reg`, `step(n=1) -> StopInfo`, `breakpoints` / `watchpoints` (add/remove/clear, symbols), `RunResult.stop` reasons; `Emulator(home=True)`, `Buttons.HOME`; touch allowed under stereo |
| CLI / live | `lazpy regs`, `step N`, `break ADDR|SYM`, `watch SYM[:LEN][:rw]`; live ops regs/step/break/watch/continue; `do` step `home` |

New core exports join every list: `libretro.osx.def` (in the patch), `tests/gate_f2.py:255`,
`tools/release_check.py:69`, `.github/workflows/core-win64.yml:280`, `core/README.md`, the runners.md Windows
export line, `tests/python/conftest.py`, `host/azh_pure.h`. New `azh_*` calls join `host/libazhost.exports` (Mac
`-exported_symbols_list`, host/Makefile:21-22; the DLL `.def` derives from it at :111).

## 5. Spikes first (sonnet, scratch worktree, Mac dev tree, nothing merged)

**M0 (main loop):** phase 12 merged; `tests/data/p12-golden.json` exists (made by phase 12 E). Precondition
check: list which golden entries are mic-on and whether they hash guest audio (decides D7), and the gate_c count
(exit line 2). If the golden does not exist yet, phase 13 spikes and L0 may still run; lane C1 waits for it.
Then the Mac dev tree `runs/p13/devcore-mac` (phase 9 recipe: copy dl/, core/, tools/; `LAZ_ROOT=<tree>
LAZ_CORE_PIN=<tree>/core/PIN-nokeys LAZ_CORE_PATCHES=<tree>/core/patches LAZ_CORE_LTO=OFF sh <tree>/tools/build-core.sh
--build` under the Mac lock, ~27 min; incremental `cmake --build <tree>/build-core/build --target citra_libretro -j 4`).
Storage rows for the tree and the review file (m14). Spikes run in sequence on the tree, each writing
/tmp/libazahar-py-p13-sN-report.md and its throwaway patch.

- **S1 breakpoints, continue, step, registers (feasibility gate, first).** D1/D2 minimal. Measure: stop before the
  instruction; ARM, Thumb, a conditional (cond-fail lands on the bp pc), mid-block, block start, inside an IT block,
  loop (5 hits in 5 continues, counter +1 each); step over a breakpoint; step over `svcSleepThread` (thread switch
  seen, 600 frames render); one step check with `citra_use_cpu_jit=disabled`; repeatable 3 runs; cost of 0/16
  breakpoints and of 16 adds in a loop (cache clears). **REDs:** (a) `InvalidateCacheRange(bp,4)` instead of the full
  clear → remove-after-block-start-hit hangs, caught by a 5 s limit in a child process; (b) step without the
  Reschedule route (raw `Step()`) → the thread-switch check fails. **Drop rule:** if the hook cannot stop before the
  instruction, (b) planted BKPT 0xE1200070 + full cache clear (azh_read masks it); else (c) breakpoints under the
  interpreter only; else park breakpoints with the reason. Registers and step ship anyway. The main loop edits exit
  lines 5-5c from the S1 report before C2a.
- **S2 watchpoints.** D3 on heap, stack, .data; read and write; HLE GetPointer on a watched buffer
  (`svcOutputDebugString`); code on a watched page still translates; unmapped address errors at once; save with
  watches set is byte-identical; routes (a) and (b) timed (cost with 4 watches, PC = accessing instruction for (a)).
  **Drop rule:** reads break HLE → write-only; no stop possible from the callback → "log hits, stop at frame end";
  else park.
- **S3 HOME.** D5 patch only, test app from L0 (or a 20-line scratch app). Two presses in each mode; after each
  round trip dump `active_slot` and `delayed_parameter` (debug log line in the spike patch): Application, empty.
  **Drop rule:** allowed mode hangs → notify-only (Python refuses `home=True` unless the app is documented to call
  `aptSetHomeAllowed(false)`); no notification at all → park laz-1108 with the reason.

## 6. Lanes

Common rules: own worktree (`vendor`, `dl` linked from MAIN; MAIN's `build-core/` dylib linked in; never run
build-core.sh in a worktree), storage rows in docs/storage/in-use.tsv, report to /tmp/libazahar-py-p13-<lane>-report.md
plus a ~15-line reply, no commit on main (the main loop merges and moves item files).

| Lane | Items | Calls | Wave | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|
| M0 | precondition + Mac dev tree build | main | 0 | phase 12 merged | Mac | (main 1.0) |
| S1 | bp/continue/step/regs spike | 80 | 1 | M0 tree | Mac | 1.75 |
| S2 | watchpoint spike (routes a/b) | 70 | 1 (after S1) | S1 | Mac | 1.5 |
| S3 | HOME spike | 50 | 1 (after S2) | S2, L0 optional | Mac | 1.0 |
| L0 | test app hooks `home`, `bp`, `watch`, core-1 thread | 70 | 1 (parallel to S1-S3) | none | Mac/PC devkitARM | 1.25 |
| C1 | patches 0016-0019, 0021 | 80 | 2 | S3, M0 golden | Mac dev tree | 1.5 |
| C2a | 0020 part 1: regs, step route, bp, cache clear, continue, stop record, RunLoop | 100 | 2 (after C1) | S1, C1 | Mac dev tree | 1.75 |
| C2b | 0020 part 2: watch, save strip, export lists | 90 | 2 (after C2a) | S2, C2a | Mac dev tree | 1.75 |
| B | core rebuild, Mac and PC | main | 3 | C2b | Mac + PC | (main 2.0) |
| H | host ABI 10 + completed-frame accounting | 100 | 4 | B (Mac dylib) | Mac | 2.5 |
| P | Python + CLI | 100 | 5 | H | Mac | 2.0 |
| LV | live protocol 6 | 70 | 5 (parallel to P) | H | Mac | 1.25 |
| E | E2E + golden | 80 | 6 | P, LV, D2 | Mac + PC | 1.5 |
| R | opus as-built review | 60 | 7 | E | read-only | (opus 1.5) |
| F | fixes from R | 50 | 8 | R | Mac | 1.0 |

Parallel: L0 beside S1-S3; P beside LV after H (different files; the `do` grammar line is wired at merge). C1, C2a,
C2b share one dev tree, so they are sequential. The rest is in order.

### Deploys (main loop)

- **D1 test app** after L0: devkitARM on the Mac (PC r67.1 at C:\devkitPro-r67.1 as fallback); new .3dsx into the
  fixtures folder from runners.md; old fixtures kept.
- **D2 PC host** after H merges: host DLL with llvm-mingw (`make check` first), `check_layout`, into a NEW
  `D:\lazpy\live\host\<sha>\`; fixture states load on the PC with the B core; then exit lines 2b, 5 cost and 11 on
  the PC.
- **D3 final** after F: host DLL at the final sha into a new folder; restage the PC live install with
  `tools/win/stage_live.py` into a new sub-folder, **requester told before the switch**; the Mac live install the
  same way.

### L0 test app (testapp/source/control.c, main.c)

Anchors: control keys control.c:53-94 (add `home`, `bp`, `watch`, each `parse_number(val, vlen, 1, 2, ...)`; absent
= off, so min 1 is fine); hooks list control.c:156-157 (`hooks=` in the start line, record.c:46); main loop
main.c:308-339. Gyro reuses `motion=1` (main.c:128, :288-295), no new hook.
- `home=1`: `aptSetHomeAllowed(false)`; per frame `home_rejected=1 frame=N` on `aptCheckHomePressRejected()`.
  `home=2`: `aptHook` logging `suspend frame=N` / `restore frame=N`, keeps drawing.
- `bp=1`: at frame 120 calls `bp_target` (ARM, noinline), `bp_thumb` (Thumb, with a BL and an IT block), `bp_loop`
  (5 iterations, conditional, global counter); `bp=2` also starts a core-1 thread (`APT_SetAppCpuTimeLimit(30)`,
  `threadCreate(..., 1, ...)`) that calls `bp_core1` every 10 frames; one SVC site `svcSleepThread(1000000)` after
  `bp_target` for exit line 4b. Each logs its result.
- `watch=1`: at frame 150 stores 0xC0FFEE00+frame into `volatile u32 watch_word`, reads it back at 160.
Symbols must be in the ELF. **RED:** `bp_target` marked inline → the lane's symbol lookup check fails. Gate: app
builds; each hook logs its line on the lazpy.3 core (HOME and bp lines never fire there); core-1 thread logs.

### C1 patches 0016-0019, 0021 (Mac dev tree)

- 0016 HOME (D5): split the :1745-1758 `if`; Prepare (:978-993) skips EnsureHomeMenuLoaded; JumpToHomeMenu
  (:995-1043) Application case as D5; citra_libretro.cpp:210-211 and :258-289; options-lazpy.txt.
- 0017 gyro: hid.cpp:405; global set in environment.cpp:224-237.
- 0018 mic: libretro_input.cpp:72 → 1024 (or the option, per M0).
- 0019 touch: mouse_tracker.cpp:74-81 and :176-188 (D8).
- 0021 version: patch 0005 suffix `-lazpy.4`; `core/PIN` `LAZPY_REV=4`.
**REDs:** (a) home gate change reverted → rejected-press check fails; (b) the round trip left in Prepare → second
press check finds `active_slot` HomeMenu; (c) 0018 back to 128 → mic rate reads ~87; (d) 0019 without the width/2
subtraction → right-eye test touch reads 320 (x=200 via the copy); (e) PIN LAZPY_REV=3 with suffix .4 →
build-core.sh version check fails. Gate: fresh-tree apply `--fuzz 0`; incremental build; checks above via a ctypes
script; `tests/p11_e2e.py --phase 12 --only boot,mic,stereo` passes.

### C2a patch 0020 part 1 (Mac dev tree, after C1)

`src/citra_libretro/lazpy_debug.{h,cpp}` (new): lists, stop record, `lazpy_regs/set_reg/step/break/stop`.
citra_libretro.cpp:306-327 loop breaks on `stopped`; resumed call honours `frame_done` and `resume_from_bp` (D1).
core.cpp:93-108 single-step branch un-ifdefed with the lazpy hook; RunLoop :286-307 and :233-272 skip cores once
stopped. arm_dynarmic.cpp: `PreCodeReadHook` override in `DynarmicUserCallbacks` (D2 emission); Breakpoint case
(:100-108) returns before LogException; the all-core clear on every list change, load and reset. `lazpy_regs(tid)`
reads the stopped thread's saved context when it is not live.
**REDs:** (a) skip the SingleStepping check → `step(1)` from a breakpoint does not move PC; (b) clear only the
current core → `bp_core1` added after it ran once never hits; (c) partial range invalidation → the 5b hang (child
process, 5 s); (d) drop `resume_from_bp` → continue makes no progress (5c). Gate: S1 scripts re-run on the real
patch, same numbers; no new serialized field (`grep serialize` diff of 0020 is empty for debug state).

### C2b patch 0020 part 2 (after C2a)

memory.cpp hook beside :645-666 (skip `is_optional`) and :737-751, exact-range filter; :458-461 fix; GetPointer
:856-871 + const twin; route (a)'s `check_halt_on_memory_access` in MakeJit (:360-374) behind
`citra_lazpy_exact_watch` if S2 chose it; save strip (D4); export lists (section 4, nine places).
**REDs:** (a) remove the :458 fix → unmapped watch times out (5 s child); (b) no `is_optional` skip → a watch on the
code page of `bp_target` stops during translation; (c) no save strip → exit line 6b bytes differ; (d) one missing
`.def` line → gate_f2 symbols RED. Gate: S2 scripts, `tests/gate_f2.py --only keyblob,symbols`, `tests/gate_c.py`,
p12 golden on the dev core.

### B core rebuild (main loop, once per machine)

Freeze 0000-0021. Mac: main-tree `sh tools/build-core.sh --build` (LTO on) under the Mac lock (~30-45 min under
load); fixture states load; gate_f2, gate_c, p12 golden. PC, in parallel: `LAZ_VARIANT=r4 sh
tools/pc/devcore-win64.sh src|configure|build` under /d/lazpy/p8/pc.lock → `D:\lazpy\p13\build-dev-r4\
azahar_lazpy_dev.dll` (new folder; r3 stays); fixture states load. A refused state is a stop for Guy (night: park
at B, write it in the handoff).

### H host ABI 10 (host/*.c, host/azhost.h)

Anchors: azhost.h:10 ABI 10, :25-26 stops 8/9/10, `azh_result` fields, prototypes near :128-130;
host/libazhost.exports; host/mem.c:55-78 dlsym the six exports (absent → AZH_E_NEEDS_LAZPY_CORE); host/watch.c:
150-155 refuse lazpy.4-only calls on older cores; host/run.c:141-165 count a frame, tick the mic clock (:151),
advance the input index, shots and heartbeat **only on completed frames** (`frame_done`); `stop_after` (~:342)
returns 8/9/10; `run_frames` (:398-437) polls `lazpy_stop`; host/input.c:107-118 sbs_full mapping, :148 and :220
allow id 14 with HOME on; host/state.c refuses saves while stopped. Pure helpers in `host/azh_pure.h`, host tests.
**REDs:** (a) count frames per retro_run → abs-frame check after a breakpoint off by one; (b) mic tick per
retro_run → with `mic_feed` on and one breakpoint hit, guest mic count over 600 frames differs from the
no-breakpoint run (must be +-0); (c) touch mapping left at 400x480 → x=200 test fails; (d) a new `azh_*` missing
from libazhost.exports → the Mac link check fails. Gate: `make check` (llvm-mingw on PC), `make test-host`, ABI 9
callers refused cleanly by the version guard.

### P Python (python/libazahar/)

Anchors: _abi.py (ABI 10 structs, stops); _worker.py ops; emulator.py new methods after `threads()` (:780),
re-apply lists in `load_state` (:733), `load_raw_state` (:751), `reset` (:763); `_result`/`_fault` (:625-646) carry
`StopInfo`; `set_input` (:667) HOME only with `home=True`; stereo touch refusal lifted; results.py `Registers`,
`StopInfo`; inputs.py `Buttons.HOME`; _cli.py commands. **REDs:** (a) no re-apply after load → breakpoint test after
load misses; (b) HOME without `home=True` accepted → refusal test fails. Gate: `pytest tests/python -q`,
`python3 -I tools/map_check.py`.

### LV live protocol 6 (live.py, _live_holder.py, _live_proto.py)

_live_proto.py:17 `LIVE_PROTOCOL = 6`; holder ops regs/step/break/watch/continue; `do` step `home`; on `stopped`
the holder pauses its frame loop and reports `stopped` in `status` until `continue`/`step` (exit line 10b).
**REDs:** (a) protocol forced to 5 → client gets `restart_message`; (b) holder ignoring `stopped` → holder CPU check
fails. Gate: live tests; one Mac session start → break → step → continue → close.

### E end-to-end (tests/p11_e2e.py --phase 13)

Checks (each its own `--only`): `home_reject`, `home_allow`, `regs`, `step`, `step_svc`, `bp_arm`, `bp_thumb`,
`bp_it`, `bp_core1`, `bp_remove`, `bp_continue`, `watch_w`, `watch_r`, `state_clean`, `gyro_pin`, `mic_rate`,
`stereo_touch`, `live_debug`; plus `--phase 12` unchanged. Mac (no RSS) and PC (2b, 5 cost, 11; 2 copies max, free
RAM >= 3.2 GB). Writes `tests/data/p13-golden.json`. **REDs, with the lazpy.3 core:** the debug checks report
NEEDS_LAZPY_CORE; `home_*` fail by value (no rejected/suspend line); `mic_rate` reads ~87; `stereo_touch` reads 139;
`gyro_pin` differs between runs on the loaded Mac. None passes.

### R and F

R: one opus as-built review, read-only, of the diff from phase 12's merge to E, against this plan and the review's
findings (cache clears, continue, step route, HOME round trip, first stop, frame accounting, export lists, no
serialized debug state). F fixes R's findings; an opus re-check only if R found a blocker.

## 7. Risks

| Risk | Sign | Answer |
|---|---|---|
| Hook stops after the instruction, or cond-fail lands wrong | S1 r0 changed | fallback (b), then (c) |
| Cache clears on every add are slow | S1 16-add loop cost | batch adds per call (one clear per `break` call with a list) |
| Step route changes timing of non-debug runs | 2b / p12 golden | branch only taken when the lazpy step flag is set |
| Watch on a page HLE uses breaks a service | S2 HLE check | GetPointer fix; else write-only |
| Fake HOME round trip leaves APT wrong | S3 second press | notify-only |
| Mic 1024 changes p12 golden | M0 list | core option, default 128 |
| Mac build under load slow | B > 60 min | PC builds in parallel; Mac at night load |
| Patch set does not apply fresh | `--fuzz 0` fails | C1/C2a/C2b gates apply fresh |

## 8. Recommended answers (night defaults, each cheap to flip)

1. Gyro pin tied to exact inputs (flip: own export). 2. Mic read 1024 for everyone unless M0 finds a hashed mic-on
golden entry, then a core option default 128 (flip: one line in options-lazpy.txt). 3. HOME as a boot option, round
trip in JumpToHomeMenu (flip: runtime toggle, or notify-only). 4. Saves refused while stopped; loads/resets clear
the stop, the lists and every JIT cache. 5. Breakpoints refused under the interpreter. 6. Watch PC exact via the
boot option if S2 cost <= 5 %, else approximate (flip: the option's default). 7. Python re-applies lists after
load/reset. 8. Limits 64 / 16 / 4 KiB. 9. Steps follow the stopped thread and stop on `thread_switch` (flip: keep
stepping whatever thread runs). 10. No release, no CI DLL this phase.

## 9. Hours

| Part | Agent h | Main h |
|---|---|---|
| M0, spikes S1-S3 | 4.25 | 1.0 |
| L0, C1, C2a, C2b | 6.25 | 0.5 |
| B rebuild (both machines) + D2 | - | 2.0 |
| H, P, LV | 5.75 | 0.75 |
| E, F | 2.5 | 1.25 (D3, records) |
| R (opus) | 1.5 | 0.5 |
| **Total** | **20.25** | **6.0** → **~26.5 h** (range 20-32; first JIT work, so phase 11's under-run is not used to shrink it) |

## 10. What stays unproven

Emulator only: no hardware run (HOME on a console goes to the real Home Menu, never exercised here). No CI-attested
Windows DLL (needs a push). Watch hits from HLE block copies and exclusive stores are not seen; a remap drops a
watch. With route (b) the watch PC is approximate. Breakpoints are not offered under the interpreter. Core-1
breakpoints are proved on one test thread only. RSS growth is measured on the PC only.

## 11. Where claims were checked

Core lines read 2026-12-15 in the patched tree named at the top, corrected by docs/reviews/phase-13-plan-review.md;
our repo anchors read the same night at main (phase 12 L0+L2 merged, L1 running). Lines move as phase 12's remaining
lanes merge: every lane brief re-greps its anchors first.
