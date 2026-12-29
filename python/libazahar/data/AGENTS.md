# libazahar-py for agents

A headless Azahar: runs 3DS homebrew with no window; you send inputs, read screens, the SD card and memory.
First run `python -m libazahar doctor` (last line `doctor: ok`, else it says what is missing).
One sessions folder per project: `export LAZ_LIVE_DIR=$PWD/runs/live`. Short replies: `export LAZ_LIVE_BRIEF=1`.
At most 2 live sessions by default, 4 copies on a machine. `live stop` every session you start; `live list` shows them.
About 2.2 GB of memory per copy (core lazpy.9).

## Live tasks (each: call, **proof**, trap)
`live(){ python -m libazahar live "$@"; }`, `A=build/app.3dsx`, `E=build/app.elf` (also takes unencrypted `.cxi`, `.cia`, `.elf`).

**Start and see**
`live start s $A --elf $E` · `live do s 'wait 60' --embed none` · `live shot s --embed none`
**`ok` true; open the PNG at `shots[].top` / `.bottom`.** Trap: `shot` before any `do` is exit 2; without
`--embed none` a reply can carry whole pictures as base64. `--elf` is needed for every name below.

**Buttons and touch**
`live do s 'press A 6; touch 160 120 6' --embed none`
**`stopped_by` "frames", `frames` 14.** See what the app logged: start with `--log app/log.txt` (SD path), then
`LAZ_LIVE_BRIEF=0 live do ...`: **`log` lines**. Brief mode drops `log`.

**Keep it running**
`live status s` — **`frame_total` grows only with `do`**; nothing runs between calls. Idle 30 min ends it.

**State and restart**
`live save-state s here.state` · `live load-state s here.state` · `live reboot s`
**load: `segment` up by 1. reboot: `frame_total` 0.** Trap: right after `reboot` the app has not booted: `do 'wait 60'`.

**A variable by name**
`live symbols s g_record` · `live peek s g_record 8` · `live poke s g_cheat_word --u32 0x11223344`
**`symbols[].addr`/`size`; `hex`** (bytes, lowest address first). Trap: zeros before the app has booted; at most 50
symbols. `poke` writes once and marks the recipe incomplete (`recipe_incomplete`).

**A hang**
`live where s` — **`threads[0]` is the main thread: `function`, `backtrace` lines `0x… name (file:line)`**; `?` = guessed
frame. `live backtrace s [--tid T]`: without `--tid` the main thread, at a debug stop the stopped thread; **`tid`,
`thread` name which.** Run `do 'wait 30'`, ask again: same `function` and no progress = hang.

**A crash**
`live start c $A --elf $E --keep` · `live do c 'wait 600' --embed none`
**exit 11, `error.class` "GuestError"** (message: type, address, function) **or `stopped_by` "fault" + `fault.function`,
`fault.pc_hex`, `fault.addr`.** Full log: `$LAZ_LIVE_DIR/c/host.log`. With `--keep` the session stays: `reboot`,
`load-state` or `stop` (`where`/`peek` answer exit 13 "has ended"). Without it: exit 14, the `end` record holds the
reason. `--fault off` lets bad memory accesses pass.

**Old and New 3DS**
`live start o $A --model old` — **`status` `model` "old"** (default "new"). A state loads only on its own model
(exit 13). `run --model old` too. `compare --old` means an older build, not an Old 3DS.

**Two side by side**
Two names (`start s`, `start c`), same `do` to each, compare the PNGs:
`python -c 'from libazahar.images import compare; print(compare("a.png","b.png").within)'` (needs numpy).

**Faults on purpose** (after `do 'wait 60'`; earlier, the program may not be loaded)
- `live inject s hang` · `where` · `live inject s undo` — **reply `tid`, `kind`.** The patched code is a shared wrapper, so
  another thread can hit it too; `undo` sends such threads back. `save-state` is refused until `undo`.
- `live inject s abort`, then `do`: **exit 11, `stopped_by` "fault".** `inject s break`, then `do`: **exit 0,
  `stopped_by` "guest_break"**. All of these mark the recipe incomplete.
- `live set s lid=closed` / `battery=1` — **`status` `lid` "closed".**
- Read-only SD card: Python only (`emu.sd_read_only(True)`, not on Windows), no live verb. `reboot()` makes it
  writable again; an app that writes when it starts may leave at its next `reset()` (the test app does).

**HOME** `start ... --home`, then `do 'home 6; wait 30'`. A held HOME, `resume_app`/`close_app`: **coming with core
lazpy.10.** An installed title to jump to: `--home --installed other.cia` (`installed=` is refused with `state=`).

## One run, no session
`python -m libazahar run $A --frames 120 --shot 120 --json` — **`result.stopped_by` "frames"**, paths in `result.shots`.

## From Python
```python
from libazahar import Buttons, Emulator, Touch

with Emulator("build/app.3dsx", "work", elf="build/app.elf") as emu:
    emu.run(60, inputs=[(1, Buttons.A), (7, Buttons(0)), (10, Touch(160, 120)), (16, Touch.up)])
    print(emu.memory.read(emu.symbols["g_record"].addr, 8).hex())   # your variable
    emu.picture()                    # .top .bottom .top_changed
    emu.run(30)
    print(emu.picture().top_changed)
    emu.save_state("a.state")
    emu.load_state("a.state")
    with emu.inject("abort"):
        r = emu.run(30, stop_on_fault=True)
        print(r.stopped_by, hex(r.fault.pc))   # fault 0x...
    emu.reboot()                     # cold start; works after a crash too
    emu.run(30)                      # backtrace() needs a frame run first
    print(emu.starts, emu.backtrace()[0].function)
```
`backtrace()` without a thread takes the stopped one, else the one running on core 0: pass the id to be sure.

## Errors
| Class (exit) | Means | Next |
|---|---|---|
| `ArgumentError` (2) | bad call | fix it; the text says what |
| `BootError` (3) | app or core did not start | read `host.log` |
| `GuestError` (11) | your program crashed | `.where`, `.pc`, `.thread` |
| `HostTimeout` (12) | no new frame in time | first boot: raise `boot_timeout` |
| `HostCrashed` (13) | the emulator process died | `host.log`; `reboot()` |
| `StateError` (13) | not possible now, or a bad state file | the text says what |
| `NeedsLazpyCore` (13) | this core lacks the call | `doctor`, `fetch` |
| `SessionEnded` (14) | the live session is gone | its `end` record, then `start` |

Exit 10: the app exited by itself. `stopped_by`: `frames` all ran; `sd_text`, `debug_text` your `until` text appeared;
`guest_break`, `guest_error` crash; `guest_exited`; `fault` bad memory access; `breakpoint`, `watchpoint`,
`thread_switch` debug stop; `wall_limit`; `callback`, `closed` (Python).

## Coming with core lazpy.10 (not working yet)
App events (`emu.events`), staying after the program ends, held HOME, network off. Memory per copy: about 0.6 GB fresh,
0.5 GB from a state, 0.75 GB after saves with `free_state_buffers=True` (1.7 GB without).

## A pass here does not prove
Speed or frame rate, the Old 3DS's real limits, sound timing, or anything on real hardware.
