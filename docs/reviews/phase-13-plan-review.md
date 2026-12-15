# Phase 13 plan review (Rev 0): adversarial, read-only

Reviewer: opus, 2026-12-15. Read: the plan in full, CLAUDE.md, rules.md, runners.md, items 1108/1111/1112/1115, the
patched Azahar tree `dl/azahar-src/build-src/azahar-unified-source-2126.2/` (patches 0000-0015) including the
vendored dynarmic, and our host/testapp/tools anchors. Core paths below are relative to that tree; `dyn/` =
`externals/dynarmic/src/dynarmic/`.

## Verdict: APPROVE WITH CHANGES

The plan's base facts hold up: the translate hook exists, it is in the frontend so it works on both the x64 and
arm64 backends, there is no fastmem, and the two upstream watchpoint bugs are real. But four design points would
hang the run or corrupt guest state as written: breakpoint removal (B1), "continue" from a breakpoint (B2), step
over an SVC (B3) and the HOME round trip (B4). Each fix is clear and cheap. Rev 1 must carry B1-B4 and the majors
before S1 starts. No second review is needed if the fixes land as written here.

Counts: 4 blockers, 8 majors, 14 minors.

---

## Blockers

### B1. Removing a breakpoint can hang the JIT inside retro_run (plan §2 :66-67, C2 :259, D4)
- Hook confirmed: `dyn/interface/A32/config.h:72` (the comment at :68-71 has the meaning backwards: returning
  **false** ends the block. See `dyn/frontend/A32/translate/translate_arm.cpp:33`, `translate_thumb.cpp:114`.)
- When the breakpoint is the first instruction of a block, the block is zero-length. Both backends register the block
  range as `closed(start, end_location.PC() - 1)`: x64 `dyn/backend/x64/a32_emit_x64.cpp:173-176`, arm64
  `dyn/backend/arm64/a32_address_space.cpp:419-421`. With start == end that range is **empty**, so
  `InvalidateCacheRange` never removes the block.
- The failure: remove the breakpoint and run. Dispatch finds the cached zero-length block. It raises
  Breakpoint at 0 cycles. The handler (the breakpoint is no longer listed) returns without halting. CheckHalt sees
  nothing and ReturnToDispatch picks the same block again. The result is an endless loop inside `RunLoop`, and the
  host wall limit cannot interrupt it (retro_run never returns).
- Truncated blocks `[start, bp-1]` also survive when only `[bp, bp+3]` is invalidated. The same stale-block hang
  can follow `load_state` and `reset`, because the JIT cache is not cleared there and Python re-applies a different
  list.
- **Fix:** on every breakpoint-list change (add, del, clear, and when the core clears its lists on load or reset),
  call `ClearInstructionCache()` on **every** core: `for i in system.GetNumCores(): system.GetCore(i).ClearInstructionCache()`.
  This follows upstream: the gdbstub does exactly this (`src/core/gdbstub/gdbstub.cpp:361-366`,
  RemoveBreakpoint :555-575). `ARM_Dynarmic::ClearInstructionCache` (arm_dynarmic.cpp:316-320) covers one core's
  `jits` map, and `InvalidateCacheRange` (:322-324) covers only the current JIT, so "an `InvalidateAll(addr)` over
  the `jits` map" (C2 :259) is wrong twice over.
- The handler must return quietly on a stale hit (pc not listed): set PC = pc and no halt. Under B1's full clear
  this can then never loop.
- **Add RED** to S1 and C2: hit a breakpoint that starts a block, remove it, run 600 frames. The run must finish
  within the wall limit (planted fault: `InvalidateCacheRange(bp,4)` instead of the full clear, which hangs and is
  caught by the 5 s limit in a child process).

### B2. "Continue" after a breakpoint re-hits forever (D1/D2, S1 "hit 3 times in 3 continues", H run_frames)
- After a stop, PC = bp. The next `Run()` dispatches to the bp block, and the hook fires again before any
  instruction runs. The plan defines "step over a breakpoint" (single-step skips the hook) but never says that
  **continue = step one instruction, then run**. As written, every `run_frames` after a breakpoint stops at once
  with 0 progress. The loop measurement in S1 cannot pass, and the live holder spins.
- **Fix:** in the core (not Python, so host, CLI and live all get it), the stop record keeps `resume_from_bp`. The
  first `retro_run` after a breakpoint stop calls the stepping path once (B3) and then runs normally. State this in
  D1 and test it in S1 ("loop body hit 3 times in 3 continues, PC advances by one iteration each").

### B3. Step by direct `GetRunningCore().Step()` skips the scheduler: stepping an SVC corrupts the kernel (C2 :261-262)
- `ARM_Dynarmic::Step` (arm_dynarmic.cpp:202-208) runs one instruction. An SVC inside it runs the HLE handler, which
  may block or exit the current thread (svcSleepThread, WaitSynchronization, ExitThread) and ask for a reschedule
  (`System::PrepareReschedule` core.cpp:544). Only `RunLoop` performs the reschedule (`Reschedule` :562-569) and
  advances timing. Stepping n times on the raw core keeps running a thread the kernel considers blocked or dead.
  The test S1 lists ("step over svcSleepThread without a hang") would likely *pass* while the state is corrupt,
  because nothing checks the thread state.
- **Fix:** reuse the upstream route. `ExecuteCore` already has the `gdb_single_step` branch (core.cpp:93-108:
  `core.Step()` then `GDBStub::OnSingleStepComplete`, with timing and Reschedule around it via RunLoop). Patch
  0020 un-ifdefs that branch and replaces the gdbstub call with a lazpy hook. Or, at minimum, call
  `system.Reschedule()` and advance core timing after each step, and report in the stop record when the thread
  changed.
- Define `step(n)` semantics: steps follow the stopped thread (stop early with reason `thread_switch` if it blocks),
  and breakpoints are skipped silently during steps. **Add RED:** step over `svcSleepThread(1 ms)`; the next
  `regs()` must show a different thread or a `thread_switch` stop, and 600 frames afterwards must still render.
  Planted fault: drop the Reschedule, and the thread-state check goes RED.

### B4. The HOME fake round trip is in the wrong function (D5 :127-131, C1 :245-246)
- libctru's allowed-HOME path calls `PrepareToJumpToHomeMenu`, then `JumpToHomeMenu`, then waits for a wakeup
  parameter.
- If the fake WakeupByPause is sent in `PrepareToJumpToHomeMenu` (applet_manager.cpp:978-993), the app then calls
  `JumpToHomeMenu` (:995-1043). That function's Application case sets `active_slot = HomeMenu` and SendParameter's
  a WakeupByPause **to HomeMenu**, which is unregistered, so it is queued in `delayed_parameter` and never drained.
  The app resumes on the early parameter, but `active_slot` stays HomeMenu. The second HOME press, and every
  notification that depends on the active slot, then goes wrong. That is exactly the "second press hangs" risk in
  §7.
- `PrepareToJumpToHomeMenu` also calls `EnsureHomeMenuLoaded()` (:1609-1627), which launches the NAND Home Menu
  title. On our setup that title is absent or unsuitable.
- **Fix:** when `lazpy_home_on` and the HomeMenu slot is not registered:
  - skip `EnsureHomeMenuLoaded`;
  - in `JumpToHomeMenu`'s `AppletPos::Application` case, keep `active_slot = Application` and send
    `{sender HomeMenu, dest Application, WakeupByPause}`, the same shape as `LeaveHomeMenu` (:1059-1071).
- The ButtonUpdateEvent change "`:1745 gate → || lazpy_home_on`" ungates the **power button** too (:1745-1758 is
  one `if`), against D5's "power stays gated". Split the `if` so only the home branch gets `|| lazpy_home_on`.
- S3 must press HOME twice and check APT state (`active_slot`, no `delayed_parameter`) after each round trip.

---

## Majors

### M1. A watch hit does not stop "at the end of the JIT block" (exit line 6 :41-42, D3)
`HaltExecution` from a memory callback is checked only at `CheckHalt` terminals and at dispatch. With cycle counting
on (config.h:229 default), `LinkBlock` checks only cycles, and `LinkBlockFast` jumps without any check (x64
`a32_emit_x64.cpp:1157-1246`, arm64 `emit_arm64_a32.cpp:61-94`). So a hit in a tight loop runs on to the end of
the slice. "Within 64 instructions" has no basis, and a gate threshold "measured" in S2 cannot go RED.
**Fix, pick in S2:**
- (a) **Exact route:** `check_halt_on_memory_access = true` (config.h:225) in `MakeJit` (arm_dynarmic.cpp:360-374)
  plus `HaltExecution(HaltReason::MemoryAbort)`. Both backends then return right after the access with PC =
  the accessing instruction (x64 `a32_emit_x64_memory.cpp:238-256`, arm64 `emit_arm64_a32.cpp:167`). The cost:
  GetSetElimination off (x64 a32_interface.cpp:219), and the access re-runs on resume (needs a "suppress next hit
  at pc" flag). Gate it behind a boot core option so phase 12 code generation is unchanged.
- (b) Keep it approximate, but restate line 6 as "stops before the slice ends, same frame, `pc_exact=0`" with a
  fixed bound (the slice length in cycles), not a measured one.

### M2. Multi-core stops: the first stop must win, and the other cores must not keep running (D1, core.cpp:286-307)
`RunLoop` runs every core's slice in sequence in one call (core.cpp:286-307, delayed-core path :233-272). After core
0 halts on a breakpoint, cores 1-3 still run their full slices. A hit there overwrites the stop record, and the
Reschedule after each core may swap the current thread. Then `regs()` reads a thread other than the one that
stopped.
**Fix:**
- the stop record is write-once until read (`lazpy_stop` clears it);
- patch `RunLoop` to skip the remaining cores once `stopped` is set;
- `lazpy_regs(tid)` reads the stopped thread's saved context when it is not the live one.
Exit line 4 should say which thread `regs()` returns after a stop.

### M3. Frame and clock accounting when retro_run returns early (D1, H :280-283)
Per `retro_run` call, the core runs `PollMicrophone` (citra_libretro.cpp:254-256) and the L3 swap edge check
(:258-289). The host ticks the mic clock (run.c:151), counts `abs_frames` (:158), and advances input, shots and
heartbeat. H fixes only `abs_frames`. Also, if the stop and the frame swap happen in the same `RunLoop`, the frame
flag (`HasSubmittedFrame` consumes it, libretro_window.cpp:335-339) and the stop interact: either a frame is lost
or the next call returns at once.
**Fix:**
- the stop record carries `frame_done`;
- the core skips PollMicrophone and the L3 edge on the resumed call of the same frame;
- the host gates the mic tick, input index, shots and heartbeat on completed frames, not on retro_run calls.
Add an H RED: with `mic_feed` on, a breakpoint hit mid-run, then continue. The guest mic count over 600 frames
must equal the no-breakpoint run (±0).

### M4. Exit line 2 rests on a golden that does not exist yet (exit line 2 :27-28, risk :329)
`tests/data/p12-golden.json` is not in the tree, and `p11_e2e.py` has no mic check yet (phase 12 lanes are still
merging). The answer "golden is mic-off" cannot be checked tonight.
**Fix:** make it an M0 precondition. List which p12 golden entries come from mic-on runs. If any hash depends on
guest mic contents or timing, D7 (unconditional 1024) breaks byte identity: either keep 128 by default (core
option) or record those entries as rates. Name the gate_c count exactly (not "28 or its phase 12 count").

### M5. Planted faults that cannot go RED as written
- C2 RED (b) "breakpoint on core 1 code": the test app, as far as testapp/source shows, runs nothing on core 1. L0
  must add a syscore thread (`APT_SetAppCpuTimeLimit(30)` + `threadCreate(..., 1, ...)`) running a `bp_core1`
  function, or the RED cannot be built. With B1's fix the RED becomes "clear only the current core".
- E RED "lazpy.3 core → every new check reports NEEDS_LAZPY_CORE": `home_*`, `gyro_pin`, `mic_rate` and
  `stereo_touch` use no new export. They fail by value, not by NEEDS_LAZPY_CORE. Reword per check.
- Exit line 6 "within 64 instructions (measured)": see M1.
- Exit line 5 "≤ 5 % frame time": give the method (PC, 600 frames, median of 3, interleaved 0/16 breakpoints), or
  PC noise decides it.

### M6. Missing exit-gate lines
- (a) Removing a breakpoint after a block-start hit does not hang (B1).
- (b) Continue from a breakpoint progresses (B2).
- (c) Step over an SVC keeps the kernel sane (B3).
- (d) `save_state` with breakpoints or watches set (not stopped) gives bytes identical to the same state with none
  set, and loads back on a session without them. D4 promises the strip, but no line proves it.
- (e) With 0 breakpoints the hook costs nothing measurable: phase 12 frame-time parity, not only digest parity.
- (f) A live session stopped at a breakpoint does not spin: the holder pauses its frame loop on `stopped` (LV
  :301-305 adds only a status flag).

### M7. Watch hook details (C2 :263-265)
- The hook at the `MemoryWatchpoint` Read case (memory.cpp:645-660) is also reached by JIT **code fetch** during
  translation (`MemoryReadCode` → `Read32OrNullopt`, the `is_optional` path). Skip it there the way patch 0014 does
  (`if constexpr (!is_optional)`), or translating code on a watched page stops the run.
- Filter by the real range, not the 4 KiB page.
- `MapPages` (memory.cpp:512+) overwrites the attributes on remap, so a watch silently disappears after
  linearFree/remap. Document it, or re-apply it in `MapPages`.
- When the core clears its own watch list on load, make sure the loaded page table holds no stale
  `MemoryWatchpoint` pages (D4 strips them on save, which covers new states but not phase 12 states, which have
  none anyway: fine).
- `WriteBlock`/`ReadBlock` (:205, :263) see watch pages without the hook. That is right for host `azh_read/write`
  (patch 0001), and it is why HLE block copies are not seen (§10 says so: fine).

### M8. Breakpoint handler shape (D2, C2 :258-260)
- `RaiseException` (`dyn/frontend/A32/translate/impl/a32_translate_impl.cpp:48-54`) writes `pc + size`. The
  breakpoint emission must be `UpdateUpperLocationDescriptor(); BranchWritePC(Imm32(pc)); ExceptionRaised(Breakpoint);
  SetTerm(CheckHalt{ReturnToDispatch})`. Without UpdateUpperLocationDescriptor, a breakpoint inside a Thumb IT
  block reports a wrong CPSR and resumes the IT block wrongly. Add "bp inside an IT block" to S1.
- `ExceptionRaised`'s Breakpoint case (arm_dynarmic.cpp:100-108) falls through to `SetPC` +
  `Core::LogException` (exception_handler.cpp:108, dumps a report). The lazpy path must `return` before that.

---

## Minors

1. Exit line 4: "2 Thumb" is wrong for Thumb-2 32-bit instructions (BL/BLX are 4). Say "the instruction's size".
2. §2 :58-59 quotes config.h:68-76 as saying the hook returns true to stop. The code is the opposite. Fix the
   wording so C2 does not copy the comment.
3. §4 export lists: add `host/libazhost.exports` (Mac `-exported_symbols_list`, host/Makefile:21-22; the DLL
   `.def` comes from it at :111). The eight places listed do not include it, and the new `azh_*` calls would not
   be exported on the Mac.
4. L0 `gyro=1` hook: the test app already logs gyro with `motion=1` (testapp main.c:130, :290-295). Reuse it, and
   cut L0 by about 0.25 h.
5. L0 hooks: `parse_number(val, vlen, 1, max, &x)` (control.c) has min 1. Check that `bp=0`/`watch=0` style values
   are not needed.
6. hid.cpp stretch is at :405, not ~:403 (C1 :244).
7. 0019 touch: besides IsWithinTouchscreen (:74-81), the mapping at :176-188 clamps to the left-eye rect and
   subtracts `left`. A touch in the right-eye copy must also subtract `width/2`, or it reads x=320. Either test it
   or state that the host only sends left-eye coordinates.
8. Exit line 8: 545 ± 3 matches the guest rate (32728 / 59.83 ≈ 547 after the resample at libretro_input.cpp:
   237-275). Say "at the guest's 32728 Hz rate". Note that the per-call floor in the resample (`output_count`
   truncation) loses up to 1 sample per Read; fine within ±3.
9. Exit line 1 says the PC dev DLL is built in B, but D2 builds it after H. Reword line 1, or move the PC core build
   into B (it does not depend on H; only the host DLL does). That also takes the PC core off the critical path.
10. Exit line 3: add "the second HOME press round-trips too" (B4).
11. D2 under the interpreter: refusing breakpoints is fine. Registers, step and watches "work in both modes", but
    step under the interpreter goes through a different `Step()`. S1 should run one step check with
    `citra_use_cpu_jit=disabled`.
12. A breakpoint-hit run is not tick-identical to a no-breakpoint run (the early slice end moves the reschedule
    points). Exit line 4/5's "same result 3 runs" is fine. Do not claim equality with a no-breakpoint run anywhere.
13. Hook lookup: 64 entries in a sorted array or a small hash. It runs at translate time only, so it is cheap
    either way. The 5 % budget is really the cost of the cache clears (B1), each followed by retranslation. Measure
    adds in a loop of 16.
14. Storage rule (rules.md 10): this review file `/tmp/libazahar-py-phase-13-review.md` needs its in-use.tsv row
    from the main loop.

### Hours realism
18.0 agent h + 5.5 main h is light for C2. 100 calls for regs + step + breakpoints + watchpoints + both upstream
fixes + the save strip + eight export lists, now plus B1-B3 and M2/M3, will not fit. Split C2 into C2a (regs, step
through ExecuteCore, breakpoints, cache clear, continue) and C2b (watchpoints, save strip, export lists), about
1.75 h each. Add about 0.5 h to H for M3. Revised total ≈ 21 agent + 6 main ≈ 27 h, still inside the stated
18-30 range. Phase 11 under-ran its plan, but phase 13 is the first JIT work, so do not use phase 11 to shrink this.

### Batching all patches into one rebuild (attack 6)
It is safe. 0016-0019 and 0021 touch files that 0020 does not (applet_manager, hid, libretro_input, mouse_tracker,
the version), and 0020's memory.cpp hunks sit beside 0014's but do not overlap. The fresh-tree `--fuzz 0` apply in
the C1/C2 gates covers ordering. The PC recipe is real: `tools/pc/devcore-win64.sh` supports `LAZ_VARIANT`
(:9, :38-39 → `build-src-r4`/`build-dev-r4`). C1 RED (d) is real (build-core.sh checks patch 0005 for
`-lazpy.$LAZPY_REV`, and core/PIN has `LAZPY_REV=3`). Risk: if B finds a problem in 0020 after the Mac LTO build,
both machines rebuild. Building the PC core in B (minor 9) gives an earlier second compiler (MSVC/clang-cl) check
of 0020.

### Phase 12 byte identity (attack 8)
These are neutral by default:
- the hook with 0 breakpoints (returns true, so code generation is unchanged);
- the gyro pin (only under exact inputs);
- HOME (off by default; the L3 path is unchanged);
- the touch fix (Python refused stereo touch in phase 12);
- `check_halt_on_memory_access`, only if gated (M1).

The one real risk is D7 mic 1024 (M4). Also make sure 0020 adds **no serialized fields** (breakpoint and watch
lists, the stop record), or every fixture state's bytes and loads change. D4's strip handles the page attributes.

---

## Answers to the open questions (§8)

1. Gyro pin tied to exact inputs: **agree.** The source is the libretro sensor callback (input_factory.cpp:105-142)
   and the event runs on guest ticks, so stretch = 1.0 is the only non-determinism. The gate on a loaded Mac is
   right.
2. Mic read 1024 for everyone: **agree only after M4.** If any p12 golden entry is mic-on and content-hashed, make
   it a core option (default 128) instead.
3. HOME as a boot core option with a fake round trip: **agree on the boot option.** Move the round trip into
   `JumpToHomeMenu`, skip `EnsureHomeMenuLoaded`, and ungate home only (B4).
4. Saves refused while stopped; loads clear the stop: **agree.** Loads and resets also clear the core lists and
   **clear every core's instruction cache** (B1). Make the strip-on-save a gate line (M6d).
5. Breakpoints refused under the interpreter: **agree.**
6. Watch hit PC approximate: **prefer measuring the exact route in S2** (M1a, behind a boot option). If it costs
   > 5 % or breaks HLE, keep it approximate with the slice-end wording, not "64 instructions".
7. Python re-applies after load or reset: **agree.** The core must full-clear the JIT cache on each re-apply (B1).
   Re-applying is also how watches come back after a state that was stripped.
8. Limits 64 / 16 / 4 KiB: **fine.**
9. No release, no CI DLL: **agree.**
