# Phase 10 plan: live sessions (laz-1000)

Status: draft for the one opus review (written 2026-12-15). Nothing is built before the revision.
Item: `docs/status/lazpy/1-in-progress/1000-phase-10-live-session.md` (hours key `phase-10`). Spec: the requester's
words, kept verbatim in the ignored `runs/p10/request.md`.

## 0. Reading

Read with this plan: `python/libazahar/emulator.py` (the `Emulator` a holder owns), `_client.py` (worker spawn, slot,
death mapping), `_worker.py` (parent watch), `_job.py` (Windows kill-on-close job), `_slots.py` (lock files),
`_cli.py` (the command line this phase extends), `inputs.py` (items, `fold`, `Held`), USING sections 2a, 3, 4, 4a, 10,
10a, 13 and 15a. The C host is not read: this phase does not change it (D1).

## 1. What it delivers (the exit gate)

A **live session**: a named emulator that stays up between short command-line calls, so a caller drives a 3DS app step
by step, looks at both screens after each step and decides the next step. Shape (section 3 has every flag):

```
python -m libazahar live start NAME APP [--sd-seed DIR] [--state P] [--idle MIN] [--log REL]
python -m libazahar live do NAME "press A 6; wait 30; hold UP 40; touch 160 120 4; shot"
python -m libazahar live shot | save-state P | load-state P | copy-sd FILE DEST | recipe | stop   NAME
python -m libazahar live list [--all]       python -m libazahar live clean
```

Exit gate (all must hold, on the Mac **and** on the Windows PC):
1. `start` returns once the app has booted, and the session survives the end of the calling process: on the PC, the
   end of the ssh call that started it.
2. One `do` call runs the steps with exact-frame inputs and returns the frame total, the paths of a fresh top and bottom
   PNG, and the new log lines. On the PC that is one ssh call, PNGs included (`--json --embed`).
3. `shot`, `save-state`, `load-state`, `copy-sd`, `stop` and `list` work on a live session.
4. At most 4 sessions (`LAZ_LIVE_MAX`); a 5th `start` fails at once with exit 13 and a plain reason.
5. A session ends cleanly on `stop`, on a guest fault, a guest error or a guest exit (an end record is kept and shown by
   the next call, exit 14), and after 30 idle minutes (default). No process is left behind in any of these cases.
6. Every `do` appends to a recipe file; `live recipe NAME` prints a `run` command that replays the session's first
   segment from boot and gives the same testapp log fields and the same final PNGs.
7. No window opens, on either machine. The C host is unchanged.

## 2. Design decisions

**D1. The holder is a plain Python process that owns one `Emulator`; nothing changes in C.** The worker model already
does the hard part. `Emulator` spawns a worker that loads the host DLL. The worker dies with its parent: on macOS
through the kqueue `NOTE_EXIT` watch (`_worker.py:185-227`), on Windows through the kill-on-close job
(`_job.assign`, called from `_client.py:183-207`). So the holder is "a script that keeps an `Emulator` open and
listens for requests". It loads no native code itself and exits like any Python process. If the holder dies
(stop, idle, fault, kill), its worker dies with it. Making the worker itself the holder was considered and rejected.
The worker's pipe protocol is pickle over an inherited handle, and it is tied to one parent. Opening it to unrelated
processes would mean a new transport inside the process that holds the DLL, plus a new death model. The extra Python
process costs about 25 MB and nothing else. The C host has no gap for this phase: every operation the session needs
(run with exact inputs and stop-on-fault, shot, save, load, set_input, stats) is already a worker op
(`_worker.py:136-138`).

**D2. IPC: `multiprocessing.connection` `Listener`/`Client`, JSON bytes, authkey.** On macOS the listener is an
`AF_UNIX` socket at `<session>/ctl.sock`. If that path is over 100 bytes (macOS `sun_path` is 104), it moves to
`$TMPDIR/laz-<sha8 of session path>.sock`. On Windows it is an `AF_PIPE` named pipe
`\\.\pipe\libazahar-live-<NAME>-<16 hex>`. The address goes in `holder.json`. Messages are `send_bytes(json)` and
`recv_bytes()`, never `send`/`recv`, so no pickle crosses the boundary. The authkey is 32 random bytes in
`<session>/authkey` (mode 0600; on Windows the file sits in the user's profile or the session folder). Why this one:
- The same stdlib call works on both systems. The package already uses it (worker pipe), and the PC's Python 3.10
  has it.
- No TCP port: nothing to firewall, and no other user on the machine can reach it. The HMAC handshake refuses any
  client without the key.
- It blocks with no polling, so a `do` reply arrives the moment the batch ends.

Rejected: TCP loopback (a port to pick and clean up, reachable by any local process, firewall prompts on Windows).
Rejected: a file spool (polling latency, atomic-rename races, and the WinError 32 scanner locks seen on the PC's D:
disk).

Calls are serialised by a client-side lock file `<session>/call.lock`, taken with `_slots`' primitives and waited up
to `--wait S` (default 600). A Windows pipe holds only one pending instance, and `PipeClient` gives up after 20 s, so a
second caller during a long `do` would fail without the lock. Lock not taken in time: exit 13, `busy`.

**D3. Detach: a new session on POSIX; breakaway, else WMI, on Windows. An L0 probe fixes the order.** All of it lives
in `_live_spawn.py`, one function `spawn_holder(session_dir) -> pid`.
- macOS: `Popen(argv, start_new_session=True, stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL, close_fds=True)`. The
  holder must not inherit the caller's pipes. If it does, the caller (a tool call, `subprocess.run(capture_output=True)`,
  an ssh channel) waits for EOF forever. `setsid` keeps it alive when the caller's process group is killed.
- Windows, route A: `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW |
  BELOW_NORMAL_PRIORITY_CLASS`, with DEVNULL handles. This works only if sshd's job allows breakaway. If
  CreateProcess fails with ERROR_ACCESS_DENIED (5), route B runs.
- Windows, route B: `powershell -NoProfile -NonInteractive -EncodedCommand <b64>` running
  `Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine=...; CurrentDirectory=...}`.
  It returns the pid. WMI's process is parented outside the ssh job. The toolkit's notes record that a robocopy
  started this way outlived its ssh call, while `nohup` and `Start-Process` did not. `-EncodedCommand` avoids all
  quoting.
- The holder argv mirrors `_client._WORKER_SNIPPET` (`_client.py:28`):
  `[worker_python(), "-X", "utf8", "-I", "-c", "import sys;sys.path.insert(0,sys.argv[2]);from libazahar._live_holder
  import main;sys.exit(main(sys.argv[1]))", session_dir, pkg_parent]`. The snippet has no quote characters, so it
  survives the WMI command line. `worker_python()` (`_client.py:42-45`) is the base interpreter on Windows. A venv
  launcher would add a process between the holder and its pid.
- A WMI child does not inherit the ssh environment. So `start` writes the caller's whole environment into
  `session.json`, and the holder applies it before it imports anything that reads `LAZ_*`. Both routes then behave
  the same. The holder points its own stdout, stderr and `faulthandler` at `holder.log`.
- Rejected: `schtasks` (it runs in the interactive desktop session, and it leaves a task to clean up). It stays a
  third fallback, used only if L0 shows that both A and B fail.

**D4. Session folder = the `Emulator` workdir.** `<live_root>/<NAME>/` holds what an `Emulator` workdir always holds
(`sys/`, `shots/`, `host.log`, `host.map`, `worker.err`), plus `session.json` (the start arguments and environment),
`holder.json` (pid, address, start time, live slot), `holder.log`, `ready.json`, `end.json`, `recipe-<seg>.txt`,
`authkey`, `holder.lock`, `call.lock` and `ctl.sock`. `live_root` is `LAZ_LIVE_DIR`, else
`~/Library/Caches/libazahar-py/live` (macOS) or `%LOCALAPPDATA%\libazahar-py\live` (Windows). On the PC, the wrapper
sets `LAZ_LIVE_DIR=D:\lazpy\live\sessions`, under the rule that keeps emulator data off C:. `NAME` matches
`[A-Za-z0-9_-]{1,32}`. Anything else is exit 2.

**D5. Cap and liveness reuse `_slots`.** The holder takes one of `LAZ_LIVE_MAX` (default 4, 1..16) live-slot locks in
`<live_root>/slots` with `_slots._try_round(folder, n)` (`_slots.py:149-165`). It does not wait: a full set writes
`end.json` reason `cap` and exits. It also takes `<session>/holder.lock` the same way, which makes "is NAME alive" a
lock probe rather than a pid guess. The probe is `_cli._slot_is_free` (`_cli.py:276-304`), moved into `_slots` as
`probe_free(path)` and used by both. The worker then takes a machine slot through the normal path. The holder sets
`LAZ_SLOT_TIMEOUT` to `--slot-wait` (default 60) so that a busy machine fails `start` within a minute (exit 13,
`SlotTimeout`) rather than in an hour. So 4 live sessions hold all 4 default machine slots; section 9 asks about this.
On Windows, `start` first checks free RAM with `GlobalMemoryStatusEx` (at least 2 GB plus 0.6 GB per running copy,
the PC rule) and refuses with exit 13 below that.

**D6. `start` waits for the boot.** It writes `session.json`, spawns the holder and then waits until `ready.json` or
`end.json` appears (polled every 0.1 s, bounded by `--boot-timeout`, default 300, and by the holder pid staying
alive). It prints `ready NAME pid=P frame_total=T exact=on|off fault=die|off core=VERSION session=DIR`. Exact
inputs are on when the core is lazpy.3 or later: the holder parses `-lazpy.N` from `stats().core_version`, and
`exact_inputs=True` raises `NeedsLazpyCore` on older cores, so the check is cheap to prove. `--no-exact` turns it off.
Stop-on-fault is on when the core exports it (`--fault off` turns it off). On an older core both are off, and
`ready` says so. If NAME's folder exists and is not alive, it is moved to `<live_root>/_ended/<NAME>-<UTC stamp>`
first. If NAME is alive, the call fails with exit 2, `already running`.

**D7. The step language is pure Python, compiled into one batch per `do`** (`_live_steps.py`, no I/O). Steps are
separated by `;` or a newline, and `#` starts a comment. Keys are `A B X Y L R ZL ZR START SELECT UP DOWN LEFT RIGHT`
(case-insensitive, joined with `+`), taken from `inputs.Buttons`. Frames are batch frames, 1-based (USING 3):

| Step | Frames it uses | Items |
|---|---|---|
| `press KEYS [N=6]` | N + 1 | KEYS down at f, released at f+N (one release frame, so two presses read as two, USING 4) |
| `hold KEYS N` | N | KEYS down at f, released at f+N, which is the next step's first frame |
| `down KEYS` / `up KEYS` / `up all` | 0 | the held mask changes at f and stays until changed |
| `touch X Y [N=4]` | N + 1 | Touch at f, lifted at f+N |
| `circle X Y N` | N | Circle at f, centred at f+N |
| `wait N` | N | none |
| `shot` | 0 | a shot at the last frame run so far (`f-1`); at batch frame 0 the holder uses `emu.shot` |

Buttons are a whole mask in `Buttons` items, so the compiler keeps its own held mask and emits the full mask at each
change (`hold A 40` while `down B` is held emits `A+B`, then `B`). A release that lands on frame `batch_frames + 1`
cannot be an item (a bad argument, USING 3). The holder applies it with `emu.set_input` right after the batch, and the
recipe records it at that absolute frame. Limits per `do`: 36,000 frames, 64 shots (`AZH_MAX_SHOTS`), and 4,096 steps.
Every `do` ends with a shot of the last frame unless `--no-shot`. `live do NAME -` reads the steps from stdin, and
`--b64 TEXT` takes them base64-encoded. Both exist because shell quoting through ssh and PowerShell 5.1 is unreliable
(L0 checks which forms survive). Errors in the text are exit 2 before anything runs, with the step number and the
reason.

**D8. What `do` returns.** Plain output, one fact per line:
```
do 3 frames=+87 total=1543 stop=frames wall=1.62
shot frame=1500 top=<path> bottom=<path>
shot frame=1543 top=<path> bottom=<path>
log <line>
log ... 12 more (host.log)
recipe <path>
```
`--json` prints one object: `{ok, exit_code, session, do, frames, frame_total, stopped_by, wall_s, shots:[{frame_total,
top, bottom}], log:[...], log_more, recipe, fault, end}`. `--embed` adds `top_b64`/`bottom_b64` to the last shot, so a
caller on another machine gets the images in the same ssh call (about 2 x 100 KB of base64). The holder renames batch
shots to `shots/do-NNNN-fTTTTTT-top.png`, so a frame total that repeats after a `load-state` never overwrites an older
file. "New log lines" covers two logs. One is the bytes `host.log` gained since the last call (prefixed `host:`). The
other, given with `--log REL` at start (for example `testapp/log.txt`), is the bytes that SD file gained (prefixed
`sd:`). Each is tracked by a byte offset in the holder and capped at 40 lines per call, plus a count of the rest. The
SD offset resets after `load-state`, and a file that got shorter starts again from 0.

**D9. Faults and deaths.** The holder runs every batch with `stop_on_fault=True` (when on) and catches
`GuestError`, `HostTimeout`, `HostCrashed` and any other error. On any of them it writes `end.json` (reason, the
`MemoryFault` fields when there is one, the last shots, the tails of `host.log` and `worker.err`, frame total, wall
clock), replies to the pending call, closes the `Emulator`, releases its locks, removes the socket and exits. Exit
codes follow USING 3: 10 guest exited, 11 guest error or fault, 12 timeout, 13 crash, cap, busy or spawn failure.
**One new code: 14, "session not running".** It covers an unknown name and an ended session, and the end record is
printed with it. 14 is the first of the reserved 14-127, so USING 3 gains one row and the reserved range becomes
15-127. A client whose holder dies mid-call (EOF, or the pid gone) reads `end.json` when there is one, and otherwise
reports 13, `holder died` with the tail of `holder.log`.

**D10. Idle.** A daemon thread checks the time of the last request (kept under a lock) every 5 s. Past `--idle MIN`
(default 30, 0 means never) it ends the session with reason `idle`, the same way as D9. Test seam: `LAZ_LIVE_IDLE_S`
overrides it in seconds.

**D11. The recipe is an azhost input script, written from the holder's own fold.** Session frame `s` is `frame_total
- frame_total_at_ready`. The `run` replay counts from the same boot, so `s` is the replay's batch frame. After each
batch, the holder folds the batch items over its mirror of the held state (`inputs.fold`, `held_after`,
`inputs.py:158-193`). For each frame where the state changed it appends a 7-field record (`frame buttons tx ty td cx
cy`; the C-stick is not in the script and the step language has none). A comment line goes before each `do`'s
records: `# do N frames a..b: <text>`. The header comments hold the app path and its sha256, the seed folder, the
state, exact, the core version, and the replay command. `save-state` adds `# save-state P k=K`. Its drain frames run
with the held input, so the frame count simply moves on by K. `load-state` starts a new segment file,
`recipe-<n+1>.txt`, whose header names the state file. `live recipe NAME [--segment N]` prints:
`python -m libazahar run APP --frames T --inputs recipe-1.txt [--sd-seed DIR] [--state P] --exact-inputs --shot T`.
Records past T are left out. This needs **two new `run` flags**, `--exact-inputs` and `--stop-on-fault`
(`_cli.py:429-446` parser, `_run_once` at `_cli.py:192-204` passes them to `emu.run`). They are worth having on their
own.

**D12. `copy-sd NAME FILE DEST`.** FILE is relative to the SD root. The holder refuses absolute paths, `..` parts
and paths that resolve outside the SD (symlinks included), all with exit 2. It copies under its own serial loop, so no
batch runs during the copy. DEST is a path on the machine that runs the call. The output warns that a guest may not
have flushed a file it still has open. Over ssh, the toolkit wrapper pulls DEST back with scp.

**D13. Python API in `live.py`.** The command line is a thin printer over it:
```python
from libazahar import live
s = live.start("s1", "build/testapp.3dsx", sd_seed=None, state=None, idle_min=30, exact=None, fault="die",
               log="testapp/log.txt", slot_wait=60, boot_timeout=300)      # -> LiveSession
s = live.attach("s1")                       # LiveSession; raises SessionEnded(end) / SessionNotFound
r = s.do("press A 6; wait 30; shot")        # DoResult(frames, frame_total, stopped_by, wall_s, shots, log,
                                            #          log_more, recipe, fault)
s.shot() -> Shot;  s.save_state(p) -> SaveInfo;  s.load_state(p);  s.copy_sd("testapp/log.txt", dest)
s.stop(keep=False) -> dict (end record);  live.sessions(all=False) -> list[SessionInfo];  live.clean()
```
`SessionNotFound` and `SessionEnded` are new `LibAzaharError` subclasses in `errors.py` (both map to exit 14). Each
`LiveSession` method opens one connection, sends one request and closes, so objects hold no socket between calls and
any number of processes can attach.

**D14. Holder request loop.** It runs on a single thread, one request at a time: `do`, `shot`, `save_state`,
`load_state`, `copy_sd`, `status`, `stop`. A request is `{"op":..., "args":{...}}`, a reply `{"ok":..., ...}`. An
error reply carries `class`, `message` and `exit_code`. Unknown ops and bad args reply exit 2 and leave the session
alive. A malformed frame or failed auth drops that connection only.

## 3. The command line

`python -m libazahar live <verb>`. Subparser metavar at `_cli.py:425` becomes `{doctor,run,live}`, and `main`
(`_cli.py:450-453`) dispatches on three names. Every verb takes `--json`.

| Verb | Arguments and flags | Prints | Exit |
|---|---|---|---|
| `start` | `NAME APP [--sd-seed DIR] [--state P] [--idle MIN] [--log REL] [--no-exact] [--fault die\|off] [--slot-wait S] [--boot-timeout S] [--elf PATH]` | `ready ...` line (D6) | 0, 2, 3, 13 |
| `do` | `NAME STEPS\|- [--b64 TEXT] [--no-shot] [--embed] [--wait S] [--timeout S]` | D8 | 0, 2, 10-14 |
| `shot` | `NAME [--embed]` | `shot frame= top= bottom=` | 0, 13, 14 |
| `save-state` | `NAME P` | `saved k= frame=` (the frozen `run` line) | 0, 2, 13, 14 |
| `load-state` | `NAME P` | `loaded frame_total=T segment=N` | 0, 2, 13, 14 |
| `copy-sd` | `NAME FILE DEST` | `copied FILE -> DEST bytes=N` | 0, 2, 14 |
| `recipe` | `NAME [--segment N]` | the replay command, then the recipe path | 0, 14 |
| `stop` | `NAME [--keep]` | the end record, one line | 0, 14 |
| `list` | `[--all]` | `NAME state pid frames idle app size` per session; `--all` adds ended ones | 0 |
| `clean` | `[--older-than H]` | `removed N ended sessions (X MB)` | 0 |

`stop` deletes the heavy parts (`sys/`, `host.map`), about 5 MB plus the SD, unless `--keep`. It keeps the shots, the
logs, the recipes and `end.json`. Ended sessions keep the same slimming after a fault or idle end, because the holder
does it on the way out (except `sys/sdmc`, kept for `copy-sd`-style inspection after a fault, removed by `clean`).

## 4. Files

New (all in `python/libazahar/` unless noted):

| File | Lines (est.) | Owner lane | What |
|---|---|---|---|
| `_live_steps.py` | 150 | L1 | D7: parse, compile to `(frames, items, shots, trailing_release)`; pure |
| `_live_holder.py` | 330 | L1 | D1, D5, D8-D11, D14: `main(session_dir)`, `serve(session_dir, emu_factory=Emulator)`, recipe writer |
| `_live_spawn.py` | 140 | L1 POSIX, L2 Windows | D3: `holder_argv()`, `spawn_holder(session_dir)`, the two Windows routes, the RAM check |
| `live.py` | 260 | L1 | D2 client side, D6, D13: `start`, `attach`, `LiveSession`, `sessions`, `clean`, paths, `call.lock` |
| `tests/python/fakeemu.py` | 90 | L1 | an `Emulator` stand-in (frames, shots as tiny PNGs, a fake host.log, a fault on demand) for fast tests |
| `tests/python/fakeholder.py` | 20 | L1 | runs `_live_holder.serve` with `fakeemu`, so the spawn and CLI tests need no emulator |
| `tests/python/test_live_steps.py` | 160 | L1 | the step table, masks, limits, errors |
| `tests/python/test_live_session.py` | 220 | L1, L4 | fast: holder + client in subprocesses with `fakeholder`; detach; cap; idle; end records; exit 14 |
| `tests/python/test_live_session_live.py` | 200 | L1, L3, L4 | slow (emulator): testapp E2E, exact frames, recipe replay, probe fault |
| `tests/live_ssh_check.py` | 120 | L2 | generic: `--ssh ARGV --python P --cmd C --app A`; checks survival across ssh calls; no host names inside |

Changed:

| File:line | Change | Lane |
|---|---|---|
| `_cli.py:276-304` | `_win_slot_is_free` / `_slot_is_free` move to `_slots.probe_free(path)`; `slot_report` (`:307`) calls it | L1 |
| `_slots.py:149` | `_try_round` stays; add `probe_free(path) -> bool` and `try_lock(path) -> Optional[Slot]` beside it | L1 |
| `_cli.py:421-447` | the `live` subparser tree (section 3); `run` gains `--exact-inputs`, `--stop-on-fault` | L1, L3 |
| `_cli.py:192-204` | `_run_once` passes `exact_inputs` / `stop_on_fault`; a fault exits 11 through `exit_code_of` (`:169`) | L3 |
| `_cli.py:450-453` | `main` dispatches `doctor` / `run` / `live` (`command_live` in `live.py`, imported lazily) | L1 |
| `errors.py` | `SessionNotFound`, `SessionEnded` (exit 14) | L1 |
| `__init__.py` | export `live` lazily (it must not import `multiprocessing.connection` on `import libazahar`) | L1 |
| `docs/USING.md` | new section 2b "Live sessions"; 2a: the two `run` flags; 3: code 14; 15: `LAZ_LIVE_DIR`, `LAZ_LIVE_MAX`, `LAZ_LIVE_IDLE_S`; 15a: the Windows detach | L4 |
| `docs/STATUS.md`, `CHANGELOG` (or the release notes draft) | phase 10 lines | L4 |
| `docs/map/*` | regenerated by `tools/mkmap.py` at merge (main loop) | main |

Not changed: `host/` (all C), `emulator.py`, `_client.py`, `_worker.py`, `_job.py`, `pool.py`. If L1 finds that the
holder needs a hook in `emulator.py` (for example a public `exact_capable` property), it adds one small read-only
property and says so in its report.

Outside this repo (main loop, private toolkit, never copied here): a Mac-side wrapper `tools/pc/live-pc` in the
toolkit. It makes one ssh call per verb with `--json --embed`, passes the steps with `--b64`, decodes the PNGs into a
local folder, and pulls `copy-sd` files back with scp. The PC host, user and key come from the toolkit's ignored
config, as for its other PC tools.

## 5. Lanes

Sonnet builders work in `.claude/worktrees/<lane>` from briefs filled from `docs/briefs/TEMPLATE.md`. They commit
only on their lane branch and write the full report to `/tmp/libazahar-py-<lane>-report.md`. The main loop merges and
commits on main and books hours. Mac emulator jobs take `sh tools/maclock.sh take <lane>`. PC jobs take the PC lock
and run in `D:\lazpy\p10\<lane>\` (tar over ssh, `bash -l` in MSYS2, as in phase 9). Worktrees link MAIN's built core
and host (runners.md), and nothing is rebuilt in C.

| Lane | Model | Worktree | Starts | Waits for | Machine | Hours |
|---|---|---|---|---|---|---|
| L0 `p10-pcprobe` | sonnet | none (scripts in `runs/p10/l0/`) | now | - | PC | 0.5 |
| L1 `p10-live` | sonnet | `p10-live` | now, beside L0 | - | Mac | 3.0 |
| L2 `p10-pc` | sonnet | `p10-pc` (from L1's `holder runs` commit) | at L1 commit 3 | L0's verdict, L1 commit 3 | PC | 2.0 |
| L3 `p10-recipe` | sonnet | `p10-recipe` | when L1 merges | L1 | Mac, then one PC run | 1.5 |
| L4 `p10-harden` | sonnet | `p10-harden` | when L1 merges, beside L3 | L1 | Mac, then one PC run | 2.0 |
| R `p10-review` | opus | read-only | when L2-L4 merge | all | desk | 1.0 |
| F fixes | sonnet | `p10-fix` | after R | R | as needed | 1.0 |

**First usable cut:** L1 alone is the **Mac cut**. It is handed to the requester the moment L1 merges, with a five-line
note: the verbs, `--json`, the session folder and the limits not yet hardened. **L1 + L2 is the PC cut**: the
requester's real target, handed over when L2's survival check is green. L3 and L4 follow while the requester already
uses it. Neither changes the command-line shape, only adds to it.

### L0 `p10-pcprobe`: what survives an ssh call on the PC (about 30 min)

The goal is to fix the D3 route order and the D7 stdin/quoting question before L2 writes code. Scripts go in
`runs/p10/l0/` (ignored), and the result in `runs/p10/l0/preflight.txt`. No repo code is changed.
1. Write `beat.py`. It writes the time to a file every second for 120 s.
2. Route A. One ssh call runs a 15-line Python that starts `beat.py` with the D3 breakaway flags, prints the pid and
   returns. A second ssh call, 20 s later, checks whether the beat file is still growing. Record the CreateProcess
   error if any.
3. Route B. The same, through `powershell -EncodedCommand` with `Invoke-CimMethod Win32_Process Create`.
4. Control. The same with a plain `Popen` (no flags). It is expected to die, which proves that the check can fail.
5. GPU through the winning route. Start `python -m libazahar doctor` (from the existing v1.4 deploy, with its
   environment passed in as D3 does) through the winning route. Its output goes to a file; check for `doctor: ok` and
   a Vulkan device line. This proves a WMI or broken-away process still reaches the GPU.
6. Steps over ssh. Send `press A 6; wait 30; hold UP 40` three ways (as one quoted argument, on stdin to a Python
   that echoes it, and as `--b64`) and record which arrive byte for byte under the PC's PowerShell 5.1 default shell.
7. Find, or note as missing, the v1.4.0 host DLL and lazpy.3 core on the PC, with their sha256 against the release's
   `SHA256SUMS`.

Verdict line (last line of `preflight.txt`):
`L0: routeA=<alive|dead|denied> routeB=<alive|dead> control=dead gpu=<ok|fail via X> stdin=<ok|bad> arg=<ok|bad>
b64=ok assets=<ok|missing>`. If the control does not die, the check is broken: fix the check, not the route.
If A and B both die, L0 tries `schtasks /create /sc once` plus `/run` as route C and writes it up. L2 then uses C,
and the plan's D3 note changes in the revision log.

### L1 `p10-live`: the live core on the Mac (about 3 h) — FIRST USABLE CUT (Mac)

Commits on `p10-live`, in this order, each one green:
1. `_live_steps.py` and `test_live_steps.py`. It covers every row of the D7 table, mask folding with `down`, the
   trailing release, limits, and error messages with step numbers. **Planted RED:** `press` with no release frame
   (N frames instead of N + 1). The test that checks `press A 6; press A 6` gives two separate presses (mask 0 at
   frame 7) goes red. Undo it.
2. `_slots.probe_free` / `try_lock`, with `_cli` moved onto them. `test_cli.py` must stay green unchanged.
3. **`holder runs`:** `_live_holder.py` (serve loop, D9 end records, D10 idle, D8 log offsets, shot renames, the
   recipe writer for D11 without the `run` side), `live.py` (start, attach, every verb, `call.lock`, exit codes),
   `_live_spawn.py` POSIX half plus a Windows stub that raises `NotImplementedError("L2")`, and `fakeemu.py` /
   `fakeholder.py`. Fast tests in `test_live_session.py`:
   - start → do → shot → stop with `fakeholder`, through the real spawn and socket
   - `start` under `subprocess.run(..., capture_output=True, timeout=20)` returns within 5 s (the inherited-pipe hang
     check)
   - `killpg` of the starting process group leaves the holder alive (the setsid check)
   - a bad authkey is refused and the session stays alive
   - a second `start` of the same name exits 2
   - `do` on an unknown name exits 14
   - a fake fault ends the session with `end.json` reason `fault`, and the next `do` exits 14 and prints the record
   - two concurrent `do` calls are serialised (both succeed, in order)
   **Planted REDs:** (a) the spawn passes `stdout=None` (inherits); the `capture_output` test times out red. (b)
   `start_new_session=False`; the `killpg` test goes red. Undo both.
4. The CLI verbs in `_cli.py` (section 3) and the `--json` objects. Fast tests drive `python -m libazahar live ...`
   as a subprocess against `fakeholder`, through a test-only `LAZ_LIVE_HOLDER_SNIPPET` override. The override is read
   only when `LAZ_LIVE_TESTING=1` is also set; it is documented as test-only.
5. The slow Mac E2E, `test_live_session_live.py::test_testapp_session` (lazpy.3 core; skipped with a reason otherwise),
   run under `maclock`:
   - `start t1 build/testapp.3dsx --log testapp/log.txt` gives `ready`, `exact=on`
   - `do t1 "wait 30; press A 6; wait 10"` gives frames=+47 and two PNGs that `images.read_png` decodes at 400x240
     and 320x240. Testapp log lines arrive with `sd:`, and the line for frame base+31 shows `k` with A set while
     base+30 does not (exact frame).
   - a second `do` with `touch 160 120 4` gives the testapp `tx/ty/td` fields on the predicted frames
   - `save-state`, then `do "wait 5"`, then `load-state` and `do "wait 5"` give the same top PNG digest both times
   - `copy-sd t1 testapp/log.txt <tmp>` gives a non-empty file
   - `stop` exits 0, and the holder and worker pids are gone within 5 s (`os.kill(pid, 0)` raises)
   - `list` shows nothing alive
   - the whole test also runs under a `capture_output` subprocess
   **Planted RED:** the compiler's release frame shifted by one (`f+N+1`); the exact-frame assertion goes red. Undo
   it.

Gate (Mac):
`nice -n 10 python3 -m pytest -q -m "not slow" tests/python 2>&1 | tail -1` → `N passed` (no failed, no error), and
under the Mac lock `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python/test_live_session_live.py
2>&1 | tail -1` → `1 passed` (0 skipped). Plus a no-window check: during the slow test, the window count of every
holder and worker pid is 0 (`CGWindowListCopyWindowInfo` filtered by pid, through an existing test helper if the
suite has one). Report: `/tmp/libazahar-py-p10-live-report.md`.

### L2 `p10-pc`: the Windows half and the PC cut (about 2 h) — FIRST USABLE CUT (PC) with L1

It starts from L1's commit 3 (rebased on L1 as L1 lands) and owns only `_live_spawn.py`'s Windows half,
`tests/live_ssh_check.py`, and PC-side files.
1. `_live_spawn.py` Windows: route A, then route B on error 5 (the order L0 found; if A was `denied`, B goes first and A
   is not tried). The RAM check. `CREATE_NO_WINDOW` on every child, the PowerShell one included. `holder.json`
   records the route used.
2. The holder on Windows: the pipe address (D2), `holder.lock` / live slots with share-mode-0 locks, and the
   environment applied from `session.json` before `libazahar` is imported.
3. The fast suite on the PC (`sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -q -m "not slow" tests/python`),
   with `fakeholder` routed through both spawn routes. A fast test forces route B with a `LAZ_LIVE_ROUTE=wmi` test
   override, read only under `LAZ_LIVE_TESTING=1`.
4. The slow testapp E2E from L1 step 5, run on the PC as is. The worker on Windows already exists, and only the holder
   and spawn are new.
5. `tests/live_ssh_check.py`, run from the Mac by an ignored `runs/p10/l2/ssh-check.sh` that holds the host, user and
   key. Call 1: `live start s1 <testapp>`; that ssh call must return within 60 s. Call 2, in a new ssh process: `live
   do s1 --json --embed --b64 <steps>`; check the JSON and decode both PNGs locally. Call 3: `list` shows s1 alive.
   Call 4: `stop s1`, then call 5: `tasklist /fi "PID eq <holder>"` and the worker pid show no task.
   **Planted RED:** spawn with plain `Popen` (no breakaway, no WMI); call 2 must exit 14 or 13 because the session died
   with call 1. Undo it.
6. A no-window check on the PC during step 4 (the existing `test_windows_windows.py` helper, `EnumWindows` filtered by
   the holder and worker pids) gives 0.
7. The PC install for the requester. Copy the lane tree's `python/` to `C:\lazpy\live\<sha10>\` (code only; C: is
   fine for code). The host DLL and core come from the v1.4.0 release assets, sha-checked (L0 step 7), and the core
   lives on D: per the data rule if it is not already in a deploy. Add `C:\lazpy\live\live.cmd`, which sets
   `LAZ_LIVE_DIR=D:\lazpy\live\sessions`, `LAZ_HOST`, `LAZ_CORE` and `LAZ_ROOT` and runs the base Python with `-X utf8
   -I -c` (sys.path insert, then `libazahar._cli.main(["live", ...])`). One `live.cmd list` over ssh proves it.
   The main loop then points the toolkit's `live-pc` wrapper at it.

Gate (PC): the fast line `N passed`; the slow line `1 passed`; `live_ssh_check.py` prints `ssh-check: ok
start=<s>s do=<s>s survive=yes stop=clean` and, with the planted RED, `ssh-check: FAIL session died after call 1`.
Report: `/tmp/libazahar-py-p10-pc-report.md`.

### L3 `p10-recipe`: replay with `run` (about 1.5 h)

1. `run --exact-inputs` and `--stop-on-fault` (`_cli.py:429-446`, `:192-204`) with fast argument tests and a fault
   exit 11 in `run`'s JSON. Without a lazpy.3 core, `--exact-inputs` exits 13 with `NeedsLazpyCore`, as the API does.
2. `live recipe NAME [--segment N]` and the header comments (D11), records past T left out.
3. Slow test `test_recipe_replays`:
   - a session runs `start`, three `do` calls (buttons, `hold`, `touch`, `circle`, a `down`/`up all` pair), then
     `recipe`
   - the printed command runs as a subprocess in a fresh workdir
   - the testapp log fields `v,s,k,t,tx,ty,td,cx,cy` (via `tests/testapp_log.py`) match frame for frame from base+1
     to T, and the final top and bottom digests (`images.digest`) are equal
   - a second case puts a `save-state` between two `do` calls (the K-frame shift)
   - a third case checks that segment 2 (after a `load-state`) replays without an error. Equality there is reported,
     not asserted (see risk R4).
   **Planted RED:** the recipe writer adds 1 to every record frame; the field match goes red at the first input.
   Undo it.
4. One PC run of `test_recipe_replays`.

Gate: Mac fast `N passed`; Mac slow `test_recipe_replays` → `3 passed`; PC slow the same. Report:
`/tmp/libazahar-py-p10-recipe-report.md`.

### L4 `p10-harden`: cap, idle, faults, list, docs (about 2 h)

1. Cap: four `fakeholder` sessions, then a 5th `start` exits 13 `cap 4 of 4` in under 3 s; after one `stop`, a
   `start` succeeds. `LAZ_LIVE_MAX=2` gives a cap of 2. **Planted RED:** the holder ignores the live-slot result; the
   5th start succeeds and the test goes red.
2. Idle: with `LAZ_LIVE_IDLE_S=3`, the session ends within 10 s, `end.json` reason is `idle`, and the holder and
   worker pids are gone (slow test on the real emulator, one copy). **Planted RED:** the watchdog compares against the
   start time instead of the last request; a session busy with calls dies. The test does a `do` every 2 s for 8 s and
   goes red.
3. Fault, slow, with the `probe_app` fixture and `sdmc:/probe/control.txt` `fault_frame=80` (the pattern of
   `test_fault_live.py`): `start`, then `do "wait 200"` exits 11. The JSON `fault` has the store at address 4 and the
   function name. `end.json` holds the same plus the last shots and log tails. The next `do` exits 14 and prints it,
   and no process is left. `--fault off` on the same app: the `do` ends with exit 11 through `GuestError` or keeps
   running, whichever the core does. Record it, and document what was seen.
4. `list` with a stale `holder.json` (a holder killed with `SIGKILL` / `TerminateProcess`): it shows `dead`, not
   `alive`, because the lock probe decides. `start` on that name moves the folder to `_ended/`. `clean` removes ended
   folders and prints the size.
5. Holder crash mid-`do` (kill the worker pid during a long `wait`): the client gets exit 13 with the death text, and
   `end.json` reason `crashed`.
6. Docs: USING 2b (every verb, the step table, outputs, the session folder, limits, the PC wrapper pattern without host
   names), 2a (`run` flags), 3 (code 14), 15 (env), 15a (detach routes); `docs/STATUS.md`. Then `python3 -I
   tools/docs_check.py` and `tools/skips_check.py` green.
7. One PC run of the slow L4 tests.

Gate: Mac fast `N passed`; Mac slow `tests/python/test_live_session_live.py` → all passed, 0 skipped; PC slow the
same; `docs_check: ok`. Report: `/tmp/libazahar-py-p10-harden-report.md`.

### R and F

R is one opus as-built review of the merged diff (L1-L4) against this plan. It is read-only and writes
`docs/reviews/phase-10-as-built.md`. F fixes what R finds. An opus re-check follows only if R found a blocker.

## 6. End-to-end proof on the test app

On each machine, at the end (main loop, from the merged main), with output kept in `runs/p10/e2e-<mac|pc>.txt`:
```
live start e2e build/testapp.3dsx --log testapp/log.txt        -> ready ... exact=on
live do e2e "wait 30; press A 6; touch 160 120 4; hold UP 20; shot; wait 10"   -> 2 shots, sd: log lines
live save-state e2e <tmp>/e2e.state ; live do e2e "wait 10" ; live load-state e2e <tmp>/e2e.state ; live do e2e "wait 10"
live copy-sd e2e testapp/log.txt <tmp>/log.txt ; live recipe e2e  (then run the printed command: digests equal)
live list ; live stop e2e ; live list  (nothing alive; no azhost/python holder or worker pid left)
```
On the PC, all of it runs as separate ssh calls from the Mac through the toolkit wrapper, with PNGs arriving through
`--embed`. Plus one fault run (testapp-probe, `fault_frame=80`) and one idle run (`--idle 1`, wait 90 s, `list` shows
`ended:idle`). Phase 10's item gets this file's summary lines as Evidence.

## 7. Staging and handover

1. Main loop: this plan, then the opus review, then the revision. Briefs for L0, L1 and L2 are written from the
   template. L0 and L1 start at once.
2. L1 merges (about 3 to 3.5 h after go). That is the **Mac cut**: the main loop sends the requester the five-line note
   and the USING 2b draft from L1's report.
3. L2 merges (about 5 to 5.5 h after go). That is the **PC cut**: the main loop installs `live.cmd` and the toolkit
   wrapper, runs section 6 on the PC once, and sends the note.
4. L3 and L4 run in parallel after L1, then R and F, then the item's exit gate. A v1.5.0 release is a separate step,
   only on Guy's word. Its notes are drafted in L4, never published.

## 8. Risks

- **R1. No route detaches on the PC** (sshd's job refuses breakaway and WMI is blocked). L0 finds out in 30 minutes,
  before L2 codes. Fallbacks: route C (`schtasks`), or the requester keeps one long ssh call open as the holder's
  parent (`live start --foreground`, which ties the session to that ssh call; a fallback, not the goal).
- **R2. A WMI-started holder has no GPU, or a different environment.** L0 step 5 boots `doctor` through it.
  `session.json` carries the environment. If the GPU is missing, route A or C is used.
- **R3. Exactness across `do` boundaries.** Batches split at `do` boundaries, while the replay is one batch. If the
  testapp `t` field (time) differs, the comparison drops the time fields and says so. Inputs and pixels must still
  match. If pixels differ, L3 reports the first differing frame, and the recipe is documented as "inputs replay,
  pixels may differ". It is not hidden.
- **R4. `load-state` in a live process versus `--state` at boot.** These may not be the same (`load_state` replaces
  the SD; the requester has seen a game ignore its control file after a cross-process load). Segment-2 replay
  equality is reported, not promised.
- **R5. Live sessions hold machine slots for up to 30 idle minutes** and can starve tests and pools. Mitigations:
  `LAZ_LIVE_MAX`, the idle default, `list` showing idle time, and `stop` in the handover note. On the shared Mac, live
  sessions count against the emulator rules like any copy.
- **R6. D: is slow on the PC** (about 100 ms per small write). A `do`'s cost is one batch plus a few small files (log
  offsets, recipe append, shot renames). If a `do` costs more than about 1 s over its emulation time, the session's
  small files move to C: and only `sys/` stays on D:, which needs Guy's word on the data rule.
- **R7. Stale sockets or pipes after a hard kill.** The lock probe decides liveness. `start` removes a stale
  `ctl.sock`, and a pipe name dies with its process.
- **R8. Auth file readable by others.** It sits in the user's own cache or profile folder, mode 0600 on POSIX.
  Windows inherits the profile's ACL. It is noted in USING.
- **R9. Shell quoting through ssh and PowerShell.** The `--b64` and stdin forms exist for that. The wrapper always
  uses `--b64`.

## 9. Open questions (for the review, then the requester if still open)

1. The requester's `start ... --save P`: is it a game save file to drop onto the SD? Proposed: the seed folder already
   covers it. If not, add `--sd-file SRC=REL` (copied before boot, as the seed is). Not in the first cut.
2. Should PNGs also be copied to a folder of the caller's choice (`--out DIR`), beside `--embed`? Proposed: `--embed`
   only in the first cut. `--out` is a 20-line add in L4 if the requester wants it.
3. Sessions on D: (rule) or C: (speed) on the PC: see R6. Default D:.
4. Is it fine that 4 live sessions can hold all 4 machine slots? Alternative: default `LAZ_LIVE_MAX=2` on the shared
   Mac and 4 on the PC.
5. Does the requester need C-stick or drag steps soon? Both are out of this phase (section 10), and either is a small
   step-language add later.

## 10. Out of this phase

- C-stick and drag (multi-frame touch paths) in the step language.
- Movies exact at every guest poll (USING 4 explains why).
- Any C host change, or a new worker op.
- More than one client inside one call (calls are serialised).
- States moved between machines (a known refusal), and a session moved between machines.
- `--watch` memory reads inside `do` (the API has them; the step language would need a syntax). A candidate for later.
- A release, a tag, any push.

## 11. Hours (rough, agent time)

L0 0.5 + L1 3.0 + L2 2.0 + L3 1.5 + L4 2.0 + R 1.0 + F 1.0 = **11 agent hours**, plus about 1.5 main-loop hours
(review loop, briefs, merges, section 6, handovers). The Mac cut comes about 3.5 h after go, the PC cut about
5.5 h after go, and the phase closes about 9 h after go with L3 and L4 in parallel.

## 12. Review response

(Filled by the revision after the one opus review.)
