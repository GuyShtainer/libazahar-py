# Lane p13-lv report (laz-1300, items 1108/1111/1112): live protocol 6
Worktree .claude/worktrees/p13-lv, branch p13-lv, tip a00acef. Nothing pushed, nothing on main.

## Commits
- 957e310 live protocol 6: ops regs/step/break/watch/continue, home step, stopped state (_live_proto, _live_steps, _live_holder, live)
- 537adb8 tests (new test_p13_live.py, fakeemu debug names, fakeholder), USING 2b + 20
- 5f8e85b tests/python/test_p13_live_live.py (real session, slow; waits on P)
- a00acef p11 live steps test follows protocol 6

## Gate lines (word for word)
- fast: "2 failed, 1018 passed, 20 skipped, 185 deselected, 27 warnings in 266.22s (0:04:26)" at loadavg ~100. The 2 failures: test_client::test_segv_is_host_crashed_within_a_second (1.39 s vs 1.0 s, load) passes alone ("2 passed in 1.70s", with the fixed next test); test_p11_live_steps protocol number (5 -> 6 literal, fixed in a00acef, passes). Log runs/p13/lv/fast.log (main checkout).
- docs_check: all PASS. map_check: "docs/map/plans.md:7: `docs/status/lazpy/4-not-started/` is gone" (pre-existing on the base, as in H's report; not touched).
- test_p13_live.py: 15 passed. Live tests (test_p13_live_live.py, test_p12_live_live.py): NOT run, they need P (see below).

## REDs
- (a) LIVE_PROTOCOL forced to 5: RED (test_protocol_is_six, and the ops tests got "break needs live protocol 6: restart the session: it runs older code" / "--home and --exact-watch needs live protocol 6..."). Reverted.
- (b) holder ignores stopped (refusal off, status key None): RED, 3 failed (stopped-state test, load/reset-clear test, CLI test). As the brief says, no CPU-based RED possible (holder never spins). Reverted.

## Step 9 (real session): DEFERRED, waits on P
Only a partial real run was possible (Mac lock, loadavg 36.9, lazpy.4 core): start printed protocol 6, `do wait 30` ran 30 frames, `home 2` refused with "buttons 0x1000 has a bit outside the mask 0xcfff" (P's mask widening missing), `regs` ended the session "crashed" (AttributeError: Emulator has no regs). All expected without P. The full round trip (break bp_target, stop, status stopped, do refused, regs pc == bp_target, step pc+4, continue 60, stop) and the 10b CPU line (30 s idle, ps CPU delta / 30 < 0.05, test notes the loadavg) are in tests/python/test_p13_live_live.py, untested; main loop: merge P, then `LAZ_CORE=<lazpy.4> LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python/test_p13_live_live.py tests/python/test_p12_live_live.py` under the Mac lock. No CPU numbers yet.

## What waits on P / merge swaps
- HOME_BIT = 1 << 12 in _live_steps.py (comment says swap for Buttons.HOME). Also P's check_buttons mask widening to 0xDFFF for home=True: until then the home step cannot compile on a real Emulator. tests/python/fakeholder.py sets _abi.AZH_BUTTONS_MASK = 0xDFFF to stand in (remove at merge if P's gate makes it unnecessary); test_home_step_is_a_home_press monkeypatches it.
- The holder reads result.stop and StopInfo fields (reason, addr, value, size, pc, pc_exact, tid), Registers (r, cpsr, fpscr, fpexc, vfp, tid, pc), emu.breakpoints/watchpoints (.add/.remove/.clear, iteration), emu.step(n), emu.regs(tid) by P's brief names; the fake RunResult gets .stop via object.__setattr__ (works with P's field too). Holder passes home=True / exact_watch=True to the factory only when set.
- Watch ops are not run live here (per sizing; lane E's live_debug).

## Behaviour notes / anchors
- Stop inside a do: held input is folded only for frames that ran (like an until hit); the recipe records inputs only and cannot reproduce a stop (said in USING).
- step always sets stopped (the host is stopped after azh_step); continue clears first, then may set a new one. `continue` reuses _run_steps("wait N", no shot), reply op "continue".
- A protocol-5 holder gets restart text for the ops, `home` step ("step home") and start --home/--exact-watch (waited start stops the session, like stereo).
- Existing tests that hard-coded protocol 5 updated (p11_live2a/2b/live_steps, p12_live, p12_live_live, p11_live2b_live).
- Anchors: all matched; `_watch` stays the watchdog, new method `_watchpoint`.
- An op that raises a non-LibAzahar error (e.g. a missing method) ends the session with exit 13 (existing holder behaviour).

## Runs folders
MAIN/runs/p13/lv/: fast.log, fast.done, smoke.log, live/ (holds only slots/ after `live clean --all`). Needs storage rows (main loop). /tmp/libazahar-py-p13-lv-report.md. Mac lock released. Stray empty runs/ dirs inside the worktree removed.

## Unproven
Everything real (stop/step/regs on the core, the 10b CPU ratio, HOME press) until P merges; an emulator run is never a hardware pass; the PC live install is deploy D3.

## Follow-up after the P merge (main 1ca034d merged into p13-lv, 5dc39b0)
- c03b7ab: HOME_BIT removed, Buttons.HOME used; fakeholder mask patch removed; _live_steps passes home=True to apply_item (the holder refuses HOME without --home); holder fold(..., home=session home); fake step reason "frames" (real step returns a StopInfo always, reason "frames" when all n ran; the session counts as stopped after any step).
- Live (Mac lock, LAZ_REQUIRE_EMULATOR=1, lazpy.4 core): "17 passed in 44.47s" (test_p13_live_live + test_p12_live_live + test_p13_live), runs/p13/lv/live2.log. First run had 1 failure in my own test (`continue` was given --embed, which that verb lacks); fixed in the test only.
- 10b idle CPU: stopped holder idle 30 s: 0.00 s CPU, ratio 0.0000 (limit 0.05), loadavg1 45.0 (earlier run 43.6).
- Live root runs/p13/lv/live cleaned (only slots/ remains).
- MISTAKE to flag: one `live clean --all` ran against the DEFAULT live root (env var was unset) and removed 3 already-ended sessions (m4mac, m4macf, m4maci) that were not mine; only ended folders, no running session touched.
