# p25-fix2: the four findings of the p25 as-built review (laz-2500)

Commit eb7f38ff on branch p25-fix2 (from p25 at f3499138). Not pushed. No emulator booted, no machine lock taken.

## Changes

### F1, encrypted app
- python/libazahar/emulator.py: CORE_ENCRYPTED also holds "is encrypted. libazahar runs unencrypted homebrew only"; the two old sentences stay.
- tests/python/test_p23_wiring.py: the host's full sentence added to CORE_TEXTS.
- Red without the fix: test_w1_the_cores_own_refusal_becomes_ours[app.zcxi is encrypted. ...]
- patch= and mods= go through the same except branch, which raises with the user's own path. No separate run for them.

### F2, re-sent controls
- tests/hostfake/test_controls.c: test_reapply sets all six and expects all six calls. A stub azh_g.core.run was needed: the texture watch hooks it, and without one the test aborted on an assert in hook_run. host/controls.c is unchanged.
- Each planted in host/controls.c, binary deleted before each build; all red with "FAIL all six are sent again, with the values set", 14 checks, 1 failed:
  - no re-send of the steps
  - no re-send of the voice mask
  - no re-send of the cheat switches
  - no re-send of the texture watch
  - cheat value without "- 1"
- Restored source: 14 checks, 0 failed.

### F3, rewind of battery, cheats, mutes, POWER
- tests/python/test_p25_controls.py, the existing P3 test: a battery change in two parts, a POWER press, two cheat switches, one mute after the target of the first back, and a second rewind point after the second back.
- The second point was needed for "fields not merged": with one point the unmerged value cannot be seen in what back() sends. The assert reads the point's stored controls.
- The fake client is renamed LidClient -> ControlClient and answers the battery and cheat getters.
- _rewind.py is unchanged. Each planted; all red in test_p3_back_repeats_a_control_at_its_frame_and_undoes_a_later_one:
  - battery never read
  - cheats never read
  - all cheats under one key
  - battery fields not merged
  - muted not copied
  - POWER not repeated

### F4, a kept voices / gpu / cheats object in a link
- python/libazahar/emulator.py: new Emulator._control_alone(op, *args) calls _refuse_in_group() then _control; the three objects get it as their request function.
- Test: a few lines in the existing test_the_emulator_tells_its_cutters_and_refuses_at_the_wrong_moment (no new function): the three objects are fetched before the link, each refuses in it, and nothing is sent.
- Red without the fix: DID NOT RAISE StateError.

## Printed test lines (after the last edit)
- make test-host: test-host: 309681 checks, 0 failed / test-savedrain: 7 checks, 0 failed / test-guestbind: 63 checks, 0 failed / test-netbind: 65 checks, 0 failed / test-netrun: 80 checks, 0 failed / test-controls: 14 checks, 0 failed (test-controls has no target of its own)
- pytest -m "not slow", the four files: 40 passed, 7 deselected
- tools/docs_check.py: PASS quickstart, steps, links, first-paragraph, images; exit 0

## For the merge with p26
p26 adds a third argument on the _controls.Voices line. Keep both: self._control_alone as the first argument, p26's third argument after changed.

## Not done
Nothing of the four. Nothing ran on a real core; Windows and Linux builds not run.
