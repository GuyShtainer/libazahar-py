"""A pad that is not perfect: :class:`Thumb` and the one function that bends the wanted stick positions of a run into the
sent ones (docs/plans/phase-61.md 5.2).

A thumb's numbers are in the console's own units (a full Circle Pad is 154, a full C-stick 156); the records are in our
scale (-32767..32767). No clock and no :mod:`random`: the jitter is a function of the seed, the frame's number and the
axis, so the same run gives the same records on every computer. Only the standard library, ``errors`` and ``inputs``.
"""
from __future__ import annotations

import configparser
import hashlib
import math
import os
import re
import struct
from array import array
from dataclasses import dataclass, replace
from typing import Optional, Tuple, Union

from . import _abi
from .errors import ArgumentError
from .inputs import Held

__all__ = ["Thumb", "bend", "circle_units", "circle_value", "cstick_units", "cstick_value"]

CIRCLE_MAX = 154                    # the core's full Circle Pad (hid.cpp)
CSTICK_MAX = 156                    # the core's full C-stick (ir_rst.cpp)
_STICK_MAX = 32767
_POLL_TICKS = 268111856 // 234      # between two reads of the Circle Pad (hid.h, pad_update_ticks)
_FRAME_TICKS = 4481136              # one screen frame (gpu.h, FRAME_TICKS)
_FLOAT = struct.Struct("f")
_WHOLE = re.compile(r"^-?[0-9]{1,19}$")
_KEYS = ("rest", "jitter", "reach", "seed", "cstick")
_MAX_FILE = 65536                   # bytes of a pad file


def _single(value: float) -> float:
    """``value`` rounded to the core's 32-bit float."""
    return _FLOAT.unpack(_FLOAT.pack(value))[0]


def _signed(magnitude: int, sign_of: int) -> int:
    return -magnitude if sign_of < 0 else magnitude


def circle_units(value: int) -> int:
    """The unit the core makes of a Circle Pad value in our scale: times 154 in floats, rounded half away from zero."""
    scaled = _single(_single(value / _STICK_MAX) * CIRCLE_MAX)
    return _signed(math.floor(abs(scaled) + 0.5), value)


def cstick_units(value: int) -> int:
    """The unit the core makes of a C-stick value in our scale: times 156 in floats, cut towards zero."""
    return int(_single(_single(value / _STICK_MAX) * CSTICK_MAX))


def circle_value(units: int) -> int:
    """The value in our scale that the core turns into exactly ``units`` (-154..154) of the Circle Pad."""
    return _signed((2 * abs(units) * _STICK_MAX + CIRCLE_MAX) // (2 * CIRCLE_MAX), units)


def cstick_value(units: int) -> int:
    """The value in our scale that the core turns into exactly ``units`` (-156..156) of the C-stick: rounded away
    from zero, because the core cuts."""
    return _signed(-(-abs(units) * _STICK_MAX // CSTICK_MAX), units)


def _number(value: object, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ArgumentError(f"Thumb: {name} must be a whole number in {low}..{high}, got {value!r}")
    return int(value)


@dataclass(frozen=True)
class Thumb:
    """What a real pad and thumb do to a wanted stick position, in the console's own units.

    ``rest`` is where the untouched pad sits (x, y), ``jitter`` the most a side moves by chance each frame, ``reach``
    the radius the pad gets to (None: no round limit), ``seed`` picks the chance, ``cstick`` is a second Thumb for the
    C-stick (without it the C-stick is left alone). ArgumentError names a bad field."""

    rest: Tuple[int, int] = (0, 0)
    jitter: int = 0
    reach: Optional[int] = None
    seed: int = 0
    cstick: Optional["Thumb"] = None

    def __post_init__(self) -> None:
        rest = self.rest
        if not isinstance(rest, (tuple, list)) or len(rest) != 2:
            raise ArgumentError(f"Thumb: rest must be two numbers (x, y), got {rest!r}")
        object.__setattr__(self, "rest", tuple(_number(side, "rest", -CSTICK_MAX, CSTICK_MAX) for side in rest))
        _number(self.jitter, "jitter", 0, CSTICK_MAX)
        if self.reach is not None:
            _number(self.reach, "reach", 1, CSTICK_MAX)
        _number(self.seed, "seed", -(2 ** 63), 2 ** 63 - 1)
        if self.cstick is not None and (not isinstance(self.cstick, Thumb) or self.cstick.cstick is not None):
            raise ArgumentError("Thumb: cstick must be a Thumb without a cstick of its own, or None")

    @classmethod
    def read(cls, file: Union[str, os.PathLike], name: str) -> "Thumb":
        """The thumb ``[name]`` of the user's own file: ``rest = 5 -3``, ``jitter = 1``, ``reach = 140``,
        ``seed = 7``, ``cstick = OTHER-NAME``, each line optional; ``#`` and ``;`` start a comment. ArgumentError names
        the file and what is wrong."""
        parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"),
                                           default_section="\0")
        try:
            with open(file, "rb") as handle:
                data = handle.read(_MAX_FILE + 1)
            if len(data) <= _MAX_FILE:
                parser.read_string(data.decode("utf-8-sig"), source=str(file))
        except (OSError, ValueError, configparser.Error) as exc:      # ValueError: not UTF-8, a NUL in the name
            raise ArgumentError(f"cannot read the pad file {file}: {getattr(exc, 'strerror', None) or exc}") from exc
        if len(data) > _MAX_FILE:
            raise ArgumentError(f"pad file {file}: more than {_MAX_FILE} bytes")
        return cls._section(parser, file, name, nested=False)

    @classmethod
    def _section(cls, parser: configparser.ConfigParser, file: Union[str, os.PathLike], name: str,
                 nested: bool) -> "Thumb":
        if not parser.has_section(name):
            raise ArgumentError(f"pad file {file}: no [{name}] in it")
        where = f"pad file {file}, [{name}]:"
        fields: dict = {}
        for key, text in parser.items(name):
            if key not in _KEYS:
                raise ArgumentError(f"{where} unknown line {key!r}; known: {', '.join(_KEYS)}")
            if key == "cstick":
                if nested:
                    raise ArgumentError(f"{where} a C-stick's thumb cannot name a cstick")
                fields[key] = cls._section(parser, file, text, nested=True)
                continue
            words = [word for word in re.split(r"[\s,]+", text) if word]
            if len(words) != (2 if key == "rest" else 1) or not all(_WHOLE.match(word) for word in words):
                raise ArgumentError(f"{where} {key} must be {'two whole numbers' if key == 'rest' else 'a whole number'}, "
                                    f"got {text!r}")
            fields[key] = tuple(map(int, words)) if key == "rest" else int(words[0])
        try:
            return cls(**fields)
        except ArgumentError as exc:
            raise ArgumentError(f"{where} {exc}") from None


def _pull(x: int, y: int, reach: Optional[int]) -> Tuple[int, int]:
    """(x, y) pulled back to the circle of radius ``reach``, each side cut towards zero."""
    square = x * x + y * y
    if reach is None or square <= reach * reach:
        return x, y
    return (_signed(math.isqrt(x * x * reach * reach // square), x),
            _signed(math.isqrt(y * y * reach * reach // square), y))


def _averaged(now: int, last: int) -> int:
    """The mean of three reads one poll apart on the straight line from ``last`` to ``now``, the latest at ``now``: each
    read a whole unit (half away from zero), the mean cut towards zero, as the core does."""
    total = 0
    for polls_ago in (0, 1, 2):
        exact = now * _FRAME_TICKS - (now - last) * polls_ago * _POLL_TICKS
        total += _signed((2 * abs(exact) + _FRAME_TICKS) // (2 * _FRAME_TICKS), exact)
    return _signed(abs(total) // 3, total)


def _draw(seed: int, frame: int, axis: int, jitter: int) -> int:
    """A number in -jitter..jitter that depends on these arguments only."""
    if not jitter:
        return 0
    digest = hashlib.sha256(f"{seed}:{frame}:{axis}".encode("ascii")).digest()
    return int.from_bytes(digest[:8], "little") % (2 * jitter + 1) - jitter


def _side(position: int, jitter: int, limit: int) -> int:
    return max(-limit, min(limit, position + jitter))


def _place(thumb: Thumb, wanted: Tuple[int, int]) -> Tuple[int, int]:
    x, y = _pull(circle_units(wanted[0]), circle_units(wanted[1]), thumb.reach)
    return _side(x + thumb.rest[0], 0, CIRCLE_MAX), _side(y + thumb.rest[1], 0, CIRCLE_MAX)


def _circle(thumb: Thumb, wanted: Tuple[int, int], last: Optional[Tuple[int, int]], frame: int,
            exact_inputs: bool) -> Tuple[int, int]:
    x, y = _place(thumb, wanted)
    if exact_inputs and last is not None:       # without exact inputs the core averages; never both
        x, y = (_averaged(*pair) for pair in zip((x, y), _place(thumb, last)))
    return (circle_value(_side(x, _draw(thumb.seed, frame, 0, thumb.jitter), CIRCLE_MAX)),
            circle_value(_side(y, _draw(thumb.seed, frame, 1, thumb.jitter), CIRCLE_MAX)))


def _cstick(thumb: Thumb, wanted: Tuple[int, int], frame: int) -> Tuple[int, int]:
    x, y = _pull(cstick_units(wanted[0]), cstick_units(wanted[1]), thumb.reach)
    x, y = x + thumb.rest[0], y + thumb.rest[1]         # the core never averages the C-stick, so neither does a thumb
    return (cstick_value(_side(x, _draw(thumb.seed, frame, 2, thumb.jitter), CSTICK_MAX)),
            cstick_value(_side(y, _draw(thumb.seed, frame, 3, thumb.jitter), CSTICK_MAX)))


def bend(thumb: Optional[Thumb], records: "array[int]", held: Held, sent: Optional[Held], frame_total: int,
         frames: int, exact_inputs: bool, first_sent: bool = False) -> Tuple["array[int]", Optional[Held]]:
    """The records to send for the wanted records of one batch, and the sent state after its last frame.

    ``records`` is what ``inputs.fold(inputs, frames, held)`` gave: 15 ints a record, frames 1..``frames``. ``held`` is
    the *wanted* state before the batch. ``sent`` is the state the core holds from the frame before (None: nothing was
    bent yet, the core holds ``held`` and the first frame is not averaged). With exact inputs a frame's mean starts
    from the frame before's wanted position (reach and rest applied). ``first_sent``: ``sent`` was made for the batch's
    first frame (a debug stop, a step or a refusal left the guest in it): a stick that did not move keeps its sent
    position there.
    ``frame_total`` counts the frames before the batch: frame n draws its jitter for number ``frame_total + n``. A
    record comes out only for a frame whose sent state differs from the one before. With ``thumb`` None, ``records``
    and ``sent`` come back as they are. A batch cut in parts gives the same records when each part gets its own slice,
    ``held``, ``sent`` and ``frame_total``. ArgumentError when more than 1,000,000 records would come out."""
    if thumb is None:
        return records, sent
    step = _abi.AZH_INPUT_INTS
    wanted = held
    now = held if sent is None else sent
    out = array("i")
    at = count = 0
    for frame in range(1, frames + 1):
        last = None if sent is None and frame == 1 else (wanted.circle_x, wanted.circle_y)
        if at < len(records) and records[at] == frame:
            wanted = Held(*records[at + 1:at + step])
            at += step
        circle = _circle(thumb, (wanted.circle_x, wanted.circle_y), last, frame_total + frame, exact_inputs)
        cstick = (wanted.cstick_x, wanted.cstick_y)
        if thumb.cstick is not None:
            cstick = _cstick(thumb.cstick, cstick, frame_total + frame)
        if first_sent and frame == 1:
            if (wanted.circle_x, wanted.circle_y) == (held.circle_x, held.circle_y):
                circle = now.circle_x, now.circle_y
            if (wanted.cstick_x, wanted.cstick_y) == (held.cstick_x, held.cstick_y):
                cstick = now.cstick_x, now.cstick_y
        bent = replace(wanted, circle_x=circle[0], circle_y=circle[1], cstick_x=cstick[0], cstick_y=cstick[1])
        if bent == now:
            continue
        count += 1
        if count > _abi.AZH_MAX_INPUTS:
            raise ArgumentError(f"the thumb changes the input on more than {_abi.AZH_MAX_INPUTS} frames of this run, "
                                "the most one run can send; run fewer frames at a time")
        out.extend(bent.as_record(frame))
        now = bent
    return out, now
