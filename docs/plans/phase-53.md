# Phase 53: the practice console for the 3DS-MCP agent (release 1.16.0, core lazpy.10)

Rev 2, 2026-12-29, opus planner, after the review `runs/p53/review.md` (answers in section 14). **This revision is the go to build.**
Marks: **[M]** measured, **[C]** read in the code by the planner, **[F]** read in a fact file under `runs/p53/facts/` only, **[I]** inferred.
`py/` = `python/libazahar/`; `S/` = the core's `src/`; "their" = the 3DS-MCP session's. Lane briefs: `runs/p53/briefs/`.

## 1. What and why
Guy: "push the system libazahar for the mcp 3ds agent to use and learn and test on". 3DS-MCP lets an AI agent drive a real
New 3DS. Our emulator should be the console it practises on: cheap enough to run three, honest when a program ends or
crashes, able to fail on request, and explained in a few KB an agent can read.

**The proof is their own test**, run by their session on our release candidate: `tests/emu/run_t1_5.py` (one emulated
console), then `tests/emu/run_g2.py` (three). An emulator pass is never a hardware pass. 3DS-MCP's code is changed only by its own
session: what we need there is section 11, not a lane.

**Already cured: HOME in a program that maps no video memory.** On lazpy.9 HOME, resume and HOME again pass on both models with no
workaround [M, 22:32]. The crashes seen before ran lazpy.8: a checkout without `core=` takes `dl/lazpy-core` (`py/_paths.py:67-75` [C]),
which still held it. The lesson is built in as 5.3. Three crash reports exist, all on lazpy.8; the one of 22:30:34 is at another place
(core offset 0x1b2d90, address 0x3b) and is unexplained. It is not chased unless it shows up on lazpy.9 or later.

## 2. Scope
### In, in their order
| Their need | What we do | Needs a new core |
|---|---|---|
| a) less memory per copy | four core patches (K1) | yes |
| b) ended, crashed, running title, and go on | events, `emu.running`, `after_end="stay"` (K2). Until then: a clear error, then `emu.reboot()` | yes; the stopgap no |
| c) faults | hang, abort, break by `emu.inject()` (L2); network off (K1); lid and battery exist, only documented | network only |
| d) HOME, held | `home="hold"`, `resume_app()`, `close_app()` (K2) | yes |
| e) Old/New | missing keys, `.3dsx` memory by choice (K1); the clock is in 1.15.0 (`speedup=True`) | yes |
| guide | `docs/AGENTS.md`, `python -m libazahar guide` (L4) | no |
| read memory by address or symbol | exists: `emu.memory.read`, `emu.memory.u32`, `Emulator(elf=)`, `run(watch=)`; documented | no |
| real reboot | `emu.reboot()`, `emu.starts` (L2) | no |
| guest network per copy | `net="on"/"off"/"loopback"` (K1) | yes |
| frame counter + "picture changed" | `emu.picture()` (L2) | no |

**One change of order, forced by a dependency:** memory is their first need, but it needs a core and three builds. What needs no core is
given first (slice A). The memory patches are the first thing the core lanes build, and are measured first.

Also in, because Guy asked or an agent fell over it: no crash window on macOS, a cap on `host.log`, errors that name the place, an old
core refused, symbol search, and answers small enough for an agent.

### The first slice (A): usable early, no new core
Host ABI 15 + Python, on core lazpy.9: quiet crashes, capped log, `GuestError` with pc and function, `emu.reboot()`, `emu.starts`,
`emu.picture()`, `emu.inject()`, SD read-only, `installed=`, the new `live` verbs, `live start --keep`, the guide. It is handed over as one
commit id on `main`, not as a release. They try it in a second clone beside their pinned 1.13.0.
Not in slice A, because no core before lazpy.10 can tell which title runs: the running title and the guard on states of another title.

### Left out, and why
| Left out | Why |
|---|---|
| Dead picture (the program runs, the picture stops) | their side already plans it in the bridge, where the picture passes anyway [F]; a core switch would do the same thing twice |
| Closing one of several programs | the console, and this emulator, run one application at a time [F]; `close_app()` closes that one |
| Screens written into their buffer | saves about 0.4 ms per frame [I]; they say speed is enough |
| A paced loop | they keep input and picture themselves; `run(1)` costs about 0.7 ms and does not grow over 10 emulated minutes [M] |
| A GDB server that speaks Luma's dialect | about 22 of their tools need attach, run, kill and a process list [F]; they can write that stub on our public calls |
| Their bridge work (Old mode, frozen, stale, close, lid) | already theirs, item mcp-362 |
| SD card full, SD card missing | full: the free space is a fixed number in the core; missing: hangs for an unknown reason [F]. Read-only covers "a write fails" |
| "Make service call X fail" | not asked for; wait for a named use |
| Starting another title from the outside, real installs | jumps between installed titles work (L2) |
| Caches and memory speed of the Old 3DS | waits for numbers, may stay a line in the guide (section 6) |

## 3. Decisions
1. **One new core, lazpy.10**, patches 0049 to 0058. Frozen once; a late patch waits for the next core.
2. **Every new behaviour is off by default.** With no new argument, pictures and tick counts equal lazpy.9's (test C10). Three named exceptions:
   a crashing frame ends after one exception dump (5.6); the console's own address is found without contacting the internet (5.8); the host always notes the
   first bad memory access, without stopping (5.2). A memory patch is on by default only if no picture, timing or state result changes and a row of batch C
   shows it: 0050, 0051 and 0053. Freeing the state buffers makes a save or load slower, so it is an **option, off**.
3. **Host ABI 14 -> 15 once, live protocol 12 -> 13 once.** L1's first commit declares all of ABI 15 (5.1). On an older core the new calls raise the
   existing `NeedsLazpyCore` with the text "needs core lazpy.10 or newer".
4. **Save states: old ones keep loading.** States of lazpy.8 and .9 load in lazpy.10. A state saved by lazpy.10 need not load in an older core. State meta stays
   ABI 3: it is strict, an unknown key is refused (`host/statemeta.c:154` [C]).
5. **The crash cure is a C handler in our host library**, because the crash is in native code.
6. **No guessed console numbers.** Where the real value is unknown the default stays as it is today.
7. No console file, name or picture enters a tracked file; our tests use our own apps. No test reaches the internet; no network address goes into a tracked file or a log.
8. Slice A is a commit, `--brief` is a switch, and the core freeze does not wait for Old 3DS numbers (main loop, 2026-12-29).

## 4. Measurements first
Each belongs to the lane that needs it and is done before the work that depends on it.

| # | Lane | Question | Cheapest way | It decides |
|---|---|---|---|---|
| U2 | L1 | Does the handler chain of 5.2 work: ours first, then Python's, then exit? | a small C program in `make test-host` with a stand-in for faulthandler (prints, puts the older handler back, raises again) | the order in 5.2, before any Python run, so no window can open |
| U3 | K1 | Memory of a **fresh** boot and of a **state** boot, before and after each patch | `footprint <pid>` after 600 frames of testapp, one copy | how far K1 goes; whether 0053 is worth it |
| U4 | K1 | How many bytes does a texture-heavy frame upload? | dev core with one log line at `upload_buffer`; testapp `uploads=8` | the size in 0051 |
| U6 | K2 | Do frames go on after an **ordered close**? After a plain return from `main` they do [M] | dev core, `stay` on, close, 600 frames | if not: stop and report, the main loop decides |
| U7 | K2 | Does a lazpy.8 and a lazpy.9 state load in the dev core? | C3, run as soon as the class version is changed | decision 4 |

## 5. Design
### 5.1 ABI 15 (L1's first commit: `host/azhost.h`, `py/_abi.py`, `py/_host.py`; core side stubs: K2's 0049)
| Host | Meaning | Core export it needs |
|---|---|---|
| `AZH_STOP_APP_ENDED = 11`, `AZH_STOP_APP_CRASHED = 12` | names `app_ended`, `app_crashed` | - |
| `azh_result`, new at the end: `char err_type[32]; uint32_t err_pc, err_lr; int32_t err_tid; int32_t app_events;` | the crash's details (0, empty, -1 = unknown); number of events waiting | - |
| `azh_app_event {int64 frame; uint64 title_id; int32 kind; uint32 pc, lr; int32 tid; char name[16], detail[64];}` 112 bytes | kind: 1 start, 2 end, 3 jump, 4 suspend, 5 resume, 6 crash | - |
| `azh_running_t {uint64 title_id; int32 state; uint32 pid; char name[16];}` 32 bytes | state: 0 none, 1 running, 2 suspended, 3 ended, 4 crashed | - |
| `int azh_crash_quiet(int fd, int step)` | 5.2 | - |
| `int azh_app_events(azh_app_event *out, int32_t max, int32_t *dropped)` | returns the rows and empties the list | `int lazpy_app_events(void *out, uint32_t max)`, rows of 104 bytes: the same without `frame` |
| `int azh_running(azh_running_t *out)` | what runs now | `int lazpy_running(void *out)`, same 32 bytes |
| `int azh_home_resume(void)`, `int azh_home_close(void)` | 5.7; `AZH_E_ORDER` when nothing is held | `lazpy_home_resume(void)`, `lazpy_home_close(void)` |
| `int azh_net_mode(int32_t mode)` | 0 on, 1 off, 2 loopback | `int lazpy_net_mode(int)` |

Worker operations with the same names without `azh_`: `app_events`, `running`, `home_resume`, `home_close`, `net_mode`. After each frame the host drains the core's
list, stamps the frame, and keeps 64 rows (then counts `dropped`). Core options are declared in 0049 too: `citra_lazpy_home` gains the value `hold`; `citra_lazpy_stay`,
`citra_lazpy_free_state_buffers` (off, on); `citra_lazpy_3dsx_memory` (`default`, 32, 64, 72, 80, 96); `citra_lazpy_net` (on, off, loopback). An old core refuses them, and the
worker already turns that into "needs core ... or later" (`py/_worker.py:60-67` [C]).

### 5.2 Crashes without a window, a capped log, errors that name the place (L1; function names L2)
Today `py/_worker.py:690` only calls `faulthandler.enable()`; it prints, puts the old handler back and raises the signal again, and macOS shows its window [M].

- New `host/crash.c`, for SIGILL, SIGTRAP, SIGABRT, SIGFPE, SIGBUS and SIGSEGV. In `_worker.main`, after the host library is loaded and **before** the core:
  `faulthandler.disable()`; `azh_crash_quiet(fd, 0)` installs E, which only does `_exit(128 + signal)`; `faulthandler.enable(file=worker.err)` keeps E as its older handler;
  `azh_crash_quiet(fd, 1)` installs ours **last**, so it runs **first** and sees the true fault address. It writes signal, address and native frames as module + offset
  (`backtrace_symbols_fd`), then calls the saved faulthandler handler (Python's trace, puts E back, raises: E exits). If that returns, or on a second entry: `_exit(128 + signal)`.
- Flags `SA_SIGINFO | SA_ONSTACK | SA_NODEFER`. Only async-signal-safe calls; one `backtrace()` at install time loads what it needs. The alternate stack belongs to
  the installing thread only: a stack overflow on another thread may end without text, never with a window. Said in the comment.
- `azhost` calls both steps too, with `stderr`. `LAZ_CRASH_REPORT=1` leaves all of it out. Windows shows no window [C]: no change.
- **Why 128 + signal and not the bare number of the trick in rules.md:** on macOS SIGBUS is 10 and SIGSEGV is 11, and our exit codes 10 and 11 mean "guest exited" and
  "guest error" (`py/_abi.py:36-37` [C]).
- `_client._died` (`:326-347`): exit code 128 + n, n one of the six by `signal.SIGxxx`, gives `HostCrashed` with `signal = n`, as a negative code does now. Its text gains
  `core: <version line of host.log>`.
- Then remove the test workarounds (`test_p16_wireless_live.py:37-45`, `test_p25_live.py:52-60`).

One crash logged 366,566 dumps, 750 MB, from one frame [M]: `ExceptionRaised` logs and sets the pc back without stopping the processor
(`S/core/arm/dynarmic/arm_dynarmic.cpp:235-258` [C]). The core cure is in 5.6; on every core:
- `host/log.c`: in one `azh_run`, core lines beyond `max(2 MB, 64 KB x frames)` are dropped; at its end one line says `[warn] host.log: dropped N core lines (B bytes) in this run`.
  Whole file: `LAZ_LOG_MAX_MB`, default 256; then one last line. The host's own lines are never dropped. The debug-text stop looks at a line **before** it is dropped.
- `host/msg.c:66`: exception type, thread, PC and LR are taken from the **full** text, before the cut at `AZH_MSG_MAX`.
- `host/mem.c:103-106`: **always arm `lazpy_fault` when the core has it.** Keep "armed" and "stop" apart: `run.c:440` may set `fault_seen` only when `stop_on_fault` is 1. The first
  access of the batch is kept, and `fault_*` in the result is filled when the stop is `fault` **or** `guest_error`, else 0 as today.
- `GuestError` gains `exception`, `pc`, `lr`, `thread`, `fault` (a `MemoryFault` or None) and `where` (function + offset if there are symbols, else None). First line:
  `the program crashed: Undefined Instruction at 0x00111510 (hidScanInput+0x8), thread 1; first fault: read of 0x00000000 at 0x00111510`.
  The pc of a data fault is approximate, the start of a block [F]: then it says "near".
- **A data abort alone is no crash today**: the program runs on and only `stop_on_fault` shows it [M]. That stays, and the guide says it.

### 5.3 An old core is refused (L1: `py/_paths.py`, `_client.py`, `_worker.py`)
When the core file is one of the **default** places (`dl/lazpy-core` or the fetched folder) and `LAZ_CORE` is not set, its version is compared after `azh_open`, before the boot,
with the `lazpy.N` in the core file name of `py/data/pins.json`. Older: `BootError`: `the core at <path> is lazpy.8, this libazahar needs lazpy.9: run tools/fetch.sh --lazpy-core --force
(or python -m libazahar fetch), or name a core with LAZ_CORE`. Equal, newer or a stock core: go on. A core named by the caller is never refused. The test is on the **path**, because
`_cli.py`, `library.py`, `_scene.py` and `_speed_cli.py` call `core_path()` themselves and pass the result on. An error, not a warning: the version line was in `host.log` and was overlooked.

### 5.4 Reboot, picture, faults, installed titles (L2, Python only)
```python
emu.reboot() -> None                 # close, start again: same app, arguments and SD folder; cold boot, never the state
emu.starts: int                      # 1 after the constructor; reboot() and reset() add 1
emu.picture() -> Picture             # top, bottom, right, frame, top_changed, bottom_changed
emu.inject(kind, *, tid=None) -> Injection     # kind: "hang", "abort", "break"; Injection.undo(); also a context manager
emu.sd_read_only(on: bool) -> None   # Mac and Linux
Emulator(..., installed=[path, ...]) # .cia files put in the emulated SD before the boot; needs home=True (or "hold")
```
- `reboot()` also works after `guest_exited` (which closes the emulator today), `GuestError` and `HostCrashed`: slice A's "it ended, go on" (0.65 s [M]). `sd_seed`, `fresh_sd` and
  `state=` are not applied again. It refuses inside `Wireless`/a group and inside a callback exactly as `reset()` does (`py/emulator.py:1709-1724` [C]), and like it re-applies breakpoints,
  watchpoints, `sd_links`, cheats and the call log. The guest clock starts again at its fixed time.
- `picture()` compares with the picture of the last `picture()` call; the first call, and the first after `reset`, `reboot` or a state load, says changed. Cost: about 0.02 ms for the
  compare [M] plus the copy of the screens, 1.25 ms [M]. At a resolution factor over 1 it raises the same error as the raw picture. `screens()` is untouched.
- `inject` writes at the thread's pc: hang = branch to itself; abort = `mov r0,#0; ldr r0,[r0]; b .`; break = `svc 0x3C` with r0 = 0, then `b .` [F, M: all three work]. ARM or Thumb by
  the thread's CPSR. Without `tid`: the program's main thread. **An abort is seen only with `stop_on_fault=True`** (or `after_end="stay"` on lazpy.10).
  `undo()` always puts back the bytes, the pc and r0; it then raises `StateError("the program has already crashed: use reboot() or load_state()")` only if the emulator
  has reported a crash (`GuestError`, `app_crashed`). While one is active `save_state` raises `StateError("an injected hang is active: undo it before saving a state")`.
  The pc is often inside a system-call wrapper that all threads share, so another thread can run into it: said in the docstring and the guide.
- `sd_read_only` changes the mode of `emu.sd`; undone by `close()`, `reboot()`, and at the next open of the same folder (a killed driver leaves it read-only). Windows:
  `ArgumentError("sd_read_only is not available on Windows")`.
- `installed`: folder layout as in `runs/p53/facts/home.md`. A program then jumps by itself. After a jump the guest clock restarts, and breakpoints, cheats, call log and symbols
  still belong to the first program. A `.3dsx` can jump **to** an installed title; only the way back fails, as its title id is 0 [M]. In slice A the docstring and the guide
  say: do not load a state from before a jump after it.

**Replay, rewind, recipes.** The journal is `_journal.py`, `_rewind.py` (`_CONTROLS` `:48`, `changed` `:245-270`), `_split.py`; recipe lines are `set-at` (`_live_holder.py:1272`), keys in `_settings.py`.
| Action | Journal | Recipe |
|---|---|---|
| `resume_app`, `close_app`, `set_net` | a control in `_CONTROLS`, replayed at its frame | `set-at: FRAME app=resume`, `app=close`, `net=MODE` |
| `inject`, `undo` | breaks the stretch, as `reg` does | the recipe is marked incomplete (`recipe_incomplete`) |
| `reboot` | breaks the stretch, as `reset` does | ends the recipe there, as `live reset` does today |
| `sd_read_only` | breaks the stretch | marked incomplete |

### 5.5 Live and command line (L3, protocol 13)
| New | Does |
|---|---|
| `live symbols NAME [PATTERN]` | names, addresses and sizes, at most 50, says how many more |
| `live where NAME` | every thread: state, function, backtrace. For a hang |
| `live poke NAME TARGET HEX`, `--u32 VALUE` | writes once (today only `set freeze:` writes, every frame) |
| `live inject NAME hang/abort/break [--tid N]`, `live inject NAME undo` | 5.4 |
| `live reboot NAME` | 5.4 |
| `live start --keep` | the session outlives a crash, see below |
| `live events NAME`, `live resume NAME`, `live close-app NAME`, `live net NAME on/off/loopback` | 5.6 to 5.8 (core lazpy.10) |
| `start` and `run`: `--stay`, `--home hold`, `--net MODE`, `--installed FILE`, `--app-memory N` | the same |
| `--brief` on every live verb, or `LAZ_LIVE_BRIEF=1` | no embedded pictures, no app log, no host lines, on a clean stop no log tail |
| `python -m libazahar guide` | prints the agent guide |

- **`--keep`.** Today the holder ends the session on `GuestError`, `HostCrashed`, a fault stop and a guest exit (`_live_holder.py:630-676`, `:865-881` [C]). With `--keep` the reply is the same, plus
  `"kept": true`, and the session then accepts only `status`, `reboot`, `load-state` and `stop`; anything else: `the program has ended (<reason>): use reboot, load-state or stop`. `load-state` with a dead
  worker reboots first. A `HostTimeout` still ends the session. Without `--keep` nothing changes.
- Unknown name: `no symbol 'g_frame'; near: g_frame_pub, g_frames`. Double name: `symbol 'g_c3d_up' exists 2 times: 0x..., 0x...; give the address`.
- Function names beside every address in `threads`, `regs`, stops and faults; pc and lr in hex. `backtrace` without `--tid`: the main thread, and it says which.
- `run --json`: one `watch` key, with the data. `live clean NAME` cleans one session. `--help` lists `hunt`, `compare` and `speed`.
- Defaults of old verbs stay. Recipe files and `live reset` get rows for the new start flags.

### 5.6 Events, ended or crashed, and go on (K2, patches 0056 and 0057)
| Kind | Hook |
|---|---|
| start | end of `System::Load` and of a reset (`S/core/core.cpp`, near 825 [F]) |
| suspend, resume | `AppletManager::JumpToHomeMenu`; `LeaveHomeMenu` and patch 0016's no-menu branch |
| jump | `AppletManager::DoApplicationJump`; missing title: detail "not found, same title again" (`NS::RebootToTitle` falls back [C]) |
| end | `AppletManager::CloseApplication`; `SVC::ExitProcess` (`S/core/hle/kernel/svc.cpp:588`), the application's process only; one end per start |
| crash | `ExceptionRaised`, `SVC::Break` (`svc.cpp:1154-1171` [C]), `ThrowFatalError` (`S/core/hle/service/err/err_f.cpp:166` [F]), and with `stay` the first unmapped access |

- The list holds 64 records in the core, is not in save states, and is emptied by a state load, after which the running title is asked anew.
- `RunResult.events: Tuple[AppEvent, ...]`; `emu.running -> Optional[Running(title_id, name, file, state)]`, state `running`, `suspended`, `ended` or `crashed`. A plain return from `main` is not reported
  today [F]; now it is an `end` event even without `stay`, and `stopped_by` stays `frames`.
- **Title of a state (wave 2, L2).** When the running title is not the booted one, `save_state` writes `<state>.title` (16 hex digits) beside the state; slots and rewind keep it in memory.
  `load_state` in another running title raises, before any request to the worker, `StateError("this state was saved in title 0004...., this emulator runs 0004....")`.
- **Always:** after the first exception, `parent.PrepareReschedule()` (it halts the processor, `arm_dynarmic.cpp:465` [C]) ends the slice: one dump, not 366,566.
- **`Emulator(after_end="stay")`** (default `"close"`). At an end or crash the core stops the program's threads, does not ask for a shutdown and sets no error. `run()` returns at that frame with
  `stopped_by` `"app_ended"` or `"app_crashed"` and the crash fields filled. Later runs give `frames` with the last picture standing; memory, threads and registers stay readable. Then `reboot()` or `load_state()`.
- **`stay` together with `stop_on_fault`: stay wins.** The stop is `app_crashed`, the fault details are filled in, and the live holder does not end.

### 5.7 HOME with the program held (K2, patch 0058)
- `home="hold"` beside `True` and `False`. HOME then suspends the program and it **stays** suspended: `emu.suspended` is True.
- `emu.resume_app()`; `emu.close_app(frames=600)`: asks the program to end, as closing it from the HOME Menu does, and runs until the `end` event. If it does not come:
  `StateError("the program did not end within 600 frames after it was asked to")`; the emulator stays usable. (`HostTimeout` would mean "the worker was killed".)
- Nothing held: `StateError("no program is held: press HOME first")`. A real HOME Menu registered (`GetAppletSlot(HomeMenu)->registered`, `applet_manager.cpp:1027-1033` [C]): all three raise
  `StateError("a HOME Menu is running: use its own buttons")`.
- Core, `S/core/hle/service/apt/applet_manager.cpp`: `JumpToHomeMenu`, 0016's branch: with hold on, do not send `WakeupByPause`, set `lazpy_suspended`. Resume sends what `LeaveHomeMenu` sends. Close: clear the
  flag, `ordered_to_close_application = true`, `active_slot = Application`, send `WakeupByCancel`, as `OrderToCloseApplication` does [C]. `ButtonUpdateEvent` sends no HOME while held.
- `BOOST_CLASS_VERSION(AppletManager)` 1 -> 2, the flag is read only from version 2 on (`applet_manager.h:577, :613` [C]).
- Said in the guide: other threads of the program go on while it is held, unless the program stops them itself [I].

### 5.8 The guest's network (K1, patch 0054)
- `Emulator(net="on")` is today's behaviour. `"off"`: the console says it has no connection, every lookup and connection fails. `"loopback"`: only 127.0.0.0/8, `::1` and the name `localhost`; every
  other name is refused **without** asking a name server. `emu.set_net(mode)` switches while it runs (the "lost network" fault). `Pool` and `Wireless` pass it on.
- One function `lazpy_net_allows(address)`, and `lazpy_net_allows_name(name)`, in a new file `S/citra_libretro/lazpy/net_mode.cpp`. Doors, all [C]:
  - `S/core/hle/service/soc/soc_u.cpp`: `Bind` :878 (loopback: `0.0.0.0` becomes `127.0.0.1`), `Connect` :1786, `SendToOther` :1129 with its own `::sendto` :1168/:1171, and `SendToImpl` ~:1185, through which
    `SendToSingle` and `SendToMultiple` go; `GetHostByAddr` :1699, `GetHostByName` :1725, `GetAddrInfoImpl` :2096, `GetNameInfoImpl` :2163, `GetHostId` :1088, `GetNetworkOpt` :2041.
  - IPv6 (`ToPlatform` :663): in loopback all but `::1` is refused.
  - `GetDefaultInterfaceInfo` :2322 opens a real TCP connection to a public address to learn the console's own, and caches the result. Use a UDP socket's `connect`, which sends no packet and gives
    the same answer [I]; `off` and `loopback` never ask (loopback says 127.0.0.1); `set_net` clears the cache.
  - `S/core/hle/service/http/http_c.cpp`: `MakeRequestNonSSL` :478, `MakeRequestSSL` :500, on `url_info.host`. The core never follows a redirect by itself; the program's next request is checked again.
  - `S/core/hle/service/ac/ac.cpp`: `GetStatus` :112 **and** `GetWifiStatus` :120.
- `off` also ends open connections: the next send or receive fails. Errors go through the file's own errno table ("network unreachable"). That a real console gives the same code is [I]: the guide says
  "fails", not which code.

### 5.9 Memory (K1, patches 0050 to 0053, in this order)
One New copy is 2,302 MB after 600 frames; Old 1,760 [M].

| Patch | Where | Change | Expected | Default |
|---|---|---|---|---|
| 0050 | `externals/dynarmic/.../backend/arm64/a32_address_space.cpp`, about 366, end of `EmitPrelude` | `mem.invalidate_all()` touches all 8 caches of 128 MB [C]; invalidate only from the start of the block to `end_of_prelude` | -1,024 MB, Old -512 [I] | on |
| 0051 | `S/video_core/renderer_vulkan/vk_texture_runtime.cpp:162` | `UPLOAD_BUFFER_SIZE` 512 MB -> the bytes of U4 x 4, rounded up to a power of two, at least 64 MB (the largest cube with all its levels is 32 MB [I]); 512 stays with custom textures or a resolution factor over 1 | about -450 MB [I] | on |
| 0052 | `S/core/savestate.cpp:280-328`, the save and load entries in `S/citra_libretro/citra_libretro.cpp:740-860` | with the option on, `FreeStateBuffers()` [C] once the frontend has its copy: at the end of `retro_serialize` and `retro_unserialize`, never in `retro_serialize_size` | -630 to -1,010 MB after the first state [M: the size] | **off**, `Emulator(free_state_buffers=True)` |
| 0053 | `S/core/memory.cpp:106`, `:347-358` | guest memory from `mmap`/`VirtualAlloc`, not a zeroed array [C]; at a state load, blocks that are all zero are not written. File format unchanged | up to -180 MB [F] | on |

- **The state buffers matter most to them:** their copies start from a saved state, so the buffers are filled at once, and a load writes the whole guest memory (`memory.cpp:353-355` [C]).
- 0053: before a load the old pages are dropped **at the same address** (Mac: `mmap` with `MAP_FIXED` again, as `MADV_DONTNEED` does not zero there; Linux: `MADV_DONTNEED`; Windows: write everything, as today).
  It is dropped if U3 shows under 100 MB on a state boot.
- The estimate for all four, 0.6 to 0.7 GB for a fresh boot, is [I]. 0050 is for arm64 (Mac) only; on the PC nothing changes there [I].

## 6. Old 3DS
**A pass on the Old model is no proof of real Old 3DS speed.** That sentence stays where it is today.

### Now: right without any number (K1, patch 0055, unless named)
| What | Where |
|---|---|
| ZL, ZR and C-stick read as "not pressed" on Old | `S/core/hle/service/ir/ir_rst.cpp` `WriteEntry` [C]: after the buttons are read, all zero if not a New 3DS |
| `Emulator(app_memory=N)`: the memory a `.3dsx` gets, 32, 64, 72, 80 or 96 MB. **Default unchanged** (96 on both, `S/core/loader/loader.h:146-151` [C]) | `citra_lazpy_3dsx_memory`; other file types: `ArgumentError("app_memory is for .3dsx files: a .cia or .cxi carries it in its header")` (L2) |
| No 4 MB of extra New 3DS memory on Old | `S/core/hle/kernel/memory.cpp:125` [F]; the lane checks first that the Old kernel has none, else leaves it out |
| Guide: test an installed program as `.cxi`, since a `.3dsx` hides the 64 MB limit; the list of what the Old model does not show gets its missing points | `docs/USING.md` 10d, `docs/AGENTS.md` (L4) |
| `tools/measure_compare.py REAL EMU`: two result files of the measuring program (tab-separated: name, mode, repeats, min, median, max, unit) -> real, emulated, ratio, worst first; rows in one file only are listed; a bad line is an error with its number | new (L4) |

### Waits for the numbers
The 3DS-MCP session writes the measuring program (`runs/p53/facts/measure-ask.md`) and runs it on a real Old and a real New 3DS. The same `.3dsx` runs in our emulator.

| Number | What it changes |
|---|---|
| M1 memory given | the default of `app_memory` on Old and New |
| M2 processor | cost per instruction, or only `citra_cpu_clock_percentage`; whether `speedup` really is 3x |
| M3 memory and caches | nothing in the core at first: "real is N times slower on large data" in the guide and the `speed` report |
| M4 graphics | the guess of 400 ns per triangle, and the cost of fills and transfers |
| M5 core 1 | whether a thread there is refused before the time limit is set, and its share (`svc.cpp:1286-1325`, `resource_limit.cpp:79-156` [F]) |
| M6 limits | which limit refuses, and with which code (`resource_limit.cpp:54-66` [F]) |
| M7 New-only services on Old | the answers of MVD, QTM, NFC (`S/core/hle/service/service.cpp:80-100`), and whether `ir:rst` exists on Old at all |
| M8-M10 SD card, call costs, timer | documentation; a patch only if a difference makes a program fail |

If M1 (one constant) and M7 (three answers) are here **before** the freeze, they go into 0055; the freeze does not wait. M2, M4, M5, M6 change timing for every user: a later core, own plan.

## 7. Lanes
All sonnet, each in its own worktree from `main` **after 1.15.0 is merged**. Agents commit in their worktree, never on `main`, never push, and write `runs/p53/report-<lane>.md`.

| Lane | Owns (nobody else edits these) | Builds | Accepted when |
|---|---|---|---|
| **L1 host and worker** | `host/*`, `Makefile`, `py/_abi.py`, `_host.py`, `_worker.py`, `_client.py`, `_paths.py`, `errors.py`, `tests/host/`, `tests/hostfake/`, `tests/python/fakeworker.py` | 5.1, 5.2, 5.3 | U2, A1, A2, A3, A11 green |
| **L2 library** | `py/emulator.py`, `results.py`, `pool.py`, `wireless.py`, `library.py`, `_cfg.py`, `__init__.py`, `_controls.py`, `_settings.py`, `_journal.py`, `_rewind.py`, `_split.py`, `_slots.py`, new `_inject.py`, `_install.py`, `tests/python/fakeemu.py` | 5.4, function names in errors; wave 2: 5.6 to 5.8, `app_memory`, `free_state_buffers` | A4 to A6 green; wave 2: C4 to C7 through Python |
| **L3 live and command line** | `py/live.py`, `_live_*.py`, `_cli.py`, `elf.py`, `tests/python/fakeholder.py` | 5.5; wave 2: the core verbs | A8, A9 green |
| **L4 test apps, guide, tool** | `testapp*/`, `examples/`, `docs/AGENTS.md`, `docs/USING.md`, `README.md`, `tools/measure_compare.py`, `pyproject.toml`, `tools/mkpins.py` and `py/data/` (the guide's copy) | the keys below **first**, then the tool, then the guide | A10 green, then section 8 |
| **K1 core: memory, network, Old** | patches 0050 to 0055; owner of `S/core/memory.cpp` | 5.8, 5.9, 6 | C1, C2, C7, C8 green on its dev core |
| **K2 core: exports, events, stay, HOME; joiner** | patches 0049 and 0056 to 0058, `core/EXPORTS`, the `.def` part of 0026, `core/README.md`, `core/options-lazpy.txt`, `core/PIN*`, `0005` (version) | 5.1 (core side), 5.6, 5.7 | C3 to C6, C9 green on its dev core |

The main loop owns `docs/map/*`, `docs/status/*`, `STATUS.md`, `tools/fetch.sh` with the pins, `docs/storage/in-use.tsv`, `docs/hours.tsv`.

**Shared core files.** The build applies patches in number order with `--fuzz 0`, and 15 patches already touch `citra_libretro.cpp`. So **0049 (K2) alone** edits `citra_libretro.cpp`'s export part, `core_settings.cpp`,
`lazpy/hooks.h`, `CMakeLists.txt` and the `.def`: all five exports as stubs that return -1, all options, their values as plain globals in `lazpy/hooks.h`, two new files `lazpy/net_mode.cpp` (then K1's) and `lazpy/app_events.cpp` (then
K2's). K1 may edit `citra_libretro.cpp` only inside the save and load entries (0052). The unmapped-access hook of `stay` uses the existing `g_fault_hook`; if `memory.cpp` must change for it, that is in 0057, made on top of K1's 0053.

**Test app keys (L4, first; its own commit):** `abort=F` (one null **read** at frame F), `undef=F` (an undefined instruction; with `abort` on the same frame the read comes first), `spin=F` (main thread loops for ever), `uploads=N` (N changed 512x512 textures
per frame), `jump=F:TITLEID` (code: `runs/p53/facts/home/jump.c`). They must work without `home`, `bp`, `watch` or `sys` (`testapp/source/hooks.c:258` [C]). Existing keys are used where they fit: `exit_at`, `break_at`, `home=2` (`home=1`
**refuses** HOME, `hooks.c:166` [C]), `hang`. `testapp-connect` gets `addr=`, `name=`, `every=N`: each N frames one `connect`, one `getaddrinfo`, one `httpc` GET of `http://addr:port/`, one result word each; defaults keep today's behaviour.

**Order**
1. **Before wave 1 (main loop):** 1.15.0 public and merged; `tools/fetch.sh` and `pins.json` name lazpy.9; `dl/lazpy-core` in the main checkout fetched again.
   First keep both old cores as `runs/p53/cores/lazpy8.dylib` and `lazpy9.dylib` (C2, C3, C9 and C10 need them). Until the fetch, every run sets `LAZ_CORE` to the lazpy.9 file.
2. **First commits, merged at once:** L1's ABI 15, L4's keys, K2's 0049. L2 and L3 start after L1's; K1 starts at once with the dev core and 0050, and takes 0049 in before 0052.
3. **Wave 1, side by side:** all six. Merge order: L1, L2, L3, L4's rest. Slice A's batch once. **Hand the commit id to the 3DS-MCP session**, with the line "fetch the core again; `host.log` must say lazpy.9".
4. **Core freeze:** K2 rebases its patches on K1's, builds the joined tree, runs batch C once; then lazpy.10 for Mac, Windows and Linux.
5. **Wave 2:** L1 (only what the real exports show), L2, L3 join the core, in that order; L4 finishes the guide.
6. The newcomer (8), one opus as-built review of the whole phase, fixes, the full suite once per system, the release steps as for 1.15.0. 7. Their proof (10).

**Side by side.** Writing: all six. Emulator runs on this Mac (18 GB, 2.3 GB a copy): one lane at a time by `tools/maclock.sh`, at most two copies, as other sessions share the machine. Core builds never two at once on the Mac, under the
same lock. K1 builds `runs/p53/devcore-k1` from lazpy.9's patches and clones it for K2 (`devcore-k2`) before its first own patch; never the main checkout's `build-core/`.
**Agents, whole job:** 2 to 3 expensive (planner, reviewer, as-built reviewer), one at a time; cheap: 7 fact lanes (done), 6 builders, 1 or 2 newcomers; never more than 6 at once.

## 8. The agent guide
`docs/AGENTS.md`, at most 8 KB, shipped in the wheel the way `options-default.txt` is, printed by `python -m libazahar guide`, linked in the first lines of `README.md` and `docs/USING.md`.

1. Five lines: what this is, `python -m libazahar doctor`, `LAZ_LIVE_DIR` per project, `LAZ_LIVE_BRIEF=1`, stop your own sessions (2 live, 4 copies at most).
2. One block per task, each with the exact call, **the one field that proves it**, and the trap: start and see (`live start`, `live shot`); buttons and touch (`live do "press A 6; touch 160 120 6"`); keep it running (`live status`); state and restart
   (`save-state`, `load-state`, `reboot`); a variable by name (`symbols`, `peek`, `poke`); a hang and a crash (`where`, `--keep`, `--fault`, later `events`, `--stay`); Old and New (`--model`); two side by side; faults (`inject`, `net`, lid, `sd_read_only`); HOME held.
3. The same from Python, one 20-line example: `Emulator`, `run(1)`, `picture()`, `reboot()`, later `events`.
4. Table of errors: class, what it means, next step. `ArgumentError`, `BootError`, `StateError`, `GuestError`, `HostTimeout`, `HostCrashed`, `NeedsLazpyCore`, `SessionEnded`; and `stopped_by`, value by value.
5. What a pass here does not prove: speed, the Old 3DS, anything on real hardware.

**Its test.** One fresh sonnet that has seen nothing of this project gets the guide, a test app and a built tree. It does the 8 tasks of `runs/p53/facts/newcomer.md` and three new ones: a program crashes and the agent goes on; HOME held and resumed; the network lost in the
middle. It may open other docs but must note each. **Pass:** all 11 reached, at most 12 KB read (it was about 90 [M]), no wrong turn caused by a wrong or missing sentence. Every wrong turn is fixed; only the tasks whose text changed are tried again, by another fresh agent, once.

## 9. Test plan
New tests go in `tests/python/test_p53_<lane>*.py`. The test app reads its keys at boot, so a boot (under 1 s) is the shortest way; states are used only where a state is the thing tested. Every live script prints the core's version line and stops if it is not the wanted one.

### Batch A: slice A, on lazpy.9
| # | Lane | Behaviour | Input | Tool | Pass | Red on |
|---|---|---|---|---|---|---|
| A1 | L1 | a crash of the worker is quiet and named, with the true address | the worker on the stand-in host: a real write to a known bad address, then `os.kill(pid, SIGBUS)` | pytest, no core | `HostCrashed`, `signal` right for both, the address and a native frame in the text; Mac: 20 s later no new crash report | bare signal number: reads as `GuestError`; ours installed before faulthandler: wrong address. Both are quiet |
| A2 | L1 | the log is capped, the debug-text stop still works | 100,000 core lines, the wanted text in the last | C check | file under the cap, one "dropped" line, stop seen | no cap |
| A3 | L1 | a crash names type, pc, function and first fault | testapp `undef=60`, batch of 70 frames; `abort=60` with `stop_on_fault=True`; both keys at 60 | live, 3 boots | `GuestError` with pc and `where`; `stopped_by="fault"` with its place; `GuestError.fault` filled with `stop_on_fault` off; `host.log` under 5 MB | hook armed only with `stop_on_fault` |
| A4 | L2 | reboot: same card, new count, also after a crash | A3's first emulator, a file written on its SD | same boot as A3 | file there, `starts == 2`, frames run | `fresh_sd` applied again |
| A5 | L2 | picture flags | testapp, 3 runs: moving, still, after `reset` | live, 1 boot | True, False, True for the top screen | never forgets the last picture |
| A6 | L2 | inject: hang and undo, save refused meanwhile; break; abort; read-only card | testapp with `elf=`, `stop_on_fault=True` | same boot as A5 | counter stands, `save_state` raises, goes on after undo; break: `guest_break`, goes on after undo; abort: `fault` at the injected pc; a write fails, then works | undo leaves the pc |
| A7 | L2 | `installed=` puts a title where a program can jump to it | testapp `jump=60:` + the id in `testapp-files/app.rsf`, `testapp-files.cia` | live, 1 boot | `host.log` names the target's `Program ID` after frame 60 | the file put one folder off |
| A8 | L3 | new verbs, texts, `--brief`, one `watch` key, protocol 12 refused | `fakeemu.py`, `fakeholder.py` | fast pytest | exact texts; brief reply under 1 KB | each text by its own assert |
| A9 | L3 | `where` finds a spinning main thread; a kept session goes on after a crash | testapp `spin=300` with `undef=60`, `live start --keep`, `do`, `reboot` with the key file changed to `spin` only | live, 2 boots | after the crash `peek` is refused with the text, `reboot` runs; main thread first, its function named | session ended |
| A10 | L4 | the compare tool; the new keys are parsed | two small made-up files, one bad line; `testapp/tests/host_test.c` | fast pytest, C check | order, ratio, line number of the error | sorted by name |
| A11 | L1 | an old default core is refused, a named one is not | the stand-in host with version `lazpy.8`, a made-up pins file | fast pytest | the text of 5.3; with `LAZ_CORE` it boots | compare as text: `lazpy.10` < `lazpy.9` |

### Batch C: the core, first on the dev core, once more on lazpy.10
| # | Lane | Behaviour | Input | Tool | Pass | Red on |
|---|---|---|---|---|---|---|
| C1 | K1 | memory per copy; time of a save and a load | testapp, 600 frames: fresh boot; boot from a state and 3 saves with `free_state_buffers` | `footprint`, 2 boots | each at most 1.0 GB; the numbers and the extra time per load go in the record | lazpy.9: 2.3 GB and more |
| C2 | K1 | texture-heavy frames look the same | testapp `uploads=8`, 300 frames | picture compare with lazpy.9 | equal | a 1 MB buffer |
| C3 | K2 | states of lazpy.8 and .9 load; the first picture is right | one testapp state of each, made once, kept in `runs/p53/states/` with its recipe | live, 2 boots | equal to the picture saved with it | flag read without the version check |
| C4 | K2, L2 | events: start, jump, title not found, end by `return`; running title; a state of the other title is refused | A7's pair, a state saved before the jump; then testapp `jump=60:` an id that is not there, `exit_at=120` | live, 2 boots | kinds in order, one end per start, right title; `StateError` with 0 requests sent | no hook in `ExitProcess`; guard removed |
| C5 | K2 | stay: undefined instruction, data fault, break, end | testapp `undef=60`, `abort=60` (with `stop_on_fault=True`), `break_at=60`, `exit_at=60` | live, 4 boots, 1 s each | right `stopped_by`, one dump in the log, 60 more frames, memory readable, `reboot()` works | `stay` off |
| C6 | K2, L2 | HOME held: stands, resumes; closed; a state saved while held; a recipe replays it | testapp `home=2` | live, 3 boots | counter stands 120 frames, goes on; `end` event; the loaded state is still held; the replay ends on the same picture | wakeup sent at once; no `app=resume` line |
| C7 | K1 | network: off, loopback, on, lost while running | testapp-connect, a small server on the Mac's own LAN address and one on 127.0.0.1; see below | live, 1 boot, `set_net` between | see below | in loopback every address is allowed |
| C8 | K1 | Old: ZL, ZR, C-stick are silent; `app_memory=64` holds | testapp as Old, keys pressed; the console's own memory words read with `emu.memory.u32` (type at `0x1FF80030`, size at `0x1FF80040` [I]) | live, 1 boot | 0 on Old; the size is 64 MB | today's core |
| C9 | K2 | guard: HOME in a program without video memory | `testapp-files.cia` (maps none [F]), `home=True`, HOME, resume | live, 1 boot | runs on | lazpy.8, after L1's quiet handler is in. If lazpy.8 does not crash here the row is dropped and phase 51's record stands |
| C10 | K2 | nothing changes for others | testapp `draw=3d cube=1`, 3,600 frames, no new argument | picture and tick compare with lazpy.9 | equal | the new keys on by default |

**C7 in detail, all on this Mac.** The script finds the LAN address at run time by the `connect` of a UDP socket, which sends nothing, and the computer's own `.local` name; both go only into the control file in the run folder, which is deleted, and are never printed. No LAN address, or the macOS firewall on (a
listener could open a dialog): skip with that reason. Pass: `on`: connect, HTTP and lookup of the own name reach the server or succeed; `loopback`: all three refused for the LAN address and name, all three fine for `127.0.0.1` and `localhost`, nothing seen by the LAN server; `off`: all refused, no wait, and the
system says "no connection"; back to `on` in the same boot: works again.

Batch A is one script; the live tests share boots as shown. The core lanes run only their own rows on their dev core. On lazpy.10 the whole of batch C runs once on the Mac; Windows and Linux run A1, C2, C4, C5 and C10. The aim is about one minute per script; C10 and C2 may take longer and run last.

**Size.** Too narrow? Two gaps are left on purpose: which error code a real console gives without a network, and the send-to calls, IPv6 and the encrypted HTTP path, which use the same check but no app of ours calls them; the as-built review reads those lines. Overkill? C5 has four boots because each is a different hook in the
core; A3 checks the message, C5 that the emulator goes on. A7 stays beside C4 because slice A is handed over before C4 can run; on lazpy.10 only C4 runs. No row tests both `live` and Python for the same thing: A8 proves the verbs against the stand-in, A9 what needs a real thread and a real crash. Too edge-heavy? No: every row is
something their agent does or meets in its first hour, except C9, which guards a crash that already happened.

## 10. Exit gate
1. Batches A and C green on lazpy.10, the full suite once per system.
2. A copy started from a state, with `free_state_buffers`, is at most 1.0 GB on the Mac; three copies' sum is written down.
3. The newcomer passes (8).
4. **Their session** runs `run_t1_5.py` on the release candidate, with its red run, then `run_g2.py` with its default ten minutes. Exit 3 means "not run", not "passed" [C].
5. A worker crashed on purpose on the Mac leaves no window and no report.
6. `release-legal-audit` before the push, as always.

If 4 cannot run in time (their gate G2 on 1.13.0 is still open, and they move only after it), the release goes out without that claim, and the item stays open.

## 11. Requests to the 3DS-MCP session
| When | Request | What they can delete then |
|---|---|---|
| now | say which of slice A they would use first; keep the pin on 1.13.0 until G2 is closed | - |
| now | one state of theirs, or its recipe, tried on lazpy.10 before they move; if it does not load, they make it again | - |
| slice A | try it in a second clone, with the core fetched again: `picture()`, `reboot()`, `GuestError.where`; point the pretend SD card at `emu.sd`, so that both sides see one card | their own compare of pictures |
| slice A | faults "frozen" and "crash" through `emu.inject()` (an abort needs `stop_on_fault=True`); the dead picture stays in their bridge | the stand-ins for these two in `tests/emu/test_desk.py` |
| lazpy.10 | `after_end="stay"`, `RunResult.events`, `emu.running` | the `guest_exited` special case in `Bridge._run_frame`, `--title`, reading the title from the `.meta` text |
| lazpy.10 | `home="hold"`, `resume_app()`, `close_app()` | HOME only counted (`home_presses`) |
| lazpy.10 | `net="loopback"` or `"off"` per copy | the macOS sandbox profile, only after C7 is green **and** they have checked it themselves |
| lazpy.10 | `free_state_buffers=True`; set `MEMORY_PER_COPY` from C1's number for a state boot, not from our estimate | - |
| lazpy.10 | run `run_t1_5.py`, then `run_g2.py`, and send the output | - |
| any time | the results of the measuring program; M1 and M7 first, as they can still reach this core | - |

## 12. Risks
| Risk | Answer |
|---|---|
| The memory estimate is wrong for copies started from a state | U3 measures it right after the one-line patch 0050; the gate is 1.0 GB, not 0.7 |
| A smaller upload buffer breaks a heavy scene | U4 before choosing; C2; 512 MB stays for custom textures |
| Partial invalidation in 0050 leaves old code in the processor's cache | per-block invalidation is already the normal path [C]; C10 over 3,600 frames; fallback: leave 0050 out, which costs 1 GB per copy |
| Held HOME confuses the program manager (a wrong slot, a lost message) | the largest unknown of K2; it copies the existing close and resume paths, C6; fallback: ship without `hold`, the rest does not depend on it |
| Our signal handler and the JIT's own on Linux | ours is set before the core loads, so the JIT's hands on to it [I]; A1 on Linux, plus the live suite there |
| Two core lanes collide at the join | 0049 first, one block of numbers per lane, K2 joins |
| A test or a user runs an old core | 5.3, A11, and the version line in every script |
| Two big files, `emulator.py` and `_live_holder.py`, block others | one owner each for the whole phase |

## 13. Decided by the main loop (2026-12-29)
HOME needs no patch; slice A is a commit; `--brief` is a switch, and the guide sets `LAZ_LIVE_BRIEF=1`; the core freeze does not wait for the Old 3DS numbers. Nothing is open.

## 14. Review answers (`runs/p53/review.md`)
- **B1** taken: running title and state guard in wave 2, inside C4; slice A keeps `installed=` (A7 reads `host.log`); `jump=` key added.
- **B2** taken: the host always arms the fault hook (5.2); A3 rewritten; `abort` is a null read.
- **B3** taken: C7 uses the Mac's own LAN address, a lookup and HTTP, all local; its red run allows every address.
- **S1** taken: section 1 is a result; the third crash report is named; U1 and the HOME patch are gone (0058 is now HOME held).
- **S2** taken: an old default core is an error (5.3, A11), and step 1 of the order fetches the core again.
- **S3** taken: `live start --keep` (5.5, A9); `stay` wins over the fault stop (5.6).
- **S4** taken: `undo()` always restores, raises only after a reported crash; A6 has all three kinds; the shared wrapper is said.
- **S5** taken: `home=2`, `break_at`, `exit_at`; no `exit` key.
- **S6** taken: ours is installed last and runs first; U2 is a C check; A1 has a real bad write. The red runs need no Linux: both mutants end quietly.
- **S7** taken: 0049 with stubs by K2, one block of numbers per lane, one owner per shared file, K2 joins.
- **S8** taken: owners in section 7; the keys merge first.
- **S9** taken: table in 5.4; the replay is in C6.
- **S10** taken: table in 5.1, L1's first commit.
- **S11** taken, except the redirect: the core never follows one (no `set_follow_location` in `http_c.cpp`), so the program's next request is checked anyway. Added: the core's own contact with a public address.
- **S12** taken: `picture_same_frames` is cut; the resolution factor and the full cost are said.
- **S13** taken: `StateError` in all cases, also with a real HOME Menu.
- **S14** taken: two rows in "Left out".
- **S15** taken: exceptions named in decision 2; freeing the state buffers is an option, off, so U5 is only a number in C1.
- **Nits** 1, 3 re-marked; 2 both costs; 4 batch of 70 frames; 5 waits 20 s; 6 mode restored at the next open; 7 said in 5.4; 8 corrected; 9 U6 only for the ordered close, fallback cut; 10 true total in section 7; 11 mentions shortened.
