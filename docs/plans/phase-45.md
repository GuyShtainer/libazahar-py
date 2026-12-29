# Phase 45: which code ran, and which tests a change needs (for 1.15.0, core lazpy.9)

Rev 1, 2026-12-29, opus planner, after one opus review (`docs/reviews/p41-47-review.md`). Nothing was run. [C] checked, [A] assumed. `py/` = `python/libazahar/`; `dyn/` = the core's `externals/dynarmic/src/dynarmic/`.

## 1. What and why
Two questions: which of the app's functions did this test reach, and which tests reach this function? The second lets a change run only its own tests.

## 2. Can the present core do it? Partly
- **Now:** breakpoints. At most 64 at once, and each change of the list clears the translated code of every core (`core/patches/0020`, `docs/USING.md` 12d [C]). "Does this test reach
  these up to 64 functions?" is answerable today with one-shot breakpoints. All functions of an app with 5,000 would take 79 runs of each test.
- **With a small core change:** all of them in one run. The emulator translates code when it is first reached, block by block (`dyn/backend/arm64/address_space.cpp:63`, called from
  `a32_address_space.cpp:327`; x64 `a32_interface.cpp:196` [C]), and our patch already has a hook that sees each instruction at that moment (`PreCodeReadHook`, `arm_dynarmic.cpp:54` [C]).
  Marking a bit when a block *starts* costs nothing while the code runs; only translating gets one store. Only the block's start: later instructions of a conditional block may not have run.

## 3. First measurement (half a day of machine time at most [A], no product code)
Patch 0043 on the kept development tree `runs/p30/devcore-mac` (bring its patches to lazpy.8 first, it is at 7 [C]; a full build is about 27 minutes [C, `docs/map/runners.md`]).
- **G3a, right:** watching starts **before the first frame of a fresh boot** of testapp-probe, 600 frames. For 128 functions picked from its `.elf` (every n-th of 344, plus known ones), the bit of the function's **entry address**
  equals a one-shot breakpoint there (2 runs of 64). 0 differences, and the 128 must hold **at least 20 reached and 20 not reached**, else pick again: two empty sets would agree.
- **G3b, off costs nothing:** host time of 3,600 frames of the 3D scene of testapp (`draw=3d cube=1 view=1`) and of a first app's saved state, hook in but not switched on: within the spread of 5 runs of the old core.
  `tools/speed_table.py` takes no saved state [C], so a small script beside the trial does it.
- **G3c, on:** same scenes: at most 5 % slower; pictures and `cycles` after 3,600 frames equal those with it off (it must not change what the app does).
- **Fallback when a or c fails:** no core change. `reached` ships with breakpoints: give up to 64 names or a source file, get yes or no per test. The table of 4.4 is the same, filled
  only for the asked functions. When only the 5 % fails, it ships as is with the cost in the guide.

## 4. Design
1. **Patch 0043** (`lazpy_cover_watch(void *bits, u32 start, u32 bytes)`, NULL = off). One bit per 4 bytes of code, memory given by the host, as the call log does; 4 MB of code = 128 KB.
   Switching on and "start again" clear the translated code (`ClearInstructionCache`, `arm_dynarmic.cpp:463` [C]); loading a state does so already (`OnReload`, `citra_libretro.cpp:570` [C]). The hook sees the emitter only as a named type, so the patch adds
   **a small helper inside the dynarmic target that returns the block's start**, as patch 0020 did for the same reason [C]; the hook marks when `pc` equals it.
2. **`emu.cover`**: `start()`, `functions()` (names from `elf.symbols`, `py/elf.py:136` [C]; reached = a marked block starts inside the function; the guide says one that was already running at `start()` counts too),
   `save(FILE, name)`. Needs `elf=`. In a Pool each emulator has its own bits. Not in a wireless group at first: `StateError`, as other controls [A].
3. **For test suites**: `with emu.cover.record("tests.json", "test name"):`. **Each entry keeps the sum of the app it was recorded with**, the functions reached and their source files. A function's files are **all files in the debug
   lines over its whole address range** (`py/_lines.py` [C exists]), so code inlined from another file counts. `cover.full_run("tests.json")` marks a full run on purpose: it stores the list of tests and of source files.
   A small pytest fixture is shown in the guide, not shipped as a plugin.
4. **Command** `python -m libazahar reached`:
   `reached tests.json --test NAME` lists functions; `--function NAME` lists tests; `--files a.c b.c` lists the tests that reach any function of those files (`git diff --name-only` feeds it);
   `--never app.elf` lists functions no test reached. Exit 0, or 3 when the answer is "run all".
5. **It errs to the safe side, but a rebuild is no reason.** `--files` picks from each test's **newest** entry, whatever app it was recorded with. "Run all", with the reason, only when: a test of the marked full run has no entry; a changed
   file is not in the marked run's list; or the file is a header, assembly or data.

## 5. Limits, written in the guide
"Reached" since the start or state load, not how often. Code modules loaded at run time are not in the `.elf`: listed as "outside". Data, timing and memory layout changes are not seen: the full suite
still runs before a release, and marks the table again. Needs the fast CPU mode, our core lazpy.9, and an app built with symbols.

## 6. Steps
| Step | What | Who |
|---|---|---|
| A | patch 0043 in the development tree, G3 | opus writes the patch, sonnet runs |
| B | with patch 0044: one core build per system, host 14. Places: `core/PIN*` (`LAZPY_REV`), patch 0005 (the version text), the Windows export list (patch 0026), `core/EXPORTS`, `host/pins.h:13-14` (the core names the host accepts end at lazpy.8 [C]), `host/controls.c:55` ff | main loop |
| C | `py/_cover.py`, `reached`, guide. Release text: every library state becomes "the core changed" **once** | one sonnet lane |
| D | one as-built review of 45, 46 part 2 (and 47 if it is not out yet) | opus |
| E | hand run: our own live tests recorded once; pick one source file of testapp and compare the picked tests with what a full run shows red after a planted fault there | main loop |

## 7. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| R1 | the table: tests by function, by file, never reached; **a rebuilt app, entries of two sums**: still an exact list; a function with lines of two files; each "run all" reason once; names from bits, first and last block of a function | a small made-up table, symbol and line list | fast pytest | right lists; exit 3 with the reason | entries of an older app dropped; only the file of a function's first line kept |
| R2 | reached, not reached, start again, after a state load, thumb and arm code | testapp with `bp=` (its `bp_thumb` functions, `testapp/source/hooks.c:59` ff [C]; testapp-probe has no thumb code); one state before the frame that calls them | one live test, 1 boot, 4 checks | in the list only after that frame; empty after `start()` until called again | the code is not cleared at `start()` |
G3a stays as a check in the core's own gate: 64 functions, 1 run, once per new core and system. Its planted fault: every instruction marked, not only block starts.

**Size.** Too narrow? x64 has another back end, so R2 also runs once on the Windows PC with G3a; that is a different path, not a repeat. Overkill? No speed test in the suite: G3b and c are measured once per core.

## 8. Risks
| Risk | Answer |
|---|---|
| A block is translated before it is reached (look-ahead) | read as "only when reached" in both back ends [C]; G3a would show extra functions |
| Clearing the translated code causes a stutter | only at `start()`, some milliseconds [A]; guest time is not touched, G3c checks |
| An old entry misses a path that newer code opened | the newest entry of each test is used, and a full run marks the table again before each release; said in the guide |
| People trust it too much and skip a needed test | exit 3 "run all", limits in the guide, full suite before release |
