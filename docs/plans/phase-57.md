# Phase 57: backwards debugging (part 1 on the present core; part 2 with core patch 0074, lazpy.13)

Final form after one review (4 blockers, 25 smaller points; answers in section 13) and one measurement (`runs/p57/v0/result.md`). Its place in the repo: `docs/plans/phase-57.md`.
Marks: **[M]** measured, **[C]** read in the code or a manual, **[I]** inferred. `P/` = `python/libazahar/`, `S/` = `src/` of the patched core source, `D/` = `externals/dynarmic/src/dynarmic/` there. Sources W1 to W5: section 12.

## 1. What and why
Guy, 2026-12-30: "make sure you have backwards debugging". The case it is built for: **the program crashed because of a wrong value; who wrote it?** From a crash, a breakpoint, a watch hit or a frame one can go back to the write, the read, the last hit, the step before. In Python, in the live session with its command line, and in GDB.
No emulator here runs backwards. Going back means: load an earlier saved point, run forward again, stop at the right place. Points and replay exist since 1.7.0 (`P/_rewind.py`). Missing: places inside a frame, the crash as a place, a check that the replay is the same run, the commands.

## 2. Scope
| Part | What the user gets | New core? | Lane |
|---|---|---|---|
| 1 | `Rewind(debug=True)`; `emu.past.changed(addr)`: the write that last changed a value; `emu.past.fault()`: the first access to memory that is not there; `emu.past.stop()`: back to your own earlier stop; `emu.back(n)`, all of them **also after a crash**; a replay that checks itself; the live verbs | no | L1 |
| 2a | `emu.past.last(addr, "w" or "r")`, `emu.past.cont()`: exact, also with many hits in one frame; `fault()` with the exact instruction | 0074 | K, L2 |
| 2b | `emu.past.step(n)`: instructions back | 0074 | K, L2 |
| 2c | GDB: `reverse-stepi`, `-step`, `-next`, `-finish`, `-continue`, also after a crash | after 2a, 2b | L2 |

Out: `why()` (section 5.8: not built until a named measurement passes); going back over a load, a reset or `inject`; linked games and groups; `mic=`; the interpreter; keeping the "future" (`back()` forgets it too); a trace of every instruction; ARM9; GPU and DSP.

## 3. Decisions
1. Opt-in. `Rewind(debug=True)` boots with `exact_watch=True` and `after_end="stay"`, whatever was given for them, and USING says so: a crash then returns `app_crashed` instead of raising `GuestError`. Without `debug` nothing sent to the core or worker changes.
2. Every answer comes from a replay compared with the first run, **memory included**. Not equal: an error, never an answer.
3. A replay **repeats the session in order**: runs, stops, steps, list changes, writes to memory and registers, and ends like it, with a crash too. A place you went back to is such an entry as well, so going on from it and going back again work.
4. A question (`changed`, `last`, `fault`) returns to where you were, unless `go=True`. `stop`, `cont`, `step`, `back` leave you there.
5. `sure=True` only when it is proven: one write in that frame, the exact instruction, its value is the value at the end of the frame, and the value now.

## 4. Facts that carry the design
- **A replay is equal** in all scenes measured: plain, with the code cache dropped, from a raw state near the end, and with an own stop, step and resume repeated; 3 of 3 each, on the Mac, test app, 75 frames [M]. Not measured: a heavy scene, 600 frames, the PC, several steps, a watch hit in the user's own run. Section 6 does that first.
- **A stop that was not in the first run disturbs, a watch that does not hit does not.** After the hit in frame 150 the next two frame ends were 3 and 14 cycles off; all was equal again from 154 [M]. So a replay with an added stop is compared up to the stop only.
- **Cycles and registers do not see a wrong value**: one poked byte changed one memory page and nothing else, 9 of 9 [M].
- **The default watch route names the wrong function** (first instruction of the next one, `0x1052b0`); the exact route names the store, `0x102a9c` in `hooks_frame` [M]. Exclusive stores and system calls never come out exact (`CallSVC` drops the register copy) [C].
- **At an exact stop** the registers are those before the instruction, but the memory already holds the new value; going on repeats the access once (`S/citra_libretro/lazpy_debug.cpp`, `S/core/arm/dynarmic/arm_dynarmic.cpp`) [C].
- **What passes the watch hook:** CPU loads and stores, and what the kernel writes with `Write32` for a system call (`S/core/hle/kernel/svc.cpp:1223, 1243, 2066, 2201`, `address_arbiter.cpp:162, 171`), put down to the current thread. **What does not:** `WriteBlock` (file reads, services), GPU, DMA, the same memory written through another address, a page mapped anew [C].
- **A read of unmapped memory does not stop the guest**, and the pc reported is the one of the JIT block (`S/core/memory.cpp:709, 818, 882`) [C]. A crash ends the history today (`P/_rewind.py:316`), and GDB's resume after one ends the session (`P/_gdb.py:435-437`) [C].
- **Counting without a stop.** Watch hits: the hook can count and return, no JIT change [C]. Breakpoints: today's ends its block and cannot be passed without a stop [C]; but the callback the exact route puts before a memory instruction does not end the block (`D/backend/x64/a32_emit_x64.cpp:772`, `D/backend/arm64/emit_arm64_a32.cpp:622`) [C].
- **Stopping at the N-th counted breakpoint without a new way out of the JIT:** every memory access that goes through a callback is followed by a check that can leave the block at that instruction (`D/backend/x64/a32_emit_x64_memory.cpp:238`, `emit_arm64_a32.cpp:169`) [C]. A read of one reserved address placed before the instruction gives a breakpoint that way out [I]. First step of lane K.
- Cores run one after another in slices on one host thread, one thread per slice (`S/core/core.cpp:285-325`) [C]. So "the n-th hit since the point" and "the n-th slice since the point" are strict orders.
- **`cpu` of phase 56** fixes some waits when code is translated; a load translates again, so code changed at run time can get another wait in the replay [C].

## 5. Design
### 5.1 History (`P/_journal.py`, `P/_rewind.py`, new `P/_past.py`)
- With `debug=True` the journal is one ordered list: run part (with its flags), stop, step, list change, memory write, register write, input change, place, **crash** and **fault**. What is a break today only because a frame is open (`P/_rewind.py:230, 262-268`) is an entry now. A crash entry holds the frame and `RunResult.crash`; the replay must end in the same crash.
- Breaks stay: load, reset, `inject`, SD files changed between runs. The text is "cannot go back past frame F: reset".
- If the emulator process itself dies, nothing is left to go back to; the text says so.

### 5.2 The check
- **While running forward:** `emu.busy` and `emu.cycles` every 10 frames and at every stop. No memory is read, so a point costs what it costs today.
- **"Now", before anything is loaded:** a fingerprint made in the worker (`P/_worker.py`): a digest per MB of the guest's memory (application and system memory, VRAM), the 84 register words of every thread, busy and cycles. Python gets only the digests.
- **The replay** compares busy and cycles as it goes and the fingerprint when it is back at "now". For a stretch between two older points the later point is loaded and its fingerprint taken there, so running forward pays nothing for it.
- **Not equal:** `StateError("the replay went another way between frame A and B: ...")` with the first MB or thread that differs and the likely causes of USING 10a. Before that one more try with the code cache dropped after the point; it helps only if the first run did the same, so it is a switch, not a rule.
- **Where you are after a refusal:** at a frame border "now" was saved as a point first, and it is loaded again. Inside a frame that cannot be saved: the guest stands at the last frame that agreed, and the text names it, as `back()` does today.
- Not compared, and USING says so: GPU and DSP state inside the emulator, sound, pictures, the SD folder.

**What the check costs.** A fingerprint reads about 136 MB; its time is **not measured** (guess: 0.2 to 0.5 s [I]), row V5. Per point: nothing. Per question of part 1: three (now, after pass 1, back at now). First step back: two. Each next step: none in full, only registers, busy and cycles, because it starts from a near point that was already compared.

### 5.3 `changed(addr, length=4)`
1. Fingerprint, then **pass 1** from the newest point to now, reading the value at each frame end; compared in full. F = the last frame that changed it. None: the stretch before, down to the oldest point ("not changed since frame N").
2. **Pass 2** to the end of F-1, set the exact watch, run on to the end of F. The first hit is exact, compared up to there. Going on through the others (at most 64) gives their number.
3. **Pass 3** back to now, compared again. With `go=True` pass 2 is repeated up to the hit instead.

| Seen in frame F | Answer |
|---|---|
| one hit, exact, its value = value at the end of F = value now | `sure=True`: frame, pc, function, thread, old and new value, call stack |
| several hits | the last one, `sure=False`, `hits=N`, "one of N writes in frame F" |
| a hit that is not exact | `sure=False`, "an exclusive store or a system call of this thread" |
| no hit | `by="unseen"`: "no write by the app's code was seen at this address", with the ways that are not seen (section 4) |

"Changed" goes by the value at frame ends: a store of the same value, or a change and back inside a frame, is not found by `changed()`; `last()` finds it. Values are read from memory, never from `StopInfo.value`.

### 5.4 `fault()` and `stop()`
- `fault()`: replays each stretch, newest first, with `stop_on_fault`; the first unmapped access of the newest stretch that has one: frame, address, kind, size, and in part 1 the pc of the block with `pc_exact=False`. In part 2 the exact instruction, and `go=True` stands before it.
- `stop(n=1)`: back to the n-th stop or step of your own before this place. That undoes a step taken too far; after a crash it is your last stop before it.

### 5.5 Core patch 0074 (small; no trace, no new way out of the JIT)
- **Count and stop at N** in `S/citra_libretro/lazpy_debug.{h,cpp}`: a second mode of the present lists, set right after a load. One counter over breakpoints, watches and unmapped accesses, in the order they happen. Pass 1 counts to the end, pass 2 stops at N. One instruction that touches several watched words (LDM, STM) counts once.
- **The old value.** The core keeps a copy of the watched ranges, renewed after each hit and at each slice start. When it stops at N it puts the copy back, so memory and registers are both those before the instruction; going on repeats the store. GDB needs this: it ignores a watch whose value did not change [I, tested in C1].
- **Marks per hit:** in a system call or not, exact or not, core, thread, slice.
- **Slices.** `S/core/core.cpp` counts them and keeps the last 65,536 (number, core, thread, ticks). `stop at slice S after T ticks` gives the slice a smaller budget, a way out that exists. If the ring no longer holds what is asked, the answer says so.
- Unmapped accesses take the pc of the register copy, which is exact with `exact_watch`.
- Off: no code is emitted, states and present exports do not change. Exports `lazpy_past_set`, `lazpy_past_read`; host `azh_past_set`, `azh_past_read`; ABI 16. An older core: `NeedsLazpyCore`.

### 5.6 `cont()`, `last()`, `step()`
- `cont()`: pass 1 counts to now; the hit at the present place does not count; pass 2 stops at the last one. None: the stretch before; at the oldest point it stands there with `reason="history_start"`. `last()` is the same with one address and no breakpoints.
- `step()`: from a **near point** (made at the last frame border by the compared replay) to the slice that led here, stopping about 2,000 ticks early; from there single steps forward until registers and pc are those of now; then again, one short. The places walked are kept, so the next step back needs one pass, not two. Is this the first instruction of its slice, the one before is the last of the same thread's slice before: also in an earlier frame, back to the newest point at most, else the text says "the thread last ran before frame N".
- If the walk does not meet the present place: `StateError`, no answer.
- **Going on from there** is allowed. A place in the middle of a block has not counted that block's cycles yet, so the run that follows may differ by a few cycles from the one you came from; it is repeatable, since the place is in the history. USING says it.

### 5.7 GDB (`P/_gdb.py`)
- Allowed with `Rewind(debug=True)` only, and only then `ReverseStep+;ReverseContinue+` are offered [W1]. `bs` and `bc` have no parameters; the thread is the one of `Hc`, and 0 or -1 mean the stopped one.
- `bs` = `step()`, `bc` = `cont()` over GDB's breakpoints and watches plus the script's. GDB builds `reverse-step`, `-next` and `-finish` from them with breakpoints of its own, so `bc` must stop at those too. Answers: `T05thread:..;`, `watch:ADDR;` for a watch, `replaylog:begin;` at the oldest place [W2].
- **After a crash** `bs` and `bc` are handled before the line that answers `X0b`; a plain `c` still ends the session as today.
- A refused replay: the reason as console text (`O` packet), then a stop reply for where the guest stands. An `E` packet is not shown as an error [review]. What GDB really prints is written down in C2.
- LLDB sends the same two packets and has `process continue --reverse` [W4]; no reverse step was found. USING names it as untested.

### 5.8 `why()`: not built
The rule "take the base register of the failing access, find its last writer, repeat" is a guess about which of two sources is wrong, and its length has no limit. In its place: a worked example in USING and `examples/past.py`: `fault()`, read the register, `changed()` or `last()` on where it was loaded from, again.
**The measurement that decides:** W1, in L2's last step. A script that follows the rule with no choice by a person, on the three planted faults of key `origin=F` (a copied pointer, a pointer from a table, a sum). It is built, as a phase of its own, only if it ends in the planted function 3 of 3 within 10 s each (Mac, large scene's figures, `every=120`). Else the example is all there is.

### 5.9 `cpu` and other options
- `debug=True` with the word `cpu` in `times=` is **refused at boot**: "backwards debugging does not go with times=cpu: waits are fixed when code is translated, and a replay translates it again". `sd`, `draw` and `calls` are allowed.
- L2 has one row for lifting it (C6): the code cache dropped after each point in the first run too, with a scene that rewrites its own code. Equal 3 of 3: allowed with that drop; else refused for good. For plain `Rewind()` one line in USING 12n says a replay may differ there by cycles.
- Refused as today: `mic=`, wireless, groups, SD links on Windows. The interpreter is refused for `debug`.

### 5.10 What it costs
From figures on record [M]: large scene, Mac: load 0.155 s, save 0.171 s, 60 frames 0.206 s; PC: load 0.73 s, save 0.32 s, 263 frames/s. The sums are [I]; h = one fingerprint. **On top comes the copy of the SD folder, per point and per load:** 46 MB took 0.6 to 1.4 s on the PC's USB disk [M].

| `every` | `changed()`, worst case, Mac / PC | First step back | Each next one | Running forward |
|---|---|---|---|---|
| 600 | 6.6 / 9.0 s + 3h | 2.7 / 4.8 s + 2h | 0.2 to 0.3 / 0.7 to 1.5 s | large scene 8 % slower; small app 700 frames/s instead of 2,700 |
| 120 | 1.7 / 3.6 s + 3h | 1.1 / 3.0 s + 2h | the same | large scene about 40 % slower; small app about 250 frames/s |

- While a watch is set the exact route costs 1.08 to 1.38 times on the Mac and 1.82 to 2.10 on the PC (USING 12d) [M]; that is pass 2 only. With none set, nothing.
- **How far back:** 20 points of 120 frames = 2,400 frames = 40 s; with 600, 200 s. Less when `max_mb` (1,024) is reached first: about 13 MB a point in the large scene plus the SD folder.
- **`reverse-step` over a line** is many `bs`: 30 of them take 5 to 10 s on the Mac and 22 to 44 s on the PC. USING recommends `reverse-next`, `reverse-continue` to a breakpoint, or `changed()`.

## 6. First step of L1: what is still open (before any code in the repo)
Scripts in `runs/p57/v1/`, made from `v0/`; present core; each row 3 times; compared are busy and cycles at every frame end, registers and memory at the end.

| Row | What | Result: what follows |
|---|---|---|
| V1 | Mac, test app `bp=2,watch=1,busy=1`, point at 100, **600 frames** | equal: go on. Unequal: once more with the cache dropped after the point in both |
| V2 | Mac, **heavy**: the large scene of `docs/research/phase-19-measurements.md` and the test app's `bigdraw=2`, 600 frames; in the large scene 10 replays from 10 different points | the share that is refused goes into USING |
| V3 | **PC (x64)**: V1, V2 and v0's row (d); the lane hands over one command, the main loop runs it | as V1, for x64 alone |
| V4 | **A hit in the user's own first run**: exact watch and breakpoint, 3 hits, 5 steps, one of them over a system call, one `set_reg`, on to 175; the replay repeats all | equal: decision 3 stands |
| V5 | Time of a fingerprint (Mac, PC); running forward with notes every 10 frames against none | sets h; the notes may cost 10 %, else every 30 frames |

## 7. Stop rules
| Rule | Judged by | Passes | If not |
|---|---|---|---|
| R1 | V1 | equal 3 of 3, plain or with the drop | `changed()` names only the frame, `sure=False`; **K and L2 are not started** |
| R2 | V2, the 10 replays of the large scene | at most 1 of 10 refused | part 1 ships (the check protects it); K and L2 wait until the cause is known |
| R3 | V3 while V1 is equal | equal 3 of 3, plain or with the drop | on x64 `changed()` names only the frame; K and L2 wait: two of three systems would be without |
| R4 | V4 | equal 3 of 3 | an own stop takes a new point at the next frame border; going back past it is refused with that text |
| R5 | V5 | h at most 1.0 s on the Mac, 2.0 s on the PC | the fingerprint covers the app's own memory only, and USING says so |
| R6 | B1, both backends | 0 cycles and 0 registers different at 70 frame ends, 3 of 3 | breakpoints are not counted: both passes stop and go on at each hit as today, at most 1,000 per question. Watches are counted all the same |
| R7 | B2 on arm64 and on x64 | pc, registers and hit number right, 3 of 3 | the backend that cannot gets R6's way |
| R8 | C3, 40 steps back | 40 of 40 pcs | `step()` is dropped, GDB is offered `ReverseContinue+` only |
| R9 | E1, large scene, `every=120` | first step 2 s, next 0.5 s (Mac); 5 s and 1.5 s (PC) | up to three times that: ships with the real numbers. Over it: `step()` stays in Python, GDB is not offered `ReverseStep+` |
| R10 | B7: new core with all of it off, against lazpy.12 | states and counts equal, time within 2 % | the patch is not frozen |
| R11 | W1 | 3 of 3 within 10 s | no `why()` |

## 8. Lanes (one after another; no two touch a file at the same time)
| Lane | Files | Starts |
|---|---|---|
| **L1**, part 1 | new `P/_past.py`; `P/_journal.py`, `_rewind.py`, `emulator.py`, `_model.py`, `_worker.py`, `_live_proto.py` (protocol 15), `_live_holder.py`, `_live_recipe.py`, `live.py` (the `live` command line is in it), `debug.py`, `results.py`; `testapp/source/origin.c`, `main.c`, `control.*`; `tests/python/test_p57_*.py` (A); `examples/past.py`; USING new section 12x, 10e, 12d, 12n; `docs/research/phase-57-measurements.md` | when phase 56's library lane is joined in `54-int` |
| **K**, core and host | `core/patches/0074-*`, `0005` (version), `core/PIN*`, `core/README.md`; in the source `lazpy_debug.*`, `core.cpp`, `arm_dynarmic.cpp`, `memory.cpp`, `D/` both backends; `host/dbg.c`, `azhost.h`, `api.c`, `libazhost.exports`; `P/_abi.py`, `P/_host.py`; `test_p57_core_live.py` (B) | when lazpy.12 is frozen **and** R1 to R3 passed; may run beside L1 |
| **L2**, part 2 and GDB | `P/_past.py`, `_rewind.py`, `_worker.py`, `emulator.py`, `_live_proto.py`, `_live_holder.py`, `_live_recipe.py`, `live.py`, `results.py`, `_gdb.py`; `test_p57_back_live.py`, `test_p57_gdb*.py` (C); `examples/past.py`; USING 12d, 12l, 12x, the results file | when L1 is reviewed and joined and K says "frozen interface" |

Free numbers: phase 56 has 0067 to 0073, lazpy.12, ABI 15, protocol 14. If it drops patches, 0074 stays 0074. Main loop: AGENTS.md, status, release, PC and Linux runs.
**Release:** part 1 goes into the next release cut after its review and holds none up. Part 2 is 1.19.0 with lazpy.13.

## 9. Test plan
**States.** One per scene, frame 100 of the test app, kept in the state library with its recipe. **New key `origin=F`** (`testapp/source/origin.c`), all relative to F: -8 a write through a second mapping of the page; -7 a system call that writes its result; -6 LDREX/STREX; -5 four bytes of a file read into a global; -4 STM over two watched words, then three stores to one word; -3 `origin_store` stores a bad pointer; -2 `origin_copy` copies it; -1 the thread sleeps; F `origin_use` reads through it (not mapped); F+1 a fatal error. Second key `rewrite=1` for C6: the app writes a small function each frame and calls it.

| # | The behaviour only this proves | Input | Pass | Red on |
|---|---|---|---|---|
| A1 | The history repeats all kinds of entries in order | 10 entries, one of each kind; fake client | the same requests in the same order | the `set_reg` entry left out |
| A2 | A replay with wrong data gives no answer | `watch=1`, one byte poked behind the journal's back | `StateError`, the right MB | memory left out of the fingerprint: an answer comes |
| A3 | `changed()` names the storing instruction | `watch=1`, asked at 170 | frame 150, the pc of the `str` in `hooks_frame` taken from the ELF's disassembly, old and new value, `sure` | the default watch route: the next function |
| A4 | What the hook does not see is not blamed on code | file read, second mapping | `by="unseen"` twice | the rule off: a wrong pc |
| A5 | What is not proven is not `sure` | three stores; system call; STREX | `hits=3`; `sure=False` three times | `sure` without its conditions |
| A6 | **A crash is a place to go back from** | `origin=F` to the fatal error; `changed()` on the bad pointer, `stop()`, `back(5)`, on to the crash again | `origin_copy`, then for its source `origin_store`; the same crash again | the old break at a crash: `StateError` |
| A7 | **An unmapped read is found** | the same boot, `fault()` | frame F, address, `load` | `stop_on_fault` not set in the replay |
| A8 | Own stops, steps and register writes are repeated | two stops, steps over a system call, `set_reg`, then `stop()` twice | registers of all threads as noted then | the step entry left out |
| A9 | Live and command line, after a crash | one session: run to the crash, `live past NAME changed ADDR`, `fault`, `stop` | the same answers as A6, A7; exit codes | the verb without the holder's crash case |
| A10 | Refusals, and nothing changes without `debug` | `cpu`, `mic=`, interpreter; a plain `Rewind()` | the texts; requests byte for byte as before | `debug` always on |
| B1 | Counting does not disturb | two cores, 70 frames, breakpoint in a hot loop and a watch counted, against none | cycles and registers of all threads equal at each frame end | a dev build that ends the block at the counter |
| B2 | Stop at the N-th, ARM and Thumb | `bp=1`: `bp_loop`, `bp_thumb`; N = last | loop counter of the last round, pc on the instruction | N-1 |
| B3 | A watch stop stands before the write | STM; the three stores, N = 2 | memory and registers of before, STM one hit; going on gives the new value | the copy not put back |
| B4 | Hits on core 1 are in order | `bp_core1` and a breakpoint on core 0, N = last two | thread, core, frame | the counter per core |
| B5 | The exact pc of an unmapped access | `origin_use` | the `ldr` from the ELF | the block's pc |
| B6 | Slice and budget | the slice before F-1 | same thread, 0 to 2,000 ticks early | budget ignored |
| B7 | Off means off | the golden runs and a speed run against lazpy.12 | R10 | hooks always emitted |
| C1 | `last()` and `cont()` to the start | three stores: `last()`; `cont()` three times with one breakpoint hit twice | second-last value as old value; two places, then `history_start` at the oldest point's frame | the present place counted: it stays where it is |
| C2 | A refused replay inside GDB | A2's poke | the text is shown, the session goes on, registers are those of the frame named | an `E` packet: GDB shows a normal stop |
| C3 | 40 steps back over a call and a system call, and into an earlier frame | from `bp_svc_site`; from the first instruction after the sleep at F-1 | the pcs, in reverse, of a **straight function read from the disassembly**, not of forward steps | one step too few |
| C4 | GDB drives it | real GDB: `reverse-stepi`, `reverse-next` over a call, `reverse-finish`, `reverse-continue` to a watch and to the start | pcs as C1 and C3, "Old value" is the old one, `replaylog:begin` **in the packet log** (GDB's own words differ by version) | the features not offered |
| C5 | GDB after a crash | `origin=F`, `c` to the crash, `reverse-continue` to a watch on the pointer | stands in `origin_copy` | `X0b` first |
| C6 | `cpu` with the cache drop | `rewrite=1`, `times=` with `cpu` | section 5.9 | the drop left out |
| E1 | Times | large scene, `every=120`: `changed()`, first and next step, 30 `bs` | R9 | a measurement |

**Runs, each its own boot and folder, under 30 s:** units (A1, A10) beside anything. L1: a (A2, A3), b (A4, A5), c (A6, A7), d (A8), e (A9), two side by side. K: f (B1, B4), g (B2, B3, B5), h (B6), i (B7 alone). L2: j (C1), k (C3), l (C4), m (C2, C5), n (C6), E1 alone. x64, once each on the final core: a, c, f, g, k, l. The full suite runs once, by the main loop.
**Size.** Too narrow? A heavy program is only in V2 and E1, and there the check is the judge. Overkill? A3, B3 and C1 look alike but run different code: first hit, N-th hit with the old value, the two passes. A4 and A5 share one boot. `last(..., "r")` is C1's code with another kind and gets no test. Too rare? A remapped page and an overfull ring get only a unit case each inside A1 and C1.

## 10. Order and exit gate
V1 to V5 -> R1 to R5 -> L1 -> as-built review of part 1 -> release when one is due. K beside L1 after R1 to R3; first its trial (R6, R7) -> interface frozen -> L2 -> E1, x64 -> freeze lazpy.13 -> review -> release.
**Exit gate:** section 9 green with its red proofs; golden tests unchanged with `debug` off; every rule of section 7 judged, its number written down; the numbers in USING are the measured ones; as-built review without a blocker.
**USING must say:** what is compared and what is not; "changed" by frame ends; the not seen ways of writing; system calls are put down to the calling thread; exclusive stores are never `sure`; the few cycles after going on; how far back; the times; `reverse-step` is slow; `cpu` refused; what a crash does.

## 11. Risks
| Risk | Answer |
|---|---|
| A big program is often refused | the check says where; R2 counts it; the drop is one more try |
| The reserved read is removed or moved by the JIT's own passes | its value is used by a call; K looks at the emitted code on both backends first; R6, R7 have a way without it |
| Putting the old value back hides a write by a file read or DMA in the same slice | the copy is renewed at each slice start; the core runs nothing else inside one |
| The walk of `step()` meets a place that only looks like now | registers of all threads, stack pointer and the ticks left are compared, not the pc alone |

## 12. Sources
W1 GDB packets `bc`, `bs`, `qSupported`: https://sourceware.org/gdb/current/onlinedocs/gdb.html/Packets.html, General-Query-Packets.html there. W2 stop replies: Stop-Reply-Packets.html there. W3 QEMU goes back the same way (nearest snapshot, one pass to find, one to stop): https://www.qemu.org/docs/master/system/replay.html
W4 LLDB: https://llvm.googlesource.com/llvm-project/+/d5e1de6da96c1ab3b8cae68447e8ed3696a7006e; `process continue --reverse` is from the review (S14). W5 the measurement: `runs/p57/v0/result.md`

## 13. Answers to the review
- **B1 taken:** 5.2, with cost; A2's red proof is memory left out. **B2 taken:** decision 1, 5.3; A3's red proof is the default route. **B3 taken:** crash and fault are entries (5.1, 5.4, 5.7); A6, A7, A9, C5.
- **B4 taken in another form:** count and stop at N in `lazpy_debug.cpp`, no trace, no new way out of the JIT. Breakpoints need a small addition in the translator, because today's cannot be passed without a stop. "The place is read-only" refused: the place is a history entry, so going on is repeatable, and GDB users expect to go on.
- S1 taken: refused, one row to lift it (5.9). S2 taken: `by="unseen"`. S3 taken: hits in a system call are marked. S4 taken in another form: hits are a counter, only the slice ring can be full, and says so. S5 taken. S6 taken.
- S7 taken: K uses the names, line numbers only as a hint. S8 taken: 0074 comes after 0073. S9 taken. S10 taken: 5.7, C4. S11 taken: stated, and one pass instead of two for the next step. S12 taken: 5.7, C2. S13 taken: C4 reads the packet log. S14 taken.
- S15 taken: by slices of the same thread, not frame by frame. S16 taken: `why()` is not built, R11 decides. S17 taken: 5.10. S18 no longer applies: there is no trace of one thread. S19 taken: 5.10. S20 taken: section 8. S21 taken: lanes one after another; the results file has an owner; `_cli.py` is not touched, as the `live` command line is in `live.py`.
- S22 taken: section 7. S23 taken: all in section 9; the remapped page and the full ring as unit cases only. S24 taken: C3's pcs come from the disassembly; the oldest place has its red proof in C1. S25 taken: shared boots; E1 runs only `every=120`.
- The smaller plan: (1), (2) and (4) taken. (3) taken in another form: the walk starts about 2,000 ticks before the place instead of at the slice start, because a slice can be over a million instructions.
