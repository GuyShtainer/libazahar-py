# libazahar-py for agents

A windowless Azahar for 3DS homebrew: send inputs, read screens, SD card and memory.
First: `python -m libazahar doctor` (last line `doctor: ok`, else it says what is missing).
One sessions folder per project: `export LAZ_LIVE_DIR=$PWD/runs/live`. Short replies: `LAZ_LIVE_BRIEF=1`, exported.
At most 2 live sessions by default, 4 copies a machine. `live stop` each one you start; `live list` shows them.
Memory per copy (core lazpy.10): about 0.9 GB, 1.7 GB after saving states; with Python's `free_state_buffers=True`
0.6 and 0.75 GB.

## Live tasks (each: call, **proof**, trap)
`live(){ python -m libazahar live "$@"; }`, `A=build/app.3dsx`, `E=build/app.elf` (also takes unencrypted `.cxi`, `.cia`, `.elf`).

**Start and see**
`live start s $A --elf $E` · `live do s 'wait 60' --embed none` · `live shot s --embed none`
**`ok` true; open the PNG at `shots[].top` / `.bottom`.** Trap: `shot` before `do` is exit 2; without
`--embed none` replies can carry base64 pictures. `--elf` is needed for names.

**Buttons and touch**
`live do s 'press A 6; touch 160 120 6' --embed none`
**`stopped_by` "frames", `frames` 14.** The app's log: start with `--log PATH` (your app's log on
the SD card), then `LAZ_LIVE_BRIEF=0 live do ...`: **`log` lines that begin `sd:`**. Brief mode drops `log`.

**Keep it running**
`live status s` — **`frame_total` grows only with `do`**. Idle 30 min ends it.

**State and restart**
`live save-state s here.state` · `live load-state s here.state` · `live reboot s`
**load: `segment` +1 (runs 1 frame). reboot: `frame_total` 0.** Trap: after `reboot`, boot first: `do 'wait 60'`.

**A variable by name**
`live symbols s g_record` · `live peek s g_record 8` · `live poke s g_cheat_word --u32 0x11223344`
**`symbols[].addr`/`size`; `hex`** (bytes, lowest address first). Trap: zeros before the app has booted; at most 50
symbols. `poke` writes once; the recipe is then `recipe_incomplete`.
By C name, with types (app built with `-g`): `live var s 'g_ptr->field'` · `--set 2` · `live var s --names 'g_*'`.
**`value`, `type`.**

**Wait for something**
`live wait-until s 600 --var 'g_room==2'` (or `--picture p.png [--box X,Y,W,H]`)
**`met` true, `frames`; never met: exit 1.** One `wait` in the recipe. `--picture` needs no `--elf`.

**A hang**
`live where s`: **`threads[0]` is the main thread: `function`, `backtrace` lines `0x… name (file:line)`**; `?` = a
guess. `live backtrace s [--tid T]`: without `--tid` the main thread, at a debug stop the stopped thread; **`tid`,
`thread` name which.** `do 'wait 30'`, ask again: same `function` and a still counter of your app
(`peek`) = hang. `frame_total` grows anyway.

**A crash**
`live start c $A --elf $E --keep` · `live do c 'wait 600' --embed none`
**exit 11, `error.class` "GuestError"** (type, address, function) **or `stopped_by` "fault" + `fault.function`,
`fault.pc_hex`, `fault.addr`.** Log: `$LAZ_LIVE_DIR/c/host.log`. `--keep` keeps the session for `reboot`,
`load-state`, `stop` (`where`/`peek`: exit 13 "has ended"). Without it: exit 14, reason in the `end` record. `--fault off`: bad accesses pass. `where`/`backtrace` of it: `--stay` (below).

**Who wrote it** (also after a crash): start with `--rewind --past`; `live past c changed NAME` —
**`found.function`, `frame`, `sure`.** Python: `Rewind(debug=True)`, `emu.past.changed("NAME")`.

**Old and New 3DS**
`live start o $A --model old` — **`status` `model` "old"** (default "new"). A state loads only on its own model
(exit 13). `run --model old` too. `compare --old`: an older build, not an Old 3DS.
**As on a console** (`run`, `live start`): `--strict` (core lazpy.11), `--times sd,draw,calls,cpu` (draw: lazpy.14;
calls, cpu: .12); Python `strict=True, times="sd"`. Remake states too.

**Two side by side**
Same `do` to two sessions, compare the PNGs:
`python -c 'from libazahar.images import compare; print(compare("a.png","b.png").within)'` (needs numpy).

**Faults on purpose** (after `do 'wait 60'`; before the first frame `inject` is exit 2)
- `live inject s hang` · `where` · `live inject s undo` — **reply `tid`, `kind`.** Shared code is patched: another
  thread can hit it. No `save-state` until `undo`.
- In a session started with `--keep` or `--stay` (else it ends): `live inject s abort`, then `do`: **exit 11, `stopped_by` "fault".** `inject s break`, then `do`: **exit 0,
  `stopped_by` "guest_break"**.
- `live set s lid=closed` / `battery=1` — **`status` `lid` "closed".**
- Read-only SD: Python only (`emu.sd_read_only(True)`, not on Windows). `reboot()` makes it writable.

## Ends, crashes, HOME, network (core lazpy.10)
`live start p $A --elf $E --stay --home hold` (also `--net on|off|loopback`; `--app-memory MB`, `.3dsx` only)
- `live do p 'wait 30'` — **reply `events`: `{"frame":1,"kind":"start",...}`.** Kinds: start, end, jump, suspend,
  resume, crash. All: `live events p`.
- `live do p 'home; wait 30'` — **event `suspend`; `status` `suspended` true, `running.state` "suspended".** The
  step is `home`, not `press HOME`. Its other threads go on while held.
- `live resume p`, `do 'wait 10'` — **event `resume`** (`resume` runs 10 frames). Nothing held: exit 13, "press HOME first".
- `live net p off` — **reply `mode` "off"; `status` `net`.** The app finds no connection. Back: `live net p on`.
- `do 'home; wait 30'`, then `live close-app p` — **`stopped_by` "app_ended", event `end` detail "closed", exit 0.**
- With `--stay` a program that ends is **`stopped_by` "app_ended", exit 10**; one that crashes is **"app_crashed",
  exit 11, with `crash` (`exception`, `pc_hex`, `function`)**. Memory and threads stay readable; then `reboot` or `load-state`.

`--home` without `hold`: the guest only sees the button. A title to jump to:
`--home --installed other.cia` (not with `state=`). Older cores: flags exit 2, verbs 13, "needs core lazpy.10".

## One run, no session
`python -m libazahar run $A --frames 120 --shot 120 --json` — **`result.stopped_by` "frames"**, paths in `result.shots`.
`run ... --stay`: `stop=app_ended` (exit 10) or `app_crashed` (11), and the events.

## From Python
```python
from libazahar import Buttons, Emulator, Touch

with Emulator("build/app.3dsx", "work", elf="build/app.elf") as emu:
    emu.run(60, inputs=[(1, Buttons.A), (7, Buttons(0)), (10, Touch(160, 120)), (16, Touch.up)])
    print(emu.memory.read(emu.symbols["g_record"].addr, 8).hex())   # your variable
    emu.picture()                    # .top .bottom .top_changed
    emu.run(30)
    print(emu.picture().top_changed)
    waited = emu.wait_until(lambda e: e.vars["g_record.frame"] >= 200, 600)   # waited.met, .frames, .last
    emu.save_state("a.state")
    emu.load_state("a.state")
    with emu.inject("abort"):
        r = emu.run(30, stop_on_fault=True)
        print(r.stopped_by, hex(r.fault.pc))   # fault 0x...
    emu.reboot()                     # cold start; works after a crash too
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
`backtrace()` with no thread: the stopped one, else core 0's; maybe none: pass an id of `emu.threads()`.

## pytest
`pytest -p libazahar.pytest_plugin`, ini `laz_app = build/app.3dsx`: fixtures `emu` (a new one per test) and
`screen_is("name")` (a stored PNG; `--laz-update=missing` writes it, then look at it). USING 12zc.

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

Exit 10: the app exited (`app_ended` with `--stay`). `stopped_by`: `frames` all ran; `sd_text`, `debug_text` your `until` text appeared;
`guest_break`, `guest_error` crash; `guest_exited`; `app_ended`, `app_crashed` (stay); `fault` bad memory access; `breakpoint`, `watchpoint`,
`thread_switch` debug stop; `wall_limit`; `callback`, `closed` (Python).

## A pass here does not prove
Speed (no `draw`: drawing near free), limits without `--strict`, sound timing, or anything on real hardware.
