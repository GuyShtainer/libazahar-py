# Phase 22 as-built review (laz-2200)

Change: `git diff p20...p22` at 5438193a. Read only; no emulator, no build, nothing on the PC. "Reproduced" means a
snippet run against the code (real modules, typed inputs, or the tests' fake emulator). "Read" means from the code only.

## Verdict: merge with fixes

No blocker. The GDB session logic, the framing and the call stack's "certain" flag held up. The faults are at the edges:
ELF files that are damaged or packed, four sentences of the guide, and error paths that no test covers.

## BLOCKER

None.

## SHOULD

**S1. Both examples of the guide fail on their first line.** `docs/USING.md:1172` and `:1196` leave out `workdir`.
- Fails: `TypeError: Emulator.__init__() missing 1 required positional argument: 'workdir'`. Reproduced.
- Change: `Emulator("app.3dsx", "runs/stack", elf="app.elf")` and `Emulator("app.3dsx", "runs/gdb", elf="app.elf",
  exact_watch=True)`.

**S2. One line table that cannot be read takes the whole call stack away.** `_lines.py:105`, `_code.py:101`,
`_unwind.py:611`.
- Fails: an ELF with compressed debug sections (`-gz`, or `objcopy --compress-debug-sections`) is a healthy file, but
  `_load_sections` ignores the section flags. `backtrace()` then raises `damaged .debug_line: a unit ends in the middle
  of a value`, and the unwind rules are lost without a word (0 functions with rules instead of 306). Reproduced with a
  compressed copy of the test app's ELF. A bad unit anywhere in `.debug_line`, also one for code outside `.text`, does
  the same (4 of 622 randomly damaged ELFs ended so).
- Change: in `_load_sections`, when `_flags & 0x800`, unpack the section: a 12-byte header (type 1 is zlib, size), then
  `zlib.decompressobj().decompress(data, size)`; another type or a zlib error is an `ArgumentError` that names the
  section. In `_sequences`, skip a unit that raises `_Damaged` and go on at `end`; the frames then have no line. Raise
  only when the unit lengths themselves are broken.

**S3. A small damaged ELF can take all memory.** `_unwind.py:104-154`.
- Fails: the CIE's program is run again for every FDE, and every advance stores a row. Time and memory grow with the
  product. Reproduced: 2.8 KB of `.debug_frame` 0.08 s; 8.4 KB 1.9 s; 14 KB 6.3 s and 488 MB. A 28 KB input was still
  running after two minutes and I stopped it.
- Change: run a CIE's program once in `_parse_cie` and keep only its end state (CFA register, offset, saved registers);
  refuse a CIE whose program advances. In `_run_program`, raise `ValueError` when the location passes `start + size`.
  An FDE's rows are then bounded by its own bytes.

**S4. Two smaller cases of the same kind.**
- `_unwind.py:84` `_Cursor.uleb` has no length limit, while `_lines._leb` stops at 70 bits. 200 KB of `0xff` takes
  2.6 s, 100 KB 0.7 s. Reproduced. Change: `raise ValueError` at `shift >= 70`.
- `_lines.py:218,228` joins directory and name for every file entry. A 60 KB table (one 20,000-character directory, 8,000
  files) takes 153 MB, a 30 KB one 38 MB. Reproduced. Change: keep `(directory, name)` and join in `at`.

**S5. "Ctrl-C is seen within about 0.3 s" is not true when the scene gets slower.** `_gdb.py:607-609`, `USING.md:1208`.
- Fails: the distance between looks only grows. After quick frames it is 160; at 30 ms a frame each look then comes 4.8 s
  after the last, until the run ends. Reproduced with `Poll` and a faked clock (8 quick parts, then 6 slow ones, all 4.8 s).
- Change: in `part_done`, when the part took `QUICK_PART_S` or more, set `self._distance = max(FIRST_CUT,
  int(self._distance * QUICK_PART_S / took))`. The guide: "usually within about 0.3 s; the first look after a scene gets
  slower can take a few seconds".

**S6. "`backtrace` works at any time, for any thread" claims too much.** `USING.md:1185`, `emulator.py:1509`.
- Fails: with `tid=None` it calls `regs(None)`, which is an `ArgumentError` when core 0 has no current thread. The plan
  itself (step 3.5's table) says this is often so between two frames, which is where every `run(n)` ends and where every
  callback runs. `disasm()` without a target fails the same way. Read (core patch 0020 gives -2; `_gdb._regs_tid` and
  `disasm` both handle it); not run on a real core.
- Change: say in both places: "After a run that ended on its frame count there may be no current thread: then give a tid from
  `emu.threads()`." Lane G2's live rows should include `backtrace()` after a plain `run(60)`.

**S7. With the wrong ELF the names are wrong and still "certain".** `_unwind.py:616-619`.
- Fails: frames are read from the ELF's code and never compared with the guest's. With guest code that shares no byte with
  the ELF I still got `svcSleepThread:85` and `main:336`, both `guessed=False`. Reproduced. A user gets here with an ELF
  that is one build older than the `.3dsx`. The "changed since the boot" check does not see that.
- Change: in `_walk_code`, compare the instruction bytes at the pc (4 bytes, when in `.text`) with `read(pc & ~3, 4)`; when
  they differ, mark every frame guessed. One line in 12k: "The ELF must be the one of this build."

**S8. The skip list lacks a file.** `tests/data/allowed-skips/fast.txt:61-64`.
- Fails: `test_p22_api.py` uses the `elf_path` fixture. Without the test app's ELF, `skips_check.py --list fast` prints
  `NOT ALLOWED` for two of its tests and exits 1. Reproduced.
- Change: add `test_p22_api.py::* => ^build/testapp\.elf missing: run make testapp`.

**S9. The error paths of the server have no test.** `tests/python/test_p22_gdb.py`.
- I changed a copy of `_gdb.py` 13 ways and ran the file. These seven left all 20 tests green:
  the `X09` answer removed; `dead` never set (cleanup talks to a dead worker); Ctrl-C in the script not marking `dead`;
  the interpreter not noticed (`jit` stays True, so `Z0` gets OK); `serve(wait=)` never returning `"no_client"`; a range
  step that never looks at the socket; `LAST_CUT` of 1,000,000.
- Change, four short tests: (a) `run` raises `HostTimeout`: GDB gets `X09`, the error leaves `serve`, no list call after
  it; (b) `_debug_request` refuses as the interpreter does: `Z0` gets `E01`; (c) `serve(wait=0.05)` returns
  `"no_client"`; (d) `Poll` alone with a faked clock: grows when quick, capped at 160, shrinks when slow (covers S5).

## NIT

- **N1.** `USING.md:1176`: the comment shows `bl #0x11121c <svcSleepThread>`; the code prints `bl 0x11121c <...>`, no `#`.
  Reproduced.
- **N2.** `USING.md:1207`: "`watch` needs `exact_watch=True`; without it the stop comes a few instructions late" says two
  things. Write "`watch` stops at the exact instruction only with ...".
- **N3.** `_gdb.py:453`: Ctrl-C in the script during any packet sets `dead`, also when the worker is fine, so GDB's
  breakpoints stay in `emu.breakpoints`. Reproduced (Ctrl-C raised in an `m` packet: `0x100100` left). Change: on
  `KeyboardInterrupt` set `dead` only when `emu._client.reply_pending`. Say in 12l, as 12h does, that after a Ctrl-C while
  the guest runs only `close()` is useful.
- **N4.** `_gdb.py:389`: a breakpoint your script adds at an address GDB already holds is removed at the detach. "Yours stay"
  is then wrong. Reproduced. One sentence in 12l is enough.
- **N5.** `_gdb.py:41`: `RUN_FRAMES` is 100 million and the part loop keeps one result per part until the run ends: 360 bytes
  each (measured). With `on_frame(every=1)` that is about 80 MB an hour at 60 frames a second. A recording with sound also
  keeps the whole capture until the next stop. `_continue` loops anyway, so 100,000 costs nothing.
- **N6.** `emu.close()` leaves the server's port open until `server.close()`. Read. One word in 12l, or close it from `_close`.
- **N7.** `_gdb.py:281`: with no threads `qfThreadInfo` answers a bare `m`; `l` is right. Reproduced.
- **N8.** `serve(wait=float("nan"))` waits for ever; a text gives a bare `TypeError`. Reproduced. Check it as other times are.
- **N9.** `_gdb.py:307`: `code_written` is set after the write. A write that fails halfway leaves stale translated code. Read.
  Set it first.
- **N10.** `_unwind.py:96`: CIE versions 3 and 4 (clang, Rust) are left out silently and the prologue reader takes over. Read.
  One line in 12k.

## Tests that can go

- `test_p22_unwind.py:103`: five rows of one path (`bx lr` after a push). Keep one Thumb or ARM row for each decoder.
- `test_p22_code.py:131` `test_kind_at_tells_data_arm_and_thumb`: `test_u2_code_literals_thumb_and_patched_bytes` goes
  through the same marks and checks what the user sees.
- `test_every_end`, "kill": the same path as "detach" but for one word. It can be one line in the recorded session.
- The fake emulator repeats the part loop of `_split.run`. `Poll` under the real loop is proven only by the live rows, so
  G2's Ctrl-C and closed-client rows must stay.

## Checked and found right

- Listens on 127.0.0.1 only, nothing in the arguments changes that. A web page's request and a silent client are dropped
  and the next one is served.
- Split and joined packets, a bad checksum, a resend after NAK, 0x03 inside data, a packet that is too long.
- A second client is told "busy", both while the guest stands and while it runs; the first one notices nothing.
- Detach, kill, vanish, `stop_run`, a guest crash and a hook that raises all leave the user's own breakpoints as they
  were and take GDB's out (N3 and N4 are the exceptions). After a guest exit the emulator is closed, as documented.
- A host that dies or times out: GDB gets `X09`, the error leaves `serve`, nothing more is sent. Reproduced with a typed `HostTimeout`; see S9 for the test.
- Callbacks: `gdb_server` and `serve` are refused inside one; `backtrace` and `disasm` are allowed and change nothing;
  freeze, recording and hooks run in the order given in `_split.py`; `close()` in a hook ends the session with `W00`.
- Call stack: 4,000 random stacks and registers with the real ELF, and 1,000 without: no exception, no loop, at most
  0.13 s, and no frame after the first was called certain. A frame after the first needs a real call before its return
  address, and the stack pointer must grow. `lr` is used for the first frame only.
- Damaged ELFs: 622 random ones gave `ArgumentError` or a short list, never another library's exception.
- Disassembly: the mode is chosen in the documented order; data inside code is shown as `.word`, `.short` or `.byte`; the
  list ends at unmapped memory; the message without capstone names the extra.
- Names, defaults and return words of 12k and 12l match the code, apart from S1, S5, S6, N1 and N2.

## Not checked

A real core and a real GDB (lane G2's rows), Windows sockets, the two-core timing of `vCont;r` over a spin loop, C++ and
clang ELFs, and any ELF but the test app's.
