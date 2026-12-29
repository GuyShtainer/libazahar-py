# As-built review of 1.15.0 (v1.14.0..c9cc427d): SHIP WITH CHANGES

No blocker. One fault in the core (new option, off by default), two in what `reached --files` answers, and guide text.
Mac only, with `runs/p51/core9`. No real console, no Windows, no Linux, no build made.

## Findings

### 1. IMPORTANT, core: with `speedup=True` a loop of one or two ticks hangs the emulator for good
- Where: patch 0045 (`KernelSystem::ApplySpeedup`, kernel.cpp:184-192) feeding `Timing::Timer::AddTicks`, core_timing.cpp:192:
  `downcount -= static_cast<u64>(ticks * cpu_clock_scale)`. The scale is now 1/3, so 1 or 2 ticks become 0.
- Case: the app has the 804 MHz mode on and gets to `while (1);` (`b .`, 1 tick). Near the end of a slice the rest is 1 or 2
  ticks; each JIT run then takes off 0, the slice never ends and `retro_run` never returns. Other cores and events stop too.
- Measured (`live.py`, test app with fast=1, `main_loop` overwritten with the loop, then `run(30)`):
  | loop | speedup | result |
  |---|---|---|
  | 1 tick | off | 30 frames in 0.07 s |
  | 1 tick | on | HostTimeout after the 10 s limit |
  | 2 ticks | on | HostTimeout after the 10 s limit |
  | 3 ticks | on | 30 frames in 0.06 s |
- Who meets it: an app that parks in an endless loop after an error. The user sees a dead emulator, not their app's stop.
- From the source, not run: with `citra_cpu_clock_percentage` over 100 as well, longer loops hang (150 % gives 0.222, so up to 4
  ticks, which takes in a plain load, compare, branch poll). Azahar has the same fault by itself at over 100 %.
- Fix: in AddTicks, when ticks > 0 and the scaled value is 0, take off 1. It keeps no state, so repeats and state loads stay
  exact, and at 100 % nothing changes. Test: the 1-tick loop above, red on this core.
- Core built again: YES. If the core is not to be rebuilt now: one guide sentence in 10d and the fix in the next core.

### 2. IMPORTANT, Python: `--files` leaves out a test whose entry has no source files (exit 0)
- Where: `python/libazahar/_cover.py`, `tests_of_files`, and `Cover.save`.
- Case a: a test recorded under the interpreter (`citra_use_cpu_jit=disabled`). Nothing refuses it: `record` wrote
  `functions: [], files: []` without a word (measured). The guide says the JIT is needed, the code does not check.
- Case b: a suite with two ELFs, one built without `-g`. Both contain common.c. The -g one puts common.c in the full run's list, so
  `--files common.c` names its tests only; the tests of the other ELF are silently missing.
- Both shown with `files.py` (hand-made tables): `(['game'], None)` and `(['fast'], None)`, where "run all" is right.
- Fix: `tests_of_files` answers "run all" when an entry has no files, and `save` raises when nothing at all was marked.
  An ELF with -g only in part of its objects stays open; say so in the guide.
- Core built again: no.

### 3. IMPORTANT, guide 12w: the pytest fixture loses tests of the same name
- Where: docs/USING.md 12w, `emu.cover.record("tests.json", request.node.name)`.
- Case: test_menu.py and test_map.py both have `test_open`. The second overwrites the first, and `--files menu.c` no longer names
  `test_open`, exit 0 (`files.py`, B1). A test with two emulators under one name does the same.
- Fix: `request.node.nodeid`. Core built again: no.

### 4. IMPORTANT, guide 12w: code that ran before `record` is missing, and the first example does just that
- The example runs 120 frames, then records. Measured (`late.py`, test app, 150 frames): recorded from the start 169 functions,
  recorded after frame 120 only 53. `app_init`, `hooks_init`, `sdlog_init` are gone, and `--files` for a file used only at the start
  names only the other test. The same holds for a test that opens with `state=`: the code that made the state is not in it.
- A change in start-up code breaks that test and `--files` does not name it. "Reached since `start()`" is true but does not say this.
- Fix: record from the first frame in the example, and one line under "What it does not say" for `state=`.
  Core built again: no.

### 5. NIT, guide 12w: the exit code 3 does not come out of the pipeline shown
- `git diff --name-only | xargs ... --files` ends with xargs's own exit code: 1 on this Mac (measured) where the tool gave 3. A script
  that tests for 3 takes the empty list for an answer. Say "any exit but 0 means run all" for the piped form.

### 6. NIT, guide: old version text
- USING.md 2659 (`LAZ_ANY_CORE`) still says our cores go to `lazpy.8` and that this release's is `lazpy.8`; the host accepts lazpy.9.
  "The core of 1.10.0 is lazpy.8" (2791) has no line for this release. Nothing is said about states between lazpy.8 and lazpy.9; see
  "States" below for a sentence that is true. If the release step rewrites these, nothing to do.

### 7. NIT, Python: `same_file` can take another file of the same ending
- `_cover.py` `same_file`: asked `a/util.c`, which no test reached, with `/repo/lib/a/util.c` in the list: it answers with the tests of
  the second file instead of "run all". Little harm, as no test reached the asked file. By reading only.

### 8. Known limit, stated in the guide, worth knowing
- A .c file that holds functions and a constant table: a change in the table names only the tests that ran a function of that file, not
  those that only read the table. "A change in data ... is not seen" covers it; the exit code is still 0.

## The nine points
1. Code watch memory (0043, controls.c): no fault found. The bits are static host memory of the exact size of the largest range, the
   core checks alignment and wrap, a watch is refused inside a frame, marks are made on the emulation thread. Reset and state load
   keep and reapply it, close forgets it. By reading.
2. 0045: every path sets the clock: boot header (core.cpp:483), a title start (ns.cpp:57), the PTM call, ApplySettings, state load (after
   the kernel is read, since new timers start at 1.0). Option off: ApplySpeedup returns at once and the PTM entry is not registered.
   Finding 1 is the only fault.
3. 0046: CreateThread refuses before the thread is reserved. LoadExec refuses before the code set and process are made; System::Load
   shuts down and returns ErrorN3DSApplication, and a title started by another gets a null process, which its caller handles
   as for any failed load. The header field is 2 bits, so 0 to 3. By reading; still without a test.
4. 0047: banks 12 x 0x80000 = the 6 MB of video memory; the picture copy ends at 0x5E7000 of 0x600000; the save areas do not overlap
   its end. No VRAM use of plain `GetPointer` is left in gsp or the applet manager. By reading; the applet half has no test.
5. 0048: the cause is right. Surfaces have null slots 0 and 1, samplers only slot 0, and both ids are the same type, so the compiler
   cannot see a mix-up. The 2D case passes `NULL_SURFACE_ID` for the sampler, which is also 0: right value, wrong name. No other
   sibling: the rest of Vulkan uses NULL_SAMPLER_ID or a real config, OpenGL asks for no null sampler.
6. States: lazpy.8 to lazpy.9 and lazpy.9 to lazpy.8 both load, and the pictures 30 and 60 frames later are equal between the two
   cores (`st.py`, `st2.py`; test app, New 3DS, one state each way). No patch changes what is written.
7. Host refusal of the other console: before the drain and the SD change in restore_core, before the drain in the raw load. Every
   option goes through azh_set_option, so the console is known. A state that does not say goes to the core. No good state refused, by
   reading.
8. `reached --files`: findings 2, 3, 4, 7, 8.
9. Guide: nothing claimed about a real console. Findings 3 to 6.

## Not checked
Windows and Linux; the LoadExec and applet halves live; busy ticks of cores 1 to 3; gates already green in the lane reports.
Scripts kept here: live.py, st.py, st2.py, files.py, late.py, go.sh; logs go.log, go2.log. Work folders deleted, Mac lock released.
