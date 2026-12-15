# p11-winreap report (branch p11-winreap, worktree .claude/worktrees/p11-winreap)

## Verdict
Both bugs fixed and pinned; gates pass (3 load flakes pass alone).

## Cause 1: test_a_stopping_holder_and_its_child_are_killed (4/4 on PC)
NOT stale pids. Probe (runs/p11/winreap/probe1.log), venv python.exe is a launcher, so a holder is a 4-deep chain:
ROW pid=19504 parent=14712 python.exe created=134418358509086860
ROW pid=9888  parent=19504 python.exe created=134418358509137884   (real interpreter)
ROW pid=2476  parent=9888  python.exe created=134418358509422773   (child launcher)
ROW pid=14420 parent=2476  python.exe created=134418358509465671   (child real)
all created after their parent, all openable for terminate. reap killed parent first: killing launcher 19504 took 9888 with it
(launcher job object), so os.kill(9888) raised OSError and was skipped silently; same for 14420 under 2476.
"reap signalled: [19504, 2476] missing: [9888, 14420]". Not a safety hit, but the stale-parent hazard is real in principle, so:
## Fix (tests/python/liveproc.py)
- descendants() on Windows walks only children created at/after their parent (GetProcessTimes via creation_times(); an
  unopenable pid is left out); pure walk() is unit tested; macOS branch unchanged in behaviour.
- reap() ends deepest first (all now signalled); an OSError on a pid that still runs raises RuntimeError naming it.
- test_a message names the unsignalled pids.
## Cause 2: leaked test_d_wait_timeout holder (separate cause)
Booting holder has no holder.json, conftest._stop_leaked_holders fell back to _pids_naming(), which (1) ran bare
"powershell", absent from PATH under cenv.sh, so OSError -> silent [] ; (2) was gated on holder.lock existing (a fast test ends first).
Fix (tests/python/conftest.py): powershell by full SYSTEMROOT path, gate on end.json absent, lookup failure raises RuntimeError,
kills go through liveproc.reap (descendants too). Reproduced before the fix (pid 1844/5588 left running; killed by me, mine).

## Commits (worktree p11-winreap)
9eca4f1 teardown walks real descendants, deepest first, reports refused kill; booting holder found by command line
(2nd commit) powershell by full path, fails loudly
Tests added in tests/python/test_live_teardown.py: stale-parent walk (pure), real-chain creation times (Windows), booting-holder lookup.

## Planted faults (PC, runs/p11/winreap/plants.out), each reverted
f1 drop creation-time check -> RED (walk returned [11,40,12,41] != [11,12])
f2 parent-first reap order -> RED (reap listed [22780] under 3320 but signalled only [3320, 15076]; not signalled: [22780])
f3 bare "powershell" -> RED (RuntimeError cannot list processes ... FileNotFoundError; 1 failed, 1 error)
Before the fix: test_a RED 4/4 on PC (d0.log).

## Gate lines (PC, under lock, DLL D:\lazpy\live\host\05b43d3157\libazhost.dll; repo copy built fresh)
teardown+session files: "19 passed in 20.01s" (g2.out)
before that, a run of teardown+exits+session: found my own test's bare-powershell failure, fixed (g1.log)
build: "test-host: 308097 checks, 0 failed"; test-version ok
full suite (full2.out): "3 failed, 977 passed, 33 skipped, 3 errors in 1354.20s (0:22:34)"
 errors: the 3 LAZ_CORE_OLD tests (test_lazpy2_core_refuses_the_new_flags, test_s1_flag_off_is_bit_exact_with_lazpy2, test_s4_states_cross_lazpy2_and_lazpy3)
 failed: test_live_exits.py::test_k_a_source_changed_while_the_sd_was_built_fails_the_start (known load-sensitive), test_live_exits.py::test_s_list_idle_comes_from_the_holders_own_clock (8.8 < 6.0), test_live_session.py::test_k_a_client_killed_mid_do_leaves_the_session_alive (no reply yet) -- all three: "3 passed in 30.20s" and "3 passed in 30.00s" on two reruns alone (load flakes; not related to teardown code).
 (A first full run, full.log, had 136 errors only because build/libazhost.dll was not shipped; discarded.)
Mac fast suite in the worktree (dl/vendor/build host linked): "828 passed, 33 skipped, 155 deselected" 0 failed
 (first run had 2 failures only because the worktree had no build/libazhost.dylib).

## Processes left on the PC
None of mine (list after the full run empty; later listing shows only another session's bw23ds job). PC work folder D:\lazpy\p8\p11-winreap holds logs only. Local logs: runs/p11/winreap/logs.

## Not done
Item/hours/handoff files not edited (brief did not ask); main loop merges.
