# p26 lane C2 part 1 (step 7a), branch p26-c2
## Commit
acda0b8f p26 C2 part 1: live set, record and backtrace, status values, recipe set-at lines and start flags
(not pushed; worktree clean)
## Test lines, word for word
- test_live_recipe.py + test_p26_live_verbs.py: "28 passed in 49.61s"
- final six files (test_live_recipe test_live_cli test_p16_live test_run_replay_flags test_p26_settings test_p26_live_verbs): "89 passed in 191.78s (0:03:11)"
## Planted fault: RED, then undone and green
`_new_segment` forgets the kept values: "FAILED tests/python/test_live_recipe.py::test_u6a_set_is_replayed_and_kept_over_a_load", "1 failed, 17 deselected" (at index 13 '--state' != '--set'); undone: "1 passed, 17 deselected".
## Choices beyond the plan's words (check them)
- Recipe lines keep a freeze target as its address (freeze:0x%08x=...) and a cheat by name, #N only where the name would not find it (_settings.resolved), so a later =off / second switch of the same thing matches.
- status "steps" is the text this session set ("100/7") or null: the host cannot read the counter back.
- A film that cannot start or finish (HostError) is exit 13 and the session lives. stop finishes the film before replying (failure: reply key record_note); other ends finish it before the emulator closes.
- After a reset the kept lid is carried; after a load it is not.
- The set reply: applied (pairs as sent), frame. record replies: recording, path, and on stop frames_recorded, audio_path. backtrace: tid, backtrace (rows), stopped.
- _settings.apply_all takes an `after` callback (note per applied pair).
## Unproven
- No boot (lane V): reading lid/battery/cheats/cycles at a debug stop on the real core (status gives null on a LibAzaharError only); record over several do calls on the real Recorder; a film that fails DURING a do raises HostError from run and so ends the session (existing general path); backtrace on the real core.
- kept_values dropping a freeze=off has no test here (U6 c of part 2 runs that code). A refusal in the middle of a live set (the "already applied" text) has no live test (apply_all is C1's).
- C1's run --record and run --json save_dir: still no committed test (no row of mine runs that code).
- There is no `live status` CLI verb (there was none before; live.py's busy text already says "ask live status NAME"). The new fields are reachable by LiveSession.call("status") only.
## For part 2 (lines at acda0b8f)
- python/libazahar/_live_recipe.py:75 kept_values(lines, frame, *, lid=False) -> list of "KEY=VALUE": set-at lines with FRAME <= frame, last per key, never power, lid only with lid=True, freeze=off dropped. Freeze pairs read "freeze:0x%08x=HEX".
- _live_recipe.py: _AT (line 22) already matches set-at (so _trim cuts it), _SET line 23, _DRAIN line 21 and _DRAIN_NOTE line 26 still to widen; a drain shift must also move later set-at / camera-at / nfc-at lines of that do if any (they are written between do calls, so normally none).
- _live_holder.py:164 Recipe.comments() gives header + comment lines in order (feed it to kept_values without reading the file).
- _live_holder.py:409 _new_segment writes the kept values as "set-at: 1" after the held record.
- _live_holder.py:251 self.recording is the running film or None (back must refuse when set); :1159 _finish_recording.
- _live_holder.py:690 handlers.update(...) in _dispatch: add back there. :1120 _set, :1072 _note_change.
- Current freezes: _freeze._freezer(emu).words (address -> [bytes]), None when nothing is frozen.
- tests/python/fakeemu.py now has the small controls (real _controls over FakeEmu._control, state in _switches), memory.write, cheats one/two, record, backtrace; its run() does not call cutters, so a fake freeze writes once only. part 2 needs run/back there to go through the cutters or to model them.
- A new start flag (--rewind) needs: live.py start old_keys, _need_flag_protocol, and the _live_proto list line.
## Text for the docs
- live set NAME KEY=VALUE ...: the keys of run --set; all checked first; from the next frame on. Python: session.set({"lid": "closed", "battery": 1}). Kept over load-state and reset (the lid comes from the state on a load). Refused at a debug stop.
- live record NAME FILE [--screens both|top|bottom] [--every N] [--no-audio]; live record NAME --stop; the session's end finishes it. Python: session.record(path) / record_stop().
- live backtrace NAME [--tid T] [--limit N] (also at a stop). Python: session.backtrace().
- status: lid, battery, slider, steps, mute, cheats, cycles, save_dir (null when the core cannot give one).
- live recipe: set-at lines become --set; --username, --birthday, --patch, --mods are printed, with a caveat when the patch copy or the mods folder changed or is gone.
## For main at merge
docs/storage/in-use.tsv: a row for /tmp/libazahar-py-p26-c2-report.md.
