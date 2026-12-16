# Phase 13 as-built review (R, opus, read-only)

Reviewed: `git diff 1b6337f p13-e` at p13-e tip **74bb7d3** (3140c44 plus E part 2's two test commits af538ec and
74bb7d3, check 28 on Windows). E part 2's PC numbers and USING numbers had not landed when this was read. Main was
3e50729. I ran nothing. Citations into the core patch use line numbers in `core/patches/0020-lazpy-debug.patch` at
74bb7d3. Dynarmic citations are to the pinned 2126.2 source (`dl/azahar-src/unpacked/.../externals/dynarmic`).

Judged against: docs/plans/phase-13.md Rev 1.1 (exit lines, D1-D9, section 4, section 6, "R and F"),
docs/reviews/phase-13-plan-review.md (B1-B4, M1-M8), and the lane reports (h, p1, lv, c1, c2a, c2b, mic, pcpy, s1-s3,
e1).

Already known and accepted, so not reported: the 6b one-byte residue, a watch stop's `value` of 0 on the default
route, and fake-worker-only tests for --watchpoint/--home/--exact-watch.

## Verdict: NO BLOCKER (3 should-fix, 6 nits)

The default route (breakpoints, step, continue, regs, approximate watches) is sound on both backends for the paths
the exit lines prove. The plan's named concerns all hold (list at the end). The three should-fix items are real
wrong behaviour on paths the API offers and the tests do not exercise:
- S1: the exact-watch re-run is not idempotent. On the PC it applies an exclusive store twice; on every platform it
  livelocks on multi-word accesses.
- S2: a step that ends on another core's breakpoint breaks the next continue.
- S3: `regs()`/`step()` with no tid pick a different thread from the one Python labels.

All three are small fixes in 0020 (plus one line of Python). I recommend fixing them in the merge round rather than
the next phase, because S1 corrupts guest state silently.

## Should-fix

### S1. Exact-watch resume re-runs the access: exclusive stores apply twice on x64, multi-word accesses livelock

**Where:**
- 0020:944-951: `lazpy_stop` arms a one-shot suppression keyed on (addr, kind, core).
- 0020:804-806: WatchHook consumes it.
- 0020:673-676: AfterRun drops it when that core's Run returns.
- 0020:259-262, :269-272: the WriteExclusive hooks.
- 0020:97 and :117: the MemoryAbort halt and `check_halt_on_memory_access`.

**The model:** halt after the access with PC on the accessing instruction, re-run that instruction, and suppress one
repeat hit. That is only right for a single, idempotent, single-word access. Two concrete failures:

**(a) x64 only (the PC build), exclusive stores.**
- dynarmic x64 clears `exclusive_state` before the exclusive-write call, then emits the abort check after it
  (backend/x64/emit_x64_memory.cpp.inc:274-330, check at :330; inline variant :411-539).
- Scenario: exact_watch on, `watchpoints.add(lock_word, 4, "w")`, and the guest takes a libctru LightLock or does
  `__atomic_fetch_add` (LDREX/ADD/STREX loop) on that word.
- Run 1: STREX succeeds and writes memory. The hook stops the guest. The JIT exits with PC = STREX before Rd is
  set.
- Resume: the re-run STREX sees `exclusive_state == 0` and returns 1 (fail) without calling the callback, so the
  suppression is not consumed. The guest loop retries: LDREX reads the value already written, and the STREX writes
  again. That write matches the suppression, so it is silently swallowed.
- Result: the counter goes up by 2. A lock acquire sees the lock already held, by itself, and spins or deadlocks.
  The user saw one clean stop.
- On Mac arm64 the same instruction is not re-run, because the arm64 backend emits no abort check for exclusive
  ops (backend/arm64/emit_arm64_memory.cpp:186-207, :641-659). The halt is then taken at the next checked access or
  at block end. pc_exact still reports 1 (0020:678-680), but pc is a later instruction. The leftover suppression
  then eats the next real hit at that address on that core for the rest of the Run.
- So the two hosts give different, and on both wrong, results for the same script.

**(b) All platforms, multi-word accesses.**
- STM, LDM, PUSH, POP and VSTM are one hook call per word.
- Scenario: watch 8 bytes `rw` on a struct the guest copies with `ldmia/stmia` (memcpy does this), or watch a stack
  slot pair that is PUSHed.
- Run 1 stops at word A. The resume suppresses A, hits A+4 and stops with the same pc. The next resume suppresses
  A+4 and hits A again. This repeats forever, and every `continue` returns the same pc.
- Also: dynarmic writes registers inside an instruction as it goes. So `ldm r0, {r0, r1}` stopped on the second
  word re-runs with r0 already overwritten.

**Fix sketch:**
- Resume from an exact watch stop the way a breakpoint stop is resumed. Set `resume_from_watch` in lazpy_stop. At
  the start of retro_run, single-step the stopped thread once through StepOnce with the watch hook muted (a
  `g.mute_watch` flag checked in WatchHook). Drop the (addr, kind, core) suppression.
- For exclusive accesses, take the approximate route on both backends: memory.cpp passes `kind | 4` from the
  WriteExclusive hook, WatchHook halts with UserDefined1 and records pc_exact 0. Either way, no access runs twice.

**Test sketch:** one e2e row on the PC: a watched word updated by an LDREX/STREX loop. The app logs the counter and
the check expects +1 per update. Plus an STM-to-watched-8-bytes scenario in the C2b driver.

### S2. A step that ends on another core's breakpoint leaves continue stuck on that breakpoint

**Where:**
- 0020:1016-1022: after the step loop, lazpy_step unconditionally sets
  `g.resume_from_bp = IsBp(out[4]) && out[0] == 0` and `g.stop_tid = target->thread_id; g.stop_core = core;`.
- 0020:60-68: the bp handler, which had just set resume_from_bp=true and stop_tid=U for the other core's stop.

**Scenario:**
- Thread T is stopped on core 0. Breakpoint B is listed in code run by thread U on core 1 (the bp_core1 setup of
  check 19).
- `emu.step(5)`. Inside StepOnce's RunLoop, core 0 steps T and then core 1 runs a normal slice and hits B. The
  handler records the stop (tid U) with resume_from_bp=true and stop_tid=U. StepOnce returns (0020:777, `!g.stopped`).
- T is still current, so out[0] == 0. Lines 1018-1022 then overwrite stop_tid=T and set resume_from_bp from T's pc
  (false).
- The host reports the breakpoint stop with tid U (host/dbg.c:220-225 prefers the record). Python's `_stop.tid` is
  U.
- Next `run()`: ResumeFromBreakpoint does nothing (0020:889). U dispatches to its cached block at B and stops again
  at B with no progress. Every continue returns the same stop, which breaks exit 5c ("continue makes progress"),
  until the user removes B.
- `step()` at that point steps T, not the stopped thread U. `regs()` reads T's registers but Python labels them U
  (see S3).
- The plan and the lazpy_step comment (0020:978-981) name this path ("A breakpoint hit on another core during the
  steps ends them early"), so it is offered, not exotic.

**Fix sketch:** in lazpy_step, write `resume_from_bp`, `stop_tid` and `stop_core` only when `!g.have_record`. Better
still, only when the steps did not end in a stop. Otherwise leave the handler's values alone.

**Test sketch:** C2a driver scenario: stop on core 0, list bp_core1, step until the result is a breakpoint, then
continue twice and expect the core-1 counter (r3 or the app log) to advance.

### S3. `regs()`/`set_reg()`/`step()` with no tid can read a different thread from the one Python reports

**Where:**
- Core side:
  - 0020:757-769 PickStepTarget: the last stop's thread if it is current on its core, else core 0's current thread.
  - `g.stop_tid`/`g.stop_core` are sticky. Only OnReload (0020:732) clears them; a plain run() does not.
  - A thread_switch step leaves them on the old thread (0020:1019).
- Python side: `python/libazahar/emulator.py:948` labels `Registers.tid` from `_thread_now()` (:950-957), which is
  `self._stop.tid` or else core 0's current thread.
- The two rules differ.

**Scenarios (each gives registers of thread X labelled as thread Y):**
1. Stop on a core-1 thread U (check 19). Remove the breakpoint, `run(10)` with no stop (so `_stop` is None), then
   `regs()`. The core returns U's registers (U is current on core 1). Python labels them core 0's current tid.
   `step()` steps U, but the docstring (emulator.py:975-976) says "else core 0's current thread".
2. Stop on core 1, then `step()` gives `thread_switch` with out[7] = the new core-1 thread V (0020:1011-1013). The
   core keeps stop_tid=U, which is no longer current, so it falls back to core 0's thread W. Python labels it V.
3. S2's case: the core reads T and Python labels U.

This breaks exit line 4 ("regs() with no tid returns the stopped thread") and M2 in all three. It does not show in
the tests because check 13 compares `regs.tid == result.stop.tid`, and both come from the same Python field
(tests/p13_e2e_checks.py:147). That line cannot fail; only the pc check on the next line has teeth.

**Fix sketch:**
- Let the core report what it read: lazpy_regs writes the tid into out[83], or returns it. ABI 10 is still unpublished,
  so adding a word to AZH_REGS_N now is cheap.
- Make the core forget the stop target when a retro_run finishes with no stop: `stop_core = -1` once the run passes
  ResumeFromBreakpoint without a new stop.
- On a thread_switch step, set stop_tid to the new thread, as Python already assumes.
- Then make check 13 compare against `emu.threads()` (the stopped tid's core and is_current), not `_stop`.

## Nits

- **N1.** core/README.md:33-35: the patch table has no rows for 0016-0019, and the 0020 row sits after a blank line,
  so it renders outside the table. NOTICES.md's patch sha list also stops at 0015 (the C2b report says so); it needs
  a regenerate before release.
- **N2.** tools/release_check.py:72-75: `EXPORT_EXTRA` now has 12 names while `RELEASE_REV = "3"`. Running
  release_check against the published lazpy.3 assets fails the symbols and Windows-count rows (:301, :311) until the
  lazpy.4 release bump. Note it in the release checklist, or key the set on RELEASE_REV.
- **N3.** emulator.py:977-979, the `step()` docstring: "a state save is refused until the next run() or step()". A
  step keeps the stopped state (host/dbg.c sets stopped = 1), so only a run(), load or reset lifts it. Suggested
  wording: "until the next run(), load or reset".
- **N4.** tests/p13_e2e_checks.py:420 (check 24): "the lists are not empty after the load" cannot fail. The Python
  lists were cleared at :412-413, before the load, and `len()` is Python-side. The meaningful assertion is the
  run(60) with no stop at :421-422. Keep it and drop or reword the len line, so the PASS text does not claim more.
- **N5.** 0020:732-735 OnReload (`g = State{}`) forgets the watch list without unregistering its pages. On a
  successful load the page table is replaced, so this is harmless. On a core-side load failure the pages stay typed
  MemoryWatchpoint with nw=0: a silent slow path, and the next save is not stripped of them. Python ends the
  instance on a core load failure, so this cannot be reached through Python today. Fix: call
  `SetWatchPagesStripped(true)` before `g = State{}`.
- **N6.** 0020:259-262, :269-272: the WriteExclusive hooks fire even when the CAS failed (`ret == false`), so a
  failed exclusive store is reported as a write hit that did not change memory. Fix: hook only when `ret`. This goes
  with S1's exclusive route.

## Lane-report claims checked against the code

- **H:** "frames_run counts completed frames only; abs 120 -> 121" matches host/run.c. The save refusal is on the
  host flag, as the report says, and the core's own refusal never fires through the host (the host drains
  lazpy_stop after every retro_run). The report is accurate.
- **C2a:** "nothing serialized" is true: all debug state is in the frontend global, and 0020 has no `serialize`. The
  claim "a bp added after the thread ran once hits on core 1 (RED when clearing only core 0)" matches the full
  ClearCaches loop.
- **C2b:** "suppress keyed on (addr, kind, core), cleared when that core's Run returns" matches the code, which is
  exactly what S1(b) livelocks on. "The resume re-executes it once" holds for a single-word plain access only. The
  driver's watch scenarios are all single-word, so S1 is outside what it proved, not a false claim.
- **C2b:** "GetPointer on a watch page from HLE unproven" is still true. The code at 0020 memory.cpp hunk
  (GetPointer twins) reads right.
- **LV:** "10b idle 0.00 s CPU" is not re-measurable here. The holder code (_live_holder.py:618, :789-796, :824)
  matches the refusal text that check 28 asserts.
- **H report item 1:** "no read/write kind for watch stops" is still open. azh_result carries no stop_kind, and USING
  does not promise one. Fine as long as it stays unpromised.

## Checked and fine (the plan's named concerns)

- **Cache clears (B1):** every list change and every load/reset clears the instruction cache of every core
  (ClearCaches loop). A stale emitted stop at an unlisted pc clears the cache and returns quietly (0020:52-56). The
  remove/load/reset check 20 covers it, and its RED (clear only core 0) is recorded.
- **Continue (D3):** resume single-steps the stopped thread with the hook skipped when its pc is still listed. A
  step landing on a listed address re-arms it. Check 21 proves progress over two sites. (The one exception is S2.)
- **Step route (B3):** steps go through ExecuteCore inside RunLoop (0020 core.cpp hunk), so timing, Reschedule and
  the other cores run as upstream. It is not a bare `core.Step()` outside the scheduler.
- **HOME round trip (B4):** handled in JumpToHomeMenu's Application case (0016). EnsureHomeMenuLoaded is skipped.
  Power stays gated. HOME is accepted only with `home=True`, through a boot option that cannot change after boot
  (api.c:389-393 allows set_option only between open and boot).
- **First stop (M2):** the bp handler and WatchHook both test `g.stopped`. RunLoop skips the remaining cores on both
  the delayed and the main path, and retro_run returns at once while a stop is unread.
- **Frame accounting (M3):** a stop's open frame is not counted. Mic tick, msg, abs_frames, heartbeat, shots and
  watch rows all run on completed frames only. A resumed mid-frame call skips the mic poll and the L3 edge. frames_run
  is i or i-1.
- **Export lists:** the 12 lazpy_ names appear in libretro.osx.def, the Windows .def count in
  tools/build-core-win64.sh, gate_f2, release_check, the workflow, runners.md, and the 5 azh_ names in
  libazhost.exports. conftest.py and azh_pure.h were never export lists (the plan's section 4 list was wrong there,
  not the code). A core with only some of the 5 debug exports is refused (host/core.c).
- **No serialized debug state:** confirmed. The save path also strips watch pages around SaveStateBuffer and refuses
  while stopped, which leaves only the accepted 6b byte.
- **ABI 10 layout:** the stop_* fields are appended to the end of azh_result, the layout table rows were added (192,
  exactly full; raise AZH_MAX_FIELDS before the next row), and the Python Result field order matches. dbg_watch_fn's
  `int kind` against the core's `uint32_t` is ABI-equal on Win64 and SysV.
- **Watch pages:** ref-counted, so overlapping watches and deleting one of two are safe. WatchAdd refuses unmapped
  pages (-4) before memory.cpp's :458 path, and the stock endless loop there is fixed too.
- **Stereo touch:** the sbs_full mapping (bottom screen at 40,480 in 800x960) and the removed Python refusal are
  consistent. Check 27 covers both edges of the 140 px split.
