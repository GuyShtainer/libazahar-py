# Phase 22 plan: adversarial review (laz-2200)

Reviewed: `docs/plans/phase-22.md` Rev 1, against main 4f3e6738 and branch `p20` 9e7bafaf. Read only: no build, no emulator, nothing on the PC.
`PLAN:n` = line of `docs/plans/phase-22.md`; `P20P:n` = line of `core/patches/0020-lazpy-debug.patch`; `EMU:n` = `python/libazahar/emulator.py`.
**[C]** = checked by reading or by a static script over `build/testapp.elf`; **[I]** = inferred, not run.

**Verdict: GO WITH CHANGES.** 2 blockers (both are text changes to the plan), 14 SHOULD, 7 NIT. The design holds; no core patch or host change is needed.

## BLOCKER

**B1. Step 3.4 can step the wrong thread (PLAN:96).** The plan calls `emu.step(1)` when the wanted thread "is the stopped or core 0's current thread". The core's `PickStepTarget` (P20P:1099-1112) always takes the last stop's thread while that thread is current on its core [C].
After a stop on core 1 (`bp_core1`, whose thread stays current for 3 frames), a request for core 0's current thread therefore steps the core-1 thread, and GDB is told the wrong one moved.
*Change:* "call `emu.step(1)` only when `emu.regs().tid == tid` (the core uses the same rule there, P20P:1391-1403; an error there means no thread); every other case takes the temporary breakpoint." U6's fake emulator must follow the same rule, and U6 gets a typed `vCont;s` for core 0's thread after a core-1 stop.

**B2. V2's script order cannot run (PLAN:137).** `bp_frame` runs once, at frame 120, in the order `bp_target`, `bp_svc_site`, `bp_thumb` (`testapp/source/hooks.c:166-172`) [C]. The plan breaks at `bp_thumb_leaf` first and only then steps over the svc below `bp_svc_site`, which has already passed.
*Change:* the order is: `bp_core1` twice, patch, third stop, **delete that breakpoint** (else it stops every 10 frames); `bp_target` + `bt`; `bp_svc_site` + `stepi` to and over the svc; `bp_thumb_leaf`; `watch watch_word`; detach.

## SHOULD

**S1. The prologue reader gives a confident wrong frame at some first pcs (PLAN:90).** A static script followed every branch in the test app's ARM functions and compared the true stack depth and lr place with the plan's straight-line rule [C]:

| ARM functions | return addresses equal | every reachable instruction equal |
|---|---|---|
| no FDE (122, mostly newlib) | 449 of 449 | 13,316 of 13,416 |
| FDE without rules (129) | 2 of 2 | 1,082 of 1,082 |

So the rule is right for every frame after the first. For the **first** frame it is wrong at 100 instructions in 17 functions (`strchr` 41, `memcpy` 11, `memchr` 10, `memset` 7, ...): the early exit jumps there before the push, but the text comes after a return. The frame is then marked "prologue" and is wrong.
*Change:* follow the branches from the function's start to pc, not the straight line (the script met no pc with two different depths); use the straight line only where no path is found, for example behind a jump table. Limits: script and rule share one instruction decoder, and jump-table targets were given the depth at the jump; the script stopped early in 5 newlib or crt functions at an sp instruction it did not know. Thumb was not compared.

**S2. The newlib claim needs its own row (PLAN:126, PLAN:136, PLAN:161).** The 1,338 of 1,349 figure covers only functions that have rules; no newlib function was in it. V1 stops at the first instruction of `_svfprintf_r`, so its big prologue (`push`, `vpush {d8-d9}`, `sub sp, #740`) is never walked: frame 1 comes from lr.
*Change:* at that stop add a breakpoint on `_localeconv_r` (called unconditionally at `_svfprintf_r+0x1c` [C]) and walk there; same boot. Add to U3: a few typed pcs in `memcpy` and `strchr` early exits. Put the S1 table into `unwind-tables.md` and correct risk 6.

**S3. Unknown writes to sp must end the reader (PLAN:90).** `ldm sp, {...}` without `!` is harmless, but `mov sp`, `ldr sp` (`__ctru_exit`) and `sub sp, sp, rN` are not in the list. *Change:* "an sp write the reader does not know ends the walk; it never guesses past it".

**S4. U6's input does not hold what the plan says (PLAN:129).** `main.wire.log` has one breakpoint (`Z0` only at one address), two watch stops, one Ctrl-C, an `X`, `next` ranges and a detach, not three breakpoint stops, so "each breakpoint is added once over three stops" is not exercised [C]. It is a rendered log (the `X` payload shown as hex), and `runs/` is git-ignored.
*Change:* take the breakpoint part from `next.wire.log` (5 `vCont;c`, 13 `Z0`), or type the packets; commit the converted bytes as `tests/data/gdb-main.txt`.

**S5. Thread ids are hex on the wire (PLAN:46, PLAN:96).** Every recorded session has thread 1 only, so a decimal/hex mix-up passes U6. *Change:* say it, and use a tid of at least 0x10 in the typed packets.

**S6. How the app's process is found is not said (PLAN:46).** `threads()` gives `pid`, and 0xFFFFFFFF means no owner. *Change:* use the live test's rule (`tests/python/test_threads_live.py`: the lowest tid whose pc is in the ELF's `.text`; its pid is the app's); without an ELF, the pid of the thread `regs()` reads, and list all threads if that fails.

**S7. Watch stop address (PLAN:54, PLAN:95).** The core reports the address of the access (P20P:1127-1156), which can lie below the watched range (a word store over a watched byte). GDB matches a stop to its watch by address and would show a bare SIGTRAP [I]. *Change:* answer with the first watched byte of the overlap; a watch that is only the user's gives a plain `T05`.

**S8. Errors for `Z0`, `Z2` to `Z4` come too late (PLAN:54, PLAN:95).** The core's list changes only at the resume, but a full list or an unmapped page (P20P:1207-1212) is known only then, after GDB was told OK. *Change:* check at the packet: count GDB's and the user's together, same start address, one read of the range; `E01` there. At the resume, remove before adding.

**S9. The interpreter makes the code-write DEL raise (PLAN:95, PLAN:59).** Without the JIT `lazpy_break` refuses (P20P:1272-1274), so the DEL after an `M` would raise out of `serve`. *Change:* try the DEL of address 0 once when `serve` starts; refused = interpreter: `Z0` gives `E01` and no DEL is sent later.

**S10. A range step runs over breakpoints (PLAN:96).** Core steps skip breakpoints (P20P:694-697), so `vCont;r` passes one inside the range silently. *Change:* also end the range when pc is in the wanted set or in `emu.breakpoints`, and on a watch stop, a thread switch or another thread's breakpoint.

**S11. Ways `run` ends that the table lacks (PLAN:33-59, PLAN:97, PLAN:130).** Missing: `"callback"` (the user's `stop_run()` in `on_frame`), `close()` inside a hook, and an exception from a hook. `request_stop` also keeps the **first** reason, so a `stop_run()` at order 60 hides Poll's interrupt at order 70 (`p20:_split.py`) [C].
*Change:* add rows: callback = a plain stop reply; closed = `W00`, `"exited"`; exception = clean up, close the socket, let it leave `serve`. Poll remembers its own 0x03. Add the callback end to U7's table.

**S12. An idle or bad client can hold the server (PLAN:47-49, PLAN:97).** `wait` covers only the accept. A client that connects and sends nothing holds the one place for ever, and the real GDB gets `E.busy`. The Framer's buffer has no limit.
*Change:* no first byte within 5 s = closed, and `serve` keeps waiting; an unfinished packet longer than PacketSize = closed; a client that is gone before its first byte does not end `serve`. The address is right (127.0.0.1 only, HTTP refused), but there is no login: USING must say that any program or user on this computer can connect and then read and write the guest's memory and registers (no host files).

**S13. V3's planted fault hangs instead of going red (PLAN:100, PLAN:138).** With `request_stop` never called, the dropped connection is not acted on either, so `serve` never returns. *Change:* write a hard limit into V2 and V3, for example a timer that kills the test's own worker after 60 s, and name the resulting failure as the expected red.

**S14. Bit 0 of a user's breakpoint (PLAN:39, PLAN:53).** `emu.breakpoints` keeps an odd address as given while the core clears bit 0 (P20P:1275) [C]. GDB's `Z0` at the even address then looks not owned by the user, and its removal deletes the user's breakpoint in the core. *Change:* compare with bit 0 cleared; make U7's user breakpoint an odd address.

## NIT

- **N1 (PLAN:94).** `vCont?` must list `c;C;s;S` or GDB stops using `vCont` [I]; `gdb-packets.md:34` has the full list, but the short list the plan points at (:192) names only c, s and r. After a `T0b` stop GDB sends `C0b`/`S0b`: accept them and ignore the signal.
- **N2 (PLAN:96).** A thread that ends during its own step never reaches the temporary breakpoint: if its tid is gone from `threads()`, report the stop on the current thread. A 0x03 that arrives while stopped is dropped.
- **N3 (PLAN:97).** "No address reuse": on the Mac a fixed port is refused right after a session ("Address already in use"); with `SO_REUSEADDR` it binds [C, small socket test]. Set it on POSIX; keep the exclusive bind on Windows.
- **N4 (PLAN:20).** A "cfi" frame after a "prologue" or "scan" frame is only as sure as that one: one line in USING.
- **N5 (PLAN:97).** Each 10-frame part writes one `batch` line to `host.log`; at 1 ms a frame that is about 40 MB an hour during a long `continue` [I]. Say it, or let the cut distance grow.
- **N6 (PLAN:103, PLAN:110).** Main has no `_split.py`. Branch all four lanes from `p20`, so G1 imports the real `Cutter` now.
- **N7 (PLAN:124).** Name how "nothing is inlined" is decided (`addr2line -i` prints one entry), so U1 cannot skip its failures.

## The brief's questions

1. **Anchors.** EMU:523, 681, 1255, 1271 and the register index map are right [C]. Cutter order 70, the reason `"interrupt"` and the `StateError` in a Wireless link match `p20`. No clash with freeze or hooks beyond S11. In `p20`, `_split.run` still raises `NotImplementedError` (lane L1), so the wiring and G2 really do wait for phase 20.
2. **Protocol.** The 200-byte `g`, stops, detach and the cache clear by a DEL of an unlisted address (P20P:1271-1296, `host/dbg.c`) are right. Gaps: B1, S5, S7, S8, S10, N1.
3. **Call stack.** Yes, a wrong frame marked "prologue" is possible (S1). Scan frames are marked. The newlib claim had no measurement; S1's table is one.
4. **Safety.** Loopback only; S12.
5. **Pass rules.** V3's fault hangs (S13); U6 passes on a wrong-thread step, on decimal tids and on repeated adds (B1, S4, S5). V2's "no DEL" fault is sound by the code: two stops translate the code first, and no list change falls between the write and the resume. The other faults turn their rows red by reading.
6. **Size.** Close to minimal. **Cut candidate:** V2 on the PC. It runs no code of ours that U5 to U7 and V3 do not run there, and it removes open point 2; but the roadmap's exit gate (`roadmap-2.md:216`) names GDB on Windows, so cutting it changes that gate. On the Mac both boots stay: V1 and V2 each need the single frame 120. Missing inputs, all inside existing rows: B1 (U6), S2 (V1, U3), S5 (U6), S11 and S14 (U7).
7. **Lanes.** No two parallel lanes share a file; G2 edits `_gdb.py` and `_unwind.py` only after G1 and B are merged. S0 can start now, then D, B and G1 (D's U2 waits for capstone).
8. **Open points.** (1) capstone is missing on the Mac: confirmed. (2) Not settled: nothing on the PC was allowed. (4) By the code the breakpoint after an svc fires on wake-up: an ADD clears every core's code, and the hook sits on the first instruction of the block at that pc (P20P:41-44, 104-130) [I until V2]. (5) The host reports it as a breakpoint (`host/dbg.c`, `step_result`); how GDB takes it is [I]. (6) Replaced by S1 and S2. (7) Sound, see 5. (3) needs nothing.
