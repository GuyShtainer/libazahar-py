# p22 G2: the live rows (laz-2200)

Verdict: V1, V2, V3 green on the Mac, all three planted faults RED; U5-U7, V2, V3 green on the PC.
No fault found in _gdb.py, _unwind.py, _lines.py or _code.py. No shipped source changed by this lane.

## Commits on p22-g2 (not pushed, not merged back)
- f8db5e04 test_p22_live.py added, tests/p19_codewrite.py deleted
- bc4207ba merge p22 (9c7a0391, holds f35449e3) into p22-g2
- b6c1a5f8 S6 check added to V1

## Mac (published host 1.6.0, core lazpy.5, on b6c1a5f8)
    ======================== 3 passed, 2 warnings in 4.54s =========================
The 2 warnings are LoadWarning (other sessions' load).

## Planted faults (each undone by git checkout; run before and again after the merge, RED both times)
- V1, backtrace ignores tid (emulator.py): FAILED  "AssertionError: {1: ['bp_target', 'hooks_frame', 'run_hooks', 'main'], 2: [...same], 3: [...same]}  assert []" -> green
- V2, no DEL after the code write (_gdb.flush_code): FAILED  "AssertionError: the counter grew by 21, x is 20" -> green (risk 7: the row does prove the clear)
- V3, Poll never calls request_stop (_gdb.py): FAILED  "Failed: no answer within 60 s" (62 s) -> green

## PC (tree b6c1a5f, SSD work tree, shared lock, guard quiet)
    ============================= 25 passed in 22.03s =============================   (test_p22_gdb.py)
    ======================= 2 passed, 1 deselected in 2.98s =======================   (V2, V3; V1 is Mac only by the plan)
GDB exists in both C:\devkitPro and C:\devkitPro-r67.1; the test looks in C:/devkitPro first. No skip.
Both work trees (C:/lazpy/w/p22-g2, D:/lazpy/p8/p22/G2) deleted, lock released.

## Review finding S6: what really happens
After a plain run(60) (also run(1), run(200)) that ended on "frames" there IS a current thread on core 0 in the test
app: tid 3, gspEventThreadMain. backtrace() raises nothing and returns that thread's stack:
svcArbitrateAddressNoTimeout, LightEvent_Signal, gspEventThreadMain, _thread_begin (guessed False).
backtrace(tid) works for all three app threads; tid 1 gives [svcArbitrateAddressNoTimeout, main],
tid 2 [svcWaitSynchronizationN, aptEventHandler, _thread_begin].
So the "no current thread -> ArgumentError" case was NOT reached live. The check in V1 takes whichever branch holds;
only the current-thread branch has run.

## Risks of the plan
- Risk 4: held. stepi over the svc (a blocking sleep) came back on the same thread, 4 bytes on (0x11121c -> 0x111220).
- Risk 5: no trouble seen; GDB treated the core-1 stops as hits.

## Text for the docs (USING 12k)
- "there may be no current thread" is true, but the other case deserves a word: the current one may be a library
  thread, not the main one (on the test app it is the GSP event thread). For a given thread, pass its tid.
- A function that ended in a tail call is not on the stack: main's wait shows as svcArbitrateAddressNoTimeout, main
  (gspWaitForEvent and LightEvent_Wait both leave by `pop {lr}; b`; checked with objdump).
- GDB `watch` with exact_watch: GDB prints the source line after the store (it steps once first). Expected.

## For the wiring / main session
- p19_codewrite is still named (history; no code imports it): docs/briefs/p19-lanes.md, p22-lanes.md, p22-plan.md,
  docs/plans/phase-19.md, phase-22.md, docs/reviews/p19-w-report.md,
  docs/status/lazpy/1-in-progress/1900-phase-19-measure-first.md.
- V2 and V3 skips "no arm-none-eabi-gdb" (V2) and V1's "capstone is not installed" are slow-tier only.
- On the Mac V1's disasm check needs capstone (run with runs/p22/venv/bin/python); without it V1 ends as a skip after
  the stack checks have passed.
- Storage rows for MAIN/runs/p22/g2 (logs, job scripts) and this report are not added (docs/ is not the lane's).

## Unproven
- The ArgumentError branch of S6 live; V1 on Windows (not planned); the full suite (not this lane's).
