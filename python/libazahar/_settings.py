"""The ``KEY=VALUE`` pairs of the small system controls, shared by ``run --set`` and the live ``set`` verb.

A pair is one word, cut at its last ``=``, so a cheat name may hold ``=``, ``:``, ``,`` or spaces:
``lid=open|closed``, ``battery=0..5``, ``charging=on|off``, ``adapter=on|off``, ``power=press``, ``slider=0..1``,
``steps=TOTAL[/PER_HOUR]``, ``answer:TEXT=ok|cancel|middle`` (a software keyboard answer; a TEXT in double quotes is
read as a JSON string), ``keyboard=clear``, ``sd-fault=full|write|locked|out[:AFTER[:CODE]]|off`` (``write`` takes ``:failed`` last: it has
failed already), ``mute=0,3|none``, ``cheat:NAME=on|off`` (``cheat:#N``: the cheat with index N),
``freeze:TARGET=HEX|off``, ``textures=on|off``, ``calls=on|off|services`` (the call log), ``draws=on|off`` (the
draw list).

``parse`` refuses a bad value, ``check`` what only the booted emulator knows, and ``apply_all`` applies. The calls are
the request functions of ``_controls``, so they work from inside a part loop, where the public setters are refused.
"""
from __future__ import annotations

import functools
import json
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import _calls, _controls, _freeze, _keyboard, _sdfault, _split
from .errors import ArgumentError, LibAzaharError

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Setting", "SetCutter", "WATCHES", "parse", "check", "apply", "apply_all", "resolved", "text"]

_ON_OFF = {"on": True, "off": False}
_NUMBER = re.compile(r"[0-9]+")
_HEX = re.compile(r"(?:[0-9a-fA-F]{2}){1,64}")
_NAMED = ("cheat", "freeze", "answer")        # the keys that carry a name after a ':'
WATCHES = ("textures", "calls", "draws")     # they only watch: no line of a live recipe
_CALL_MODES = {"on": True, "off": False, "services": "services"}


@dataclass(frozen=True)
class Setting:
    """One parsed pair. ``name`` is the cheat (a name, or an index as int) or the freeze target, else None. ``value``
    is what the call takes; None is ``freeze:TARGET=off``."""

    key: str
    name: Any
    value: Any
    pair: str


def _number(word: str, high: int) -> int:
    if not _NUMBER.fullmatch(word) or int(word) > high:
        raise ValueError(f"a number 0..{high} is needed, not {word!r}")
    return int(word)


def _on_off(word: str) -> bool:
    if word not in _ON_OFF:
        raise ValueError(f"on or off is needed, not {word!r}")
    return _ON_OFF[word]


def _call_mode(word: str) -> Any:
    if word not in _CALL_MODES:
        raise ValueError(f"on, off or services is needed, not {word!r}")
    return _CALL_MODES[word]


def _lid(word: str) -> bool:
    if word not in ("open", "closed"):
        raise ValueError(f"open or closed is needed, not {word!r}")
    return word == "open"


def _power(word: str) -> None:
    if word != "press":
        raise ValueError(f"only press is possible, not {word!r}")


def _slider(word: str) -> float:
    value = float(word)
    if not 0.0 <= value <= 1.0:                      # false for NaN too
        raise ValueError(f"a number 0..1 is needed, not {word!r}")
    return value


def _steps(word: str) -> Tuple[int, int]:
    total, slash, per_hour = word.partition("/")
    return (_number(total, _controls._STEPS_MAX),
            _number(per_hour, _controls._PER_HOUR_MAX) if slash else 0)


def _voices(word: str) -> Tuple[int, ...]:
    if word == "none":
        return ()
    return tuple(_number(one, _controls.VOICE_COUNT - 1) for one in word.split(","))


def _frozen(word: str) -> Optional[bytes]:
    if word == "off":
        return None
    if not _HEX.fullmatch(word):
        raise ValueError(f"1 to 64 whole bytes in hex (no 0x) or off is needed, not {word!r}")
    return bytes.fromhex(word)


def _net(word: str) -> str:
    if word not in ("on", "off", "loopback"):
        raise ValueError("the value is on, off or loopback")
    return word


def _app(word: str) -> str:
    if word not in ("resume", "close"):
        raise ValueError("the value is resume or close")
    return word




def _button(word: str) -> str:
    if word not in _keyboard.BUTTONS:
        raise ValueError(f"ok, cancel or middle is needed, not {word!r}")
    return word


def _clear(word: str) -> None:
    if word != "clear":
        raise ValueError(f"only clear is possible, not {word!r}")


def _sd_fault(word: str) -> tuple:
    """``(kind, after, code)``, with a fourth True for a ``write`` that has failed already."""
    kind, *numbers = word.split(":")
    failed = kind == "write" and numbers[-1:] == ["failed"]
    if failed:
        numbers.pop()
    if kind == "off" and not numbers:
        return None, 0, None
    if kind not in _sdfault.KINDS or len(numbers) > 2:
        raise ValueError(f"full, write, locked or out with [:AFTER[:CODE]], or off, is needed, not {word!r}")
    after = int(numbers[0], 0) if numbers else 0
    code = int(numbers[1], 0) if len(numbers) > 1 else None
    _sdfault.arguments(kind, after, code)               # an AFTER or CODE out of range is refused here
    return (kind, after, code, True) if failed else (kind, after, code)


def answer_name(text: str) -> str:
    """The TEXT of an ``answer:TEXT=BUTTON`` pair: as it is, or as a JSON string when a pair cannot hold it."""
    return json.dumps(text) if not text.isprintable() or text.startswith('"') else text


def _answer_text(name: str) -> str:
    if not name.startswith('"'):
        return name
    value = json.loads(name)
    if not isinstance(value, str):
        raise ValueError(f"a JSON string is needed, not {name!r}")
    return value


_VALUES: Dict[str, Callable[[str], Any]] = {
    "answer": _button, "keyboard": _clear, "sd-fault": _sd_fault,
    "lid": _lid, "battery": functools.partial(_number, high=5), "charging": _on_off, "adapter": _on_off,
    "power": _power, "slider": _slider, "steps": _steps, "mute": _voices, "cheat": _on_off, "freeze": _frozen,
    "textures": _on_off, "calls": _call_mode, "draws": _on_off, "net": _net, "app": _app}


def parse(pair: str) -> Setting:
    """``KEY=VALUE`` as a Setting; ArgumentError, which names the pair, for anything else."""
    if "\n" in pair or "\r" in pair:
        raise ArgumentError(f"set {pair!r}: a pair is one line")
    left, equals, word = pair.rpartition("=")
    key, colon, name = left.partition(":")
    if not equals or key not in _VALUES or bool(colon) != (key in _NAMED) or (colon and not name and key != "answer"):
        keys = ", ".join(f"{k}:NAME" if k in _NAMED else k for k in _VALUES)
        raise ArgumentError(f"set {pair!r}: not KEY=VALUE with a key of {keys}")
    try:
        value = _VALUES[key](word)
        target: Any = _answer_text(name) if key == "answer" else name or None
        if key == "answer":
            _keyboard.encoded(target, value)
    except ValueError as exc:
        raise ArgumentError(f"set {pair!r}: {exc}") from None
    if key == "cheat" and _is_index(name):
        target = int(name[1:])
    return Setting(key, target, value, pair)


def text(setting: Setting) -> str:
    """The pair ``setting`` was parsed from."""
    return setting.pair


def resolved(emu: "Emulator", setting: Setting) -> str:
    """The pair as a live recipe keeps it: a freeze target as its address, a cheat by its name (``#N`` only where the
    name would not find that cheat), so that two pairs for one thing read the same."""
    word = setting.pair.rpartition("=")[2]
    if setting.key == "freeze":
        return f"freeze:0x{emu._address(setting.name):08x}={word}"
    if setting.key == "cheat":
        cheat = emu.cheats[setting.name]
        by_name = emu.cheats[cheat.name].index == cheat.index and not _is_index(cheat.name)
        return f"cheat:{cheat.name if by_name else f'#{cheat.index}'}={word}"
    return setting.pair


def _is_index(name: str) -> bool:
    return name[:1] == "#" and _NUMBER.fullmatch(name[1:]) is not None


# ---- the calls ----
def _changed(emu: "Emulator") -> Callable[[str, tuple], None]:
    return functools.partial(_split.changed, emu)


def _set_battery(field: str, emu: "Emulator", setting: Setting) -> None:
    _controls.set_battery(emu._control, _changed(emu), **{field: setting.value})


def _set_slider(emu: "Emulator", setting: Setting) -> None:
    emu._slider = _controls.set_slider(emu._control, _changed(emu), setting.value)


def _mute(emu: "Emulator", setting: Setting) -> None:
    # the pair names the whole mask: one request, so a failure cannot leave all voices on
    emu.voices._set(sum(1 << voice for voice in set(setting.value)))


def _cheat(emu: "Emulator", setting: Setting) -> None:
    emu.cheats[setting.name].enabled = int(setting.value)


def _freeze_one(emu: "Emulator", setting: Setting) -> None:
    if setting.value is None:
        _freeze.unfreeze(emu, setting.name)
    else:
        _freeze.freeze(emu, setting.name, setting.value)


def _draws(emu: "Emulator", setting: Setting) -> None:
    if setting.value:                   # as gpu.watch(draws=True): the rows name their textures
        emu.gpu.watch(True, draws=True)
    else:                               # the list alone: textures=on stays
        _controls._send(emu._control, _changed(emu), "draw_watch", 0)


CALLS: Dict[str, Callable[["Emulator", Setting], None]] = {
    "lid": lambda emu, s: _controls.set_lid(emu._control, _changed(emu), s.value),
    "battery": functools.partial(_set_battery, "level"),
    "charging": functools.partial(_set_battery, "charging"),
    "adapter": functools.partial(_set_battery, "adapter"),
    "power": lambda emu, s: _controls.press_power(emu._control, _changed(emu)),
    "slider": _set_slider,
    "steps": lambda emu, s: _controls.set_steps(emu._control, _changed(emu), s.value[0], per_hour=s.value[1]),
    "mute": _mute,
    "cheat": _cheat,
    "freeze": _freeze_one,
    "textures": lambda emu, s: emu.gpu.watch(s.value),
    # not through _changed: going back must not switch the log off (the library's calls.watch does the same)
    "calls": lambda emu, s: _calls.watch(emu._control, emu.workdir, s.value),
    "draws": _draws,
    "net": lambda emu, s: _set_net(emu, s.value),
    "app": lambda emu, s: _controls._send(emu._control, _changed(emu), f"home_{s.value}"),
    "answer": lambda emu, s: emu.keyboard.answer(s.name, button=s.value),
    "keyboard": lambda emu, s: emu.keyboard.clear(),
    "sd-fault": lambda emu, s: emu._sd_fault(*s.value),
}


def _set_net(emu: "Emulator", mode: str) -> None:
    from .emulator import NET_MODES
    _controls._send(emu._control, _changed(emu), "net_mode", NET_MODES[mode])
    emu._net = mode                     # reset() sets it again


def check(settings: Sequence[Setting], emu: Optional["Emulator"], *, now: bool = False) -> None:
    """Refuse, before anything is applied, what only the booted emulator knows: a cheat that is not loaded, a freeze
    target that does not resolve, ``off`` for one that will not be frozen by then. ``settings`` are in the order they
    will be applied. With ``now`` they are applied at once, so a freeze's range must be mapped at this moment too
    (GuestMemoryError). With no emulator yet there is nothing to do: ``parse`` has checked the values."""
    if emu is None:
        return
    freezer = _freeze._freezer(emu) if any(s.key == "freeze" for s in settings) else None
    frozen = set(freezer.words) if freezer is not None else set()
    for setting in settings:
        try:
            if setting.key == "cheat":
                emu.cheats[setting.name]
            elif setting.key == "freeze":
                addr = emu._address(setting.name)
                if setting.value is not None:
                    if now:
                        emu.memory.read(addr, len(setting.value))
                    frozen.add(addr)
                elif addr in frozen:
                    frozen.discard(addr)
                else:
                    raise ArgumentError(f"nothing is frozen at 0x{addr:08x}")
        except (KeyError, IndexError):
            raise ArgumentError(f"set {setting.pair!r}: no such cheat is loaded") from None
        except LibAzaharError as exc:
            exc.args = (f"set {setting.pair!r}: {exc.args[0]}", *exc.args[1:])
            raise


def apply(emu: "Emulator", setting: Setting) -> None:
    """Do the call of one pair."""
    CALLS[setting.key](emu, setting)


def apply_all(emu: "Emulator", settings: Sequence[Setting],
              after: Optional[Callable[[Setting], None]] = None) -> None:
    """Apply in order, calling ``after`` for each applied pair. A refusal of the emulator is raised again with the pair
    and those already applied in its text."""
    for count, setting in enumerate(settings):
        try:
            apply(emu, setting)
        except LibAzaharError as exc:
            done = ", ".join(repr(s.pair) for s in settings[:count]) or "none"
            exc.args = (f"set {setting.pair!r} (already applied: {done}): {exc.args[0]}", *exc.args[1:])
            raise
        if after is not None:
            after(setting)


class SetCutter(_split.Cutter):
    """``run --set FRAME:KEY=VALUE``: each pair is applied before the part that starts at its frame, so that frame is
    the first to see it. FRAME counts from 1 in the run."""

    order = 25                                       # after rewind's 20: a point comes before the change

    def __init__(self, emu: "Emulator", events: Sequence[Tuple[int, Setting]]) -> None:
        self._emu = emu
        self._events = sorted(events, key=lambda event: event[0])     # stable: a frame's pairs keep their order
        self._pending: List[Tuple[int, Setting]] = []                 # (absolute frame, pair), not yet applied
        self._froze = False

    def run_started(self, first: int, frames: int) -> None:
        self._pending = [(first + frame - 1, setting) for frame, setting in self._events]

    def before_part(self, frame: int, is_open: bool) -> None:
        if is_open:
            return
        due = [setting for at, setting in self._pending if at <= frame + 1]
        self._pending = self._pending[len(due):]
        self._froze = any(s.key == "freeze" and s.value is not None for s in due)
        apply_all(self._emu, due)

    def next_cut(self, frame: int) -> int:
        if self._froze:                              # a new Freezer takes part from the next part on
            self._froze = False
            return frame + 1
        return max(frame + 1, self._pending[0][0] - 1) if self._pending else _split.NEVER
