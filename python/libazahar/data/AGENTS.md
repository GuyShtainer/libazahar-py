# libazahar-py for agents

Windowless Azahar for 3DS homebrew: inputs, screens, SD card, memory.
First: `python -m libazahar doctor` (ends `doctor: ok`, else says what is missing).
One sessions folder per project: `export LAZ_LIVE_DIR=$PWD/runs/live`. Short replies: `LAZ_LIVE_BRIEF=1`, exported.
At most 2 live sessions by default, 4 copies per machine. `live stop` each one you start; `live list` lists them.
Memory per copy (lazpy.10): about 0.9 GB, 1.7 GB after saving states; Python `free_state_buffers=True`:
0.6, 0.75 GB.

## Live tasks (each: call, **proof**, trap)
`live(){ python -m libazahar live "$@"; }`, `A=build/app.3dsx`, `E=build/app.elf` (also takes unencrypted `.cxi`, `.cia`, `.elf`).

**Start and see**
`live start s $A --elf $E` · `live do s 'wait 60' --embed none` · `live shot s --embed none`
**`ok` true; open the PNG at `shots[].top` / `.bottom`.** Trap: `shot` before `do` is exit 2; without
`--embed none` replies can carry base64. Names need `--elf`.

**Buttons and touch**
`live do s 'press A 6; touch 160 120 6' --embed none`
**`stopped_by` "frames", `frames` 14.** App log: start with `--log PATH` (on the SD card), then `LAZ_LIVE_BRIEF=0 live do ...`: **`log` lines that begin `sd:`**. Brief mode drops `log`.

**Keep it running**
`live status s` — **`frame_total` grows only with `do`**. Idle 30 min ends it.

**State and restart**
`live save-state s here.state` · `live load-state s here.state` · `live reboot s`
**load: `segment` +1 (1 frame). reboot: `frame_total` 0**: `do 'wait 60'` next.

**A variable by name**
`live symbols s g_record` · `live peek s g_record 8` · `live poke s g_cheat_word --u32 0x11223344`
**`symbols[].addr`/`size`; `hex`** (lowest address first). Trap: zeros before boot; 50 symbols at most.
`poke` writes once; the recipe is then `recipe_incomplete`.
By C name (app built `-g`): `live var s 'g_ptr->field' [--set 2]`, **`value`**.

Wait: `live wait-until s 600 --var 'g_room==2'` (or `--picture p.png`), **`met`, `frames`; never: exit 1.**

**A hang**
`live where s`: **`threads[0]` is the main thread: `function`, `backtrace` lines `0x… name (file:line)`**; `?` = a
guess. `live backtrace s [--tid T]` (default: main, or the stopped thread); **`tid`, `thread`.** `do 'wait 30'`, ask again: same `function` and a still counter of your app
(`peek`) = hang (`frame_total` grows anyway).

**A crash**
`live start c $A --elf $E --keep` · `live do c 'wait 600' --embed none`
**exit 11, `error.class` "GuestError"** (type, address, function) **or `stopped_by` "fault" + `fault.function`,
`fault.pc_hex`, `fault.addr`.** Log: `$LAZ_LIVE_DIR/c/host.log`. `--keep` keeps the session for `reboot`,
`load-state`, `stop` (`where`/`peek`: exit 13; for those, `--stay` below). Without it: exit 14, reason in
`end`. `--fault off`: bad accesses pass.

**Who wrote it** (crash too): start with `--rewind --past`; `live past c changed NAME` —
**`found.function`, `frame`, `sure`.** Python: `Rewind(debug=True)`, `emu.past.changed("NAME")`.

**Old and New 3DS**
`live start o $A --model old` (`run` too) — **`status` `model` "old"** (default "new"). A state loads only on
its model (exit 13). `compare --old`: an older build, not an Old 3DS.
**As on a console** (`run`, `live start`): `--strict` (core lazpy.11), `--times sd,draw,calls,cpu` (draw: lazpy.14;
calls, cpu: .12); Python `strict=True, times="sd"`. Remake states.
Odd 64-bit atomics: `--align-stop`, `emu.atomics()` (10f).

**Two side by side**
Same `do` to both, compare PNGs:
`python -c 'from libazahar.images import compare; print(compare("a.png","b.png").within)'` (needs numpy).

**Faults on purpose** (after `do 'wait 60'`, else `inject` is exit 2)
- `live inject s hang` · `where` · `live inject s undo` — **reply `tid`, `kind`.** Patches shared code (another
  thread can hit it); no `save-state` until `undo`.
- With `--keep` or `--stay` (else it ends): `inject s abort`, `do`: **exit 11, "fault".** `inject s break`,
  `do`: **exit 0, "guest_break"**.
- `live set s lid=closed` / `battery=1` — **`status` `lid` "closed".**
- Read-only SD: `emu.sd_read_only(True)` (Python, not Windows); `reboot()` undoes it.

**Is the screen still changing?** `emu.count_pictures()` (Python) or `run --count-pictures`: **new pictures per screen, and
the longest still one.** `speed` prints them per 60 and exits 1 on fewer new pictures (may be on purpose). Trap: a still
menu reads 0 (no fault); a blinking dot or fade counts as new, so a frozen game with one is not found; no right eye; a
console may show a new picture later. Frames `back()` runs again count again. Cost: 4.5 % (0.049 ms a frame).

## Ends, crashes, HOME, network (core lazpy.10)
`live start p $A --elf $E --stay --home hold` (also `--net on|off|loopback`; `--app-memory MB`, `.3dsx` only)
- `live do p 'wait 30'` — **reply `events`: `{"frame":1,"kind":"start",...}`.** Kinds: start, end, jump, suspend,
  resume, crash. All: `live events p`.
- `live do p 'home; wait 30'` — **event `suspend`; `status` `suspended` true, `running.state` "suspended".** The
  step is `home`, not `press HOME`. Its other threads go on while held.
- `live resume p`, `do 'wait 10'` — **event `resume`** (`resume` runs 10 frames). Nothing held: exit 13, "press HOME first".
- `live net p off` — **reply `mode` "off"; `status` `net`.** No connection. Back: `live net p on`.
- `do 'home; wait 30'`, then `live close-app p` — **`stopped_by` "app_ended", event `end` detail "closed", exit 0.**
- With `--stay` a program that ends: **`stopped_by` "app_ended", exit 10**; one that crashes is **"app_crashed",
  exit 11, with `crash` (`exception`, `pc_hex`, `function`)**. Memory, threads stay readable; then `reboot`/`load-state`.

`--home` without `hold`: the button only. A title to jump to: `--home --installed other.cia` (not with
`state=`). Older cores: flags exit 2, verbs 13.

## One run, no session
`python -m libazahar run $A --frames 120 --shot 120 --json` — **`result.stopped_by` "frames"**, paths in `result.shots`.
`run ... --stay`: `stop=app_ended` (exit 10) or `app_crashed` (11), and the events.

## From Python
```python
from libazahar import Buttons, Emulator, Touch

with Emulator("build/app.3dsx", "work", elf="build/app.elf") as emu:
    emu.run(60, inputs=[(1, Buttons.A), (7, Buttons(0)), (10, Touch(160, 120)), (16, Touch.up)])
    print(emu.memory.read(emu.symbols["g_record"].addr, 8).hex())
    emu.picture()                    # .top .bottom .top_changed
    emu.run(30)
    print(emu.picture().top_changed)
    emu.wait_until(lambda e: e.vars["g_record.frame"] >= 200, 600)   # .met, .frames
    emu.save_state("a.state")
    emu.load_state("a.state")
    with emu.inject("abort"):
        r = emu.run(30, stop_on_fault=True)
        print(r.stopped_by, hex(r.fault.pc))   # fault 0x...
    emu.reboot()                     # cold start, also after a crash
    emu.run(30)
    print(emu.starts, emu.backtrace(emu.threads()[0].tid)[0].function)

with Emulator("build/app.3dsx", "work2", home="hold", after_end="stay", net="off") as emu:
    emu.run(30)
    r = emu.do("home; wait 30")
    print([e.kind for e in r.events], emu.suspended, emu.running.state)
    emu.resume_app()
    emu.set_net("loopback")
    emu.run(10)
    emu.do("home; wait 30")
    print(emu.close_app().stopped_by)    # app_ended
```
`backtrace()` default: stopped thread, else core 0's; maybe none: pass an `emu.threads()` id.

## pytest
`-p libazahar.pytest_plugin`, ini `laz_app`: fixtures `emu`, `screen_is("name")`; `--laz-update=missing`. USING 12zc.

## Errors
| Class (exit) | Means | Next |
|---|---|---|
| `ArgumentError` (2) | bad call | fix it; the text says what |
| `BootError` (3) | app or core did not start | read `host.log` |
| `GuestError` (11) | your program crashed | `.where`, `.pc`, `.thread` |
| `HostTimeout` (12) | no new frame in time | first boot: raise `boot_timeout` |
| `HostCrashed` (13) | emulator process died | `host.log`; `reboot()` |
| `StateError` (13) | not possible now, or a bad state file | the text says what |
| `NeedsLazpyCore` (13) | this core lacks the call | `doctor`, `fetch` |
| `SessionEnded` (14) | the live session is gone | its `end` record, then `start` |

Exit 10: the app exited. `stopped_by`: `frames` all ran; `sd_text`, `debug_text` your `until` text appeared;
`guest_break`, `guest_error` crash; `guest_exited`; `app_ended`, `app_crashed` (stay); `fault` bad memory access; `breakpoint`, `watchpoint`,
`thread_switch` debug stop; `wall_limit`; `callback`, `closed` (Python).

## A pass does not prove
Speed (no `draw`: drawing near free), limits without `--strict`, sound timing, real hardware.
