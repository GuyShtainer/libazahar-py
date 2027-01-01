# Phase 63: variables by name, waiting for a condition, and pytest (laz-6300)
Plan by the planner (opus), 2027-01-01, revised the same night after `review-63.md` (section 10). Library only: no new core, no host change, no new file on the release page
for the test app. `P/` = `python/libazahar/`, `T/` = `tests/python/`. Marks: [M] measured or counted, [C] read in code, [I] inferred. Code places are of branch `61-w2` (live
protocol 19) at `an earlier commit`; lanes V and PX start from `54-int`.
## 1. What a user gets
```python
emu.vars["g_ctl.rooms"]                     # 3: a number, by its C name and field
emu.vars["g_heap_record->frame"]            # through a pointer
emu.vars["g_room"] = 2                      # written with the variable's own size
emu.wait_until(lambda e: e.vars["g_room"] == 2, 600)            # at most 600 frames
emu.wait_until(ScreenIs("menu.png", box=(0, 0, 200, 40)), 600)  # the screen looks like a stored picture
@pytest.mark.laz(state="menu")              # pytest: the emulator is ready and stands in the menu
def test_second_room(emu, screen_is):
    emu.do("press A 6")
    assert emu.wait_until(lambda e: e.vars["g_room"] == 2, 60)
    screen_is("second room")
```
And in a live session: `live var NAME g_ctl.rooms`, `live wait-until NAME 600 --var "g_room==2"`.
## 2. Why
- Our guide counts bytes by hand: `emu.memory.u32("g_uds+36")` (`docs/USING.md:1922`, `:1943`) [C]. When a field is added in front, such a script reads something else and says
  nothing.
- Waiting for a condition needs a function of one's own with `emu.on_frame(fn)` and `emu.stop_run()` (`docs/USING.md:2031`); ready-made there is only a text in an SD file
  (`P/emulator.py:1801`). A live session has only the text [C].
- pytest users copy a fixture out of the guide (`docs/USING.md:2799`) [C]. New: types and the pytest part (no hit for `DW_TAG`, `pytest` in `P/` [M]); for waiting the short
  form, a first look, pictures, live.
## 3. Decisions
1. **Off for who does not use it.** The debug information is read at the first use of `emu.vars`, never at boot.
2. **The pytest part loads only when asked:** `pytest_plugins = ["libazahar.pytest_plugin"]` in the top `conftest.py`, or `-p libazahar.pytest_plugin`. **No entry point** in
   `pyproject.toml`: an entry point would load it into every pytest run of everybody who has the library installed. So `pyproject.toml` does not change and pytest is no
   dependency.
3. **`emu.memory` and `NAME+OFFSET` stay as they are.** `vars` is beside them, not in their place.
4. **A wrong value is worse than no value.** Anything the reader does not know (an unknown form, a variable with no fixed address, a bit field on write) is an `ArgumentError`
   that says what and why. It never guesses.
5. **A wait is one run**, ended by the splitter that `on_frame` uses (`P/_split.py`), not many short runs. So it is one entry in a recipe, and the options of `run` work as
   they are. It adds nothing to the host.
6. **Pictures are exact by default.** A tolerance is the test's own choice, as in `images.compare` (`P/images.py:192`) [C].
7. Live protocol **20**. An older session refuses with the usual restart message (`P/_live_proto.py:96`).
## 4. The parts
### 4.1 Types from the ELF: `P/_dwarf.py` (new)
- Input: a `Code` (`P/_code.py:36`); `section(name)` gives `.debug_info`, `.debug_abbrev`, `.debug_str`, `.debug_line_str` and unpacks compressed ones (`:93-102`) [C]. The
  bounded reader `_Reader` of `P/_lines.py` is imported, not copied.
- What a real app holds [M, the released 1.20.0's source app]: 89 units, all DWARF 5, 0.44 MB of `.debug_info`, 344 bit fields, 15 forms. Variables with an address: **263
  outside functions, 3 of them at address 0, so 260 usable**; 61 inside functions; 40 whose expression goes on after the address (`DW_OP_addr X; DW_OP_stack_value`: X is the
  value, no place).
- **A place counts only if the whole expression is exactly one `DW_OP_addr`, and the address lies in a loaded section** (the headers, `.bss` included; `P/elf.py:115
  _sections`). Address 0 or outside: "the linker removed it".
- **First pass:** the outermost entries of every unit (namespaces opened, functions skipped): name, source file, address. **Types are read only when a path asks for them.** A
  static inside a function is not offered; the error says so.
- Versions 4 and 5. A unit of another version or a damaged one is left out and named in the error for a name that is not found; the others stay. Refused by name: type units,
  split debug files (`-gsplit-dwarf`), sections packed with zstd, thread-locals, a variable that is only a constant (`DW_AT_const_value`).
- References to a declaration (`DW_AT_specification`, `DW_AT_abstract_origin`) are followed, also into another unit. Every chain has a length limit, so a damaged file cannot
  loop.
- Types: numbers, `bool`, `char`, `float`, `double`, enum, pointer, array (several dimensions), struct, class, union, a base class, members of a nameless struct or union,
  `typedef`, `const`, `volatile`, bit fields. A struct that a unit only declares (13 in our app) is looked up by name in the other units, else refused, never size 0. An array
  with no length (`x[]`, 14 in our app) can be indexed; reading it whole or asking its size is refused with its own text.
### 4.2 `emu.vars`: `P/_vars.py` (new)
- **Path:** `NAME`, then any of `.field`, `->field`, `[N]`; a leading `*` follows a pointer. `ns::NAME` for C++.
- **Two files with the same static name** (our app has `g_c3d_up` twice and `g_program` five times [M]): a bare name is refused and the error lists the choices
  `scene3d.c:g_c3d_up`, `stencil.c:g_c3d_up`. That form works as a path. Where the file names are equal too (`base.c` in two libraries), a longer end of the path is listed and
  taken: `citro2d/source/base.c:`.
- **Values:** `int`, `float`, `bool`; an enum is an `int` whose text is its name; a pointer is an `int`; a `char` array is `bytes` up to the first zero; another array a list,
  a struct a dict, both at most 64 KB.
- `vars[PATH] = value` writes **one** number, `bool`, `float`, enum (number or name) or pointer. Out of range, a struct, an array or a bit field: `ArgumentError`, nothing
  written.
- `vars.at(PATH)` gives `VarPlace(addr, size, type)` (`Place` is taken, `P/results.py:113`), for `watch=`, `freeze`, `watchpoints`. `vars.names("g_*")` lists.
- It reads through `emu.memory.read` (`P/memory.py:238`), so unmapped memory is the usual `GuestMemoryError`. No ELF, a stripped ELF (`NoSymbolTable` comes first there,
  caught) or one without `-g`: `ArgumentError` with the cure. An ELF that changed since the boot is refused as today (`P/emulator.py:886-889`) [C].
- **Said in the guide:** values are those between two frames; an app that is in the middle of a change shows half of it. A variable the compiler removed has no address.
  Modules loaded at run time are not in the ELF.
### 4.3 Waiting: `P/_wait.py` (new)
- `emu.wait_until(check, frames, *, every=1, **run_options) -> Waited(met, frames, result, last)`; true when `met`. `check` is a function that gets the emulator, or a
  `ScreenIs`. `run_options` are those of `run`; `result` is its `RunResult`, None when no frame ran.
- It looks once **before** the first frame. Then it is one `run(frames)` with a cutter of its own (as `FrameHook`, `P/_hooks.py`), due every `every` frames **counted from the
  wait's start** and at the last frame; a look that is met calls `_split.request_stop`. Never met is not an error: `last` holds the last comparison or reason, for the assert's
  message.
- **No picture yet** (after a boot, a reset, a load: the host has none until a frame ran): `ScreenIs` is "not met", `last` None, and the next look comes one frame later.
- **`GuestMemoryError` in a check means "not yet"** (a pointer not set up so far); its text is in `last`. Any other exception leaves `wait_until`, as from a callback. After
  the program's end the splitter calls no check.
- A run that ends for another reason ends the wait, with its own `stopped_by`. Refused, as every hook is: inside a callback and in a `Wireless` link.
- In the guide: `on_frame` with `stop_run` stays the way for more than a condition; with `every` above 1 a value that is true only between two looks is missed; a look at a
  picture copies both screens (W measures the cost once, the guide gives it).
### 4.4 Stored pictures: `P/_pictures.py` (new)
- `ScreenIs(path, *, screen="top", box=None, max_delta=0, max_pixels=0)`; `box` is (x, y, width, height) as in `smooth`. The stored file is a cut of that size or a whole
  screen that is cut the same way; another size is an `ArgumentError`.
- `look(emu) -> (met, last)`; `last` is None when the host has no picture yet.
- Exact limits need no numpy: bytes are compared; `last` is a `CompareResult` where numpy is there, else one line of text. A tolerance goes through `images.compare`, which
  asks for the `numpy` extra by name. Only PNGs in the host's own layout are read, as today: from `shot`, `live shot` and the pytest part.
### 4.5 pytest: `P/pytest_plugin.py` (new)
- **Settings** in the user's ini file, relative to it: `laz_app`, `laz_elf`, `laz_states` (a state library file), `laz_pictures` (default `pictures`), `laz_failures` (default
  `laz-failures`).
- **Fixture `emu`:** one emulator for each test, work folder in `tmp_path`, `log_runs=False` (else a wait fills the kept log with `batch frames=` lines), closed at the end.
  The mark `laz(state=..., app=..., elf=..., **options)` passes options on to `Emulator`; `state` is a file or a name in the library (`StateLibrary.path(name, make=True)`,
  `P/library.py:741`).
- With a library, `app`, `model`, `speedup`, `strict` and `times` come from it (`P/library.py:622-645`); a `laz_app` or a mark that says otherwise is refused. Fixture
  `laz_emulator` makes more than one; `laz_open` is the class they open. A user's own `emu` wins over ours (pytest's rule [I], T3 proves it).
- **Fixture `screen_is(name, **as ScreenIs)`:** compares with `pictures/NAME.png`. `NAME.darwin.png`, `.win32.png` or `.linux.png` wins on that system. A missing picture
  **fails** and says how to make it.
- **`--laz-update=missing`** writes missing pictures, **`failing`** the differing ones too. Each is listed at the end of the run. Without the switch nothing is ever written
  there.
- **When a test fails**, before the emulator closes: both screens, the last 200 lines of `host.log`, and for a picture the wanted, the found and the marked difference go to
  `laz-failures/<test>/`; the report names the folder. `<test>` is made safe for Windows and short, with eight characters of the test id's sha256, so that two never share one.
  If keeping fails, one line says so; the test's own error stays first.
### 4.6 The live session
- `live var NAME PATH [--set VALUE]`: value, `type`, `addr_hex`, `size`. `live var NAME --names "g_*"`: at most 50.
- `live wait-until NAME FRAMES (--var "PATH OP VALUE" | --picture FILE [--screen S] [--box X,Y,W,H] [--max-delta D] [--max-pixels P]) [--every N]`, OP one of `== != < <= >
  >=`. Not met: `ok` false, exit 1, as a failed `smooth --limit` (`P/_live_holder.py:1585`) [C].
- **One `do`:** `_run_steps("wait FRAMES")` with the wait's cutter on, so the recipe gets one entry with the frames that ran, written once, and the reply has the whole log. It
  replays with neither the picture nor the ELF. FRAMES has `do`'s limit (36,000); refused while the guest is stopped.
- `--set` is a write like `poke`, so the recipe notes it as not replayed (`P/_live_holder.py:1999`) [C].
## 5. The riskiest bet, and the first step
**Bet:** a type reader in plain Python gets every address and size right on the ELFs people really build, fast enough. **Step 0 (lane V, before `_vars.py`; no emulator).**
`_dwarf.py`, and `T/gdbtypes.py`, which asks devkitARM's GDB the same questions in one batch; its output goes to `runs/p63/s0/` (`print &PATH`, `print sizeof(PATH)`, `ptype
/o`). GDB answers them from our ELF without a running program [M: `g_record` has 32 bytes with `tick` at 24, `g_ctl` has 280 bytes].
- **How to ask:** always `'file.c'::NAME` (a bare static picks one silently), one `-ex` for each question (with `-x FILE` the first "No symbol" ends the batch), many `-ex` in
  one GDB start.
- **Inputs:** every variable outside functions, all fields three levels deep and the first and last element of arrays, in `testapp.elf`; and a C++ sample made in the test
  (namespaces, a base class, a template, a nameless union, bit fields, a static, `std::string`, `std::map`), as DWARF 4, as 5, and with `-flto` (there a static's file is that
  of the unit it was written in, not `<artificial>`).
- **Result: three counts:** equal, different, GDB has no answer. Each of the third is listed by name and explained.
- **Must hold:** different = 0, and at least 250 variables of `testapp.elf` compared. The first pass takes at most 2 s on `testapp.elf` on the Mac and at most 150 MB; one path
  after it at most 50 ms.
- **Stop rule.** One round of repair. Then, if anything in C units still differs: **A is dropped**, and the phase ships waiting and pytest, which do not need it. If only C++
  or `-flto` differs: those units are refused by name and the guide says so. If it is right but slower than the limit: one round on speed; over 10 s on `testapp.elf` it is
  dropped too.
## 6. Lanes (sonnet; no file in two lanes)
| Lane | Files | When |
|---|---|---|
| **V** | new `P/_dwarf.py`, `P/_vars.py`, `T/test_p63_vars.py`, `T/gdbtypes.py` (asks GDB, for step 0 and T2); `tests/data/allowed-skips/fast.txt`, `linux.txt`, `w7.txt` (T2's rows) | now |
| **PX** | new `P/_pictures.py`, `P/pytest_plugin.py`, `T/test_p63_pytest.py`, `T/test_p63_pytest_live.py` | now, beside V |
| **W**, wiring | new `P/_wait.py`, `T/test_p63_wait.py`, `T/test_p63_live.py`; `P/emulator.py` (`vars`, `wait_until`), `P/live.py`, `P/_live_holder.py`, `P/_live_proto.py` (20), `P/__init__.py` (`ScreenIs`, `VarPlace`, `Waited`); `T/fakeemu.py`, `T/test_api.py`, `T/test_p16_live.py`, `T/test_p54_lib.py` (names and the protocol number); `docs/USING.md`, `docs/AGENTS.md` | after V and PX are joined **and** the pad release is out |
- **V and PX start from `54-int`** (branches `63-v`, `63-p`), **W from the joined tree with the pad release in it.** Files the pad work changed as well, by `git diff --stat
  54-int...61-w2` [M]: `emulator.py`, `live.py`, `_live_holder.py`, `_live_proto.py`, `__init__.py`, `docs/USING.md`, `test_api.py`, `test_p16_live.py`, `test_p54_lib.py`.
  **All of them are in W only.** It changes `winlive.txt` too; V's three lists are others.
- V hands W `Vars(emu)` and `VarPlace`; PX hands W `ScreenIs.look(emu)`. W changes nothing in their files except a fault its own tests show. V and PX each write their part of
  the guide as text in their report; W puts it in.
- If step 0 drops A, W leaves out `vars`, `live var` and `--var`; the rest of this plan stands.
- No lane builds a core or takes the PC. V uses no emulator; PX starts one for T7 only, W for T5 and T6, under the Mac lock.
## 7. Tests
All run on Python 3.10. None uses the core's debugger. **None measures real time**, so none goes on the runs-alone list (step 0's times are a script, not a test).

| | Behaviour only this test proves | Input | Pass | Must turn red when | Needs |
|---|---|---|---|---|---|
| T1 | a path finds its place and its value: field, pointer, array, enum, signed number, bit field, two statics of one name; refused: writing a struct, **an expression that goes on after the address**, **address 0**, a static of a function, an array with no length; a damaged unit loses only itself | a small DWARF 5 unit built byte by byte in the test, memory as a dict | exact values, addresses, error texts | only the first operation of a place is looked at; an array's element size is taken as 4 | nothing |
| T2 | **addresses and sizes are GDB's, on a real ELF** | step 0's comparison as a test: `build/testapp.elf`, and the C++ sample as version 4 and 5 | different = 0; at least 250 variables of the app compared | the offset of a nameless struct is left out | devkitARM's GDB and compiler, `testapp.elf` |
| T3 | the pytest part: pass, picture differs, picture missing, a failed assert keeps its pictures, two tests whose names differ only in `/` and `:` keep two folders, an own `emu` wins, `--laz-update=missing`, a mark against the library is refused; **without the switch-on nothing of it is there** | one small test file run by a pytest of its own, with a stand-in for `laz_open`; a second run with the update switch | the outcomes, the files in `laz-failures/`, `--fixtures` without our names | the pictures are kept after the emulator closed | nothing (numpy for the marked difference) |
| T4 | `wait_until`: true at once (0 frames), true at frame 7 with `every=3` counted from the start, never (the last frame is looked at), **no picture before the first frame**, **`GuestMemoryError` is "not yet"**, another exception goes through | the real `Emulator` on the stand-in client (as `T/test_p61_emulator_thumb.py`), which refuses a picture before a frame as the host does | exact frame counts, `last` | the first look is left out; `GuestMemoryError` goes through | nothing |
| T5 | on the real core: values are the app's own; a write arrives; live the same, **a wait is one line of the recipe** and it replays; a live wait for a picture | source app, `rooms=3`, `draw=2d`; **one saved state shortly before frame 401, where A may open room 2** (`testapp/source/main.c:291`). From it: `g_record.frame` and `g_heap_record->frame` against the log's `f=`; A, then wait for `g_room==2` against the log's `room` line; again with `g_ctl.rooms` written to 1: no `room` line. Live: `--var "g_room==2"`; a shot 20 frames on, load again, `--picture` that shot | equal numbers; 20 frames; the replay's log is the session's (that session writes nothing) | the write goes to the next field; the recipe is written at each look | core, source app |
| T6 | a picture wait right after a load ends **exactly** on the frame of the picture | the **released** app, which shows a frame counter: save a state, run 40, keep the picture of the counter; load, `wait_until(ScreenIs(...), 60)` | no error at the first look; 40 frames | "no picture" is an error | core, released app |
| T7 | the real fixture: state by name from a library, `screen_is`, kept pictures | released app, a library with one state; an inner pytest with `--laz-update=missing` stores the counter after 40 frames; a second one: 40 frames passes, 41 fails | outcomes, and the three pictures with the log in `laz-failures/` | the fixture opens without the state | core, released app |
- Also, in T4's file: a protocol 19 stand-in refuses `var` and `wait-until` with the restart message.
- **What shares a boot.** T5: one emulator makes the state and loads it again for each part; one live session starts from the same state. T6: one boot. T7: the library's own,
  then one for each of the three inner tests. T1 to T4 need none and run side by side.
- **On a fresh install, and the skip lists** (`tests/data/allowed-skips/`): T1, T3, T4, T6, T7 skip nowhere, GitHub included; T3's "differs" part needs numpy, which is there
  wherever the image tests run.
- T2 skips on every GitHub machine and on a PC clone without devkitARM: a row `test_p63_vars.py::<T2's name>` in `fast.txt`, `linux.txt` and `w7.txt` with both texts `no
  arm-none-eabi-...` and `build/testapp.elf missing`, as `test_p22_lines.py` has in `fast.txt:68`.
- T5 skips on GitHub's Windows and macOS live runs (the released app has no ELF and no `rooms=`) and **must run** on GitHub's Linux live run, our Mac and our PC. No new row:
  it calls `need_source_app()` first (`rooms` is a key, not one of the hooks), and the general row in `winlive.txt` covers it.
- T6 and T7 compare pictures made in the same run on the same machine, so another graphics card does not matter. **Dry run before the version commit**, as `runs/p61/sim.sh`: a
  clone with only the fetched core and the released app, the slow `test_p63_*` tests, then `tools/skips_check.py sim.xml --list winlive`.
- **By the tree,** a changed `_live_holder.py` and `emulator.py` call for the live, step and API tests once, on the joined tree. `test_p22_*` runs again only if `_code.py` or
  `_lines.py` changes; the plan changes neither.
- **Size.** Seven tests, four without an emulator. Too narrow? C++ is judged by T2 only and never on a running app: reading memory is the same path, so a second app would
  prove nothing new. Overkill? T1 and T2 both read types: T1 runs everywhere and holds the refusals, T2 is the only one that can find a wrong idea of the format. Too
  edge-heavy? The odd cases sit in T1 and T3 as rows of one test each; T5 to T7 are the plain use, each of another part.
## 8. Order
1. V's step 0 and PX side by side (step 0's figures go into V's report first, then here); V's `_vars.py`; join V and PX: T1, T2, T3, T7.
2. After the pad release: W. T4, T5, T6, the tests by the tree.
3. One as-built review (opus), the dry run, the release: all additions, so the next 1.x number.
## 9. Left out on purpose, and decided
- Left out: locals of a stopped function (GDB does it over `emu.gdb_server`) and statics inside functions; writing structs and arrays and changing bit fields
  (`emu.memory.write` at `vars.at(PATH).addr` does it); `var` and `wait-until` for the one-shot `run` command, and a picture in the step language (first see if anyone asks); a
  "looks roughly like" score; an HTML report (pytest has its own).
- Decided: no entry point for pytest; a missing picture is a failure; `NAME+OFFSET` does not learn paths.
## 10. Review answers (`review-63.md`): nothing is refused
- **M1** taken: figures corrected, exactly one `DW_OP_addr`, T2 at 250 or more, a row in T1.
- **M2** taken: loaded sections only, a row in T1.
- **M3** taken: `'file.c'::NAME`, one `-ex` for each question, three counts.
- **M4** taken, further than asked: no reason held for pieces, so a wait is now one run on the same splitter as `on_frame`.
- **M5** taken: no picture is "not met"; rows in T4 and T6.
- **M6** taken as proposed; a row in T4.
- **M7** taken by M4's change: one `do`, one recipe entry, one log; T5 checks it.
- **M8** taken: `log_runs=False`.
- **1** taken: a static inside a function is refused by its own text, and the guide says so.
- **2** taken: a longer end of the path; the error lists it.
- **3** taken: a declared struct is looked up by name, never size 0.
- **4** taken: own text for an array with no length.
- **5** taken: the five kinds refused by name (4.1).
- **6** taken: `NoSymbolTable` is caught, the `-g` text given.
- **7** taken: `-flto` is in step 0's sample, with the file of the unit it was written in.
- **8** taken: a line for the guide (4.3).
- **9** taken: W measures a look once, the guide gives it.
- **10** taken: the library's options are passed on, a contradiction refused (4.5, T3).
- **11** taken: safe, short, distinct folder names (4.5, T3).
- **12** taken: a picture wait in T5's live session.
- **13** taken: `roadmap-7.md`, order table.
- **14** taken; the item file is the main loop's: `hours: phase-64` and "phase 64" in `6200-aligned-atomics.md`.
- **Found while revising:** `Place` is a public name already (now `VarPlace`); T6 needed W's `wait_until` inside lane P (now T6 in W and T7 in PX); `rooms` is not a hook name;
  the example file is dropped, as `examples/README.md` wants scripts that print `ok`; an exact `ScreenIs` no longer needs numpy when the pictures differ.
