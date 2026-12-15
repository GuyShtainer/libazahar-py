# Phase 10 plan review (laz-1000, live sessions): the one opus review

Reviewed: `docs/plans/phase-10.md` rev 0 (commit 86f3ba7), against the request (`runs/p10/request.md`, ignored), the
code it anchors to (`python/libazahar/*.py`, `host/frame.c`, `host/state.c`, `host/input.c`), `docs/USING.md` 3, 4,
4a, 10, 10a, 13, 15a, `docs/map/runners.md` and `tests/python/`. Read-only; written 2026-12-15.

## Verdict: SHIP WITH CHANGES

The architecture is right. A plain Python holder owns one `Emulator`, the C host is untouched, the cap and liveness
reuse `_slots`, and the IPC is stdlib `multiprocessing.connection` with bytes only. Most anchors check out:
- `_worker.py:136-138` (ops), `:185-227` (kqueue watch)
- `_client.py:28` (snippet), `:42-45` (`worker_python`), `:183-207` (job assign)
- `_slots.py:149-165` (`_try_round`)
- `_cli.py:169`, `:192-204`, `:276-304`, `:421-447`, `:450-453`
- the 20 s `PipeClient` limit (`CONNECTION_TIMEOUT = 20.`)
- `AZH_MAX_SHOTS` 64
- the `save_state` frame-count move by k (`host/state.c:357`)

No blocker. There are nine majors, and each has a contained fix. The weakest parts:
- What the holder does with a fault and a guest exit. Both come back as return values, not exceptions.
- What L0 actually proves about the Windows detach.
- The races around a booting session.
- The PC's two-copy rule.

## Findings

### Majors

**1. major: a fault and a guest exit are return values, not exceptions; D9 only catches exceptions.**
Plan lines 165-172 (D9) and 264 (L3: "a fault exits 11 through `exit_code_of`"). Code:
- `emulator.py:380-383`: with `stop_on_fault=True` the batch returns `stopped_by == "fault"` with `result.fault` set,
  and "the Emulator stays open".
- `emulator.py:415-423, 433-435`: a guest exit returns `stopped_by == "guest_exited"` and closes the Emulator. No
  exception is raised.
- `_cli.exit_code_of` (`_cli.py:169-179`) takes an exception, so it can never see a fault result.

Built as written, the holder would answer a fault `do` with exit 0 and keep the session alive. A guest exit would leave
a holder that serves a closed `Emulator` (`HostError` on the next call, exit 13, not 10 or 14). L1's tests never fault
on the real emulator, so the Mac cut would ship without the spec's "dies on a guest fault, with the fault record".

Change:
- D9 names the three triggers: an exception, `result.stopped_by == "fault"` (exit 11, end reason `fault`) and
  `result.stopped_by == "guest_exited"` (exit 10, reason `exited`).
- L3 maps `stopped_by == "fault"` to exit 11 in `command_run` itself, beside the existing guest-exit check at
  `_cli.py:253`, not through `exit_code_of`.
- Move one real-emulator fault case (the probe app, `fault_frame=80`) from L4 into L1 step 5, so the Mac cut is proved
  to end on a fault.

**2. major: L0 cannot see a holder that dies late, or is quota-limited, and it checks the wrong things for the PC
cut.** Plan lines 304-326 (L0), 81-85 (route B), 489-492 (R1, R2).
- L0 checks once, 20 s after a 120 s beat. A session must live 30 idle minutes. The killers that matter come later:
  - the WMI provider host unloading when idle, if the child stays in its job
  - an ssh connection-sharing master expiring
  - a session cleanup that is not immediate
- The toolkit note the plan cites only records that a WMI-started robocopy outlived its ssh call, and that
  `Start-Process` died. Nothing is recorded about `nohup` (plan line 84 overstates the note). The note does not show a
  process inside a quota'd job.
- WMI provider hosts run under memory and handle quotas. A holder still inside that job would be killed when its
  worker (0.5 to 0.8 GB on a real scene, rules.md 5) passes the quota. L0 step 5 boots `doctor` (60 frames of the
  test app), which is far too small to hit the quota.

Change. L0 runs a beat of at least 35 minutes and checks it at 20 s, 5 min and 35 min, with ssh connection sharing
off (`-o ControlMaster=no -o ControlPath=none`). For each route it records:
- `IsProcessInJob` for the started process, and the job's limits if it is in one (`QueryInformationJobObject`)
- the process's session id
- a real-scene boot of at least 1 GB RSS through the winning route, kept up for 5 minutes, instead of `doctor` alone
- one named-pipe round trip with an authkey, between a beat process started by the route and a second ssh call. The
  pipe's default DACL depends on the token, so a WMI-started owner versus an ssh client is not proven by file growth.
- a 600 KB single-line stdout through the PC's default shell, compared by sha256 on the Mac
- the exit status of `exit 14` through that shell

L2's route order then comes from L0's verdict line, not from a runtime fallback on error 5. Plan line 380 handles only
`denied`. If A is `dead` (created, then killed), the error-5 fallback never fires.

**3. major: a WMI-started holder may own a console window; hard rule 5 says never open one.** Plan lines 78-95 (D3)
and 381 (L2 step 1: "`CREATE_NO_WINDOW` on every child, the PowerShell one included").
- `Win32_Process.Create` with only `CommandLine` and `CurrentDirectory` cannot take `CREATE_NO_WINDOW`. A console
  `python.exe` it starts gets a console of its own.
- Started locally from an interactive token, WMI processes can appear on the desktop. The session they land in from
  an ssh logon is unmeasured.
- L2 step 6 filters `EnumWindows` by the holder and worker pids. A console window belongs to conhost, so that check
  passes even when a window is open.

Change:
- On route B, start the holder with the base `pythonw.exe`. It has no console at all, and the holder already sends
  stdout, stderr and faulthandler to `holder.log`.
- Pass a `Win32_ProcessStartup` with `ShowWindow=0` as well.
- L0 records the session id and whether a window exists. L2's window check also covers a conhost whose parent is the
  holder, or the holder calls `GetConsoleWindow()` and fails loudly if it is non-null.

**4. major: a booting session looks dead, so `start`, `list` and `clean` can wreck it.** Plan lines 105-111 (D5:
`holder.lock` taken by the holder), 120-122 (D6: a not-alive folder is moved to `_ended/`) and 234 (`clean`).

The holder takes `holder.lock` only after the spawn, the interpreter start and the imports: 0.5 to 2 s on the Mac,
plus PowerShell and WMI on the PC. In that window the lock probe says "not alive". A second `start NAME` then moves
the folder away from under the booting holder, and a concurrent `clean` deletes it. Two concurrent `start NAME` calls
both write `session.json`, and either may read the other's `ready.json`.

Change. `start` claims NAME first: an atomic `mkdir` of a fresh folder, or a `start.lock` the client holds for its
whole boot wait. "Alive" becomes "`holder.lock` held OR `start.lock` held". `clean` and the move to `_ended/` honour
both. Add a fast test: two concurrent `start NAME` calls give one `ready` and one exit 2, and a `clean` during a boot
removes nothing.

**5. major: on POSIX the holder stays a child of the caller, so a tree kill takes it, and zombies fool the pid
checks.** Plan lines 75-77 (D3 macOS), 116 ("bounded by the holder pid staying alive"), 343 and 349-350 (the
`killpg` test), 363 (`os.kill(pid, 0)` after `stop`).
- `start_new_session=True` survives a process-group kill. A harness that kills a timed-out tool call by walking
  parent links (a "tree kill") still finds the holder for as long as `start` is waiting on the boot, up to 300 s.
- Through the Python API (D13) the holder is a child of the long-lived caller. Once it exits it is a zombie until
  reaped, `os.kill(pid, 0)` succeeds on a zombie, and `Popen.__del__` warns.

Change:
- Double-fork on POSIX. An intermediate child starts the holder with `setsid` and exits at once, and `start` reaps
  the intermediate, so the holder is reparented to launchd before `start` begins waiting.
- `start` watches the boot by `ready.json`, `end.json` or the holder's `holder.lock` being taken, never by
  `os.kill(pid, 0)`.
- Add a test: SIGKILL of every descendant of the `start` process found by parent links leaves the session alive.
  Planted RED: no double fork.

**6. major: idle and end-of-session races are not specified.** Plan lines 165-169 (D9 order) and 175-177 (D10).
- The idle thread measures time "since the last request". It does not exclude a request in flight. A `do` of up to
  36,000 frames runs about 10 minutes at full speed, and more than 30 minutes at 15 to 20 fps on a heavy scene. The
  default idle limit would then fire mid-batch and close the `Emulator` from a second thread while the main thread is
  inside `emu.run`.
- The main thread blocks in `accept()`, which another thread cannot interrupt reliably on Windows.

Change:
- One `serve_lock` is held by the main loop for each request. The watchdog checks idle only while it can take that
  lock, and the clock starts at the end of the last request.
- On idle, the watchdog holds the lock, does the D9 exit and leaves with `os._exit`.
- Fix the exit order in D9: write `end.json`, close the `Emulator`, close the listener and unlink the socket, release
  the live slot, slim `sys/` (retry WinError 32; leave what is left to `clean`), then release `holder.lock` last.
  This way a client that sees "not alive" always finds `end.json`, and an old holder can never unlink a new holder's
  socket.
- A reply that cannot be sent (the ssh client was killed mid-`do`) is dropped. The session stays alive and the result
  is kept for a `live last NAME` verb (or `status --last`), so the caller can recover the shots without re-running.
- The L4 idle test adds a `do` that runs longer than `LAZ_LIVE_IDLE_S`. It must survive. Planted RED: the watchdog
  ignores the in-flight lock.

**7. major: on the PC, a cap of 4 breaks the PC's rule of at most two copies.** Plan lines 105-113 (D5), 32 (gate 4)
and 521-522 (Q4). `docs/map/runners.md` (the PC section): "free RAM >= 2 GB + 0.6 GB per copy, **at most two
copies**, one job of ours at a time". The plan keeps the RAM half and drops the two-copy half. L3 and L4 also make
"one PC run" each after the PC cut is handed over, while the requester's sessions may be live. That can mean three or
four copies.

Change:
- `live.cmd` sets `LAZ_LIVE_MAX=2`. Raising it needs Guy's word.
- L2, L3 and L4 PC runs check `live list` and the RAM rule before starting, and count live sessions as copies.
- The handover note says that live sessions count against the PC rule.

**8. major: a `shot` with no new frame fails right after `start`, and is stale right after `load-state`.** Plan lines
136 (D7: "at batch frame 0 the holder uses `emu.shot`"), 31 (gate 3) and 227-229.
- `host/frame.c:106-116, 141-149`: a shot before any frame has been delivered fails with `AZH_E_ORDER` "no frame has
  been delivered yet". The boot (`_worker._op_start`) runs no frames, so `live shot NAME` straight after `start` is an
  error, and so is a `do` whose first step is `shot`.
- After `load_state` the readback (`azh_vk_readback`) returns the last rendered picture, from before the load. The
  map's `px_frame` and `frame_total` disagree then, which is the guard `Emulator.screens()` raises on
  (`emulator.py:606-607`). That is exactly the "load, then look" flow the requester will use.

Change:
- A shot at frame 0 replies with a plain `no frame yet: run a do first` (exit 2), not exit 13.
- `load-state` sets a `stale` flag that `shot` prints (`stale=yes`) until a frame runs. Better still, `load-state`
  says in its reply that `do "wait 1"` shows the loaded screen.
- Keep "no frames before `ready`" explicit in D6, so recipe frame 1 stays session frame 1.

**9. major: the printed replay command exits 2 when the last step leaves a trailing release.** Plan lines 139-141
(the release at `batch_frames + 1` is "recorded at that absolute frame") and 186-189 (the printed command names
`--inputs recipe-1.txt --frames T`; "Records past T are left out"). `_cli._check_batch` (`_cli.py:182-189`) refuses
any input frame outside 1..T before the boot. If the session's last `do` ends with `hold`, its release is written to
`recipe-1.txt` at T+1, and the command as printed exits 2.

Change. `live recipe` writes a trimmed copy, `recipe-<seg>-T<T>.txt`, and prints that path. Or T includes the release
frame (T+1, with `--shot T` unchanged). Also:
- The printed command carries `--stop-on-fault` whenever the session had it.
- Segment 2 and later drop `--sd-seed`. A state boot copies the seed on top of the snapshot (`emulator.py:298-299`),
  which the live `load_state` did not do.
- Segment 2 and later start with a frame-1 record of the held state at the load. USING 10a: `load_state` keeps the
  held input, while `Emulator(state=...)` starts with nothing held.
- For a later segment, s is counted from the `frame_total` just after the load, not from `ready`.

### Minors

**10. minor: the K-frame save-state case may not replay equal, for a reason the plan does not name.** Plan lines 185
and 420. The save's drain frames run with exact inputs off, while the replay runs those frames in exact mode. USING 4:
exact mode writes one extra HID ring entry and signals the pad and touch event once more per frame, so the guest can
see a difference. With constant input the test app probably still matches. A real game that counts ring entries may
not. Change: name it in R3. The recipe header marks the drain frames (`# save-state ... k=K drain frames a..b not
exact`). If L3 case 2 is red only on that account, report it rather than weaken the other cases. Also add to the
recipe notes the inputs USING 10a calls not fixed in a fresh `run` folder (console ID, MAC, PS random bytes).

**11. minor: the D2 reason for `call.lock` is wrong, although the lock is right.** Plan lines 69-71. `PipeListener`
keeps one unconnected instance queued after every `accept()`, so a second caller connects at once. It then blocks
inside `Client()`'s `answer_challenge` (`recv_bytes`, with no timeout) until the holder accepts. Only a third caller
fails, after 20 s. On macOS, `Listener(backlog=1)` refuses extra connects. Change: correct the reason. State that the
lock is also what bounds the wait (`--wait`), because the handshake itself has none. The holder wraps `accept()` in
`except (EOFError, OSError, AuthenticationError)` so that a client killed mid-handshake drops only its own connection
(D14).

**12. minor: what ssh returns, and output size.** Plan lines 156-158 (D8), 390-395 (L2 step 5) and 511-512 (R9).
- Over the PC's default PowerShell 5.1 shell, a native command's exit code is likely to collapse to 0 or 1 (L0 now
  checks this, finding 2). `live_ssh_check.py` and the wrapper must read `exit_code` from the JSON, and the planted
  RED ("call 2 must exit 14 or 13") must assert on the JSON field.
- Keep `json.dumps` at `ensure_ascii=True`, so the guest's log text survives the shell's code page.
- `--embed` puts about 0.3 to 0.5 MB on stdout. The wrapper must never echo it into a tool result, and the plain CLI
  should refuse `--embed` without `--json`.
- Only the last shot is embedded. A `do` with several `shot` steps on the PC needs `--embed all` or an scp pull. Add
  `--embed all` (it settles Q2).
- Each ssh call also pays the PC shell's profile load (it prints one stderr line per command). Measure it in L0 and
  count it in R6's "1 s over emulation" budget.

**13. minor: `start` timing on the requester's tool calls.** Plan lines 115-117. The client waits `--boot-timeout`
(300 s), while the holder may first wait `--slot-wait` (60 s) for a machine slot. A client that gives up at 300 s
leaves a holder that may still become ready, an orphan holding two slots. Tool calls often have a 2-minute limit.
Change:
- The client waits `slot_wait + boot_timeout + 10 s`.
- On its own timeout it ends the holder it started (its own process) and writes `end.json` reason `boot-timeout`.
- Add `start --no-wait` plus `live wait NAME [--timeout S]`, so a cold real-game boot fits in several short calls.

**14. minor: `session.json` holds the caller's whole environment.** Plan lines 91-93 and 509-510 (R8). Under ssh that
environment includes `SSH_*` variables and any tokens, and on the PC the file sits on D:. R8 says the profile's ACL
covers it, which is wrong for D:, and the authkey sits there too. Change: write an allowlist (`LAZ_*`, `PATH`,
`SystemRoot`, `TEMP`/`TMP`, `LOCALAPPDATA`, `USERPROFILE`, `VK_*`, `TZ`, `HOME`). On Windows, set an owner-only DACL
on the session folder (`icacls /inheritance:r /grant:r %USERNAME%:F`), or keep `authkey` and `session.json` under
`%LOCALAPPDATA%`.

**15. minor: anchors that do not hold.**
- Plan line 335: `test_cli.py` cannot stay "green unchanged". `tests/python/test_cli.py:280-289` monkeypatches
  `_cli._slot_is_free` and spies on it from `slot_report`. Keep `_cli._slot_is_free(folder, index)` as a one-line
  wrapper over `_slots.probe_free`, and have `slot_report` keep calling the wrapper.
- Plan line 357: `images.read_png` does not exist. Use `tests/testapp_log.read_png` or `images.stats(path)`.
- Plan line 418: `images.digest` takes `(top, bottom)` arrays (`images.py:34`), not PNG paths. Decode first, or use
  `images.compare`.
- Plan line 372: the suite has no macOS window helper. Only `test_windows_windows.py` (EnumWindows) exists. L1 writes
  the `CGWindowListCopyWindowInfo` helper and its own "can it fail" self-check (a window of its own that must be
  listed).
- Plan line 267: the reason for the lazy `live` export does not hold. `import libazahar` already imports
  `multiprocessing.connection` through `emulator`, then `_client` (`_client.py:14`). Lazy is fine, but drop the reason.

**16. minor: SD log offset after `load-state`.** Plan lines 162-163. Resetting to 0 re-prints the snapshot's whole log
as "new" (capped at 40 lines). Change: after a load, set the offset to the snapshot file's size. Only bytes the guest
writes after the load count as new.

**17. minor: recipes are the product, but `clean` deletes them.** Plan lines 231-238. `recipe` should work on an ended
session (say so: exit 0 with no holder). The move to `_ended/<NAME>-<stamp>` hides a recipe from `live recipe NAME`.
Change:
- `recipe NAME --out FILE` copies the trimmed recipe out.
- `clean` keeps `recipe-*.txt` and `end.json` unless `--all`.
- `live recipe` accepts an `_ended/` name.

**18. minor: shot limit.** Plan line 141. 64 `shot` steps plus the automatic last shot make 65 shots, over
`AZH_MAX_SHOTS`. Count the automatic shot in the limit, or skip it when the last step already shot that frame.

**19. minor: the 5th `start` should fail before a spawn.** Plan lines 105-107 and 432. Through PowerShell and WMI, a
holder that starts only to find the cap full can take several seconds. Change: `start` probes the live slots with
`probe_free` before it spawns, and the holder's `_try_round` stays the authority.

**20. minor: the storage map rows (rules.md 10) are missing from the plan.** Each of these needs an `in-use.tsv` row
when it is made, and a move to `unused.tsv` plus deletion at its freeing event:
- `runs/p10/l0/`, `runs/p10/l2/` and `runs/p10/e2e-*.txt`
- the worktrees `p10-live`, `p10-pc`, `p10-recipe`, `p10-harden` and `p10-fix`
- `/tmp/libazahar-py-p10-*-report.md`

Tests must set `LAZ_LIVE_DIR` to a `tmp_path`, never the user cache. Add one line to section 5.

**21. minor: is L1 alone a usable first cut?** Plan lines 299-302. It is acceptable: the request says "Mac first if
that gets it out sooner". It is usable only once finding 1 is in L1. The note to the requester must also say that:
- their PC-made states will not load on the Mac (USING 15a, "size of long"), so a Mac walk starts from a boot, a
  seed or a `.sav`;
- live sessions use machine slots on the shared Mac;
- `recipe` replay (L3) is not in the Mac cut yet.

Q1's `--sd-file` (below) belongs in L1 for the same reason: it is the requester's current workaround.

**22. minor: hours.** Plan lines 536-540. 11 agent hours is generous for the code. Phase 9's sonnet lanes took 0.3 to
0.6 h each (`docs/hours.tsv`). It is light for the PC: Windows detach debugging is where L2 will stall. Finding 2's
35-minute L0 beat adds wall time, not agent time, if run in the background. Keep 11. Move 0.5 h from L1 to L2, and say
that the PC cut's "5.5 h after go" depends on L0 being clean.

### Spec items the plan drops or bends
- `--save P` at `start` (request line 6). It is deferred (Q1). See Q1 below: put it in L1.
- "each answering with a fresh screenshot". `save-state` and `load-state` return no picture, and `shot` at frame 0 or
  after a load is broken or stale (finding 8).
- "writes them to a shared folder that is already synced". The plan chose `--embed`, which the spec allows ("our
  call"). It is fine with `--embed all` (finding 12).
- Gate 6 promises equal PNGs, while R3 may downgrade the promise to "inputs replay, pixels may differ". Say in the
  gate that a downgrade changes the gate through the revision log, with the requester told.

## Section 9 open questions: what the code settles

1. **`--save P`: settled, and better done now.** `sd_seed` is copied onto the SD before a normal boot and on top
   after a state boot (`emulator.py:286-287, 298-299`), so a `.sav` at its relative path in a seed folder works today.
   `--sd-file SRC=REL` (repeatable, the same copy, the same `..` and absolute-path refusal as D12) is about 15 lines.
   Add it in L1 and map the spec's `--save P` onto it in USING 2b.
2. **`--out DIR`: settled, not needed.** On the Mac the paths are local. On the PC the problem is several shots per
   `do`, which `--embed all` solves in the same call.
3. **D: or C:: not settled by the code.** The data rule says D:. Keep R6's measurement (more than about 1 s over
   emulation per `do`) as the trigger to ask Guy.
4. **4 live sessions holding all 4 machine slots: settled.**
   - Yes, they would: `DEFAULT_CAP = 4` (`_slots.py:37`), and each `Emulator` worker takes one slot
     (`_client.py:144`).
   - No deadlock: the holder takes the live slot, then the machine slot, and nothing takes them in the other order.
   - Starvation is real: any other `Emulator` on the machine (tests, pools, other users of the default slot folder)
     waits up to `LAZ_SLOT_TIMEOUT` (3600 s).
   - On the PC the two-copy rule decides: `LAZ_LIVE_MAX=2` (finding 7).
   - On the shared Mac, default to `min(4, _slots.cap() - 1)`, so one slot is always left for tests. Tell the
     requester the cap is 3 on the Mac and 2 on the PC unless Guy raises it.
5. **C-stick soon: partly settled; it is not "a small step-language add".** The API has `CStick` and a 9-int record
   (`inputs.py:89-92`, `AZH_INPUT_INTS = 9`). But the input script has 7 fields, with the C-stick forced to 0
   (`host/input.c:263`, `_cli.parse_script`), so a recipe cannot carry it. Adding it means either a Python-only 9-field
   script that `run` reads (diverging from `azhost --inputs`) or a C change, which this phase rules out. Record that
   in section 10.

## The revision should at least
Fix findings 1 to 9 in the plan text, answer Q1 and Q4 as above, add the storage rows (20), and correct the anchors
(15).
