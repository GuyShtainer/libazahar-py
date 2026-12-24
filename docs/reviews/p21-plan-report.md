# Phase 21 plan, rev 1: planner's report (2026-12-24)

Plan: docs/plans/phase-21.md. Nothing built, no emulator run, nothing committed. Code read on branch p20 (62bd80b9; its code equals 8f374cd3).

## Checked, and how
All by reading; no test was run.
- Splitter: every Cutter method, the loop's order, `frame_total` read again after `before_part`, `run_quietly`, `Part` with an open frame (`_split.py`).
- Emulator: run, save, load, reset, set_reg, step, camera, NFC and close paths, and which of them call `changed` and with what arguments.
- Hooks: `LogHook` has no `changed`, so it would report the replay's log lines (fix W2). `SaveHook` scans anew at each run. `Recorder` re-bases on a load.
- Host: a save is refused while stopped (state.c:368); a failed save may have run frames (375-383); a load that fails after the SD folder is replaced kills
  the instance (590); a load restarts the microphone feed (api.c:738) and clears the debug lists (739); only a reset clears the picture (540).
- Core patch 0021: a camera never set shows black, the same as None.
- Wireless `_join` refuses a copy with a cutter. Phase 22's `GdbServer.serve` exists on branch p22.
- Phase 20's as-built review and fix brief: no blocker. F2 edits `_split.py` and `_hooks.py`, F1 edits `_record.py`. Anchors there will move.
- Timings are the project's own (phase 19 M1, item 1904), not measured again. Arithmetic from them: 17 points of the large scene in 1024 MB; run about 3x
  as long in the light scene at every=600 (0.31 s of frames, 0.6 s a point), about a quarter longer in the large one.
- `docs_check.py` (every line PASS) and `map_check.py` (OK) in the main checkout, with the plan in place.

## Not checked (marked [I] in the plan)
1. All guest memory equal after a load AND a replay. Phase 19 compared pictures, log and SD there, not memory. Lane L tests it first; only `check=True` depends on it.
2. A breakpoint stop inside a frame against a replay without the stop. Row V1a. Fallback: make each such stop a break.
3. A state after the first frame of a boot is accepted. Row V1.
4. `back()` after a guest crash: no row at all. A really full disk: on the fake only.
5. A point saved during a sound capture leaves no gap. The host does not refuse it (read); row V3 shows it.
6. An older point still loads after a `reset()`. Row V1d.
7. Cheats after a load may act some frames off. No row; USING says it.
8. Cost of the two SD scans for each `run()`, mostly on Windows. Measured by V4.
9. Camera and NFC events in a run cut into parts, on the real core: phase 20's review says no row shows it. Row V2 does.

## Where a reviewer may push
- `sd=False` is cut (roadmap had it). `max_mb` is 1024, not 200.
- `mic=` with `rewind=` is refused.
- `check=True` is an addition: about 60 lines [I] and one live row.
- SD files changed inside a callback are not noticed, only documented.
- V3 adds an argument to a row of phase 20 instead of booting again.
