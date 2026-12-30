---
id: laz-5700
title: lazpy
order: 5700
kind: phase
page: Backwards debugging: step back, run back to the last break, who wrote this value
hours: phase-57
---
# Backwards debugging

## What it is
From any stop (a breakpoint, a watch, a crash) go backwards in the game's time: one instruction back, back to the previous hit of a breakpoint or a watch, and
who last wrote an address. In Python, in the live session and in GDB. Today only whole frames can be taken back (rewind, 1.7.0) and GDB is refused beside it.

## Exit gate
Set by the plan of phase 57, once it is reviewed.

## Evidence
- 2026-12-30 13:02 Guy: "make sure you have backwards debugging". Checked first: frame rewind exists, stepping back and running back do not. The planner started (opus, ab05ded485a77b9fb) on `runs/p57/briefs/P.md`.

## Pointers
- Rewind: `python/libazahar/_rewind.py`, `docs/USING.md` 12n; GDB: `python/libazahar/_gdb.py`, 12l

## Lessons and notes
- 2026-12-30 13:14 Plan rev 1 is written (ab05ded485a77b9fb): runs/p57/phase-57.md, not reviewed. Part 1 (past.changed, with a replay that checks itself) needs no new core; parts 2 to 4 (step and run back, GDB reverse, past.why) need core patch 0074, planned as 1.19.0.
- The riskiest bet, measured first on the present core: a replay equals the first run to the instruction. If not, only past.changed ships, naming the frame.
- 2026-12-30 13:21 First measurement (ab3cfbd872b3548e8, runs/p57/v0/result.md, Mac, our test app, 75 frames, 3 repeats): a replay equals the first run to the instruction in all three scenes, without dropping the code cache. A watch that hits shifts the later frame ends by 3 to 14 cycles (threads, registers and end memory stay equal), so a check must not compare cycles past a watch hit. Heavy apps and the PC are not measured. The review is running (a976a2f0ae3e9e713).
- 2026-12-30 13:28 Review (a976a2f0ae3e9e713, runs/p57/review.md): 4 blockers, 25 smaller. The replay check cannot see wrong data; the default watch names the wrong function; a crash cannot be gone back from; the core patch does not fit the JIT as drawn. The planner revises it (brief runs/p57/briefs/V.md).
- 2026-12-30 13:42 The plan is final (docs/plans/phase-57.md): blockers 1 to 3 taken, blocker 4 in another form (hits are counted in our own debug file, no new JIT exit), read-only past refused. L1 = measure, then past.changed (no new core), after 56-l is joined; K = patch 0074, lazpy.13, after lazpy.12 is frozen; L2 = step and run back, GDB. past.why only if W1 finds 3 of 3 planted faults.
- 2026-12-30 14:31 Lane L1 started (a703caf401bf8f6da, worktree 57-l1 from 56-l), on a lazpy.11 core from runs/p54/cores.
- 2026-12-30 15:27 Part 1 is built (lane a703caf401bf8f6da, runs/p57/report-l1.md, branch 57-l1): debug=True, past.changed (who last wrote an address), going back from a crash. On the Mac with lazpy.11 R1, R2, R4, R5 pass; R2 only when each point is loaded again after its save (10 of 10 equal; 0 of 10 without), which debug=True does. A1 to A10 pass, each seen red (A7 and A9 with another break than the plan's, A4 weakly).
- Cost, measured: large scene 6.2 ms a frame against 1.8 at every=120 (3.5 times; the plan said 40 %), 1.5 times at every=600; changed() 2.4 to 4.4 s for a recent write, 20 to 36 s when nothing wrote it. Main keeps every=120: still faster than a console, and only with debug=True; the guide has the figures.
- 2026-12-30 15:27 56-l merged in (f468fdea). The as-built review and the Windows and Linux runs with lazpy.12 (R3 too) are started. Main's choice: part 1 ships in 1.18.0 if the review finds no blocker.
- 2026-12-30 15:36 As-built review (a7526ea71e4a31bde, runs/p57/review-part1.md): NO-GO, 7 blockers, 15 smaller points. The worst: sure=True can name a store whose value was overwritten later in the frame. Others: a question can leave the present in the past or lose a stop. All in the Python part, no design change. The builder fixes them; an opus re-check follows.
- 2026-12-30 15:55 Fix round (a703caf401bf8f6da, runs/p57/report-l1-fix.md): all 7 blockers were real and are fixed (2c638f80), 9 unit and 2 live tests red on the old code and green now; phase 57's live files and 65 older rewind and back tests pass on lazpy.12 on the Mac; unit set 1362 passed, 1 failed (the list of public names, fixed by main in b4d0ff60). Left: a save drains frames (guide sentence); a step that writes the same value again is not seen.
- 2026-12-30 16:01 Opus re-check (a7526ea71e4a31bde, runs/p57/review-part1-recheck.md): the 7 are closed, 1 new blocker: a change during the user's own step() was called sure, though another thread or core can write meanwhile. Fixed by main in b542c8e8: never sure, pc and thread read before the step, its own note. Phase 57 unit files plus test_api 28 passed, live files 10 passed on lazpy.12 on the Mac, the reviewer's t4.py gives sure=False. A last short look at the fix is running.
- 2026-12-30 16:04 GO from the opus second look (a7526ea71e4a31bde, runs/p57/review-part1-recheck.md): part 1 ships in 1.18.0. Its two smaller points are fixed by main in b2317ff8 (a step with no current thread; a stop at another watch), 2 new unit tests red on the old code, 18 unit and 3 live tests pass. The full suite on Windows and Linux runs on b2317ff8, R3 first.
- 2026-12-30 16:10 R3 passes on Windows (b2317ff8, lazpy.12, run alone, a169e9bb2447f9246): v1 equal 3 of 3, v2 3 of 3, d 6 of 6; v5, the fingerprint, median 0.45 s (limit 2.0). Lane K (patch 0074, lazpy.13) started: ac11e3b27ed2fdc6d, sonnet, worktree 57-k from 57-l1, brief runs/p57/briefs/K.md.
- 2026-12-30 16:22 (about) Linux on the PC: row v1 as a plain replay is unequal 3 of 3 (cycles at frame 491 off by 86, memory equal, the same each time), equal 3 of 3 with the code cache dropped. By reading, debug=True avoids it, as it loads each point after its save; a169e9bb2447f9246 is showing that on Linux.
- 2026-12-30 16:37 Lane K: R6 and R7 pass on arm64 (runs/p57/report-k.md); interface frozen at 8f1c3a27 (B1 to B6 pass, each seen red); x64 not run yet. Main allowed K to edit core/EXPORTS and patch 0026 (two names). Lane L2 (last, cont, step, GDB) started: af8616c0e66dcd7f5, sonnet, worktree 57-l2 from 8f1c3a27, brief runs/p57/briefs/L2.md.
- 2026-12-30 16:42 Guy: "stop the work done on my mac now, im going. work on pc is fine". Lanes K and L2 and the 1.16.0 waiter are stopped, their worktrees kept as they are; the PC runs go on.
- 2026-12-30 17:08 Windows and Linux on b2317ff8 with lazpy.12 (a169e9bb2447f9246, runs/p57/report-x64.md): phase 57 passes on both, no refusal from a differing clock on Linux; the shipped route crosses frame 491 cleanly 6 of 6. Full suite: Windows 2409 passed, 14 failed; Linux 2440 passed, 18 failed; causes: 2 expected on each, test gaps (fixed in 4fef5897), a stale mic-gate, the WSL's own name lookup and missing zstd. Open: 7 Windows boots crashed with 4 workers when a 64 MB GPU buffer could not be had (each passes alone); test_reset_live over its limit (one rise, then flat, not a leak).
- Known and in the guide: a question that saves its own point moves the guest clock (7183 cycles back in our test app), nothing where a point stands already.
- The tester's accident on the PC: it unpacked 12 files into the WSL home and removed them; main looked (read only): no trace that a Makefile of Guy's was there. Guy is told.
- 2026-12-30 20:43 Lane K done on arm64 (57-k at 92ab9d23, runs/p57/report-k.md): R6, R7 arm64 and R10 pass; B1 to B6 pass; B7 against lazpy.12: 85 counts and 302768894 state bytes, 0 different, new/old time 0.9972 (the old runs spread wider than 2 % under other load). Interface as frozen at 8f1c3a27. Left for the join and the freeze: x64 rows B1 to B5, the version and pins (still lazpy.12), ABI 16 in tests/python/test_raw_state.py:44 and test_memory.py:185.
- 2026-12-30 21:59 Lane L2 done on the Mac (57-l2 at 977fe4e7, runs/p57/report-l2.md): step() ships (R8 40 of 40; first 3.0 to 3.2 s, next 0.47 to 0.52 s on the large scene, within 3x), GDB offers reverse step and run back, `times=cpu` works with the past (C6 equal 3 of 3), no why() (R11 not passed: a copied pointer is found in 3.07 s, the two other plants are not in the test app). Its two edits of L1's tests follow the plan (line 76 and C6). Found and fixed there: a part 1 --past live session died at a breakpoint right after a point; changed() lost sure=True with breakpoints listed. For the as-built review: C6's red proof (drop left out) did not go red; a counted unmapped hit under after_end="stay" has no current thread (lane K); LLDB is not tested. Next: join 57-k and 57-l2, x64 parts a, c, f, g, k, l, one opus review, freeze lazpy.13.
- 2026-12-30 22:01 57-k and 57-l2 joined as 57-j (no file in common; ABI 16 in the two tests). runs/p57/57-j/run.sh builds it and runs the fast tier and every phase 57 live file. The as-built review of part 2 has its brief (runs/p57/briefs/V3-asbuilt2.md) and starts after the audit.
- 2026-12-30 22:11 As-built review of part 2 (runs/p57/review-part2.md): NOT ready, 7 blockers (a guest write lost with a read and a write watch; wrong mark after cont() with two matchers; last() naming a neighbour's writer or an older one; fault() with 3+ bad accesses; last(go=True) with nothing found drops the history; GDB's refused step and Ctrl-C), 16 smaller points; the JIT side reads sound; C6's cache drop is not needed and goes. The joined tree before the fixes: fast tier 2112 passed, 2 failed (an old core in dl/, an ABI number, fixed), back_live 6, changed_live 2, core_live 7. 57-l1 merged in (57-j at 4c7c06cb). Fix round: runs/p57/briefs/F2.md; then an opus re-check, because there were blockers.
- 2026-12-30 22:48 The fix round's commits are on 57-j up to 7934101a; its live batch still runs, no report yet.
