# Phase 22 plan: debugging tools (disassembly, call stack, GDB connection)

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan, before its review |

Item laz-2200. Source: `docs/plans/roadmap-2.md` (phase 22 entry, sections 2, 3.4 to 3.6), `docs/research/unwind-tables.md`, `docs/research/gdb-packets.md`. **[C]** = checked by reading or measuring, **[I]** = inferred.
**Exit gate:** the section 5 rows pass on the machines they name: everything on the Mac; on Windows the raw protocol row, and the GDB row where devkitARM is installed.
**All of it is Python.** No host C change, no core patch, no ABI bump. Standard library only; capstone is an optional extra. CLI and live verbs wait for phase 26. Out: instruction trace, Azahar's own stub, connections from another machine, live sessions.
`EMU` = `python/libazahar/emulator.py` (1,308 lines before phase 20), `P20` = `core/patches/0020-lazpy-debug.patch`. Phase 20's `_split.py` is used exactly as its plan's section 2 has it.

## 1. Public calls
Methods of `Emulator`; a closed emulator raises `HostError` as today. `target` = address, symbol or `NAME+OFFSET`. "The ELF" = `elf=`, or the app itself when it is an `.elf`.

**Disassembly.** `disasm(target=None, count=10, *, thumb=None) -> Tuple[Instruction, ...]`. `Instruction(addr, size, raw, text, symbol)`, frozen; `symbol` is `"bp_target+0x4"` or None. `target=None`: the pc of the thread `regs()` reads. `count` 1..4096.
- The bytes come from **guest memory**, not the ELF, so a patched instruction shows as patched. Needs our core (memory reads) and `pip install libazahar-py[disasm]`.
- ARM, Thumb or data: the ELF's `$a/$t/$d` marks; data prints as `.word 0x00125d70`. With no ELF: `thumb=`, else bit 0 of an int address, else the T bit when the address is the pc, else ARM. A branch or literal target that is a symbol is named in `text`.

**Call stack.** `backtrace(tid=None, *, limit=64) -> Tuple[Frame, ...]`, innermost first. `Frame(pc, function, file, line, how)`, frozen; `function`, `file`, `line` may be None. `tid` as in `regs`. Needs core lazpy.4. Works at any time, not only at a stop.
- `how` says how **this** frame was found: `"pc"` (the first), `"cfi"`, `"prologue"`, `"lr"`, `"scan"`. For frames after the first, `pc` is the return address; `function` and `line` are looked up at the call before it.
- The walk ends at a return address that is outside `.text` or does not follow a call, at a stack pointer that does not grow, or at `limit`. It never raises for a broken stack: it returns the frames so far.

**GDB.** `gdb_server(port=0) -> GdbServer`: listens on 127.0.0.1 only. `.port`; `.serve(*, wait=None) -> str`; `.close()` (safe twice); context manager. `python/libazahar` never starts GDB itself.
```python
with emu.gdb_server() as server:
    print("target remote 127.0.0.1:%d" % server.port)
    why = server.serve()        # blocks, in this thread, until the GDB session is over
```
- `serve` takes one client, then returns `"detached"`, `"killed"`, `"vanished"`, `"exited"`, `"crashed"`, or `"no_client"` when nobody came in `wait` seconds (None: for ever). It can be called again. **It runs in the caller's thread**, because the worker's client is not thread safe.
  Between `serve` calls nobody answers: a GDB that connects then waits and times out.
- While the guest runs, the script's own hooks run too: `on_frame` with `press()` is the way to play while GDB is connected.

| Odd case | What happens |
|---|---|
| no ELF | `disasm("name")`: `ArgumentError`, as today. `disasm(0x...)`: works, ARM unless told. `backtrace`: `how="scan"`, no names, **may list calls that already returned**. GDB: works; GDB has its own ELF |
| the ELF changed on disk since the boot | `ArgumentError` naming the file (size and time are kept at the boot; the file is read at the first `disasm` or `backtrace`) |
| no capstone | `ArgumentError("disasm needs capstone: pip install libazahar-py[disasm]")` at the call, not at the import |
| bytes that are no instruction; an unmapped page | `.word` / `.short`; the list ends there, `GuestMemoryError` only if the first address is unmapped |
| Thumb code | bit 0 is cleared before every lookup; the prologue reader knows 16-bit `push` and `sub sp`. Breakpoint kind 2 or 3 is accepted: the core drops bit 0 itself (P20 `lazpy_break` [C]) |
| an inlined function | `backtrace` names the function that holds the code (`hooks_frame` for `bp_frame`); `line` is the inlined line. GDB shows both |
| a C++ name | as in the ELF, not decoded |
| a frame left open by a stop | all three work. After `serve` the frame may still be open; the next `run` finishes it, as today |
| the guest exited | `disasm`, `backtrace`: `HostError` (closed). In `serve`: the client gets `W00`, `"exited"` |
| the guest crashed (`GuestError`) | the emulator stays open, so both calls still answer; the thread may not be the one that crashed [I]: use `tid`. In `serve`: a stop `T0b`, registers and memory can be read; the next resume gives `X0b`, `"crashed"`; no exception leaves `serve` |
| `HostTimeout`, `HostCrashed` in a run | `X09` to the client, our breakpoints forgotten, the exception leaves `serve` |
| several threads | GDB sees the threads of the app's process only (`threads()` also lists system modules). `vCont;s:<tid>` steps that thread, also when it is not on a core (step 3.4) |
| a second client while one is connected | accepted, gets `E.busy: another debugger is connected`, closed; the first one notices nothing |
| a client whose first byte is not `+`, `$`, `-` or 0x03 | closed. A web page can send HTTP to a local port; it must not reach the guest |
| the client vanishes | our breakpoints and watchpoints are removed, the guest stays where it is, `"vanished"` |
| detach; `kill` | the same with `"detached"`, `"killed"`. **`kill` does not close the emulator**: the script owns it |
| Ctrl-C in GDB while the guest runs | seen at the next look at the socket (every 10 frames): `T02`. The guest is then between two frames, often with no thread on core 0; the thread shown is the last stop's, else core 0's, else the app's lowest tid |
| Ctrl-C in the script | while waiting for GDB: `serve` cleans up and `KeyboardInterrupt` leaves it. While frames run: only `close()` is useful after it, as in phase 20 |
| the user's own breakpoints | stay, and stop the guest with a plain `T05`. GDB's `Z0` on the same address is OK and not owned, so `z0` or a detach never removes the user's |
| more than 64 breakpoints or 16 watchpoints together; a second watch at one start address with another length or kind | `E01`: GDB says it cannot insert it. The limits are the core's |
| a write into code | takes effect at the next resume (step 3.3) |
| freeze, recording | allowed. Freeze writes nothing into an open frame; a recording takes the frame when it completes |
| rewind (phase 21) | `serve` and `rewind` refuse each other with `StateError`. Phase 21 adds the one line |
| `gdb_server` or `serve` in a callback, or in a `Wireless` link | `StateError` |
| stock core | `NeedsLazpyCore` at `gdb_server`; the interpreter: `Z0` gives `E01` |

**The watch stop: accept and document, hide nothing.** With `Emulator(exact_watch=True)` a watch stops **before** the instruction, with memory already changed, and the next step runs it once more with the hook muted (P20 `lazpy_step`, `mute_first` [C]). That is just what GDB
on ARM expects: it steps once, then reads the value. Without `exact_watch` the stop comes some instructions later (`pc_exact` False); GDB still shows the right old and new values, but a later line. USING says: boot with `exact_watch=True` for `watch`. The note in item 2200 ("fires after") is true only for the default route.

## 2. New modules (interfaces the lanes share)
```python
# _code.py (S0): what the ELF says about code. No emulator. Reuses _sections, _slice, _cstring, _pick_table of elf.py; elf.py itself does not change.
class Function(NamedTuple): name: str; start: int; end: int; thumb: bool
class Code:
    def __init__(self, path: Path) -> None                      # ArgumentError names the path; every offset is checked: the file is untrusted
    def function_at(self, addr: int) -> Optional[Function]      # FUNC symbols by address, local ones too; size 0 ends at the next symbol
    def kind_at(self, addr: int) -> str                         # "arm", "thumb", "data" from $a/$t/$d; "arm" when there are none
    def label(self, addr: int) -> Optional[str]                 # "name" or "name+0x4"
    def section(self, name: str) -> Tuple[int, bytes]           # (address, bytes); (0, b"") when missing
# _lines.py (D):   class Lines(code): at(addr) -> Optional[Tuple[str, int]]
# _disasm.py (D):  disassemble(read, addr, count, code: Optional[Code], thumb: Optional[bool]) -> Tuple[Instruction, ...]
# _unwind.py (B):  walk(read, regs: Registers, code: Optional[Code], lines, limit) -> Tuple[Frame, ...]    # read(addr, n) -> bytes, raises GuestMemoryError
# _gdb_wire.py (G1): Framer (bytes in, packets out, acks), escape/unescape, TARGET_XML, pack_g(Registers), reg_index(gdb_number)
# _gdb.py (G1):    GdbServer(emu, port), Session(emu, sock), class Poll(_split.Cutter)
```

## 3. Steps
Tests go in `tests/python/`. The planted fault is made in the lane's worktree, seen red in its row, and undone; the report quotes both runs.

| Step | Lane | Work and anchor | Row | Planted fault |
|---|---|---|---|---|
| 0.1 | S0 | `_code.py` as above. `elf.py` drops the mapping symbols (`_MAPPING`) and names with two addresses, so this module reads the table itself | U1 | bit 0 of a Thumb symbol kept |
| 1.1 | D | `_lines.py`: `.debug_line` versions 2 to 5. The test app has 73 tables of version 3 and 9 of version 5 [C]; v5 file names are in `.debug_line_str` and count from 0. Values are linked: `.rel.*` is ignored. Skip sequences outside `.text` | U1 | v5 file index counted from 1 |
| 1.2 | D | `_disasm.py`; capstone is imported in the call (`import capstone` in a function, as numpy at EMU:277) | U2 | ignore `$d` |
| 2.1 | B | `_unwind.py`, CFI: CIE v1, follow each FDE's own CIE, code alignment 1 or 2 per CIE, skip FDEs outside `.text` (about half start at 0), the 10 opcodes of `unwind-tables.md`; `restore_state` restores the CFA rule too; VFP registers parsed and ignored. Carry r4-r11 from frame to frame (`archive_rename` has its CFA in r11 [C]) | U3 | `restore_state` without the CFA |
| 2.2 | B | The prologue reader, for a function with no FDE **or an FDE with no rules** (11 libctru svc stubs push but have an empty one [C]). Read from the function's start to pc; add up `push`, `stmdb sp!`, `str/strd [sp,#-n]!`, `vpush`, `sub sp,#n`; note where lr went. An `add sp`/`pop` that leads to a return is undone after that return, because code after it belongs to the path before it. **Tried in a throw-away script: it agrees with the CFI at 1,338 of 1,349 return addresses of the test app; the other 11 are all `archive_rename` [C]** | U3 | ignore `sub sp` |
| 2.3 | B | lr of a register is used only for the first frame, and only where nothing pushed it. `follows_call(addr)`: ARM `bl`/`blx`, Thumb `bl`/`blx`; it ends the walk for every kind. It is what stops at `main`: crt0 loads lr by hand, so `main` returns to the first byte of `__ctru_exit` [C] | U4 | no such check |
| 2.4 | B | The scan, with no ELF: words from sp up, at most 16 KB or the end of the mapped range, kept when `follows_call` | U4 | keep every word that points into code |
| 3.1 | G1 | `_gdb_wire.py`. `g` = 200 bytes: r0-r12, sp, lr, pc, cpsr, d0-d15 (`vfp` words 0-31, low word first), fpscr. GDB number → `set_reg` index: 0-15 same, 16 → 16, 17-32 → two words from 17, 33 → 81 (EMU:1255 [C]). The XML is the one of `gdb-packets.md` | U5 | `}` escape not undone |
| 3.2 | G1 | `Session`: the packets of the short list in `gdb-packets.md`; an empty reply for all others. `m` at most 0x2000 bytes; any `GuestMemoryError` → `E01`. Every non-resume answer within 2 s | U6 | `Z0` answered empty |
| 3.3 | G1 | **Breakpoints:** `Z`/`z` only change a wanted set. The difference to the core's list is applied **at `c`, not at a step**: a step skips breakpoints anyway [C], and so GDB's own `z0`, step, `Z0`, continue changes nothing in the core. Watchpoints are applied at both. Own only what was not already in `emu.breakpoints`. **Code writes:** any `M`/`X` sets a flag; at the next resume one `_debug_request("break", (AZH_DBG_DEL, 0))` clears the translated code on every core. A DEL clears also when the address is not listed, and so does an ADD of a new one (P20 [C]): this answers the open question, and no stray breakpoint is needed | U6 | apply at each packet; then, no DEL |
| 3.4 | G1 | **Stepping one thread:** if it is the stopped or core 0's current thread, `emu.step(1)`. On `"thread_switch"` (an svc that blocks), or if the thread is on no core: a temporary breakpoint at its saved pc (`threads()`), run until **that** tid hits it, then step only if no step was done yet. Another breakpoint on the way is reported instead. No free slot of 64: report the switch as it is. `vCont;r`: repeat until pc leaves the range, look at the socket every 200 steps | U6, V2 | report the switch |
| 3.5 | G1 | `Poll(Cutter)`, `order` 70, `next_cut` = the next multiple of 10 (about 1 % of a light frame's time; 0.3 s at 30 ms a frame): 0x03 or a dead client → `request_stop(emu, "interrupt")`; a second client → busy. Attached only while the guest runs. `serve` calls `emu.run(...)` again until something stops it. While stopped: `select` with a 0.5 s limit, so that Ctrl-C works on Windows [I]. Socket: exclusive bind on Windows, no address reuse | U7, V3 | look at the listener only while stopped |
| 3.6 | G1 | Ends: the odd-case table; one `finally` that removes what we own and detaches the cutter | U7 | remove with `clear()` |
| 4.1 | main | The wiring (section 4) | the fast suite | - |
| 5.1 | G2 | `test_p22_live.py`: V1 to V3; fix what they show in `_gdb.py`, `_unwind.py`. Delete `tests/p19_codewrite.py`: V2 has its proof | V1-V3 | V1: walk from the saved pc of the wrong thread. V2: no DEL. V3: never call `request_stop` |

## 4. Lanes
S0 is about 40 calls; then **D, B and G1 side by side**, each about 100 calls, each in its own worktree. **S0, D, B and G1 can start now, beside phase 20:** they touch new files only and boot nothing.

| Lane | May touch (nothing else) | Waits for |
|---|---|---|
| S0 code map | `_code.py`, `test_p22_code.py` | nothing |
| D disassembly, lines | `_lines.py`, `_disasm.py`, `test_p22_disasm.py`, U1's line half in `test_p22_lines.py` | S0; capstone on the Mac (section 6) |
| B call stack | `_unwind.py`, `test_p22_unwind.py` | S0 |
| G1 GDB server | `_gdb_wire.py`, `_gdb.py`, `test_p22_gdb.py`, `tests/data/gdb-main.txt` | nothing; it writes against the `Cutter` text and a fake emulator of its own. Once phase 20's S0 is merged it imports the real base class |
| wiring | main session | phase 20 merged (it owns `emulator.py`), D, B, G1 |
| G2 live rows | `test_p22_live.py`, `_gdb.py`, `_unwind.py`, `tests/p19_codewrite.py` (delete) | the wiring; the Mac outside phase 19's timing window |

**The main session wires, at the merge:** in `emulator.py` three one-line methods that import late (`disasm`, `backtrace`, `gdb_server`), the class defaults `_elf_file = None` and `_code = None`, the path, size and time of the ELF kept in `_load_symbols` (EMU:523), and `_code_map()`, which makes `Code` once.
Also `__init__.py` (`Instruction`, `Frame`, `GdbServer`), `pyproject.toml` (`disasm = ["capstone"]`, beside numpy at :13), the skip lists, `docs/storage/in-use.tsv`, `mkmap`, status files. Early lanes leave alone every file that `phase-20.md` section 4 names.

## 5. Test plan
Guy's rule (2026-12-24): each test is necessary, the set is minimal, and it starts from the quickest state. App = `build/testapp.3dsx` and `build/testapp.elf`; addresses always come from the ELF's symbols, never typed in.

**Without a boot.** U1 to U4 need the built ELF, and U1 and U3 devkitARM's tools as the judge; where they are missing the row is an allowed skip. Mac only: pure Python, the same on Windows. U5 to U7 also run on the PC (sockets).

| # | Only this row proves | Input | Checked by | Pass |
|---|---|---|---|---|
| U1 | names and lines are right, for ARM, Thumb, DWARF 3 and 5 | each function's start and each return address minus 1 in `testapp.elf` | one `addr2line -f` call | the same line everywhere; the same function where nothing is inlined |
| U2 | code, literals, Thumb and patched bytes are told apart; the error without capstone | `bp_target` (8 instructions, 1 literal), `bp_thumb`; a fake memory with one word changed; the module name set to None | `objdump -d` for addresses and sizes; the texts of the changed word and the literal | equal; the error names the extra |
| U3 | both unwinders agree with the toolchain | every row of `readelf --debug-dump=frames-interp`; then the prologue reader at every return address in functions with rules | direct comparison | CFI: all equal. Prologue: all equal but `archive_rename` |
| U4 | where a walk ends, and the scan | a made stack over the ELF's bytes: a real return address, a word into code that follows no call, a Thumb one, `__ctru_exit`; with and without the ELF | the list of frames | only the real ones; nothing raised on an unmapped stack |
| U5 | framing | a packet cut over three reads, a bad checksum, an escaped `X`, acks on and off; `pack_g` of numbered registers | bytes | `-` for the bad one; 200 bytes in order |
| U6 | the answers GDB 14.1 needs, and what reaches the core | the recorded session `runs/p19/gdb/logs/main.wire.log` (36 KB), GDB's side only, cut to connect, three breakpoint stops, a step over one, `next`, an `X` write, detach; plus five typed packets: `vCont;s` on another thread and into a thread switch, `Z2`, `z2`, `Z0` with the list full | the replies; the fake emulator's list of calls | no needed packet is empty; over the three stops each breakpoint is added once; one DEL after the write; the step waits for its own thread |
| U7 | every end leaves the user's things alone | a real socket and a fake emulator with one user breakpoint: detach, kill, vanish, 0x03, second client, `GET /`, guest exit, `GuestError` | one table: `serve`'s answer, last packet, `emu.breakpoints` | as the odd-case table; the user's breakpoint is still there |

**With a boot.** A boot takes a second or two, a frame about 1 ms, so walking to frame 120 is cheaper than loading a state.

| # | Only this row proves | Start and steps | Cost | Machines | Pass |
|---|---|---|---|---|---|
| V1 | the walk works on a real stack: compiled code, hand-written Thumb, newlib, a thread that waits in an svc | control `bp=1`; breakpoints on `bp_target`, `bp_thumb_leaf`, then `_svfprintf_r`; `backtrace()` at each stop, and once `backtrace(tid)` of the thread that waits below `aptEventHandler`; `disasm()` at the first stop | 1 boot, 121 frames | Mac | `bp_target, hooks_frame, run_hooks, main`; `bp_thumb_leaf, bp_thumb, hooks_frame, ...`; `_svfprintf_r, snprintf, record_fmt_bp, hooks_frame, run_hooks, main`; `aptEventHandler` is in the list; the first instruction is at the pc |
| V2 | the real GDB drives the real core | control `bp=2, watch=1`, `exact_watch=True`; `gdb -batch` with a script: stop twice at `bp_core1`, write `#100` over `#1` at `bp_core1+8`, continue to the next stop, read `g_core1_counter` before and after; `break bp_target`, `bt`; `break bp_thumb_leaf`; `stepi` over the `svc` below `bp_svc_site`; `watch watch_word`; detach. GDB is a child process, ended after 60 s | 1 boot, about 160 frames | Mac; PC if its devkitARM has GDB | the counter grew by x + 100; GDB's `bt` names `bp_target`, `bp_frame`, `hooks_frame`, `main`; after the `stepi` the same thread, 4 bytes on; new value 0xC0FFEE96 with the storing line; `"detached"` |
| V3 | the splitter, the socket and the core together, with no GDB installed | **the same boot**, after V2 (or alone where GDB is missing): a small client in the test connects, `vCont;c`, 0x03, `g`, then drops the connection | up to 200 frames | Mac, PC | `T02` within 1 s; pc is a mapped address; `"vanished"`; `run(10)` then ends with `"frames"` |

**Size.** 7 rows without a boot; 3 live rows, **2 boots and about 480 frames on the Mac, 1 boot and about 360 on the PC.** Too narrow? C++ is not walked live: its functions have the same tables, and U3 covers the opcodes; other GDB versions, GUI front ends (`-i=mi`) and a second
app are not tried, and USING names GDB 14.1. Overkill? U6 and V2 both speak the protocol, but only U6 sees the calls to the core and only V2 sees a real stop. Too edge-heavy? The ends share one table on a fake; the boots go to break, back trace, step, watch, patch and Ctrl-C.
Freeze and recording beside GDB get no row: phase 20's rows prove the order of cutters and the open frame.

## 6. Docs, gates, hours, risks, choices
**Docs:** `docs/USING.md`: new sections 12k disassembly, 12l call stack, 12m GDB (12h to 12j are phase 20's), additions to 1 (the extra), 12d (after a write into code from a script, add and remove a breakpoint), 20 (new names); `STATUS.md`; the next file in `docs/release-notes/`; `docs/research/unwind-tables.md` (the
measured agreement of step 2.2); item 2200's watch note. Say plainly: a scan can list old calls; an uninitialised or broken stack gives a short list; `serve` blocks; Ctrl-C lands between frames; time in the guest stands still while GDB waits; no speed or timing claim.

**Gates** (commands and locks: `docs/map/runners.md`). Each lane runs its own rows and the old **fast** tests of files it touched. The full old suite runs **once**, on the merged branch:
- Mac: `make && make build/mic-gate`; under `sh tools/maclock.sh wait p22`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`.
- PC, under the shared lock, in its lane folder: `sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -m "not slow"`, then `test_p22_live.py`; GDB from `C:\devkitPro-r67.1`. `tools/skips_check.py` on the junit files.
- Docs and records: `python3 -I tools/docs_check.py`; `python3 -I tools/mkmap.py && python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`.

**Hours:** 11 to 14 (roadmap: 11 to 15; phase 10 took 11.14 and phase 11 took 15.08 in `docs/hours.tsv` [C]): S0 0.5, D 1.5, B 2, G1 3, wiring 0.5, G2 2, gates, docs and as-built review 2 to 4. The split per lane is a guess [I].

**Risks and open points**
1. OPEN: capstone is not installed on the Mac [C: the import fails], and on the PC it was not looked at. Lane D needs one `pip install capstone` there; the main session does it, or asks Guy. Without it only U2 waits.
2. OPEN: does the PC's devkitARM r67.1 have `arm-none-eabi-gdb`? Look once before G2. If not, V2 is an allowed skip there and V3 is the Windows proof.
3. One `run` takes at most 100,000,000 frames (EMU:31 [C]); `serve` loops, so a longer session goes on.
4. A temporary breakpoint at the pc after an `svc` must fire when the thread wakes up [I]. V2's `stepi` shows it. If it does not, report the thread switch to GDB and say so in USING.
5. GDB after a stop at a breakpoint it has just taken out for a step (another core's thread): it should treat it as a hit [I].
6. The prologue reader is measured on code the compiler made from C with unwind data; newlib is built with other options. V1's `_svfprintf_r` row is its only real check; `snprintf` there has two pushes and a `sub sp` [C].
7. V2 proves the cache clear only if the plain write would fail: its planted fault must be seen red. Two stops come before the write so that the code after the breakpoint is already translated.

**Choices Guy may flip** (the first is what gets built)
1. `serve()` blocks the script. Or a background thread, which needs a lock around every call to the worker.
2. A watch stop is what the core gives, and USING recommends `exact_watch=True`. Or `gdb_server` refuses `watch` without it.
3. GDB and rewind refuse each other. Or `back()` works while GDB is connected, which leaves GDB with old registers.
4. `kill` in GDB ends the session, not the emulator. Or it closes the emulator.
5. Only the app's threads are listed. Or also the system modules'.
6. `Frame` has `file` beside the roadmap's `line`. Or only `line`.
7. The PC runs no call stack or disassembly live row. Or V1 there too: one more boot.
