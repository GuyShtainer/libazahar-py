# laz-1300 (items 1108, 1111, 1112): live protocol 6: regs, step, break, watch, continue, the `home` step, a stopped holder (lane p13-lv, worktree .claude/worktrees/p13-lv, branch p13-lv from main 300972e (main after the H merge))

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-13.md` section 4 API (~:213-225), section 6 "LV"
(~:379-384), exit lines 10 and 10b, D1 (one stop at a time, continue), D4 (load/reset clear the stop).
Items: `docs/status/lazpy/1-in-progress/1108-*.md`, `1111-*.md`, `1112-*.md`, `1300-*.md` (read only).
Read FIRST: `docs/reviews/p13-h-report.md` (main loop copies it at the H merge; else `/tmp/libazahar-py-p13-h-report.md`),
then "The Python API" section of `docs/briefs/p13-p.md`: lane P builds those exact names beside you; code the holder
against them and do not edit P's files (emulator.py, results.py, inputs.py, _worker.py, _abi.py, _cli.py, docs/USING.md
sections other than 2b and the live lines of 20).
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane per
step, always before the gate. The main checkout is read-only: every path you edit is under the worktree. Do not move
item files or edit the handoff, docs/status, docs/storage or docs/hours.tsv (the main loop does); list every folder you
make under runs/ in the report. Never use `git stash`.
Machines: Mac only. Mac lock ONLY around emulator runs (`sh tools/maclock.sh wait p13-lv 3600` / `release p13-lv`). No
core build. The PC live restage is the main loop's (deploy D3), not this lane's. Never kill another session's processes
(your own holders only, by the pid in their session.json).
Load: other sessions keep the Mac at load 100-1000. The 10b CPU check is a ratio of this holder's own CPU time, not wall
time, so load does not decide it; every timing line in the report names `os.getloadavg()[0]`.
Disk: `df -h /System/Volumes/Data` before the first emulator run; stop below 8 GB free. Run output and live roots in ONE
folder `<MAIN>/runs/p13/lv/` (`LAZ_LIVE_ROOT` there); `live clean` your sessions when done.
Setup: `git worktree add -b p13-lv .claude/worktrees/p13-lv 300972e` (done by the main loop); git-ignored links `ln -s <MAIN>/vendor vendor;
ln -s <MAIN>/dl dl; ln -s <MAIN>/build-core build-core`; `build/` a REAL folder: `make`, then copy MAIN's
`build/testapp.3dsx` and `build/testapp.elf` in. Core: `LAZ_CORE=$PWD/build-core/azahar_lazpy_libretro.dylib`, must print
`2126.2-lazpy.4`, else stop.

## Steps (python/libazahar/ unless named; re-grep every anchor first)
1. **Protocol 6.** `_live_proto.py:17` `LIVE_PROTOCOL = 6` and its docstring line ("Protocol 6: the regs, step, break,
   watch and continue ops, the `home` step, the `home` and `exact_watch` keys of session.json, `stopped` in `status`").
   Client side (`live.py` `_new_op` ~:596): each new op and the `home` step use `needed=6`, so a protocol 5 session
   gets `restart_message` (exit line 10).
2. **Session keys.** `live.start(..., home=False, exact_watch=False)` (~:220) and `live start --home --exact-watch`
   write `home` / `exact_watch` into session.json; the holder's `_boot` (`_live_holder.py` ~:262-273, the `extra` dict)
   passes `home=True` / `exact_watch=True` to the factory, like `stereo`.
3. **Holder ops** (`_dispatch` ~:530-532): `regs` {tid?} → `emu.regs()` as a dict; `step` {n} → `emu.step(n)`; `break`
   {op add|del|clear, target} → `emu.breakpoints`; `watch` {op, target, length, kind} → `emu.watchpoints` (name the
   method `_watchpoint`: `_watch` is the watchdog thread at ~:425 and `_watch_rows` the sampling rows); `continue`
   {frames, default 60, at most `_live_steps.MAX_FRAMES`} → `emu.run(frames)` with the held input. Symbols resolve
   through the session's elf like `_peek` (~:655). Replies carry `stop` (reason, addr, value, size, pc, pc_exact, tid)
   when there is one.
4. **The stopped state (exit line 10b).** The holder has no free-running frame loop (it runs frames only inside a call,
   `_loop` ~:374), so "pause" means: when a `do`, `continue` or `step` returns a debug stop, the holder keeps it in
   `self.stopped`; `status` (~:870) adds `stopped` (the stop dict, or null); while stopped, `do` is refused with exit 2
   "the session is stopped at <reason> pc=0x...: continue or step first" and nothing runs; `continue` and `step` clear
   it (and may set a new one); `load_state` and `reset` clear it (D4). Nothing in the holder polls while stopped.
5. **`home` step** (`_live_steps.py` `_step` ~:140): `home [N]` presses HOME for N frames (default `DEFAULT_PRESS`), as
   `press`. Use `Buttons.HOME` if lane P is already on main, else a module constant `HOME_BIT = 1 << 12` with a
   comment the main loop swaps for `Buttons.HOME` at the merge (plan: "the `do` grammar line is wired at merge"). The
   holder refuses the step unless the session has `home` (exit 2, "start the session with --home").
6. **CLI verbs** (live.py `add_parser` ~:1069, `_run_verb` ~:971): `live regs NAME [--tid T]`, `live step NAME [N]`,
   `live break NAME add|del|clear [ADDR|SYM]`, `live watch NAME add|del|clear [SYM|ADDR[:LEN][:r|w|rw]]`,
   `live continue NAME [FRAMES]`; plain output one line per field, `--json` the reply.
7. **Docs.** docs/USING.md section 2b (protocol 6 ops, `--home`, `--exact-watch`, the stopped state and its refusal)
   and the live lines of section 20; docs/HOST-API.md only where protocol 5 is named as the newest.
8. **REDs**, each planted, run, reverted: (a) `LIVE_PROTOCOL` forced to 5 in the holder's session.json → the client
   test gets `restart_message` for `regs`; (b) the holder ignores `stopped` (no refusal, no status key) → the
   stopped-state unit test fails and the real-session `do`-while-stopped line runs frames.
9. **Real session** (Mac, needs lane P's API): if P (part 1) is merged on main, `git merge main` into p13-lv first;
   then one session: `live start S build/testapp.3dsx --elf build/testapp.elf` with the test app's `bp=1` control file
   → `break S add bp_target` → `do S "wait 200"` stops (reply `stop.reason` breakpoint) → `status` shows `stopped` →
   `do` refused → `regs` (pc == bp_target) → `step S 1` (pc +4) → `continue S 60` (no stop) → `stop`. Then the 10b
   check below. If P is not on main yet, write both as DEFERRED to lane E's `live_debug` check and gate on step 10's
   unit tests alone.
10. **Gate**, once: `python3 -m pytest -q -m "not slow" tests/python > runs/p13/lv/fast.log 2>&1` (0 failed); the live
    tests touched (`LAZ_CORE=... LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python/test_p13_live_live.py
    tests/python/test_p12_live_live.py`) if step 9 ran; `python3 -I tools/docs_check.py`; `python3 -I tools/map_check.py`.

## Test plan (behaviour / input / tool and pass)
| # | Behaviour | Input | Tool, pass |
|---|---|---|---|
| 1 | protocol 5 session refuses each new op with the restart text | fake session.json `protocol: 5` | unit (tests/python/test_p13_live.py, new), ArgumentError text equals `restart_message(op, 6)` for regs, step, break, watch, continue, `home` (RED a) |
| 2 | each op calls the matching Emulator method with the right args | tests/python/fakeholder.py + fakeemu.py (extend fakeemu with the P names) | unit, the fake's call list |
| 3 | stopped state: set by a stopping `do`, shown in `status`, `do` refused, cleared by continue, step, load, reset | fakeemu returning a RunResult with `stop` | unit (RED b) |
| 4 | `home` step compiles to a HOME press; refused without `home` | `compile_steps("home 6")`, fake holder without `home` | unit, items mask has bit 12; exit 2 text |
| 5 | session keys reach the factory | fake factory capturing kwargs | unit, `home=True`, `exact_watch=True` |
| 6 | CLI verbs parse and print | tests/python/test_live_cli.py style, fake session | unit |
| 7 | one real round trip start → break → stop → refused do → regs → step → continue → stop | test app `bp=1`, symbol bp_target | new tests/python/test_p13_live_live.py (slow), the step 9 lines |
| 8 | a stopped holder does not spin (10b) | the step 9 session, stopped, 30 s idle | same test: holder CPU seconds (`ps -o time= -p PID` before and after) / 30 < 0.05 |

Sizing: the protocol, dispatch, stopped-state, step-grammar and CLI rules are pure Python and get unit tests with the
existing fakes, one input per rule; one real session proves the wiring end to end and carries the 10b CPU line, since
both need the real holder and a real stop. Watch ops and `--exact-watch` in a real session would run the same holder
code as `break` and P's own watch tests, so they are not repeated here (lane E's `live_debug` covers live as a whole).
Not too narrow (every new op has a unit test, the real path one run), not overkill (one real session), not edge-heavy.
RED (b) cannot go RED through CPU alone (the holder never spins), so it is caught by the refusal and status lines; the
report says so.

## Hand-back
Write the full report to `/tmp/libazahar-py-p13-lv-report.md`: commits, the gate lines word for word, both planted
faults RED or SURVIVED, whether step 9 ran or was deferred to E, the CPU numbers with load, anchors corrected, the
`HOME_BIT` swap if left for the merge, what stays unproven (an emulator run is never a hardware pass; the PC live
install is deploy D3's). Reply in about 15 lines: verdict, the gate lines, findings or open items one line each, the
report path.
