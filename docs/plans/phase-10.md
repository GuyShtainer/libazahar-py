# Phase 10 plan: live sessions (laz-1000)

Status: **rev 1** (2026-12-15). It answers the one opus review (`docs/reviews/phase-10-plan-review.md`, SHIP WITH
CHANGES) and the requester's answers to rev 0's open questions (kept in the ignored `runs/p10/answers.md`). Section 12
lists each finding and what changed. This revision is the green light to build.
Item: `docs/status/lazpy/1-in-progress/1000-phase-10-live-session.md` (hours key `phase-10`). Spec: the requester's
words, kept verbatim in the ignored `runs/p10/request.md`.

## 0. Reading

Read with this plan:
- `python/libazahar/emulator.py`: the `Emulator` a holder owns.
- `_client.py`: worker spawn, slot, death mapping.
- `_worker.py`: parent watch.
- `_job.py`: the Windows kill-on-close job.
- `_slots.py`: lock files.
- `_cli.py`: the command line this phase extends.
- `inputs.py`: items, `fold`, `Held`.
- `host/sdcopy.c` and `host/plat/win_sdcopy.c`: how states copy the SD.
- USING sections 2a, 3, 4, 4a, 10, 10a, 13 and 15a.

The C host is read but not changed (D1).

## 1. What it delivers (the exit gate)

A **live session** is a named emulator that stays up between short command-line calls. A caller drives a 3DS app step
by step, looks at both screens after each step and decides the next step. Section 3 has every flag:

```
python -m libazahar live start NAME APP [--sd-seed DIR] [--sd-file SRC=REL ...] [--state P] [--idle MIN] [--log REL]
python -m libazahar live do NAME --b64 TEXT          (or: live do NAME "press A 6; wait 30; hold UP 40; shot")
python -m libazahar live shot | save-state P | load-state P | copy-sd REL DEST | recipe | last | wait | stop   NAME
python -m libazahar live list [--all]          python -m libazahar live clean [--all]
```

Every verb prints one JSON object by default. `do`, `shot`, `save-state` and `load-state` embed every PNG they made as
base64 (`--embed all` is the default). `--plain` prints lines for people.

Exit gate. Each item must hold on the Mac **and** on the Windows PC:
1. `start` returns once the app has booted, and the session outlives the calling process. On the PC that means the
   end of the ssh call that started it, checked again 35 minutes later.
2. One `do` call runs the steps with exact-frame inputs. It returns the frame total, a fresh top and bottom PNG
   (paths and embedded bytes) and the new log lines. On the PC that is one ssh call.
3. `shot`, `save-state`, `load-state`, `copy-sd`, `stop` and `list` work on a live session. `save-state` and
   `load-state` also answer with a fresh picture.
4. At most 2 sessions per host by default (`--max` up to 4). A start over the cap fails at once with exit 13 and a
   plain reason, before anything is spawned. Batch `run` jobs keep their machine slots.
5. A session ends cleanly on each of these, and no process is left behind in any case:
   - `stop`;
   - a guest fault, a guest error or a guest exit (the end record is kept, and the next call shows it with exit 14);
   - 30 idle minutes (the default);
   - the PC's `ALONE` file appearing.
6. Every `do` appends to a recipe. `live recipe NAME` prints a `run` command that replays the session's first segment
   from boot. The replay gives the same testapp log fields and the same final PNGs. If L3 measures that pixels cannot
   match (R3), this gate changes through the revision log and the requester is told.
7. No window opens on either machine. No console window opens on the PC either. The C host is unchanged.
8. A large game file in the seed (or given with `--sd-link`) is read in place: linked or cloned, never copied once per
   session.

## 2. Design decisions

**D1. The holder is a plain Python process that owns one `Emulator`; nothing changes in C.**
- The worker model already does the hard part. `Emulator` spawns a worker that loads the host DLL, and the worker
  dies with its parent:
  - on macOS through the kqueue `NOTE_EXIT` watch (`_worker.py:185-227`);
  - on Windows through the kill-on-close job (`_job.assign`, called from `_client.py:183-207`).
- The holder is "a script that keeps an `Emulator` open and answers requests". It loads no native code itself.
- If the holder dies (stop, idle, fault, kill), its worker dies with it.
- Rejected: making the worker itself the holder. Its pipe protocol is pickle over an inherited handle, tied to one
  parent. Opening it to other processes would put a new transport inside the process that holds the DLL.
- The holder costs about 25 MB.
- The C host has no gap. Every operation a session needs is already a worker op (`_worker.py:136-138`): run with exact
  inputs and stop-on-fault, shot, save, load, set_input and stats.

**D2. IPC: `multiprocessing.connection` `Listener`/`Client`, JSON bytes, authkey.**
- On macOS: `AF_UNIX` at `<session>/ctl.sock`, created with `backlog=1`. If that path is over 100 bytes (`sun_path`
  is 104), it moves to `$TMPDIR/laz-<sha8 of the session path>.sock`.
- On Windows: `AF_PIPE` at `\\.\pipe\libazahar-live-<NAME>-<16 hex>`.
- The address goes in `holder.json`.
- Messages use `send_bytes(json.dumps(..., ensure_ascii=True))` and `recv_bytes()`. No pickle crosses the boundary,
  and guest text survives any code page.
- The authkey is 32 random bytes in `<session>/authkey`. Its folder is owner-only (D16).

Why this IPC:
- The same stdlib call works on both systems, and the package already uses it.
- No TCP port, so no firewall prompt.
- The HMAC handshake refuses any client without the key.
- It blocks with no polling.

Rejected: TCP loopback (a port to manage, reachable by any local process) and a file spool (polling, rename races,
WinError 32 scanner locks on the PC's D: disk).

**Calls are serialised by a client-side `<session>/call.lock`,** waited up to `--wait S` (default 600). The handshake
has no timeout of its own, so the lock is what bounds a caller's wait. `PipeListener` keeps one unconnected instance
queued, so a second caller connects at once and then blocks in `answer_challenge` until the holder accepts. Only a
third caller hits `PipeClient`'s 20 s limit. On macOS, `backlog=1` refuses extra connects. Lock not taken in time:
exit 13, `busy`.

The holder wraps every `accept()` in `except (EOFError, OSError, AuthenticationError)`. A client killed mid-handshake
then drops only its own connection.

**D3. Detach. Every route ends with the holder outside the caller's process tree.**
All of it lives in `_live_spawn.py`, as one function `spawn_holder(session_dir) -> pid`.

macOS: a double spawn, with no `fork()` in a process that may have threads.
- `start` runs a short intermediate `python -I -c` with `stdin`, `stdout` and `stderr` all DEVNULL except one pipe
  for the pid.
- The intermediate runs `Popen(holder_argv, start_new_session=True, stdin/stdout/stderr=DEVNULL, close_fds=True)`,
  prints the holder pid and exits at once.
- `start` reads the pid and reaps the intermediate. The holder is then reparented to launchd before `start` begins to
  wait.
- What this survives: a process-group kill, and a tree kill that walks parent links from the caller. Through the
  Python API, the holder is never a zombie child of the caller.

Windows: the route order comes from L0's verdict line (L0 writes it to `runs/p10/l0/preflight.txt`, and L2 makes it
the default order). There is no runtime fallback on an error code.
- Route A (if L0 finds it alive at 35 min): `CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
  | CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS`, with DEVNULL handles, starting the base `python.exe`.
- Route B: `powershell -NoProfile -NonInteractive -EncodedCommand <b64>`, started with `CREATE_NO_WINDOW`. It runs
  `Invoke-CimMethod Win32_Process Create`:
  - `CommandLine` starts the base **`pythonw.exe`** (no console at all);
  - a `Win32_ProcessStartup` instance carries `ShowWindow=0`;
  - it returns the pid.
- Route C (only if L0 finds A and B both die): `schtasks` once plus `/run`. The task is deleted at once after the run.

Common to all routes:
- The holder argv mirrors `_client._WORKER_SNIPPET` (`_client.py:28`): `[python, "-X", "utf8", "-I", "-c", "import
  sys;sys.path.insert(0,sys.argv[2]);from libazahar._live_holder import main;sys.exit(main(sys.argv[1]))",
  session_dir, pkg_parent]`. The snippet has no quote characters, so it survives the WMI command line.
- `worker_python()` (`_client.py:42-45`) gives the base interpreter. `pythonw.exe` is its sibling file.
- On Windows the holder calls `GetConsoleWindow()` at start. A non-null console ends it with reason `console`. That is
  a loud failure, never a silent window.
- The holder sends its stdout, stderr and `faulthandler` to `holder.log` first thing (under `pythonw`, stdout is
  `None`).

**D4. Session folder.** `<live_root>/<NAME>/` is the `Emulator` workdir: `sys/`, `shots/`, `host.log`, `host.map` and
`worker.err`. It also holds:

| File | What |
|---|---|
| `session.json` | start arguments plus an environment allowlist (D16) |
| `holder.json` | pid, address, route, start time, live slot |
| `holder.log` | the holder's own output |
| `ready.json`, `end.json`, `last.json` | boot done; why it ended; the last reply |
| `recipe-<seg>.txt` | the recipe |
| `authkey` | D2 |
| `start.lock`, `holder.lock`, `call.lock` | D5, D2 |
| `ctl.sock` | macOS only |

Where `live_root` is:
- `LAZ_LIVE_DIR` when set;
- else `~/Library/Caches/libazahar-py/live` on macOS;
- else `%LOCALAPPDATA%\libazahar-py\live` on Windows;
- on the PC, the wrapper sets `D:\lazpy\live\sessions` (the data rule; the requester agrees).

`NAME` matches `[A-Za-z0-9_-]{1,32}`; anything else is exit 2. Tests always set `LAZ_LIVE_DIR` to a `tmp_path`.

**D5. Claiming a name, the cap and liveness.**
- **The claim.** `start` creates `<NAME>/` with an atomic `mkdir`, or reuses it only after the checks below. It then
  takes `start.lock` and holds it for its whole wait.
- **Alive** means `holder.lock` held **or** `start.lock` held. Both are probed with `_slots.probe_free(path)`, which is
  `_cli._slot_is_free`'s body (`_cli.py:276-304`) moved into `_slots`.
- `_cli._slot_is_free(folder, index)` stays as a one-line wrapper, because `tests/python/test_cli.py:280-289`
  monkeypatches it.
- A second `start NAME` while NAME is alive or booting: exit 2, `already running`.
- `clean` and the move to `_ended/` skip anything alive.
- **The cap.** Live slots are `<live_root>/slots/slot-<k>.lock`, `k < max`. `max` is `--max N` (1..4), else
  `LAZ_LIVE_MAX`, else **2**.
- `start` probes the live slots before it spawns. If all `max` are held: exit 13, `cap 2 of 2`, in well under a
  second.
- The holder then takes one with `_slots._try_round(folder, max)` (`_slots.py:149-165`). That take is the authority:
  a lost race writes `end.json` reason `cap`.
- The holder also takes `holder.lock` (it retries 50 x 20 ms, because a probe holds it for microseconds).
- The worker takes a machine slot by the normal path (`_client.py:130-167`). The holder sets `LAZ_SLOT_TIMEOUT` to
  `--slot-wait` (default 60), so a busy machine fails `start` within a minute (exit 13, `SlotTimeout`).
- With the default live cap of 2 and the machine cap of 4 (`_slots.py:37`), two machine slots stay free for batch
  runs.
- No deadlock is possible: the order is live slot, then machine slot, and nothing takes them the other way round.
- **PC rules.** Before spawning on Windows, `start` checks free RAM with `GlobalMemoryStatusEx`: at least 2 GB plus
  0.6 GB per live copy. It also checks the `ALONE` file (D15). Live sessions count as copies under the PC's
  "at most two copies" rule, which is why the PC default stays 2 (section 9, Q1).

**D6. `start`, `wait` and the boot.**
1. `start` writes `session.json` and builds the SD (D13).
2. It spawns the holder and waits until one of these happens:
   - `ready.json` appears;
   - `end.json` appears;
   - its own limit passes: `slot_wait + boot_timeout + 10 s` (default 370 s).
3. It never uses `os.kill(pid, 0)`. The holder is not its child, and a zombie would fool the check.
4. On its own timeout it ends the holder it started (by pid, which is its own spawn) and writes `end.json` reason
   `boot-timeout`. Exit 12.
5. `start --no-wait` returns once `holder.lock` is held (seconds), with `{"state": "booting"}`. `live wait NAME
   [--timeout S]` then waits in short calls. A cold boot fits tool calls of a few minutes.

The reply carries `name, pid, frame_total, exact, fault, core, session, route, sd`.
- **No frames run before `ready`.** The base for recipe segment 1 is the `frame_total` at `ready`, so recipe frame 1
  is the session's first frame.
- **Exact inputs** are on when the core is lazpy.3 or later. The holder parses `-lazpy.N` from
  `stats().core_version`. `--no-exact` turns them off.
- **Stop-on-fault** is on when the core exports it. `--fault off` turns it off.
- An older core gets both off, and `ready` says so.
- A NAME folder that exists but is not alive is moved to `<live_root>/_ended/<NAME>-<UTC stamp>` first.

**D7. The step language** (`_live_steps.py`, pure, no I/O).
- Steps are separated by `;` or a newline. `#` starts a comment.
- Keys are `A B X Y L R ZL ZR START SELECT UP DOWN LEFT RIGHT`, case-insensitive, joined with `+`, taken from
  `inputs.Buttons`.
- Frames are batch frames, 1-based (USING 3).

| Step | Frames used | Items |
|---|---|---|
| `press KEYS [N=6]` | N + 1 | KEYS down at f, released at f+N (one release frame: two presses read as two, USING 4) |
| `hold KEYS N` | N | down at f, released at f+N, which is the next step's first frame |
| `down KEYS` / `up KEYS` / `up all` | 0 | the held mask changes at f and stays |
| `touch X Y [N=4]` | N + 1 | Touch at f, lifted at f+N |
| `circle X Y N` | N | Circle at f, centred at f+N |
| `wait N` | N | none |
| `shot` | 0 | a shot of the last frame run so far |

- A `Buttons` item is the whole mask, so the compiler keeps its own held mask and emits the full mask at each change.
  For example, `hold A 40` while `down B` is held emits `A+B`, then `B`.
- A release on frame `batch_frames + 1` cannot be an item (USING 3). The holder applies it with `emu.set_input` after
  the batch, and the recipe records it at that absolute frame (D11 handles the trailing record).
- Limits per `do`: 36,000 frames, 4,096 steps and 64 shots (`AZH_MAX_SHOTS`) **counting the automatic last shot**. The
  automatic shot is skipped when the last step already shot that frame.
- A `shot` before any frame has run in the session (straight after `start`) is exit 2: `no frame yet: run a do
  first`. Section 3 has what to do after a load.
- `live do NAME -` reads the steps from stdin, and `--b64 TEXT` takes them base64-encoded. The requester and the PC
  wrapper use `--b64`.
- Errors in the text are exit 2 before anything runs. The message names the step number and the reason.
- No C-stick and no drag in v1 (section 10).

**D8. What `do` returns.** A JSON object by default:
```
{ok, exit_code, session, do, frames, frame_total, stopped_by, wall_s,
 shots: [{frame_total, top, bottom, top_b64, bottom_b64}], log: [...], log_more, recipe, fault, end}
```
- `exit_code` in the JSON is the truth, for callers whose shell does not pass the process exit code (PowerShell 5.1
  over ssh; L0 measures this). The process exit code is set too.
- `--embed all` is the default, `--embed last` and `--embed none` shrink the reply, and `--plain` prints lines (and
  refuses `--embed`).
- The holder renames batch shots to `shots/do-NNNN-fTTTTTT-top.png`, so a frame total that repeats after a load never
  overwrites an older file.
- **New log lines** come from two sources:
  - the bytes `host.log` gained since the last call, prefixed `host:`;
  - with `--log REL` at start (for example `testapp/log.txt`), the bytes that SD file gained, prefixed `sd:`.
  Each is capped at 40 lines per call plus a count. After `load-state` the SD offset is set to the loaded file's size,
  so only bytes the guest writes after the load count as new. A file that got shorter starts from 0.
- The reply is also written to `last.json` before it is sent. If the caller died mid-`do`, the send fails, the session
  stays alive, and `live last NAME` returns the reply (the shots too).

**D9. Ends.** Every batch is checked for three triggers. Two of them are return values, not exceptions
(`emulator.py:380-383`, `:415-435`):

| Trigger | Exit | `end.json` reason |
|---|---|---|
| `result.stopped_by == "fault"` (the `Emulator` stays open; the holder ends it) | 11 | `fault`, with the `MemoryFault` fields |
| `result.stopped_by == "guest_exited"` (the `Emulator` is already closed) | 10 | `exited` |
| `GuestError` | 11 | `guest-error` |
| `HostTimeout` | 12 | `timeout` |
| `HostCrashed`, `HostError`, or any other exception | 13 | `crashed`, with the class and message |

The end order is fixed, so a client that sees "not alive" always finds `end.json`, and an old holder never removes a
new holder's socket:
1. Write `end.json`: reason; fault fields; the last shots (`errors.newest_shots`, `errors.py:53`); the tails of
   `host.log`, `worker.err` and `holder.log`; frame total; wall clock.
2. Send the pending reply.
3. Close the `Emulator`.
4. Close the listener and unlink the socket.
5. Release the live slot.
6. Slim the folder. After `stop`, remove `sys/` and `host.map` unless `--keep`. After any other end, remove
   `host.map` and everything in `sys/` except `sys/Azahar/sdmc`, which stays so that `copy-sd` still works. WinError
   32 is retried 5 x 200 ms, and anything left is for `clean`.
7. Release `holder.lock` last.
8. Exit.

- **Exit code 14 is new: "session not running".** It covers an unknown name and an ended session, and the end record
  is printed with it. 14 was the first reserved code, so USING 3 gains a row and the reserved range becomes 15-127.
- A client whose holder vanishes mid-call (EOF) reads `end.json` when there is one. Otherwise it reports 13,
  `holder died`, with the tail of `holder.log`.

**D10. Idle.**
- The main loop holds a `serve_lock` for each request. The idle clock starts when a request ends.
- A daemon watchdog wakes every 5 s and tries to take `serve_lock` without waiting. It checks idle only when it gets
  the lock, so a long `do` (36,000 frames at 15 fps is 40 minutes) is never idle.
- Past `--idle MIN` (default 30, 0 = never), the watchdog keeps the lock and runs the D9 end with reason `idle`, then
  `os._exit(0)`. The main thread may be blocked in `accept()`, which cannot be interrupted on Windows, and that does
  not matter.
- Test seam: `LAZ_LIVE_IDLE_S` (seconds).

**D11. The recipe.** An azhost input script (USING 4a), written from the holder's own fold of the items
(`inputs.fold`, `held_after`, `inputs.py:158-193`).
- Session frame `s` is `frame_total - base`.
- For each frame where the held state changes, the holder appends a 7-field record: `frame buttons tx ty td cx cy`.
- Each `do`'s records are preceded by `# do N frames a..b: <text>`.
- The header comments hold:
  - the app path and its sha256;
  - the seed folder, and the `--sd-file` / `--sd-link` entries;
  - the state, exact on/off, stop-on-fault, and the core version;
  - the fixed-input caveat of USING 10a (console ID, MAC and random bytes differ in a fresh folder).
- **Save-state** adds `# save-state P k=K drain frames a..b not exact`. The drain runs with the held input, so the
  frame count simply moves on by K. The drain frames run without exact inputs, while the replay runs them in exact mode
  (R3).
- **Load-state** starts segment `n+1`:
  - its base is the `frame_total` just after the load;
  - its first record, at frame 1, is the whole held state at the load (`load_state` keeps the held input; a state boot
    starts with nothing held, USING 10a);
  - its replay command drops `--sd-seed`, because a state boot copies the seed on top of the snapshot
    (`emulator.py:298-299`) and the live load did not.
- **`live recipe NAME [--segment N] [--out FILE]`** writes a trimmed copy, `recipe-<seg>-T<T>.txt`, holding only
  records in 1..T, so a trailing release never makes `run` exit 2 (`_cli._check_batch`, `_cli.py:182-189`). It
  prints: `python -m libazahar run APP --frames T --inputs <trimmed> [--sd-seed DIR] [--sd-file SRC=REL ...]
  [--state P] --exact-inputs [--stop-on-fault] --shot T`.
- `recipe` works on an ended session and on an `_ended/<NAME>-<stamp>` name, with no holder.
- **`run` gains `--exact-inputs`, `--stop-on-fault` and `--sd-file SRC=REL`** (`_cli.py:421-447` parser, `_run_once`
  at `_cli.py:192-204`). `command_run` maps `stopped_by == "fault"` to exit 11 beside its guest-exit check
  (`_cli.py:253`), not through `exit_code_of`, and adds `fault` to its JSON.

**D12. `copy-sd NAME REL DEST`** (confirmed by the requester: it pulls the game's `.sav` out after an in-game save).
- REL is relative to the SD root. Absolute paths, `..` parts and paths that resolve outside the SD (symlinks included)
  are exit 2.
- On a live session, the holder copies between requests, so no batch runs during the copy.
- On an ended session, the client copies from the kept `sys/Azahar/sdmc` with no holder.
- DEST is on the machine that runs the call. Over ssh, the toolkit wrapper pulls DEST back.
- The reply warns that a guest may not have flushed a file it still has open.

**D13. The SD card, and the game file read in place.**

What the code allows (checked):
- `Emulator` copies a seed with `shutil.copytree(symlinks=False)` (`emulator.py:286-287`, and on top after a state
  boot `:298-299`). That copies the full content of every file.
- The host's SD snapshot (`save_state`) and restore (`load_state`) use `azh__copy_tree`, and it **refuses symlinks**:
  - `host/sdcopy.c:34-53`, POSIX: regular files only, copied as APFS clones;
  - `host/plat/win_sdcopy.c:81, 147`: a reparse point is refused; files go through `CopyFileA`.
  So a symlinked game file would make every `save-state` fail.
- A hard link is a regular file to both copiers. An APFS clone is a regular file too.

Decision: the holder builds the SD itself, then passes `sd_seed=None`, so `Emulator` copies nothing.
- `_live_sd.populate(sd, seed, sd_files, sd_links, link_min)` runs before `Emulator()` on a normal boot. The SD path
  becomes a small helper, `emulator.sd_folder(workdir)`, used at `emulator.py:232`. `Emulator` only `mkdir`s it with
  `exist_ok` and does not clear it, because `fresh_sd` is False.
- On a `--state` boot, `populate` runs after the boot and before `ready`, as `Emulator` does with a seed.
- **Seed files of `link_min` or more** (default 16 MB, `--link-min`) are placed without copying the data:
  - macOS: an APFS clone (`cp -c`, copy-on-write, so a guest write never reaches the source);
  - Windows: `os.link`, a hard link (same volume; the PC's sessions and the upload store are both on D:).
- Smaller files are copied, so a `.sav` the game writes is always the session's own copy.
- **`--sd-link SRC=REL`** (repeatable) places one file the same way from anywhere. One use is a file in the PC upload
  route's content store, so the requester's 500 MB game file is read where the upload put it.
- **`--sd-file SRC=REL`** (repeatable) always copies, and **overrides** a file the seed already holds. It is the
  requester's place-save swap: `--sd-file X.sav=3ds/<game>/<game>.sav`. REL gets D12's checks.
- If a link fails (another volume, or `EXDEV` / `ERROR_NOT_SAME_DEVICE`), the file is copied, and the `ready` reply
  lists it under `sd.copied` with the reason. It is never silent.
- **Guarding the store.** A hard link shares its data with the store, so a guest write would change the store's file.
  The holder records size and mtime of every linked file at `ready`, and checks them after each `do`. On a change it
  ends the session with reason `sd-link-modified` and names the file. The requester's game opens its data file
  read-only, and the check catches anything else. The holder never changes the store's attributes.
- **States on the PC copy the game file.** `save-state` on a session with a linked 500 MB file writes 500 MB into
  `<P>.sd` (`CopyFileA`), and `load-state` copies it back and breaks the link. On the Mac both are clones and cost
  nothing. The reply of both verbs on Windows carries `sd_bytes` and a note. USING 2b says that come-back points on the
  PC should be in-game saves pulled with `copy-sd`, which is already the requester's way. A link-aware state copy would
  be a C change, so it stays out of this phase (section 10).
- `stop` and `clean` remove only the session's names. A hard link removed is the store's file untouched.

**D14. Holder request loop.**
- One thread, one request at a time, under `serve_lock`. The ops are `do`, `shot`, `save_state`, `load_state`,
  `copy_sd`, `status`, `last` and `stop`.
- A request is `{"op": ..., "args": {...}}`. A reply is `{"ok": ..., ...}`. An error reply carries `class`, `message`
  and `exit_code`.
- Unknown ops and bad arguments reply exit 2, and the session stays alive.
- A failed handshake or a malformed frame drops that connection only.

**D15. The PC's `ALONE` file.** The PC upload route treats `C:\lazpy\ALONE` as "PC away", and this phase honours it
the same way.
- The code reads the path from `LAZ_LIVE_ALONE_FILE` (no default, so the Mac is unaffected). The PC's `live.cmd` sets
  it to `C:\lazpy\ALONE`.
- `start` refuses with exit 13, `PC reserved (ALONE)`, unless `LAZ_LIVE_ALONE_OK=1`, which lets the ALONE owner in.
- A running holder checks the file every 30 s (it is the idle watchdog's tick). It ends with reason `alone` after the
  current request.
- The kept SD lets the requester `copy-sd` the `.sav` afterwards.

**D16. What the session folder holds, and who can read it.**
- `session.json` stores an **environment allowlist** only: `LAZ_*`, `PATH`, `SystemRoot`, `SYSTEMDRIVE`, `WINDIR`,
  `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `LOCALAPPDATA`, `APPDATA`, `USERPROFILE`, `USERNAME`, `HOME`, `VK_*`, `MVK_*`,
  `NUMBER_OF_PROCESSORS` and `PROCESSOR_*`. Never `SSH_*`, never tokens.
- On POSIX, the session folder is mode 0700 and `authkey` 0600.
- On Windows, `start` runs `icacls <session> /inheritance:r /grant:r "<USERDOMAIN>\<USERNAME>:(OI)(CI)F"` once the
  folder is made, because D: does not inherit the profile's ACL. If that fails, `start` fails with exit 13.

**D17. Python API in `live.py`.** The command line is a thin printer over it.
```python
from libazahar import live
s = live.start("s1", "build/testapp.3dsx", sd_seed=None, sd_files=(), sd_links=(), state=None, idle_min=30,
               exact=None, fault="die", log="testapp/log.txt", max_sessions=None, slot_wait=60, boot_timeout=300,
               wait=True)                         # -> LiveSession
s = live.attach("s1")       # raises SessionNotFound / SessionEnded(end)
r = s.do("press A 6; wait 30; shot")    # DoResult(frames, frame_total, stopped_by, wall_s, shots, log, log_more,
                                        #          recipe, fault)
s.shot(); s.save_state(p) -> SaveInfo; s.load_state(p, show=True); s.copy_sd(rel, dest); s.last(); s.wait(timeout)
s.recipe(segment=1, out=None); s.stop(keep=False) -> dict
live.sessions(all=False) -> list[SessionInfo]; live.clean(all=False)
```
- `SessionNotFound` and `SessionEnded` are new `LibAzaharError` subclasses in `errors.py`. Both map to exit 14.
- Each method opens one connection, sends one request and closes it, so any number of processes can attach.
- `live` is exported lazily from `__init__.py` to keep `import libazahar` as it is. The import cost is the same either
  way.

## 3. The command line

`python -m libazahar live <verb>`.
- The subparser metavar at `_cli.py:425` becomes `{doctor,run,live}`.
- `main` (`_cli.py:450-453`) dispatches three names, and `command_live` is in `live.py`.
- JSON is the default for every verb, and `--plain` gives lines.

| Verb | Arguments and flags | Exit |
|---|---|---|
| `start` | `NAME APP [--sd-seed DIR] [--sd-file SRC=REL]... [--sd-link SRC=REL]... [--link-min MB] [--state P] [--idle MIN] [--log REL] [--no-exact] [--fault die\|off] [--max N] [--slot-wait S] [--boot-timeout S] [--no-wait] [--elf PATH]` | 0, 2, 3, 12, 13 |
| `wait` | `NAME [--timeout S]` | 0, 12, 14 |
| `do` | `NAME (STEPS \| - \| --b64 TEXT) [--no-shot] [--embed all\|last\|none] [--wait S] [--timeout S]` | 0, 2, 10-14 |
| `shot` | `NAME [--embed ...]`: exit 2 before any frame; carries `stale: true` right after a `load-state --no-show` | 0, 2, 13, 14 |
| `save-state` | `NAME P`: the frozen `saved k= frame=` facts, plus a shot (the drain ran frames, so the picture is fresh) | 0, 2, 13, 14 |
| `load-state` | `NAME P [--no-show]`: by default runs 1 frame (`wait 1`, recorded as segment frame 1) and returns that shot | 0, 2, 13, 14 |
| `copy-sd` | `NAME REL DEST` (also on an ended session) | 0, 2, 14 |
| `recipe` | `NAME [--segment N] [--out FILE]` (also ended and `_ended/` names) | 0, 14 |
| `last` | `NAME`: the last reply (`last.json`) | 0, 14 |
| `stop` | `NAME [--keep]`: the end record | 0, 14 |
| `list` | `[--all]`: `name state pid frames idle_s app size_mb route` per session; `state` is `booting`, `alive`, `dead` (stale `holder.json`, lock free) or `ended:<reason>` | 0 |
| `clean` | `[--all] [--older-than H]`: removes ended folders but keeps `recipe-*.txt` and `end.json` unless `--all` | 0 |

## 4. Files

New (in `python/libazahar/` unless noted):

| File | Lines (est.) | Lane | What |
|---|---|---|---|
| `_live_steps.py` | 160 | L1 | D7: parse and compile to `(frames, items, shots, trailing_release)`; pure |
| `_live_sd.py` | 110 | L1 | D13: `populate`, link or clone, the store guard, REL checks (shared with D12 and `run --sd-file`) |
| `_live_holder.py` | 380 | L1 | D1, D5, D8-D11, D14, D15: `main(session_dir)`, `serve(session_dir, emu_factory=Emulator)`, recipe writer |
| `_live_spawn.py` | 170 | L1 POSIX, L2 Windows | D3, D16 ACL, the RAM and ALONE checks |
| `live.py` | 300 | L1 | D2 client, D5, D6, D17, `command_live` |
| `tests/python/fakeemu.py` | 100 | L1 | an `Emulator` stand-in (frames, tiny PNG shots, host.log lines, a fault, a guest exit, an exception on demand) |
| `tests/python/fakeholder.py` | 20 | L1 | runs `_live_holder.serve` with `fakeemu`, for spawn and CLI tests with no emulator |
| `tests/python/test_live_steps.py` | 170 | L1 | the step table, masks, limits, errors |
| `tests/python/test_live_session.py` | 280 | L1, L4 | fast: the real spawn and socket with `fakeholder` |
| `tests/python/test_live_session_live.py` | 240 | L1 | slow: testapp E2E, exact frames, the probe fault |
| `_live_recipe.py`, `tests/python/test_run_replay_flags.py`, `test_live_recipe.py`, `test_live_recipe_live.py` | 350 | L3 | the recipe reader and trimmer; `run` flag tests; fast and slow replay tests (rev 1.1: own files, so L3 and L4 run in parallel) |
| `tests/python/test_live_harden.py`, `test_live_harden_live.py` | 300 | L4 | fast and slow hardening tests (rev 1.1) |
| `tests/live_ssh_check.py` | 140 | L2 | generic: `--ssh ARGV --python P --cmd C --app A`; no host names inside |

Changed:

| File:line | Change | Lane |
|---|---|---|
| `_slots.py:149` | add `probe_free(path) -> bool` and `try_lock(path) -> Optional[Slot]` beside `_try_round` | L1 |
| `_cli.py:276-304` | the probe bodies move to `_slots.probe_free`; `_slot_is_free(folder, index)` stays as a one-line wrapper (`test_cli.py:280-289` patches it); `slot_report` (`:307`) unchanged | L1 |
| `_cli.py:421-447`, `:450-453` | the `live` tree and its dispatch | L1 |
| `_cli.py:400-418`, `:189-201`, `:250` | `run --exact-inputs`, `--stop-on-fault`, `--sd-file`, `--sd-link`; a fault exits 11 | L3 |
| `emulator.py:232` | `sd_folder(workdir)` helper, used there (no behaviour change) | L1 |
| `errors.py` | `SessionNotFound`, `SessionEnded` (exit 14) | L1 |
| `__init__.py` | lazy `live` export | L1 |
| `docs/USING.md` | 2b "Live sessions"; 3 code 14; 15 `LAZ_LIVE_*`; 20 the live API | L4 (from L1's 2b draft) |
| `docs/USING.md` | 2a's `run` paragraph (the new flags); the end of 10a (replaying a live session) | L3 |
| `docs/USING.md` | 15a the Windows routes, `pythonw`, the ACL, states copying linked files | L2 |
| `docs/STATUS.md`, the release-notes draft | phase 10 lines | L4 |
| `docs/map/*`, `docs/storage/in-use.tsv` | regenerated or added by the main loop at launch and merge | main |

Not changed: `host/` (all C), `_client.py`, `_worker.py`, `_job.py`, `pool.py`, and `emulator.py` beyond the helper.

Outside this repo (main loop, private toolkit, never copied here): a Mac-side wrapper `tools/pc/live-pc`. It sends
one ssh call per verb with `--b64`. It reads `exit_code` from the JSON, decodes the PNGs into a local folder, and
never echoes base64 into a tool result. It pulls `copy-sd` files back with scp. Host, user and key come from the
toolkit's ignored config.

## 5. Lanes

Common rules:
- Sonnet builders work in `.claude/worktrees/<lane>`, branched from **main HEAD at launch**, from briefs filled from
  `docs/briefs/TEMPLATE.md`.
- They commit only on their lane branch and write the full report to `/tmp/libazahar-py-<lane>-report.md`. The main
  loop merges, commits on main and books hours.
- Mac emulator jobs run under `sh tools/maclock.sh take <lane>`.
- PC jobs run under the shared PC lock `D:/lazpy/p8/pc.lock` in `D:\lazpy\p10\<lane>\` (tar over ssh, `bash -l` in
  MSYS2, never inline bash through PowerShell).
- Worktrees link MAIN's built core and host (runners.md). Nothing is rebuilt in C.
- **Storage (rules.md 10):** at launch, the main loop adds `in-use.tsv` rows for the lane's worktree, its
  `runs/p10/<lane>/` folder and its `/tmp/libazahar-py-<lane>-report.md`. At merge, it moves them to `unused.tsv` and
  deletes them in the same step. The same applies to `runs/p10/e2e-*.txt` at phase close.
- **PC copies:** every PC run first reads `live list` and the free RAM, and counts live sessions as copies.

| Lane | Model | Worktree | Starts | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|
| L0 `p10-l0` | sonnet | none (scripts in `runs/p10/l0/`) | now | - | PC (35 min beat in background) | 0.75 |
| L1 `p10-live` | sonnet | `p10-live` | now, beside L0 | - | Mac | 2.5 |
| L2 `p10-pc` | sonnet | `p10-pc` (from L1's commit 4, `holder runs`) | at L1 commit 4 | L0's 5 min interim for coding, its 35 min verdict for the gate | PC | 2.5 |
| L3 `p10-recipe` | sonnet | `p10-recipe` | when L1 merges | L1 | Mac, one PC run | 1.5 |
| L4 `p10-harden` | sonnet | `p10-harden` | when L1 merges, beside L3 | L1 | Mac, one PC run | 2.0 |
| R `p10-review` | opus | read-only | when L2-L4 merge | all | desk | 1.0 |
| F `p10-fix` | sonnet | `p10-fix` | after R | R | as needed | 1.0 |

**First usable cut:** L1 is the **Mac cut**, handed to the requester when L1 merges. It includes the real-emulator
fault end and `--sd-file`. The note to the requester says:
- the verbs, the default JSON, the session folder;
- a state the PC made does not load on the Mac (USING 15a), so a Mac walk starts from a boot, a seed or a `.sav`;
- live sessions use machine slots on the shared Mac (2 by default);
- recipe replay comes with L3.

**L1 + L2 is the PC cut**, the requester's real target, handed over when L2's survival check is green. Its note adds:
the PC's two-copy rule counts live sessions; `ALONE` ends sessions; save-state copies a linked game file.

The PC cut's timing depends on L0 coming back clean. If L0 finds that only route C works, add about 1 h.

### L0 `p10-l0`: what survives an ssh call on the PC

Brief: `docs/briefs/p10-L0.md`. The goal is to fix D3's route order and settle the shell questions before L2's gate.
- Every route starts `beat.py` (a line every 10 s for 40 min). It is checked at 20 s, 5 min and 35 min from separate
  ssh calls with `-o ControlMaster=no -o ControlPath=none`. A plain `Popen` control must die, which proves the check
  can fail.
- For each route, L0 records:
  - `IsProcessInJob` and the job's limits;
  - the session id;
  - whether a window (or a conhost child) exists;
  - a 1.2 GB `hog.py` started by the route and held 5 minutes (a job memory quota would kill it);
  - a named-pipe round trip with an authkey between a route-started listener and a later ssh call;
  - a `doctor` boot through the route (GPU).
- The shell questions: a 600 KB one-line stdout through the PC's default shell (sha256 compared on the Mac); `exit 14`
  through it; how a step text arrives as a quoted argument, on stdin and as base64; and the per-call profile cost.
- The v1.4.0 host DLL and lazpy.3 core on the PC: where they are and their sha256.

### L1 `p10-live`: the live core on the Mac. FIRST USABLE CUT (Mac)

Brief: `docs/briefs/p10-L1.md`. Six commits:
1. The steps.
2. The slot probes.
3. The SD build (`--sd-file`, `--sd-link`, clone or link, the store guard).
4. `holder runs`: holder, client, POSIX spawn, fakes, and fast tests including the double-spawn, claim and end-order
   tests.
5. The CLI.
6. The slow Mac E2E: testapp, exact frames, save and load, copy-sd, the probe fault, and no process left.

Planted REDs:
- `press` without its release frame;
- inherited stdout;
- no double spawn;
- no start claim;
- a fault treated as success;
- the release frame shifted by one.

### L2 `p10-pc`: the Windows half and the PC cut (about 3 h; brief `docs/briefs/p10-L2.md`, rev 1.1 after L0)

It branches from main HEAD at launch (L1 and L4 merged; L3 runs beside it, function-disjoint; the brief lists the
split). L0's verdict sets the facts: routes a and b both alive at 35 min, outside the ssh job, session 0, no console;
the pipe, the GPU and a 600 KB stdout line all fine; through PowerShell a bare exit code arrives as 1, so callers add
`; exit $LASTEXITCODE` and read `exit_code` from the JSON; stdin is exact only when piped straight into python, so
steps go as `--b64`.
1. Routes in `_live_spawn.py`: A (`0x01004208`, L0's flags) by default, B (WMI, `pythonw.exe`, `ShowWindow=0`) by
   `LAZ_LIVE_ROUTE=b`, honoured always as an operator switch; route C is not built; no runtime fallback. `start`
   stores the route in `session.json`; the holder reports it in `holder.json` and `ready`.
2. The pipe (`\\.\pipe\libazahar-live-<NAME>-<16 hex>`, AF_PIPE), `_exchange` choosing the family by address,
   `_kill_own` without SIGKILL, no unlink of a pipe name.
3. `start`'s Windows guards in a new `_live_win.py`: icacls (D16) and free RAM (D5, with a test seam).
4. Cross-platform test helpers (`tests/python/liveproc.py`); on Windows `os.kill(pid, 0)` kills, so the L1/L4 tests
   are ported; the PC fast suite runs once per route.
5. The deploy: a staged folder, not the toolkit's Python deploy step (that one rewrites the stamp the requester's
   batch route reads). `tools/win/stage_live.py` stages on the Mac and installs on the PC into
   `D:\lazpy\live\code\<sha10>\` with a manifest and the lazpy.3 DLL hashes checked; `D:\lazpy\live\live.env.json`
   (LAZ_HOST, LAZ_CORE, LAZ_ROOT = the code folder, LAZ_LIVE_DIR = `D:\lazpy\live\sessions`, LAZ_LIVE_MAX=2,
   LAZ_LIVE_ALONE_FILE=`C:\lazpy\ALONE`), the fixed launcher `D:\lazpy\live\live_pc.py` and `live.cmd` for local use.
6. The Mac driver `tools/live_remote.py`: one ssh call per verb, PNGs decoded from the JSON into a local folder, exit
   code from the JSON, `copy-sd` and `put` by scp. Config in an ignored file.
7. The real install from the branch tip; the main loop re-stages from merged main with the same tool.
8. `tests/live_ssh_check.py` on the testapp: route a started, `do`, alive at 5 and 35 min by separate calls and a
   `do` at 35 min (L0 proved 35 min for beat processes only; this is the first real holder with a worker and
   Vulkan); route b at the same time for 5 min; `stop` and `tasklist` finds no pid; an `--idle 1` session ends
   `idle`. Planted RED: route A flags 0 on a lane-local install.
9. Slow tests on the PC: L1's and L4's live E2E, plus `test_live_windows.py` (no window in the holder's family, no
   conhost, the 20 MB hard link and the store-guard RED, a planted console ending with `console`).
10. USING 15a rows and a "From a Mac over ssh" paragraph.

Gates: Mac fast `N passed`; PC fast twice (route a, route b) `N passed, M skipped` (macOS-only skips); PC slow all
passed, 0 skipped; `stage: ok sha=<sha> host=<8 hex> core=<8 hex>`;
`ssh-check: ok route=a start=<s>s do=<s>s survive35m=yes do35=ok stop=clean gone=yes route=b=ok idle=ended`; the
planted RED `ssh-check: FAIL session died after call 1`; docs_check exit 0.

### L3 `p10-recipe`: replay with `run` (about 1.5 h; brief `docs/briefs/p10-L3.md`)

Rev 1.1, after L1 merged (d1a1ebd + 6c24ea7): the holder already writes `recipe-<seg>.txt` (header, `# do` and drain
comments, 7-field records); L3 adds the reader, the trimmed copy and the `run` flags. It runs in parallel with L4.
1. `run --exact-inputs`, `--stop-on-fault`, `--sd-file SRC=REL` and (new in 1.1) `--sd-link SRC=REL`, so a replay of
   a linked game file never copies it. Either SD flag prebuilds the workdir's SD with `_live_sd.populate` in the
   holder's order (`_live_holder.py:204-214`), then `sd_seed=None`. A fault exits 11 in `command_run` (`_cli.py:250`)
   with a top-level `fault` in its JSON. Without a lazpy.3 core, `--exact-inputs` exits 13 (`NeedsLazpyCore`).
2. `live recipe` per D11 in a new `_live_recipe.py`, reading only the recipe file's header (so it works after
   `clean`): T from the `# do`/drain comments, the trimmed copy, `--out`, segment 2+ with `--state` and no SD flags,
   `_ended/` names. Two hooks in `live.py` (a `_run_verb` branch, a verb block).
3. Slow `tests/python/test_live_recipe_live.py`, three cases. Logs via `testapp_log.parse_log`, PNGs via
   `images.compare(..., max_delta=0)` on paths.
   - Case 1, buttons, `hold`, `touch`, `circle`, `down`/`up all`, ending on a `hold` (a trailing release): the fields
     `v,s,k,t,tx,ty,td,cx,cy` match frame for frame, the PNGs are equal, and the printed command exits 0.
   - Case 2, with a save-state in the middle: frames before the drain asserted; after it, the first difference is
     reported (R3), not asserted.
   - Case 3, segment 2: it replays without an error, and equality is reported (R4).
   **Planted RED:** every record frame +1 (`_live_holder.py:489`). The match goes red at the first input.
4. Docs: USING 2a's `run` paragraph and a closing paragraph of 10a only (L4 owns the rest of the file).
5. No PC run in the lane: a PC live session needs L2. The main loop runs the recipe case on the PC in section 6.

Gate: Mac fast `N passed`; Mac slow `test_live_recipe_live.py` + `test_live_session_live.py` → `5 passed`, 0
skipped; `docs_check` exit 0.

### L4 `p10-harden`: cap, idle, ALONE, deaths, docs (about 2 h; brief `docs/briefs/p10-L4.md`)

Rev 1.1, after L1 merged: the 3rd-start cap test exists (`test_live_session.py:237`), and a client killed mid-`do`
is covered (`:214`). L1 found that a plain `stop` removes `sys/`, so `copy-sd` afterwards exits 2.
1. **copy-sd after a plain stop.** The behaviour stays (a plain stop frees the disk); the end record gains
   `sd_kept`, and `copy-sd` says "use stop --keep". **Planted RED:** the check dropped.
2. **Cap.** `--max 4` allows 4, `--max 5` exit 2, `LAZ_LIVE_MAX=1` and `=9`; the race for the last slot (two starts,
   `--max 1`: one ready, one exit 13, no loser holder left). **Planted RED:** `_take_live_slot` takes no slot.
3. **Idle.** `LAZ_LIVE_IDLE_S=2` ends `idle` in 10 s; a `do` longer than the limit survives; `--idle 0` stays.
   **Planted RED:** the watchdog ignores `serve_lock`. One slow real-core idle run.
4. **ALONE.** `start` refused with the file; `LAZ_LIVE_ALONE_OK=1` starts and (fix in 1.1) is not ended by its own
   ALONE file; a file that appears mid-`do` ends the session `alone` after that `do`; `copy-sd` works after.
   **Planted RED:** the `_watch` ALONE check removed.
5. **Stale and killed holders.** SIGKILL → `dead`; `start` moves it to `_ended/`; `clean` keeps the recipes; `clean
   --all` removes everything.
6. **A worker killed mid-`do`** (slow): exit 13, `end.json` reason `crashed`. **Planted RED:** `crashed` mapped to 0.
7. **Fault, the `--fault off` form** (slow): the probe app with `fault_frame=80`; record and document what happens.
8. **Docs.** USING 2b from L1's draft (with the copy-sd note, the N+1 cost of `press`/`touch`, the one-frame
   `load-state` show), 3 (code 14), 15 (`LAZ_LIVE_*`), 20 (the live API), `docs/STATUS.md`, a v1.5.0 notes draft.
   USING 15a's live paragraph moves to L2, which alone knows the Windows route. 2a's `run` paragraph and 10a are
   L3's.
9. No PC run in the lane (needs L2); the main loop runs the idle and fault cases on the PC in section 6.

File split for the parallel run: `live.py` and `_live_holder.py` are shared by function (each brief has the table);
`_cli.py` is L3's alone; `fakeemu.py` L4's alone; `USING.md` by section. The main loop merges L3 and L4.
Gate: Mac fast `N passed`; Mac slow `test_live_harden_live.py` + `test_live_session_live.py` → `5 passed`, 0
skipped; `docs_check` exit 0.

### R and F

R is one opus as-built review of the merged L1-L4 diff against this plan. It is read-only and writes
`docs/reviews/phase-10-as-built.md`. F fixes what R finds. An opus re-check follows only if R found a blocker.

## 6. End-to-end proof on the test app

The main loop runs this on each machine from the merged main and keeps the output in `runs/p10/e2e-<mac|pc>.txt`.
On the PC, every line is a separate ssh call through the toolkit wrapper, and the PNGs arrive embedded.
```
live start e2e build/testapp.3dsx --log testapp/log.txt --sd-file <tmp>/control.txt=testapp/control.txt
live do e2e --b64 <"wait 30; press A 6; touch 160 120 4; hold UP 20; shot; wait 10">   -> 2 shots, sd: lines
live save-state e2e <tmp>/e2e.state ; live do e2e --b64 <"wait 10"> ; live load-state e2e <tmp>/e2e.state
live copy-sd e2e testapp/log.txt <tmp>/log.txt ; live recipe e2e   (run the printed command: logs and PNGs equal)
live list ; live stop e2e ; live list   (nothing alive; neither pid left)
```
On top of that, three more runs are kept in the same file:
- one fault run (the probe app, `fault_frame=80`: exit 11, then 14);
- one idle run (`--idle 1`, then `list` shows `ended:idle`);
- on the PC, one linked-seed run (a 20 MB file linked, `sd.copied` empty).

Phase 10's item gets the summary lines of this file as Evidence.

## 7. Staging and handover

1. This revision, then briefs L0 and L1 (written beside this plan). The main loop adds the storage rows, then
   launches L0 and L1 at once.
2. **L1 merges, about 2.5 to 3 h after go: the Mac cut.** The main loop sends the requester the note (section 5) and
   L1's USING 2b draft.
3. **L2 merges, about 5 to 5.5 h after go, if L0 is clean: the PC cut.** The main loop installs `live.cmd` and the
   toolkit wrapper, runs section 6 on the PC once, and sends the note.
4. L3 and L4 run in parallel after L1. Then R and F, then the item's exit gate.
5. A v1.5.0 release is a separate step, only on Guy's word. L4 drafts its notes and never publishes them.

## 8. Risks

- **R1. No route detaches on the PC for 35 minutes.** L0 finds out early (its 20 s and 5 min checks come within
  10 minutes). Fallbacks:
  - route C;
  - `start --foreground`, which holds one ssh call open as the holder's parent. It is a fallback, not the goal.
- **R2. A route has no GPU, a job quota, or a console window.** L0 measures all three for each route. D3 then puts
  `pythonw`, `ShowWindow=0` and the `GetConsoleWindow` check on top.
- **R3. Exactness across `do` boundaries and save-state drains.** Batches split at `do` boundaries, while the replay
  is one batch. A save's drain runs without exact inputs, while the replay runs those frames in exact mode. Exact mode
  writes one more HID ring entry per frame (USING 4), so a guest that counts entries can tell the two apart. L3
  measures both cases:
  - if the time field `t` differs, it is left out and named;
  - if pixels differ, the first differing frame is reported, and gate 6 changes through the revision log.
- **R4. `load-state` in a live process versus `--state` at boot.** The SD and the held input differ (D11 corrects
  both). The requester has also seen a game ignore its control file after a load. Segment-2 equality is reported, not
  promised.
- **R5. Live sessions hold machine slots** for up to 30 idle minutes. Covered by the cap of 2, the idle default,
  `list` showing idle time, and `stop` in the note.
- **R6. D: is slow on the PC** (about 100 ms per small write). A `do` writes a few small files. If one costs more than
  about 1 s over its emulation, including the shell's profile load that L0 measures, the main loop asks Guy about
  moving the small files to C:.
- **R7. A guest writes a linked file.** The store guard ends the session at the first check, so the damage window is
  one `do`. On the Mac, clones make it impossible.
- **R8. Stale sockets or pipes after a hard kill.** The lock probe decides liveness. `start` removes a stale
  `ctl.sock`, and a pipe dies with its process.
- **R9. States on the PC copy linked files** (500 MB per save). D13 documents it. The reply carries `sd_bytes`.

## 9. Open questions

The requester answered rev 0's questions (section 12). What remains:
1. **For Guy.** Two live sessions on the PC plus one batch job of the requester's would make three copies, while
   runners.md allows two for our jobs. Proposed: live sessions count toward the requester's own RAM check, and the PC
   rule binds our lanes' runs. Guy is asleep, so this is a night decision. It is cheap to flip: `LAZ_LIVE_MAX=1` in
   `live.cmd`.
2. If the guest really writes the game data file, the store guard will end sessions. A per-session copy would then be
   needed for that one file (`--sd-file`). That is the requester's call.

## 10. Out of this phase

- C-stick and drag in the step language. The API has `CStick`, but the input script has 7 fields with the C-stick
  forced to 0 (`host/input.c:263`, `_cli.parse_script`). A recipe would need a Python-only 9-field script or a C
  change.
- Movies exact at every guest poll (USING 4).
- Any C host change, including a link-aware SD copy for states (R9).
- More than one client inside one call.
- Moving states or sessions between machines.
- `--watch` reads inside `do`, and `--out DIR` (the requester does not need it in v1).
- A release, a tag, any push.

## 11. Hours (rough, agent time)

L0 0.75 + L1 2.5 + L2 2.5 + L3 1.5 + L4 2.0 + R 1.0 + F 1.0 = **11.25 agent hours**, plus about 1.5 main-loop hours.
L0's 35-minute beat is wall time in the background. Phase 9's sonnet lanes took 0.3 to 0.6 h each, so this is
generous on the code and right for the Windows detach.

Targets: the Mac cut about 3 h after go; the PC cut about 5.5 h after go if L0 is clean; the phase closes about 9 h
after go.

## 12. Review response (rev 1)

One line per review finding, then the requester's answers.

| # | Finding | What changed |
|---|---|---|
| 1 | Fault and guest exit are return values | D9 table with three trigger kinds; `command_run` maps `fault` to 11 at `_cli.py:253` (D11, L3); a real probe-fault case moved into L1 commit 6 |
| 2 | L0 too short and too narrow | L0 checks at 20 s, 5 min and 35 min with ssh sharing off; records job, limits, session, window, a 1.2 GB hog for 5 min, a pipe and authkey round trip, 600 KB stdout, `exit 14`, step forms, profile cost; L2 takes the order from L0's verdict, with no error-5 fallback; the `nohup` overstatement is removed |
| 3 | WMI console window | Route B starts `pythonw.exe` with `ShowWindow=0`; the holder checks `GetConsoleWindow()`; L2's window check covers conhost children; L0 records windows |
| 4 | A booting session looks dead | D5: atomic `mkdir` plus `start.lock` held through the wait; alive = either lock; `clean` and `_ended` honour it; fast tests for two concurrent starts and `clean` during a boot |
| 5 | POSIX child and zombies | D3: double spawn through an intermediate process, so the holder is reparented before the wait; D6 waits on files and locks, never `kill(pid, 0)`; tree-kill test with a planted RED |
| 6 | Idle and end races | D10 `serve_lock`, idle checked only when the lock is free; the D9 end order with `holder.lock` released last; `last.json` and `live last` for a lost reply; L4 long-`do` idle test with a planted RED |
| 7 | PC two-copy rule | Default live cap is now 2 everywhere, `--max` up to 4; `live.cmd` sets 2; PC runs count live sessions; the night question is in section 9 |
| 8 | Shot before any frame, stale after a load | Exit 2 `no frame yet`; `load-state` runs 1 frame and shoots by default (`--no-show` gives `stale: true`); D6 states that no frames run before `ready` |
| 9 | Replay command exits 2 | Trimmed `recipe-<seg>-T<T>.txt`; `--stop-on-fault` carried; segment 2+ drops `--sd-seed`, starts with a frame-1 held-state record, and counts from the post-load frame total |
| 10 | Drain frames not exact | Named in R3; the recipe marks the drain frames; L3 case 2 reports and does not weaken; USING 10a's fixed-input caveat is in the header |
| 11 | Wrong reason for `call.lock` | D2 corrected (the handshake has no timeout, only the third caller fails); `backlog=1`; `accept()` guarded |
| 12 | ssh exit codes, output size | `exit_code` in the JSON is authoritative, and L2 asserts on it; `ensure_ascii=True`; `--embed all` (requester's default) with `last` and `none`; `--plain` refuses embed; L0 measures the profile cost |
| 13 | `start` timing | Client waits `slot_wait + boot_timeout + 10`; on timeout it ends its holder with reason `boot-timeout`; `--no-wait` plus `live wait` |
| 14 | Whole environment in `session.json` | Allowlist (D16); owner-only ACL by `icacls` on Windows, 0700/0600 on POSIX |
| 15 | Anchors | `_slot_is_free` kept as a wrapper; `tests/testapp_log.read_png` and `images.compare` used; the Mac window helper is **not** added (refused: the holder is plain Python with no GUI framework, the worker is unchanged and already windowless, and only the PC gained a new window risk, which L2 checks); the lazy-export reason is dropped |
| 16 | SD log offset after load | The offset is set to the loaded file's size |
| 17 | `clean` deletes recipes | `clean` keeps recipes and `end.json` unless `--all`; `recipe --out`; `recipe` works on ended and `_ended/` names |
| 18 | 65 shots | The automatic shot counts toward 64 and is skipped when the last step shot that frame |
| 19 | Cap after spawn | `start` probes live slots before it spawns; the holder's take stays the authority |
| 20 | Storage rows | Section 5 common rules; the briefs say the main loop adds the rows at launch |
| 21 | Is L1 a usable cut | Yes, with finding 1 and `--sd-file` in L1, and the note lists the state, slot and replay limits |
| 22 | Hours | 0.5 h moved from L1 to L2; L0 0.75 h; the PC-cut time is conditional on L0 |
| spec | Pictures from save and load; gate 6 downgrade | `save-state` and `load-state` answer with a shot; gate 6 says how a downgrade happens |
| Q1-Q5 | Settled by the code | Q1 `--sd-file` in L1; Q2 `--embed all`, no `--out`; Q3 D:; Q4 cap 2; Q5 recorded in section 10 |

Requester's answers folded in:
- `--sd-file SRC=REL`, repeatable and overriding a seed file (D13, L1);
- default `--json --embed all` (D8);
- sessions on D: (D4);
- the game file read in place through clones or hard links, never copied per session (D13; symlinks are out because
  the host's SD copy refuses them);
- `ALONE` honoured (D15);
- a cap of 2 per host with `--max` up to 4 (D5);
- no C-stick or drag in v1 (section 10);
- `copy-sd REL DEST` (D12).

## 13. Rev 1.1 (after L1 merged, 2026-12-15)

What L1's as-built changed in the later lanes (L1 report findings):
- the holder already writes the recipe, so L3 is a reader, a trimmer and the `run` flags; `run` also gains
  `--sd-link`;
- a plain `stop` removes the SD card: L4 adds `sd_kept` to the end record and a clear `copy-sd` error, and 2b says it;
- `press`/`touch N` cost N+1 frames, and `load-state` shows one frame: both go in 2b;
- `LAZ_LIVE_ALONE_OK=1` let the owner start but the watchdog would still end it: L4 fixes `_watch`;
- L3 and L4 run in parallel on their own test files and split `live.py`, `_live_holder.py` and `USING.md` by function
  or section (the tables in the two briefs); USING 15a goes to L2;
- the lane PC runs move into section 6 (they need L2's Windows half).

## 14. Rev 1.2 (after L0 passed and L4 merged, 2026-12-15)

What L0's verdict changed in L2 (section 5 L2, brief `docs/briefs/p10-L2.md`):
- route order a, b; route C dropped (both A and B lived 35 min); `LAZ_LIVE_ROUTE=b` is an operator switch, not only
  a test seam; route A's flags are exactly L0's (`CREATE_NO_WINDOW` is meaningless beside `DETACHED_PROCESS`);
- exit codes come from the JSON (a bare exit code through PowerShell arrives as 1) and steps go as `--b64` only;
- the install is a staged folder on D: with a fixed launcher and an env file, not a code-only folder on C:, and it
  leaves the requester's batch route untouched; a Mac driver (`tools/live_remote.py`) makes each verb one ssh call;
- the survival check uses a real holder for 35 min (L0 had beat processes only), with route b and an idle session
  beside it, two copies at most;
- the no-window check reuses `test_windows_windows.py`'s helpers for route a; route b's holder sits in another window
  station, so the console guard and a no-conhost check cover it;
- `os.kill(pid, 0)` kills on Windows, so L2 ports the L1/L4 live tests to `tests/python/liveproc.py`; L3's new tests
  may still need the same port in F.
