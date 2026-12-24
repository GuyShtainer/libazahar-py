# What devkitARM's GDB sends to a remote server (laz-1900 / input to the phase 22 plan), 2026-12-24

GDB: `/opt/devkitpro/devkitARM/bin/arm-none-eabi-gdb`, GNU gdb 14.1. Program: `build/testapp.elf`. Server:
`dummy_server.py` (this folder, own code from the public protocol docs, 127.0.0.1 only). No emulator was run.
**[M]** = seen in a log here. **[I]** = inferred. The machine behind the server is fake: a step is pc+4 (BL and BX LR are
followed), the stack is filled with one address inside `main`, "continue" jumps to a recorded breakpoint. So stop places,
argument values, `finish` and backtrace contents say nothing about the real emulator; packets do.

## Commands
    cd runs/p19/gdb
    python3 -I -B run.py <name> <script.gdb> [--no-elf] [server options]     # logs/<name>.{wire,gdb}.log, .cmds.gdb
    python3 -I -B second.py hold|close|refuse|error                          # second client
run.py starts `dummy_server.py --elf ... --log ...` (port 0), runs `arm-none-eabi-gdb -nx -batch -iex "set history save off"
[elf] -x cmds`, and sends SIGINT to that GDB when the server logs "RUNNING" (this is the Ctrl-C test).

Main runs: `main main.gdb` (the full list, ends in detach), `kill kill.gdb`, `hw hw.gdb`, `next next.gdb` (+ `--no-range`,
`--no-vcont`, `--no-z0`, `--no-z0 --no-x`), `regs-<variant> regs.gdb --xml <variant> [--no-elf]`, `watch watch.gdb`, `minimal-threadreply` (as `minimal` without `--s05`),
`watch-noz2`, `hw-noz1`, `swwatch swwatch.gdb --no-z2`, `mem mem.gdb [--packet-size 0x400 | --no-x]`,
`threads threads.gdb --threads 3`, `slow-stop slow.gdb --slow 5 --slow-left 2`, `slow-stop20 ... --slow 20`,
`slow-mem[12] slow.gdb --slow-mem 5|12 --slow-mem-left 1`, `minimal min.gdb --s05 --no-noack --no-x --empty <list>`,
`noack-off regs.gdb --no-noack`, `badmem badmem.gdb`, `mon mon.gdb`, `intr intr.gdb`, `kill-novkill kill.gdb --no-vkill`.

## Connect sequence [M]
`+`, `qSupported:multiprocess+;swbreak+;hwbreak+;qRelocInsn+;fork-events+;vfork-events+;exec-events+;vContSupported+;QThreadEvents+;no-resumed+;memory-tagging+`,
`vCont?`, `vMustReplyEmpty`, `QStartNoAckMode`, `Hg0`, `qXfer:features:read:target.xml:0,1000`, `qTStatus`, `?`,
`qfThreadInfo`, `qsThreadInfo`, `qAttached`, `Hc-1`, `qOffsets`, `g`, (thread list again), `m` at pc, `qSymbol::`.

## Packets
"Needs" = must have a real answer; "empty ok" = `$#00` works.

| packet | answer | verdict |
|---|---|---|
| `qSupported:...` | `PacketSize=4000;QStartNoAckMode+;qXfer:features:read+` | **needs** (else no target description) [M]. swbreak/hwbreak not advertised by us; nothing broke [M] |
| `vCont?` | `vCont;c;C;s;S;r` | empty ok: GDB then uses `c` / `s` [M] |
| `vCont;c`, `vCont;s:1;c`, `vCont;s:1`, `vCont;r<lo>,<hi>:1;c` | stop reply | **needs**, if `vCont?` advertised |
| `c`, `s` | stop reply | **needs** as the fallback |
| `?` | `T05thread:1;` or `S05` | **needs** [I: not tried empty] |
| `g` | all registers | **needs** |
| `P<n>=<hex>` | `OK` | **needs** for register writes [M]; `G` and `p` were never sent [M] |
| `m addr,len` | hex, or `E01` | **needs**. `E01` prints "Cannot access memory at address 0x..." [M] |
| `X addr,len:bin` (probe `X addr,0:`) | `OK` | empty ok: GDB then writes with `M` [M] |
| `M addr,len:hex` | `OK` | **needs** if `X` is empty |
| `Z0/z0,addr,4` | `OK` | empty ok but then GDB writes its own instruction (below). Answer it |
| `Z1/z1` (`hbreak`) | `OK` | needs for `hbreak`: empty gives "Cannot insert hardware breakpoint", no fallback [M] |
| `Z2/Z3/Z4`, `z2..4` (watch, rwatch, awatch) | `OK` | needs: empty gives "Could not insert hardware watchpoint" and the command aborts [M] |
| `0x03` byte (Ctrl-C) | `T02thread:1;` | **needs** while running: GDB prints "Program received signal SIGINT" [M] |
| `QStartNoAckMode` | `OK` | empty ok / not advertised: acks stay on, all works [M] |
| `qXfer:features:read:target.xml:off,len` | `m...`/`l...` | **needs** for VFP (below) |
| `qfThreadInfo`, `qsThreadInfo` | `m1`, `l` | empty ok with `S05` stops (GDB falls back to `qL`, shows one thread `<main>`) [M]. With `thread:1` in stop replies but no list, the session breaks: "[Thread 1 exited]", "The current thread has terminated" (run `minimal-threadreply`; in another run the watch report was lost) [M]. Answer both |
| `qThreadExtraInfo,<t>` | hex text | empty ok; the text shows in `info threads` [M] |
| `qL...` | empty | only sent when `qfThreadInfo` is empty [M] |
| `Hg<t>`, `Hc-1` | `OK` | empty ok with one thread [M]; with several, `Hg` chooses whose `g` follows |
| `T<t>` (alive) | `OK` | empty ok with one thread [M] |
| `qC` | `QC1` | empty ok [M] (seen only in the minimal run) |
| `qAttached` | `1` | empty ok [M]. `1` = GDB treats it as attached [I] |
| `qOffsets`, `qSymbol::`, `qTStatus`, `vMustReplyEmpty` | empty | empty ok [M] |
| `qRcmd,<hex>` (`monitor x`) | empty | empty ok; GDB says "Target does not support this command." [M] |
| `D` (detach) | `OK` | **needs** [I] |
| `vKill;a410` (kill) | `OK` | empty ok: GDB then sends `k` [M] |
| `k` | none, close | **needs** close |

Never seen: `p`, `G`, `vAttach`, `vRun`, `vFile`, `qXfer:threads/memory-map`, `QThreadEvents` [M for these scripts].

## Target description
Variant `seq` (and `r25`, same with `cpsr regnum="25"`) shows r0-r12, sp, lr, pc, cpsr, d0-d15, fpscr and the s0-s31
views; writes to `$r0` and `$d2` arrive as `P0=` and `P13=` [M]:

```xml
<?xml version="1.0"?>
<!DOCTYPE target SYSTEM "gdb-target.dtd">
<target version="1.0">
<architecture>arm</architecture>
<feature name="org.gnu.gdb.arm.core">
<reg name="r0" bitsize="32"/>
<reg name="r1" bitsize="32"/>
<reg name="r2" bitsize="32"/>
<reg name="r3" bitsize="32"/>
<reg name="r4" bitsize="32"/>
<reg name="r5" bitsize="32"/>
<reg name="r6" bitsize="32"/>
<reg name="r7" bitsize="32"/>
<reg name="r8" bitsize="32"/>
<reg name="r9" bitsize="32"/>
<reg name="r10" bitsize="32"/>
<reg name="r11" bitsize="32"/>
<reg name="r12" bitsize="32"/>
<reg name="sp" bitsize="32" type="data_ptr"/>
<reg name="lr" bitsize="32"/>
<reg name="pc" bitsize="32" type="code_ptr"/>
<reg name="cpsr" bitsize="32"/>
</feature>
<feature name="org.gnu.gdb.arm.vfp">
<reg name="d0" bitsize="64" type="ieee_double"/>
<reg name="d1" bitsize="64" type="ieee_double"/>
<reg name="d2" bitsize="64" type="ieee_double"/>
<reg name="d3" bitsize="64" type="ieee_double"/>
<reg name="d4" bitsize="64" type="ieee_double"/>
<reg name="d5" bitsize="64" type="ieee_double"/>
<reg name="d6" bitsize="64" type="ieee_double"/>
<reg name="d7" bitsize="64" type="ieee_double"/>
<reg name="d8" bitsize="64" type="ieee_double"/>
<reg name="d9" bitsize="64" type="ieee_double"/>
<reg name="d10" bitsize="64" type="ieee_double"/>
<reg name="d11" bitsize="64" type="ieee_double"/>
<reg name="d12" bitsize="64" type="ieee_double"/>
<reg name="d13" bitsize="64" type="ieee_double"/>
<reg name="d14" bitsize="64" type="ieee_double"/>
<reg name="d15" bitsize="64" type="ieee_double"/>
<reg name="fpscr" bitsize="32" type="int" group="float"/>
</feature>
</target>
```
`g` order (numbers 0..33): r0..r12, sp, lr, pc (4 bytes each), cpsr (4), d0..d15 (8 each), fpscr (4): 200 bytes,
little-endian.

| variant | result [M] |
|---|---|
| `seq`, `r25` | everything right, with and without the ELF |
| `noarch` (no `<architecture>`) | same as `seq` |
| `coreonly` | core registers right; `$d0`, `$s0` are `void` |
| no XML, `g` = legacy 168 bytes (r0-pc, f0-f7 12 bytes each, fps, cpsr) | core right, shows useless f0-f7, no VFP |
| no XML, `g` = core 68 bytes | connect fails: "Truncated register 16 in remote 'g' packet" |
| no XML, `g` = our 200 bytes | connect fails: "Remote 'g' packet reply is too long (expected 168 bytes, got 200 bytes)" |

`show architecture` says armv7 with the ELF (its `readelf -A` says Tag_CPU_arch v7, although the console's core is
ARMv6K) and arm without it [M]. Disassembly of the functions tried was fine.

## Breakpoints [M]
- `Z0,addr,4` only, no code write. GDB inserts all of them at every resume and removes all at every stop
  (`Z0 ... vCont ... z0`), also around each range step group of `next`.
- To leave a breakpoint under pc: `z0`, `vCont;s:1` (no `;c`: other threads must stay stopped), `Z0`, then continue.
- `Z0` empty: GDB writes `fe de ff e7` (word 0xe7ffdefe, an undefined instruction) with `X` (or `M`) and writes the
  old word back at each stop. That is a code write, which may not take effect in our core (roadmap 3.5 [I]).
- `break`, `tbreak`, `finish`, `advance`, `until`, `next` over a call: all `Z0`. `hbreak`: `Z1`.
- **Consequence [I]:** patch 0020 clears translated code on every core at each list change, so a naive server does that
  twice per stop. Keep the wanted list in the server and apply only the difference at the next resume.

## Stepping [M]
| server offers | `next` on 6 lines + 2 `step`: what goes over the wire |
|---|---|
| `vCont;...;r` | `vCont;r<lo>,<hi>:1;c` per address range; into a callee: `Z0` at the return address, `vCont;c` |
| `vCont` without `r` | one `vCont;s:1;c` per instruction, same return breakpoint |
| no `vCont` | one `s` per instruction |

Each stop costs about: `g`, `m pc,4`, one or two 64-byte stack reads; after a finished command also the thread list.
`stepi` = `vCont;s:1;c`. The thread named in `vCont;s:<t>` is the one to step. GDB did no software single step on this
target (no breakpoint-based stepping) [M].

## Watchpoints [M]
- `watch` = `Z2`, `rwatch` = `Z3`, `awatch` = `Z4`, length 4 for a u32. Old value read with `m` before the resume.
  They are inserted and removed like breakpoints, and are also in place during a step.
- Stop reply: `T05watch:<addr>;thread:1;` (`rwatch:`, `awatch:`). `<addr>` = the watched address.
- After it GDB removes the watchpoint, sends one `vCont;s:1`, then reads the value: it expects the trap **before** the
  access (ARM behaviour) [I]. A server that reports after the write still gets the right old/new values, but the shown
  line is one instruction later than the report [I]. Check this against the core's watchpoint in the plan.
- A `watch` stop with an unchanged value makes GDB resume silently [I, from the manual; not tried].
- Software watch (`set can-use-hw-watchpoints 0`): one `vCont;s:1;c` + one `m` per instruction. Far too slow for real
  use; it is never chosen automatically when `Z2` is refused.

## Memory reads and writes [M]
- Usual reads: 4 bytes (instruction, variable) and 64 bytes (GDB's stack and code cache lines).
- `x/256xw` = 256 separate `m ...,4` reads (one round trip each).
- Bulk (`dump binary memory`, printing a 64 KiB array): `m` of PacketSize/2 (0x2000 with PacketSize=4000; 0x200 with
  400). Bulk writes (`restore`): `X` up to 0x3ef0 bytes (0x3e0 with 400); `M` up to 0x1ff0.
- A whole `main.gdb` session was 432 packets from GDB, `next.gdb` 184.
- `set {int}$pc = ...` = `X pc,4:...` (after the `X addr,0:` probe). Nothing else follows it, so the server itself must
  make the breakpoint-list change that clears translated code (roadmap 3.5).

## Threads [M]
Three fake threads: `qfThreadInfo` → `m1,2,3`, `qThreadExtraInfo` each, `Hg<t>` + `g` per thread. `thread 2` then
`stepi` sent `vCont;s:2;c`; our reply named thread 1 and GDB switched to it.

## Second client while one is connected [M]
| server does | second GDB shows |
|---|---|
| leaves it in the listen queue | three "Ignoring packet error", then "Remote replied unexpectedly to 'vMustReplyEmpty': timeout" after 42 s |
| accepts and closes | "Remote communication error.  Target disconnected: Connection reset by peer." 0.1 s |
| closes the listening socket after the first client | "127.0.0.1:<port>: Operation timed out." after 12.6 s |
| accepts, sends `+$E.busy: another debugger is connected#..`, closes | "warning: Remote failure reply: E.busy: another debugger is connected" then "Connection reset by peer", 0.6 s. **Best** |

The first client was not disturbed in any case (detach rc 0).

## Slow answers [M]
- Stop reply delayed 5 s (step and continue) and 20 s: GDB waits, prints nothing.
- A memory reply delayed 5 s: survived; GDB sent `-` twice (read after our sleep), no message.
- A memory reply delayed 12 s: "Ignoring packet error, continuing...", then garbage ("Invalid hex digit 116"), the
  command fails and "Can't detach process."
- [I] The limit is `remotetimeout` (default 2 s) times a few retries: keep every non-resume answer under 2 s. Stop
  replies have no limit. Ctrl-C is a raw byte, so "continue" must poll the socket between batches.

## What the phase 22 server needs (short list)
`qSupported`, `qXfer:features:read`, `?`, `g`, `P`, `m`, `M` and/or `X`, `Z0-Z4`/`z0-z4`, `vCont?` + `vCont`
(`c`, `s`, `r`) and/or `c`/`s`, `0x03`, `qfThreadInfo`/`qsThreadInfo`, `Hg`, `D`, `vKill`/`k`, acks and
`QStartNoAckMode`. Empty reply for everything else.

Not measured: a real stop inside the emulator, a Thumb breakpoint (kind 2), GDB with more guest threads stopping,
Windows, a GUI front end (`-i=mi`, which may send more).
