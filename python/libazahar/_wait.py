"""``Emulator.wait_until``: one run that ends at the first frame where a condition holds, and the condition of
``live wait-until --var``.

The run is the splitter's (_split.py): a cutter of its own looks before the first frame, every ``every`` frames counted
from the wait's start, and after the last one.
"""
from __future__ import annotations

import inspect
import operator
import re
from contextlib import contextmanager
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, Callable, Iterator, NamedTuple, Optional, Tuple, Union

from . import _split
from ._hooks import _every
from ._pictures import ScreenIs
from ._vars import _NUMBERS, Vars
from .emulator import MAX_FRAMES, _index
from .errors import ArgumentError, GuestMemoryError
from .results import RunResult

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Waited", "wait_until"]

Check = Union[ScreenIs, Callable[["Emulator"], Any]]

_OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt,
        ">=": operator.ge}
# The operator is the last one of the text, and the ">" of "->" is none.
_CONDITION = re.compile(r"^\s*(.*\S)\s*(?<!-)(==|!=|<=|>=|<|>)\s*([^\s<>=!]+)\s*$")


class Waited(NamedTuple):
    """What ``wait_until`` found; true when ``met``."""

    met: bool
    frames: int                     # the frames that ran
    result: Optional[RunResult]     # None when no frame ran
    last: Any                       # the last comparison, value or reason

    def __bool__(self) -> bool:
        return self.met


class _Wait(_split.Cutter):
    """Looks between two parts of a run. Due every ``every`` frames of the run and at its last frame; one frame later
    while there is no picture."""

    order = 65                      # after on_frame (60): its work of this frame is seen

    def __init__(self, emu: "Emulator", check: Check, every: int, hold_errors: bool) -> None:
        self.met = False
        self.last: Any = None
        self.error: Optional[ArgumentError] = None
        self._emu, self._check, self._every = emu, check, every
        self._hold_errors = hold_errors
        self._soon = False
        self._done = self._total = 0

    def look(self) -> None:
        self._soon = False
        try:
            if isinstance(self._check, ScreenIs):
                self.met, self.last = self._check.look(self._emu)
                self._soon = self.last is None
            else:
                self.last = self._check(self._emu)
                self.met = bool(self.last)
        except GuestMemoryError as exc:         # a pointer that is not set up yet: not yet
            self.met, self.last = False, str(exc)

    def run_started(self, first: int, frames: int) -> None:
        self._done, self._total = 0, frames

    def part_done(self, part: _split.Part) -> None:
        self._done += part.frames               # frames a rewind point ran in between are not the run's

    def next_cut(self, frame: int) -> int:
        step = 1 if self._soon else self._every - self._done % self._every
        return frame + max(1, min(step, self._total - self._done))

    def at_cut(self, frame: int, stopped: bool) -> None:
        try:
            self.look()
        except ArgumentError as exc:
            if not self._hold_errors:
                raise
            self.error = exc                    # end the run in order: the frames that ran are kept
        if self.met or self.error is not None:
            _split.request_stop(self._emu, "callback")


@contextmanager
def looking(emu: "Emulator", check: Check, every: int, *, hold_errors: bool = False) -> Iterator[_Wait]:
    """The wait's cutter, attached and with its first look done; detached at the end. ``hold_errors``: an
    ``ArgumentError`` of a look during a run ends the run and is kept in ``error``, instead of leaving the run."""
    wait = _Wait(emu, check, every, hold_errors)
    _split.attach(emu, wait)                    # refuses a Wireless link, before the first look
    try:
        _split._call(emu, (wait,), "look")      # as a callback: no run() from inside a check
        yield wait
    finally:
        _split.detach(emu, wait)


def wait_until(emu: "Emulator", check: Check, frames: int, *, every: int = 1, **run_options: Any) -> Waited:
    """Run at most ``frames`` frames, until ``check`` is met: see ``Emulator.wait_until``."""
    emu._live()
    _split.refuse_in_callback(emu, "wait_until")
    if not isinstance(check, ScreenIs) and not callable(check):
        raise ArgumentError(f"wait_until takes a function of the emulator or a ScreenIs, not {check!r}")
    message = f"frames must be an integer 1..{MAX_FRAMES}"
    if not 1 <= _index(frames, message) <= MAX_FRAMES:
        raise ArgumentError(message)
    every = _every(every)
    inspect.signature(emu.run).bind(frames, **run_options)          # an unknown option fails also when met at once
    with looking(emu, check, every) as wait:
        result = None if wait.met else emu.run(frames, **run_options)
    return Waited(wait.met, 0 if result is None else result.frames, result, wait.last)


# ---- the condition of a live session ----
def _blind(emu: "Emulator", path: str) -> Tuple[Vars, Any]:
    """``(variables, place)`` of ``path``, found without reading guest memory (every pointer reads as 0x01010101), so
    that a wrong path or value is refused before a frame runs, also where a pointer is not set up yet."""
    real = emu.vars
    real._load()
    blind = Vars(SimpleNamespace(_code_map=emu._code_map,       # type: ignore[arg-type]
                                 memory=SimpleNamespace(read=lambda addr, length: b"\1" * length)))
    blind._code, blind._types = real._code, real._types
    return blind, blind._spot(path)


def value_type(emu: "Emulator", path: str) -> Any:
    """The type at ``path``, found without reading guest memory."""
    return _blind(emu, path)[1].type


def parse_value(text: str, kind: Any) -> Any:
    """``text`` as a value for a variable of type ``kind``: a whole number (also ``0x``), a float, ``true``, ``false`` or
    a name of the enum. ArgumentError for anything else, and for a variable that is not one number."""
    if kind.kind not in _NUMBERS:
        raise ArgumentError(f"{kind.name} is not one number, bool, float, enum or pointer")
    names = kind.names if kind.kind == "enum" else {}
    word = text.strip()
    if word in names:
        return names[word]
    if word in ("true", "false"):
        return word == "true"
    for read in (lambda: int(word, 0), lambda: int(word, 10), lambda: float(word)):
        try:
            return read()
        except ValueError:
            pass
    have = f" or one of {', '.join(names)}" if names else ""
    raise ArgumentError(f"{text!r} is no value for a {kind.name}: a number, true, false{have}")


def var_condition(emu: "Emulator", text: str) -> Tuple[Callable[["Emulator"], bool], Callable[[], Any], str]:
    """``"PATH OP VALUE"`` as ``(check, seen, shown)``: the check for a wait, the value it read last (None before the
    first), and the condition written tidily."""
    found = _CONDITION.match(text)
    if found is None:
        raise ArgumentError(f"{text!r} is not a condition: PATH OP VALUE, with OP one of {' '.join(_OPS)}")
    path, op, word = found.groups()
    blind, spot = _blind(emu, path)
    wanted = blind._stored(spot, parse_value(word, spot.type), path)
    seen: list = [None]

    def check(emulator: "Emulator") -> bool:
        seen[0] = emulator.vars[path]
        return _OPS[op](seen[0], wanted)

    return check, lambda: seen[0], f"{path}{op}{word}"
