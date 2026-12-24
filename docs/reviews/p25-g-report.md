# Phase 25 lane G (Python, step P1): report. Verdict: DONE (no emulator, no core build)

Branch p25-g, worktree .claude/worktrees/p25-g, tree clean, not pushed. Commit de7a12e2.

## Built
- python/libazahar/_controls.py (new): Battery, Voice, Texture, Target(Texture); Voices, Gpu, Cheats, Cheat; functions
  set_lid, lid, set_battery, battery, press_power, set_slider, set_steps, cycles.
- python/libazahar/_worker.py: 16 _op_ functions and their _OPS entries. Op names = the azh names without azh_
  (lid_set, ..., read_phys, cheat_set). Nothing else in the file changed.
- tests/python/test_p25_controls.py (new): row P1.

## Test lines
    1 passed                                          (only this file was run)
    fault (None sent as 0), then put back:
    E         At index 1 diff: ('battery_set', 3, 0, 0) != ('battery_set', 3, -1, -1)
    1 failed
    1 passed
Also a throwaway check, not committed: the real worker ops through ctypes callbacks built from _host's prototypes
(rows decoded, 4 MiB read, every refusal raised its error). It does not prove the real host: that is lane I.

## P2 for the main session

### errors.py (NEEDED: without it a control's AZH_E_ORDER becomes HostError, not the plan's StateError)
Below WIRELESS_OPS:
    CONTROL_OPS = ("lid_set", "lid_get", "battery_set", "battery_get", "power_press", "voice_mask", "voice_table",
                   "tex_watch", "tex_list", "read_phys", "slider", "steps", "cycles", "cheat_count", "cheat_get",
                   "cheat_set")
In from_code, change the wireless line to:
    if code == _abi.AZH_E_ORDER and (op in WIRELESS_OPS or op in CONTROL_OPS or _is_guest_device_order(text, op)):
Other codes already fit: AZH_E_ARG -> ArgumentError (a ValueError, so gpu.read's bad range), NEEDS_LAZPY_CORE ->
NeedsLazpyCore. GuestMemoryError is not used by any of these calls.

### emulator.py
Imports: add "import functools" and "_controls" to the "from . import ..." line.
Beside "_in_group = False":
    _slider: Optional[float] = None
    _voices: Optional[_controls.Voices] = None
Methods:

    # ---- system controls (core lazpy.6) ----
    def _control(self, op: str, *args: Any) -> Any:
        self._live()
        _, value = self._client.request(op, args, Wait(total=self.timeout))
        return value

    def _controlling(self, what: str) -> Callable[[str, tuple], None]:
        """The three refusals of a change; returns the ``changed`` function for _controls."""
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, what)
        return functools.partial(_split.changed, self)

    def close_lid(self) -> None:
        """Close the lid, as the app is told it. A second close does nothing."""
        _controls.set_lid(self._control, self._controlling("close_lid"), False)

    def open_lid(self) -> None:
        """Open the lid. A second open does nothing."""
        _controls.set_lid(self._control, self._controlling("open_lid"), True)

    @property
    def lid(self) -> str:
        """"open" or "closed"."""
        return _controls.lid(self._control)

    def set_battery(self, level: Optional[int] = None, *, charging: Optional[bool] = None,
                    adapter: Optional[bool] = None) -> None:
        """What the app is told about the battery; None leaves that value. level 0..5 (ValueError)."""
        _controls.set_battery(self._control, self._controlling("set_battery"), level, charging=charging,
                              adapter=adapter)

    @property
    def battery(self) -> _controls.Battery:
        return _controls.battery(self._control)

    def press_power(self) -> None:
        """One press of POWER. StateError: lid closed, a message unread, or the app has not reached aptInit."""
        _controls.press_power(self._control, self._controlling("press_power"))

    def set_slider(self, value: Optional[float]) -> None:
        """The 3D slider, 0.0..1.0; None goes back to the option's value."""
        self._slider = _controls.set_slider(self._control, self._controlling("set_slider"), value)

    @property
    def slider(self) -> Optional[float]:
        """What set_slider set, None when it was not set (the option's value then applies)."""
        return self._slider

    def set_steps(self, total: Optional[int], *, per_hour: Optional[int] = 0) -> None:
        """The step counter: total 0..2147483647, per_hour 0..65535; None or -1 = the core's own."""
        _controls.set_steps(self._control, self._controlling("set_steps"), total, per_hour=per_hour)

    @property
    def cycles(self) -> int:
        """Guest CPU cycles; 268,111,856 are one second."""
        return _controls.cycles(self._control)

    @property
    def voices(self) -> _controls.Voices:
        """The sound's 24 voices: mute, unmute, solo, muted, table()."""
        self._live()
        self._refuse_in_group()
        if self._voices is None:                # one object: it holds the mask
            self._voices = _controls.Voices(self._control, functools.partial(_split.changed, self))
        return self._voices

    @property
    def gpu(self) -> _controls.Gpu:
        """Textures, targets and physical memory: watch(), textures(), targets(), read()."""
        self._live()
        self._refuse_in_group()
        return _controls.Gpu(self._control, functools.partial(_split.changed, self))

    @property
    def cheats(self) -> _controls.Cheats:
        """The loaded cheats' names; cheats[name or index].enabled switches one."""
        self._live()
        self._refuse_in_group()
        return _controls.Cheats(self._control, functools.partial(_split.changed, self))

- Which calls tell _split.changed: close_lid, open_lid, set_battery, press_power, set_slider, set_steps,
  voices.mute/unmute/solo, gpu.watch, cheats[...].enabled=. kind = the op name, args = the op's args, e.g.
  ("lid_set", (0,)), ("battery_set", (level, charging, adapter)) with -1 = leave, ("slider", (percent,)),
  ("steps", (total, per_hour)), ("voice_mask", (mask,)), ("tex_watch", (on,)), ("cheat_set", (i, on)),
  ("power_press", ()). No read calls it.
- Refusals: set_camera itself has only self._live(); the group and callback refusals above follow reset(). The
  callback one is only on the Emulator methods, as the brief says, so emu.voices.mute, gpu.watch and a cheat switch are
  allowed inside a callback. Reads are refused only after close (and voices, gpu, cheats in a group). For row P2's
  "one control for each".
- __init__.py: export Battery, Voice, Texture, Target, Voices, Gpu, Cheats, Cheat from ._controls.

## Differs from the plan, or beyond it
- errors.py needs the change above (not a file of this lane).
- There is no host call that reads the slider: emu.slider is what Python last set, None when never set.
- set_steps: total also takes None or -1 (the core's own), like per_hour.
- A wrong argument raises ArgumentError (a ValueError); set_slider(None) means the option's value.
- cheats[-1] is an IndexError (no counting from the end).
- Texture rows carry all eleven fields phase 26 reads; viewport is (left, bottom, width, height), (0,0,0,0) on textures.
- Gpu._list() returns (rows, dropped) for phase 26's sheet.

## For P3 (rewind)
A replay that sends "voice_mask" straight through request leaves Voices.muted stale; replay through the Voices object
or set its mask too. The same holds for Emulator._slider.

## Storage
This report has no storage-map row (docs/storage is not a file of this lane).
