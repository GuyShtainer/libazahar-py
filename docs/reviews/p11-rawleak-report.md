# laz-1100 p11-rawleak report (lane p11-rawleak, worktree .claude/worktrees/p11-rawleak, commit cc45279)

Verdict: NOT a per-cycle leak in our code. Gate at load < 10 NOT run (Mac 1-min load stayed 17-138 for 1.5 h); fix is committed but unproven at the gate.

## Cause
- The state is only 208201 bytes, so 100 cycles can never hold 276-467 MB in buffers. Peak RSS of the worker (ru_maxrss, host/api.c:754) steps up once while the core settles, then stays flat.
- Per-cycle probe on main (pytest, load 17-27): boot 532 MB, after save 970, after 1 load 1069, cycle 1 1236, cycle 2 1476, cycles 3..15 1476.1 flat. A second 100-cycle run: +188.5 MB by cycle 10, flat to cycle 100.
- The test warms up with ONE cycle, so the one-time step (cycles 2..10) lands inside its measured window. Bisect not needed: e608d66 itself shows the same shape (base 1476 MB, +85.1 MB by cycle 10, flat to 40). Not host/state.c (azh__state_mem_save frees its buffer, host/state.c:627; _op_raw_save frees at python/libazahar/_worker.py:102-110), not the motion/memory/lane F commits. The core file is the same build-core dylib (Dec 3) as before; the 10.6 MB of e608d66 was a lucky small step.
- Size of the step varies run to run and with load (85, 188, 276, 331, 396, 430, 467 MB); under load 40-55 even 30 warm-up cycles did not absorb it (430.8 MB). RSS peak is load-sensitive, which is why the test skips at load >= 10.

## Commits (lane branch p11-rawleak)
- cc45279 tests/python/test_raw_state_live.py: warm up until peak RSS is unchanged for 3 cycles (max 30), then the unchanged 100 cycles and 20 MB limit. C unchanged, so no PC DLL rebuild; only a test file changed.

## Probe numbers
- before (main, original test, load 17-27 and 27+): 331.5, 395.7 MB (my reruns), 276.6/467.8/415.1 (original measurements).
- standalone probe.py (non-pytest, load 27): growth 0.0 at every 10 cycles (its base was already 2754 MB, i.e. past the step).
- after (fixed test): 430.8 MB at load 40-55 (not valid: load >= 10). Gate number at load < 10: pending.

## Planted fault
- _worker.py _op_raw_save kept a 5x copy of every buffer: test RED, 211.7 MB growth (load-high run, failed on the 20 MB limit). Removed (git checkout), tree clean.

## Gate lines
- make test-host: "test-host: 308088 checks, 0 failed", "test-savedrain: 0 failed".
- fast suite (numpy and pillow installed in the lane venv): "840 passed, 18 skipped, 155 deselected, 27 warnings in 463.26s".
- test_raw_state_live.py -m slow at load < 10: NOT RUN. Script runs/p11/rawleak/gate1.sh waits for load < 10 under the Mac lock, then runs the original test (copy tests/python/test_orig_tmp.py, untracked) and the fixed one side by side; output runs/p11/rawleak/gate1.txt.

## Open
- If the fixed test still shows a step > 20 MB at load < 10, the step is the core (not our code) and the limit or a longer settle rule needs Guy's call; then a 300-cycle run would confirm flatness.
- Cleanup pending: worktree, runs/p11/rawleak/, tests/python/test_orig_tmp.py (untracked) once the gate is read.
