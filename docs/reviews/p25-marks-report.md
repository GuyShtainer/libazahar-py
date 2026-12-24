# p25 marks: live results in the user guide
| mark (old line in docs/USING.md) | verdict | change |
|---|---|---|
| L1 28 intro | rows ran | "nothing has run" -> tested on Mac, own test apps; not every call |
| L1 713 sec 11 | proven (lid, battery, slider, steps, cheat, voices, lists, read) | mark removed |
| L1 732, 825 code writes | proven for .3dsx on lazpy.6 | scope added |
| L1 1140 freeze on code | no row | said not tested |
| L1 1331 rewind | only undo of battery/slider/steps | said so |
| L1 1368, 1398, 1422 controls, sleep, after load | part proven | notes of what is not tested |
| L2 1405, 1411, 1418; L3 1419 | refuse/allow, POWER both ways proven | notes per claim |
| L4 1454 voices | mute, ramp, table count | note |
| L5 1469, 1487 + research doc | list, faces, depth, read | notes; "not run yet" removed |
| L1 1607 cheats | off switch proven | note |
| L6 1773 | lazpy.5 <-> lazpy.6 proven | sentence added |
| L1 1791, README, STATUS | ran on Mac | Mac/own apps; no Windows, Linux, real 3DS |
Corrected (was wrong): sec 12p said only getting voices/gpu from emu is refused in a link; kept objects refuse too
(python/libazahar/emulator.py _control_alone; fake-only test tests/python/test_p25_controls.py).

## Claims no row proves (kept, "not tested on the real core"), with the code that does it
- code writes: file kinds/fallback range host/controlsev.c:187; breakpoints stay host/controls.c:509; freeze python/libazahar/_freeze.py:40,91 + host/api.c:810
- rewind forward repeat, voices/cheats/watch: python/libazahar/_rewind.py:272-345
- None/rounding/range checks, muted, solo: python/libazahar/_controls.py; link/callback refusals: emulator.py _controlling
- HOME waits: core/patches/0040-lazpy-sleep.patch (applet_manager.cpp); held POWER lost by a state: same patch, sleep.cpp
- waiting message in states: only the comment in 0040 (Azahar's own serialize, not read here)
- asleep state on lazpy.5 cannot be woken: inferred, lazpy.5 has no lid export
- three POWER StateErrors, click then order: core/patches/0028-lazpy-power.patch, host/controlsev.c:105-128
- resend after load of mask, cheats, watch: host/controls.c:450
- textures()/targets() filter, list and read errors, Voice fields, HLE error, 1024 cap: _controls.py, host/controls.c:325-345
  (frame-drew-nothing, list empty after load, effect sends, adpcm zeros: core patches 0029/0030, not re-read)
- v1.6.0 host refuses lazpy.6: host/pins.h at tag v1.6.0

## Checks
docs_check: 8 PASS. map_check: OK. grep 'p25 live' docs README.md STATUS.md: nothing. No emulator, no build.
Commit: 38e936fd on p25, not pushed. Trailer says Sonnet 5.6 (the model that wrote it), not the brief's Opus 5.6.
