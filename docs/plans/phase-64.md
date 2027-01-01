# Phase 64: the next core (lazpy.16): badly aligned 64-bit atomics, a stop at a chosen call, which lines ran

Written 2027-01-01 by the planner (opus), revised the same day after one review (`review-64.md`; table in section 11). Item laz-6200, second entry of `roadmap-7.md`.
Marks: **[M]** measured, **[C]** read in code, **[I]** inferred, **[mem]** from memory, not checked. `S/` = `src/` and `D/` = `externals/dynarmic/src/dynarmic/` of the patched Azahar source
(core lazpy.15); `P/` = `python/libazahar/`; `T/` = `tests/python/`.

## 1. What you can do with it
| | New | Today |
|---|---|---|
| **D** | An app that runs `ldrexd` or `strexd` on an address that does not divide by 8 is **counted**, with the first address. With `Emulator(align_stop=True)` it **ends as a data abort** at that instruction | it runs on here; one Old 3DS was reported to stop |
| **E** | The guest stops **before** a chosen system call or service request, with registers and call stack, and can go on | the call log shows a call after it was made; USING 12u: "Not there: a stop at a chosen call" |
| **F** | `emu.cover` can write an **lcov file**: which source lines ran | functions only |

What is known about D: one data abort on a real Old 3DS, fault status 1 (alignment), pc on an `ldrexd` whose address ended in 4, as reported; the same build ran here on both models. **We have not measured it on a console ourselves**, and the guide says so.

## 2. Decisions
1. **The count is always on** if step 0 shows no cost; **the stop is off by default.**
2. **The stop is a boot option** (`citra_lazpy_align_stop`, as `citra_lazpy_strict` is: `S/citra_libretro/core_settings.cpp:893`, `:1444`), not a switch during the run. So it is not
   in the lists of controls that a load, a rewind or a replay must send again, and no translated code has to be dropped.
3. **`strict=True` does not turn it on yet.** Strict means "what a console refuses"; for this we have one report. After a console try of our own it is one line.
4. **Only the 8-byte forms.** `ldrex`/`strex` (4) and `ldrexh`/`strexh` (2) are neither counted nor stopped. The guide says: the processor's manual asks for alignment there too
   [mem], nobody has shown us a console that stops, and we do not check it. The test app gets these cases so that a console sitting can try them (section 8).
5. **Plain `ldrd`/`strd` never count**: they are other instructions with their own code (`D/frontend/A32/translate/impl/load_store.cpp:251`, `:297`, `:337`) [C].
6. **F stays, small** (4.3), and is the first to go: a stop rule says when.
7. Numbers: core **lazpy.16**, patches **0081 to 0083**, host ABI **19** (now 18, `P/_abi.py:82`), stop reason **14**, live protocol **21** (the pad release has 19, phase 63 has 20).

## 3. Where the instructions pass
| | Mac (arm64) | PC and Linux (x64) |
|---|---|---|
| Translation, both | `arm_LDREXD` `D/frontend/A32/translate/impl/synchronization.cpp:321`, `arm_STREXD` `:396` | the same |
| Code for `ldrexd` | `D/backend/arm64/emit_arm64_memory.cpp:151`, always a call; it lands in `a32_address_space.cpp:83-87` | `D/backend/x64/a32_emit_x64_memory.cpp:198`, then `emit_x64_memory.cpp.inc:223-243` |
| Code for `strexd` | the call lands in `a32_address_space.cpp:138-145` | `a32_emit_x64_memory.cpp:230`, then `emit_x64_memory.cpp.inc:274-306` |
| Inline path? | none for these | **there is one** (`.inc:334`, `:411`), taken only with `fastmem_exclusive_access`: false by default (`D/interface/A32/config.h:216`), and we never set it (`S/core/arm/dynarmic/arm_dynarmic.cpp:574-595`) |

- **All four meet in one place:** `ExclusiveMonitor::ReadAndMark<T>` and `DoExclusiveOperation<T>` (`D/interface/exclusive_monitor.h:34`, `:51`), plain C++ that is called anyway, with the
  address and the size in `T` [C]. The memory callback behind it is no place to count: `MemoryRead64` also serves `ldrd` (`arm_dynarmic.cpp:128`).
- A `strexd` with no reservation never gets there (`.inc:291-292`, arm64 `:198`): not counted. With one it does, even for another address, and then fails: the monitor wants exactly the address of the `ldrexd` [C].
- **Interpreter** (only with the JIT switched off): `S/core/arm/dyncom/arm_dyncom_interpreter.cpp:2282` and `:3757` [C].
- **A callback in the middle of a block may see old registers.** The pass that removes register writes does not count such a callback as a reader
  (`D/ir/opt/a32_get_set_elimination_pass.cpp:359-364`, `D/ir/microinstruction.cpp:202-239`) [C]. The exact watch gets away with it because its option switches the pass off
  (`a32_address_space.cpp:172`). Ours must not need that option, which slows every memory access.
- **The write can kill the emulator on a Mac.** A complete atomic at address % 16 = 12 ends in `MemorySystem::WriteExclusive` (`S/core/memory.cpp:877`), a compare-and-swap on the host address [C]. On arm64
  that faults when the bytes cross a 16-byte line (run on an M3: offsets 0, 4, 8 work, 12 ends with SIGBUS [M]; the whole way through the emulator not run [I]).

## 4. Design
### 4.1 D, patch 0081
- **The write first.** In all **four** places where `WriteExclusive` swaps (direct page, `MemoryWatchpoint`, `RasterizerCachedMemory`, `RasterizerCachedMemoryWatchpoint`): when `vaddr % sizeof(T) != 0`, compare and write
  with `memcpy`. That is safe, as all guest cores run in turn on one host thread (`S/core/core.cpp`, RunLoop) [C]. An aligned address keeps today's way.
- **Count.** In `ReadAndMark` and `DoExclusiveOperation`: `if constexpr (sizeof(T) == 8)`, then `if (address & 7)` calls a function pointer that the core sets, before the lock is taken. It counts loads and stores
  apart and keeps the first one's address, kind and thread. **No pc:** linked blocks jump to each other without writing it, so it could name innocent code (`a32_emit_x64.cpp:1209`, `emit_arm64_a32.cpp:66-87`) [C];
  the report says "run again with `align_stop=True` for the place". The interpreter calls the same function, for a `strexd` inside its `if (IsExclusiveMemoryAccess(...))`.
  The count starts at 0 at every boot and counts what ran, replays of a rewind included.
- **Stop.** With the option on, `PreCodeReadHook` (`arm_dynarmic.cpp:67`) sees the instruction word and gives every `ldrexd`/`strexd` **a block of its own**:
  1. not at a block's start: end the block there (`LinkBlockFast`, as `LazpyEmitCount` does, `a32_translate_impl.cpp:189-192`), so all registers are in the state when the next starts;
  2. emit a callback `LazpyAlign` in front of it, also in a single step. **On a conditional instruction only after its condition passed**, by the way the exact watch uses
     (`a32_translate_impl.cpp:134-148`, flushed in `conditional_state.cpp:87-96`), or an instruction that is skipped would end the run. It needs its own field, as both can be on;
  3. at the instruction after it: write the pc, then `CheckHalt{ReturnToDispatch}` as at `:119-128`. **Not** `CheckHalt{LinkBlock}`: that leaves with an old pc.
- **The callback** reads the address register. Good: back at once. Bad: count it, keep all registers and flags with the instruction's pc under **an own pending mark**, then `AppCrashed("data abort: 64-bit atomic load
  at 0x0017A2B4, not divisible by 8 (fault status 1, alignment)")`, `LogException(DataAbort)`, `AfterException`, the way of every other crash (`arm_dynarmic.cpp:300-303`). So `GuestError`, `after_end="stay"`,
  `where` and the live session work as they do now. The type `DataAbort` exists and is unused (`S/core/arm/exception_handler.h:17`).
- **The instruction still runs once before the block ends; then it is undone.** `LazpyAfterRun` (`:353`, called after a run and after a single step) looks at our mark before its own early return, puts registers, flags **and pc**
  back, and clears the reservation (`ClearExclusiveState`; in the callback it would be too early, the `ldrexd` sets it again). A `strexd` writes nothing at all only because the callback clears the reservation **as well**.
- With the option on only the callback counts (the function pointer stays empty), so the abort is counted once. A `strexd` without a reservation is then stopped although the count alone would pass it over; the guide has one line.
- The guest's own exception handler is **not** called; the guide says so. With the interpreter the option is refused, as breakpoints are (-4).
- In Python: `Emulator(align_stop=True)`, `run --align-stop`, `live start --align-stop`; `emu.atomics()` gives `BadAtomics(loads, stores, addr, kind, tid)`; `run` prints one line when it is not zero, `live status` has the
  same. Not there, and said so: `hunt`, the state library, `speed` and the pytest part do not carry the option.

### 4.2 E, patch 0082
- **The stop is in `DynarmicUserCallbacks::CallSVC`** (`arm_dynarmic.cpp:164`), before the kernel sees the call. A call that matches is **not made**: pc goes back to the `svc` (2 bytes in Thumb), a
  stop record is written as for a breakpoint (`:223-237`), and the block's own ending leaves (`a32_exception_generating.cpp:32-36`: the next pc is written first, then `CheckHalt`) [C].
  So there is never a stop *inside* a system call, the risk the roadmap named. The call log sees the call once.
- **Going on is a pass for one call, not a single step.** The resume leaves a mark "this thread may make the call at this pc"; `CallSVC` takes it away when that thread makes any call. The breakpoint's way
  (`S/citra_libretro/lazpy_debug.cpp:497-519`) gives up when another thread was chosen in between, and the same call would stop twice. `lazpy_step` leaves the same mark; its loop must end on `g.stopped`.
- So a breakpoint on the same `svc` stops first, and the single step that leaves it stops again at the call. `resume_from_bp` is not set by a call stop. The mark goes with the list at a load or a reset.
- **Filter**, up to 8: a system call number; a service by name; a name with the first word of the request; or the word alone. The name is the port's, as the log has it (`S/citra_libretro/lazpy/calls.cpp:276-285`); the word is read
  from the thread's command buffer. An open file has no port name: the guide shows the word alone for it. **It matches the calls of every process and thread**, HOME's and a library's own included; the guide says so.
- Stop reason **14** `call`: `addr` = the number, `value` = the request's first word, pc exact. The list is cleared by a load and sent again exactly as breakpoints are.
- In Python: `emu.call_stops.add(0x0A)`, `.add("ptm:u")`, `.add("ptm:u", 0x00070000)`, `.add(word=...)`, `.remove`, `.clear`; then `emu.regs()` and `emu.backtrace()` as today. `live break add --call ...`.
- **Going back.** The core stops also while the debugger counts: an ordinary run with a breakpoint and the rewind on counts too (`P/_past.py:123-128`). A replay has no call list, because loading its point cleared it and
  `Walk.enter` sends only breakpoints and watchpoints (`P/_past.py:219-229`) [C]. A replay could therefore not find a call stop again and would end in `Diverged`, so **a call stop ends the recorded stretch**
  (`_rewinder._break("a call stop")`, as an app's exit does, `:147`): going back over it is refused with that text. One line in the guide. "Back to the last call" is not in this phase.
- Off: one compare per system call.

### 4.3 F, patch 0083
- Today only a block's start is marked, because a later instruction "may be jumped over" (`arm_dynarmic.cpp:71-75`). **What can be skipped is only an instruction with a condition of its own.** When
  the first ones of a block are skipped, the guest goes on at the next one without a condition, which then starts a block and is marked there (`conditional_state.cpp:45-50`, `:78-82`) [C].
- So a **second table** marks every translated **ARM** instruction without a condition, and conditional branches (reached means decided). Other conditional ones stay out. It marks only where the hook goes on (a block cut
  there, or a breakpoint, has not run the instruction), and costs at translation only. The first table and `functions()` stay as they are. Same rules as `lazpy_cover_watch`.
- **Thumb is left out.** One bit stands for 4 bytes (`S/citra_libretro/lazpy/cover.h`, `CoverMark`), Thumb instructions have 2, so a taken branch would mark the one it jumps over.
- `emu.cover.lcov(path)`, for each line of the ELF's line table (`P/_lines.py`), ARM instructions only (`kind_at`, `P/_code.py:74`): one marked: `DA:n,1`. None marked and none conditional: `DA:n,0`. **None marked and at least one
  conditional: no row**, as nobody can say. The call returns how many lines had no row for that reason and how many functions were left out as Thumb. "1" means "ran", not how often; the guide says so.

### 4.4 Save states
Nothing new enters a state: option, counts and lists live beside it, like the debugger's (`S/citra_libretro/lazpy_debug.h:76-100`) [C], and `AZH_STATE_META_ABI` stays 3. So states of 1.19.0 and 1.20.0 (both lazpy.15) should load [I]; C6 proves it. A state made with the stop off loads with it on. The shorter blocks can move the guest's clock by some ticks between the two [I]: compare on with on.

### 4.5 The calls between the parts
| Core export | Host call (ABI 19) | Meaning |
|---|---|---|
| `int lazpy_align(uint32_t out[5])` | `azh_align(azh_align_info *out)` | `loads, stores, addr, kind, tid`; kind 0 none, 1 load, 2 store |
| `int lazpy_break_call(int op, uint32_t kind, uint32_t number, const char *port)` | `azh_break_call`, the same four | op = `AZH_DBG_ADD`, `DEL`, `CLEAR`; kind 1 `number` is the system call, 2 port, 3 port and word, 4 word alone |
| `int lazpy_cover_ran(void *bits, uint32_t start, uint32_t bytes)` | `azh_cover_ran_watch(start, bytes)`, `azh_cover_ran_read(out, cap)` | as `azh_cover_watch`, `azh_cover_read` |

## 5. Step 0, before the rest of lane K
A draft of 0081 and 0082 on K's branch, with the host number, the version and the test app's `align` and `ask` keys; built on the Mac (about 27 min) and on the PC (about 20 min).
| | Question | How | Pass |
|---|---|---|---|
| **V1** | What does the count cost? | on the PC by the recipe of laz-3000's row O1 (`runs/p30/o1pc/`): 7 rounds of 20 s in turn, lazpy.15 against the draft with the stop off, same host, `align=F:loop` (good 64-bit atomics only), median frames/s. For real apps: the draft counts **all** 64-bit atomics of the 3D scene per frame (a helper that leaves before the real patch), times the loop's cost of one. On the Mac the loop once, for information | loop at most 3 % slower, or inside lazpy.15's own spread; scene by that sum at most 1 % of a frame |
| **V2** | Is the abort exact? | `ldrexd` at + 4; a `strexd` at + 4 after a good `ldrexd`, its status register set to a marker; both code generators | pc is the instruction; all 16 registers and the flags as before it, **the marker included** |
| **V3** | Does a stopped call go on? | stop at one system call, go on for 300 frames | one stop, the call once in the call log, the app's answers as without the stop (not the clock: it may move by a tick) |

**Stop rules**
- **V1 fails:** the 7 rounds once more. Still over: no count by default; the check is then made only with the option on, which becomes `align="count"` or `"stop"`. Off is then lazpy.15's code.
- **V2 fails** and one fix round does not cure it: the abort keeps its exact pc and address (both are known in the callback) and the report says "registers after the instruction". If the **pc or address** is wrong
  on either generator, the stop is dropped and D is the count alone.
- **V3 fails** after one fix round: **E is dropped**, with no replacement. A stop after the call would be a stop inside a call that waits.
- **F:** more than about 60 changed lines in the core, or any false line in C5: out, with no replacement.
- V1 and V2 both fail, or `mode add` still ends the worker on the Mac: K stops and reports; nothing else is built.

## 6. Lanes (sonnet; no file in two lanes)
| Lane | Files | When |
|---|---|---|
| **K**, core, host, test app | `core/patches/0081`, `0082`, `0083`, `0005` (version) and `0026` (Windows `.def`, by `tools/core_exports.py --patch`); `core/EXPORTS`, `core/PIN`, `core/PIN-nokeys`, `core/README.md`; `host/align.c`, `callstop.c` (new), `azhost.h`, `azh_internal.h`, `azh_pure.h`, `pins.h`, `watch.c`, `azhost_main.c`, `api.c`, `core.c`, `dbg.c`, `controls.c`, `run.c`, `libazhost.exports`; `docs/HOST-API.md`; `P/_abi.py`, `P/_host.py`; `testapp/source/align.c`, `align.h` (new), `control.c`, `control.h`, `main.c`, `testapp/README.md`; `tests/test_version.c`; `T/test_p64_core_live.py` (new), `T/test_abi.py`, `test_raw_state.py`, `test_memory.py`, `test_reset_probe.py` | **now**, from `54-int`: step 0 first |
| **L**, library parts | new `P/_callstop.py`, `P/_atomics.py`, `P/_lcov.py`, `T/test_p64_lib.py` | **now**, beside K; no emulator |
| **W**, wiring | `P/emulator.py`, `_worker.py`, `results.py`, `errors.py`, `__init__.py`, `_cover.py`, `_rewind.py`, `_past.py`, `_reverse.py`, `_journal.py`, `_cli.py`, `live.py`, `_live_holder.py`, `_live_proto.py` (21), `_live_recipe.py`; `T/fakeemu.py`, `T/fakeworker.py`, `test_api.py`, `test_p16_live.py`, `test_p54_lib.py`; `T/test_p64_live.py` (new); `tests/data/allowed-skips/*`; `docs/USING.md`, `docs/AGENTS.md` with its copy `P/data/AGENTS.md`; `tools/release_check.py` (`RELEASE_REV`) | **after phase 63 is joined** (which itself waits for the pad release), and K and L |
- Without `host/pins.h:16-17` the host refuses lazpy.16 at every boot; without `host/watch.c:187` reason 14 comes out as -1. ABI 18 is asserted in `test_raw_state.py:44`, `test_memory.py:185` and `test_reset_probe.py:39`;
  `tests/test_version.c:31` asserts that lazpy.16 is refused.
- K and L wait for no release: neither the pad branch (`git diff --name-only 54-int...61-w2` [M]) nor phase 63's list has a file of theirs. **They are not joined before phase 63 is**: the host's number 19 and the core's pin would
  otherwise get into a release that ships lazpy.15.
- K builds in its own folder (`LAZ_ROOT`), never in the shared `build-core/`; that one is replaced only after the join, and announced. One build at a time, under the Mac lock and the PC lock.
- K's core ends at plain exports and host calls that `_host.py` can reach, so its tests do not need W. L works on plain values: a filter to `(kind, number, port)`; five numbers to `BadAtomics`; a table, code words and a line table to text.
- The names of the released core files (`tools/fetch.sh`, `P/data/pins.json`) are release work, in no lane.

## 7. Tests
**The input.** New keys of the test app, in `align.c`, each acting at frame F from a function with its own name:
`align=F:MODE` (several with `+`, one frame after the other) with `ld`, `st` (a good `ldrexd`, then a `strexd` at + 4 whose status register holds a marker), `add` (`__atomic_fetch_add` at an address with % 16 = 12), `plain` (`ldrd`, `strd` at + 4),
`cond` (an `ldrexd` at + 4 whose condition is false, then one at + 0 whose condition is true), `atomic` (`__atomic_load_n` at + 4, as in the item's exit gate), `loop` (step 0), `w`, `h` (4- and 2-byte forms, one byte or two off, across a 16-byte
line), and `ask=F`: one `svcGetProcessorID` and one `ptm:u` battery request.
**The state.** One state per build at F - 5 for each app run (key file and state in the save-state library with its recipe); no test walks from boot.

| | Behaviour only it proves | Input | Tool and pass | Red proof |
|---|---|---|---|---|
| **C1** | Off: counted, nothing else counts, and the app lives | boot A, stop off: `ld`, `st`, `add`, `plain`, `cond`, `w`, `h` in turn | loads 2, stores 2, first address = the variable of `ld`; `add`'s value is right; the app runs on | count all 8-byte reads: `plain` shows. Without the `memcpy` way the worker dies at `add` (Mac) |
| **C2** | On: an `ldrexd` ends the run | state of `atomic`, stop on, `after_end="stay"`; the registers before it from a breakpoint there, same boot | data abort, pc = the `ldrexd` in the ELF, address in the text, 16 registers as before, loads 1 | no restore: two registers differ |
| **C3** | On: a `strexd` is undone; **a skipped one and plain ones pass** | boot B, stop on, `after_end="stay"`: `plain`, `cond`, then `st` | passes the first two; abort at the `strexd`; **its status register still holds the marker** | no restore: the marker is 1. Callback before the condition: ends at `cond` |
| **C4** | A chosen call stops before it is made, and goes on | state of `ask`: stops at 0x11 and at `ptm:u`, go on each time; stops outside `laz_ask` are passed over; then again with a breakpoint on the same `svc` | in `laz_ask` one stop per call, pc on the `svc`, `backtrace()` names it; the log has each call once, the app's answers are right; with the breakpoint: breakpoint, call stop, call once | keep pc after the `svc`: the call is missing. No pass mark: it stops for ever |
| **C5** | The lines are right | `cond` and a function with a branch not taken, in C4's boot | the second table holds the addresses of a list made by hand; the skipped instruction is not in it | mark every instruction: the skipped one shows |
| **C6** | Old states load | the release fixtures of 1.19.0 and 1.20.0 on lazpy.16, on the Mac | `T/test_release_fixture.py`, unchanged | none: it is an old test on a new core |
| **L1** | Words to filter and back; refusals (a name too long, a ninth filter); the list sent again | plain values, a stand-in request | pytest, no emulator | swap name and word |
| **L2** | Table and line table to an lcov text | a small table made by hand: a line that ran, one that did not, only conditional, mixed without a mark, a Thumb function | the text, byte for byte, and both numbers | give the mixed line a 0 |
| **W1** | The option and the stops through a live session, after a load, and going back | `live start --align-stop`, rewind on, `break add --call`, go to the stop, `back` over it, load a state, go on | `back` refused with "a call stop"; the stop comes again after the load; then the abort's text in the verb | do not send the list again. No `_break`: the text is `Diverged`'s |
| **W2** | An older core is refused | lazpy.15 | `NeedsLazpyCore` for each of the three, before anything runs | skip the check |

- **Shared boots:** C1 alone (A); C3 (B); C2; C4 with C5; W1. Five in all. C1 to C5 run on Mac, Windows and Linux: two code generators, and two calling conventions on x64. W1 and W2 on Mac and Windows; L1, L2 in the quick set.
- **On a fresh install:** C1 to C5 and W1 need the test app built from source, with its ELF: rows in the skip lists. C6 needs the fixtures folder. L1 and L2 need nothing. W2 needs the old core and skips without it.
- **Real time:** none of these tests measures it. Only V1 does, and it is not part of the suite.
- **Batches:** C1 to C5 once on K's final core; the full suite once on the joined tree. K's draft runs V1 to V3 and `add` only.

**Size, looked at again.** No test was added; `add`, the marker, the breakpoint on a `svc`, the Thumb row and the assert about going back are steps inside boots that were there, each on a code path of its own (the host write, the undoing, the single step into a call,
the lines left out, the journal). Too narrow? The 4- and 2-byte forms share C1's write path and are otherwise only shown to change nothing; interpreter counting and three of the four write places are read, not tested. Overkill? C2 and C3 look alike, but only C2
compares all registers against a run without the stop, and only C3 has the skipped instruction. Too edge-heavy? `cond` is rare in C code, but a false abort is the worst fault this phase can have. Left out: two cores with atomics at once, a full filter list on
the real core, lcov of a whole app.

## 8. What only a real console can prove
- That `ldrexd` **and** `strexd` at + 4 stop an Old and a New 3DS, with which fault status; what `ldrex`, `strex`, `ldrexh`, `strexh` do. The test app's `align=` keys are the input; the sitting belongs with laz-5600, one start per case as
  each may end in a crash screen. **The phase does not wait for it.** Until then the guide says "reported once on an Old 3DS".
- What a program's own exception handler sees there.

## 9. Order and exit gate
1. K's step 0 with L beside it. 2. K's three patches, builds on three systems, C1 to C6. 3. Phase 63 joined; then K and L joined; then W. 4. One review of the whole as built; the full suite; the shared core replaced.
5. Release in the order of `phase-27.md` section 8 (fresh installs, the legal check, push and publish), as the next free minor number, **after** 1.20.0, the pad release and phase 63's. Publishing keeps its own gates.

**Done when** the gate of laz-6200 holds on three systems (C1, C2, C3), V1's numbers are in the item, and E and F have passed or are dropped by their rule. Guide: a new section for D; E in 12d and 12u ("Not there" loses its line); F in 12w.

## 10. Risks
| Risk | What holds it |
|---|---|
| Somebody sets `fastmem_exclusive_access` in a later Azahar, and the count goes silent on x64 | C1 turns red on the next core |
| The stop comes twice for one call when another thread was chosen in between | the pass mark; C4 counts the stops |
| A call stop moves the guest's clock by a tick or so [I] | the guide says so, as for breakpoints; V3 compares answers and the call log, not the clock |
| The callback and the block probe of `emu.hot`, or the exact watch, at the same instruction | separate fields; C3 runs once more with both on, in the same boot if the probe can be switched there |

## 11. The review's findings
None was refused. Every cure was looked up in the code; where it came out differently, it says so.
| Finding | | Where, and what differs |
|---|---|---|
| M1 the write can kill the worker | taken | 3, 4.1, C1 `add`. There are **four** compare-and-swap places, not one |
| M2 the count's pc | taken | 4.1, 4.5: no pc |
| M3 C3 and V2 are blind | taken | 4.1, V2, C3: the marker in the status register |
| M4 going back after a call stop | taken | 4.2, W1. The old line "while `emu.past` counts, it never stops" was wrong too: it would have lost stops in ordinary runs (`P/_past.py:123-128`) |
| M5 missing files | taken | 6. Two more found: `tests/test_version.c:31`, `T/test_reset_probe.py:39` |
| M6 V1 cannot be measured | taken | 5 |
| M7 Thumb in F | taken, the second cure | 4.3, L2; the core does not mark Thumb at all |
| 1, 2 pc and reservation after the abort | taken | 4.1. The callback clears the reservation as well: an `ldrex` at the same bad address before the `strexd` would let it write |
| 4 interpreter's `strexd` | taken | 4.1. Its check compares in steps of 8 bytes (`armstate.h:273`), so `st` counts there as well |
| 3, 5 count and stop differ, counted twice | taken | 4.1: only the callback counts with the option on; one line in the guide |
| 7 going on after a call stop | taken | 4.2. So "a stepped thread does not stop at a call" is gone |
| 9, 10 V3's way out and its pass | taken | 5: E is dropped; answers and call log |
| 11 mixed lines | taken | 4.3, L2 |
| 6, 13 registers after the end, C6's fixtures | taken | C2 and C3: `after_end="stay"`; C6 on the Mac only |
| 8, 12, 14 what the texts must say | taken | 4.2 and C4 (calls of every process); 4.1 (where the option is not carried); 1 ("was reported to stop") |
