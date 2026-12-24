# Phase 25 step P2 (laz-2500): controls in the Emulator class. Verdict: DONE (no emulator, no core build, no PC)

Worktree .claude/worktrees/p25-g, branch p25-g, commit 7dc0ed58, tree clean, not pushed.
Files: python/libazahar/{emulator,errors,__init__}.py, tests/python/{test_p25_controls,test_api}.py.

## Check lines
    test_p25_controls.py + test_api.py (-m "not slow"):  8 passed, 7 deselected   (the 7 slow ones boot an app: not run)
    test_p20_split.py:                                   22 passed
Fault (close_lid's changed replaced by a no-op in emulator.py, restored from a saved copy):
    E       AssertionError: assert [('slider', 50)] == [('lid_set', ...'slider', 50)]
    1 failed, 2 passed        then restored: 8 passed
(My first attempt ran no test at all, a shell quoting slip; the lines above are from the real runs, on the committed code.)

## Point 2: what the listeners are told (for P3)
- _split.changed(emu, kind, args) is called inside the call itself, right after the worker op succeeded, for EVERY
  cutter in order, with _in_callback True. Nothing is called when there is no cutter, for a read, or for a refused call.
- Kinds and args: lid_set (0|1,); battery_set (level, charging, adapter), -1 = leave; power_press (); slider (percent,),
  -1 = the option's value; steps (total, per_hour), -1 = the core's own; voice_mask (mask,); tex_watch (0|1,);
  cheat_set (index, 0|1).
- A change made in a before_part by a cutter ordered after rewind (freeze 30, on_frame 60) comes after rewind's own
  before_part, but rewind still gets changed() at once, at the same emu.frame_total. So P3 must record from changed()
  and never sample the values in before_part.
- At changed() time emu.slider and emu.voices.muted still hold the OLD value (assigned after); args carry the new one.
  Side effect: if a changed() raised, those two would stay stale although the core has the new value.
- A rewind attached late has not heard earlier changes. It can read lid, battery, emu.slider, voices.muted and cheat
  switches; there is no getter for steps or the texture watch.
- Replay: the Emulator methods refuse inside a callback, and outside one they call changed() again (guard against
  recording the replay). A replay through _controls or request must also set emu._slider and the Voices mask.
  battery -1 means "leave", so undoing a first set_battery needs the values read before it. press_power can refuse.

## Point 3: after reset() and a state load
Yes, emu.slider and voices.muted stay true. Python keeps both, and the host sends its kept values again after
azh_reset, azh_load_state and azh_state_mem_load (host/api.c 571, 753, 775); only azh_close forgets them. Read from the
code, not run on a core; a re-send the core refuses is only a warning in host.log.
For back(): the host re-sends the LATEST values after the load, so rewind must set the old ones after it loads.

## Differs from the P1 report or the brief
- Added a private helper _part_of_controls (the refusals of voices, gpu, cheats); docstrings in errors.py now name the
  system controls.
- Gap: voices/gpu/cheats refuse a link only when the property is read. An object kept from before the link can still
  mute, watch or switch a cheat while in it. Closing it means a check in _controls' changes or in emulator.py's request.
- Test P2 also checks that every CONTROL_OPS op is a worker op and maps AZH_E_ORDER to StateError. Of the three calls
  allowed in a callback only voices.mute is tested; gpu.watch and the cheat switch use the same helper.
- set_steps 0..65535 was already checked in _controls.py; the Emulator docstring says it.
- Commit trailer is "Claude Sonnet 5.6" (the model that wrote it), not the brief's "Claude Opus 5.6".

## Left
Nothing for P2. Guide text waits for phase 21. No new runs/ or worktree entry; /tmp report file has no storage-map row
(docs/storage is not in this step's files).
