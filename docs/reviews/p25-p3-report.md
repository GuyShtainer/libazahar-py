# Phase 25 step P3 (laz-2500): rewind and the system controls. DONE

Branch p25-p3, commit 284ed0b1. Not pushed. Tree clean.
Files: python/libazahar/_rewind.py, python/libazahar/_journal.py, tests/python/test_p25_controls.py.
Fake host only: no core build, no emulator, no slow test run.

## Check lines
- test_p25_controls.py + test_p21*.py + test_p20_split.py, -m "not slow": 55 passed, 2 deselected (committed code).
- With test_api.py too, just before two line wraps: 60 passed, 9 deselected.
- Faults, each red then restored (test_p25_controls.py, 1 failed, 3 passed each):
  slider kind left out; old values sent before the load; pending-cut early return put in.
- Throwaway script, not committed: battery, cheat, voice mask and POWER over two back() calls gave the expected
  requests, host values and voices.muted.

## Built
- changed() records the eight kinds at emu.frame_total, also while a cut is pending; replay sends them as recorded.
- Each point keeps the control values; back() sends those that differ after the load, before the first frame.
  Lid is left to the state. POWER is only replayed, never undone.
- emu.slider and voices.muted are set to what was sent. Cheat rows read the host, so nothing to copy.
- A raising "load" listener: breakpoints are armed again, then the error goes on.

## Differs from the brief
- Replay sends the recorded (op, args) through rewind's own poke request, the same call _controls makes. It does
  not go through the typed functions of _controls.py (that would only convert the args back). _controls.py unchanged.
- _journal.py changed too: Point got one field, controls.
- Battery and cheat switches are read (battery_get, cheat_count, cheat_get) at the first point after a boot, load or
  reset. changed() comes after a set, so the older value cannot be read then.

## Choices and limits to know
- A control changed while a frame is left open (debug stop) breaks the journal, as a write does; this includes voice
  mute and the texture watch.
- back() past the first set_battery sends all three fields, so the host then keeps all three as the caller's for
  later loads, also fields the caller never set.
- Not run on a real core: the order against the host's re-send is read from host/controls.c only.
- Guide text (USING) not written; not part of this step.
