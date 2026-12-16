# p13 C2a report (laz-1300 / item 1111): core patch 0020 part 1

Lane: .claude/worktrees/p13-c2a, branch p13-c2a. Commits: 052faf9 (patch 0020 + item moved to 1-in-progress + storage rows + handoff row), 54d03b5 (gate evidence). 0021 was already in main (0005 says -lazpy.4).
Patch: core/patches/0020-lazpy-debug.patch (9 files, +447/-8): new src/citra_libretro/lazpy_debug.{h,cpp}; edits to arm_dynarmic.cpp, core.cpp, citra_libretro.cpp, libretro.osx.def, CMakeLists.txt, dynarmic a32_translate_impl.cpp and config.h.

## Design as built
- Header-only `inline Core::LazDbg::g` shared by core and frontend; not saved in states. `grep -i serial` over 0020: no match.
- Breakpoints: UserCallbacks::PreCodeReadHook -> LazpyEmitBreakpoint (dynarmic) emits a new distinct `Exception::LazpyBreakpoint`; guest BKPT still takes the old path (host sees stop_reason 3 guest_break, 61 frames, with or without a listed bp).
- Single-step branch in ExecuteCore is my own (`g.step_thread`, core.Step() inside RunLoop), not an un-ifdef of the GDB branch.
- Every list change, load (retro_unserialize) and reset clears all cores' caches and the list/stop (OnReload).
- Interpreter: lazpy_break -> -4; step and regs work.
- Exports only in libretro.osx.def (lazpy_break, stop, step, regs, set_reg). Other platforms' lists = C2b.

## Gate (Mac)
- Fresh unpack runs/p13/c2a/fresh, patches 0000-0021(0005) with --fuzz 0: all apply, no .rej; 9 touched files equal the dev tree.
- Dev tree build ok (incremental, cmake citra_libretro). Dev tree left with 0016-0021 applied (0020 included; C2b continues on it). It is not a git repo, so `git diff --stat` is replaced by the 0020 stat above.
- Driver runs/p13/c2a/drv.py (rungood.sh): DRIVER 12/12 scenarios PASS (final run); regs_step repeated 3x PASS; cost 16 bps vs 0: ratio 1.051 (earlier run 1.038, Mac load noisy, walls 1.8-3.3 s; not gated).
- `LAZ_CORE=<dev dylib> tests/p11_e2e.py --phase 12`: "E2E: 10/10 PASS" (mic 158.01 / 225.48).
- `gate_c.py --core <dev dylib>`: "gate_c: 28 passed, 0 failed".
- Fast suite in the worktree: "1004 passed, 19 skipped, 184 deselected" (0 failed). First try had 2 failures only because the worktree had no build/ (symlinked MAIN/build afterwards, untracked).
- The built Mac libazhost in MAIN/build is older than host/pins.h and refuses -lazpy.4: all runs used LAZ_ANY_CORE=1.

## Planted faults (each in own build, reverted, touched, rebuilt good)
- (a) no SingleStepping check: RED (regs_step arm_step r2 stays, svc/bl/t16 steps fail; loop5 stuck on the same pc).
- (b) clear only core 0: RED (core1post: bp added after the thread ran once never hits in 80 calls).
- (c) InvalidateCacheRange(addr,4) instead of the full clear: SURVIVED (removal PASS, no hang on arm64; same as S1). Full clear stays as a guard for x86/other.
- (d) drop resume_from_bp: RED (loop5: same hit repeated, no progress).
- (e) swallow guest BKPT while a bp is listed: RED (bkpt_listed: stop_reason 0, 200 frames).

## Anchors corrected
- 5c "loop-body breakpoint hits 5 times": in the built app bp_loop's tst (0x101a00) is reached 3 times (r3 = 0, 1, 3, loop unrolled by two). Used tst(+8) and add(+20): exactly 5 hits in 5 continues, in order (loopbody scenario covers the 3-hit variant). The S1 "[46..50]" counter was the spike app.
- Guest BKPT host stop_reason is 3 (guest_break), not 5.
- bp_target is called once at frame 120 (not every frame).
- IT blocks are not testable in the test app (ARMv6K); S1 covered them with asm.

## C2b must know
- Debug state is not in states; load/reset clear list and stop. retro_run returns at once while a stop is unread (lazpy_stop reads and clears). After a stop `frame_done` is in out[8]; resume skips PollMicrophone and the L3 edge check when mid-frame.
- Return codes: break count / -1 full / -3 bad op / -4 interpreter; step n steps, -2 no thread, -3 n==0 or >10000, -5 unread stop; regs/set_reg 0, -2, -3. out[83] layout r0-15, cpsr, 64 VFP words, fpscr, fpexc. tid 0xFFFFFFFF = stopped thread.
- Export lists for the other platforms (nine places) and the notices sha256 (NOTICES.md) need updating; hours.tsv rows left to the main loop (rule 27).
- Driver, orig files and logs live in runs/p13/c2a (storage rows added; the item file is not done: stays in 1-in-progress until C2b and step B).

## Unproven
PC build (step B), the 5 % cost line (measured on the PC), x86 behaviour of range invalidation, IT-block breakpoints in a real app.
