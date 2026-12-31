"""The live-session step language (docs/plans/phase-10.md D7): ``press A 6; wait 30; shot`` compiled to the pieces of
one ``Emulator.run`` batch. Pure: no I/O, only the standard library and ``inputs``.

Steps are separated by ``;`` or a newline, ``#`` starts a comment, verbs and keys are case-insensitive and keys join
with ``+``. Frames are batch frames, 1-based.

| Step                  | Frames used | Items                                                              |
| ``press KEYS [N=6]``  | N + 1       | KEYS down at f, released at f+N (one release frame)                |
| ``hold KEYS N``       | N           | down at f, released at f+N (the next step's first frame)           |
| ``down KEYS``         | 0           | the held mask changes at f and stays; ``up KEYS`` / ``up all``     |
| ``touch X Y [N=4]``   | N + 1       | Touch at f, lifted at f+N                                          |
| ``drag X1 Y1 X2 Y2 N``| N + 2       | Touch at (X1,Y1) on f, a straight line to (X2,Y2) at f+N, lifted at f+N+1 |
| ``until FILE TEXT N`` | up to N     | runs until the SD FILE holds TEXT (checked every 30 frames), at most N; last step only |
| ``circle X Y N``      | N           | Circle at f, centred at f+N                                        |
| ``cstick X Y N``      | N           | C-stick at f, centred at f+N (ZL / ZR are keys: ``hold ZR 10``)    |
| ``combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`` | N | every given part at f; at f+N the touch lifts, the sticks centre, the keys return to the earlier mask |
| ``path circle X0 Y0 X1 Y1 [cstick ...] N`` | N | a straight line of stick values, one a frame; the sticks centre at f+N |
| ``path rows NAME CX,CY ...`` | one a row | the same from written values (``path @FILE`` is made into this by ``_stick``) |
| ``motion AX AY AZ GX GY GZ N`` | N  | Motion at f (accel in milli-g, gyro in milli-degrees per second), neutral at f+N |
| ``wait N``            | N           | none                                                               |
| ``shot``              | 0           | a shot of the last frame run so far                                |
"""
from __future__ import annotations

import os
import re
from pathlib import Path, PureWindowsPath
from dataclasses import dataclass, replace
from typing import List, Optional, Tuple

from ._stick import parse_row, short_steps, stick_items
from .errors import ArgumentError
from .inputs import (Buttons, CStick, Circle, Held, Item, Motion, Touch, check_circle, check_cstick, check_motion,
                     check_touch)

__all__ = ["Until", "Compiled", "compile_steps", "MAX_FRAMES", "MAX_STEPS", "MAX_SHOTS", "KEY_NAMES"]

MAX_FRAMES = 36_000
MAX_STEPS = 4_096
MAX_SHOTS = 64                  # AZH_MAX_SHOTS, counting the automatic last shot
DEFAULT_PRESS = 6
DEFAULT_TOUCH = 4
KEY_NAMES = ("A", "B", "X", "Y", "L", "R", "ZL", "ZR", "START", "SELECT", "UP", "DOWN", "LEFT", "RIGHT")
_INT = re.compile(r"^-?[0-9]+$")


@dataclass(frozen=True)
class Until:
    """The ``until FILE TEXT N`` step: stop when the SD file ``file`` holds ``text``, after at most ``frames`` frames."""

    file: str
    text: str
    frames: int


@dataclass(frozen=True)
class Compiled:
    """One ``do``, compiled.

    ``frames`` is the batch length (0 when the steps only change the held input), ``items`` the ``(batch_frame, item)``
    pairs for ``run(inputs=...)`` (a Buttons item is the whole mask), ``shots`` the batch frames to shoot (sorted,
    each 1..frames), ``shot_at_start`` is True when a ``shot`` came before any frame of this batch (the holder takes it
    with ``emu.shot``), ``trailing`` the held changes due at frame ``frames + 1``, which no item can carry (the holder
    applies them with ``set_input`` after the batch), ``steps`` the normalised text of each step and ``held_after`` the
    held input once everything, trailing included, has happened. ``until`` is the last step's stop rule, or None.
    """

    frames: int
    items: Tuple[Tuple[int, Item], ...]
    shots: Tuple[int, ...]
    shot_at_start: bool
    trailing: Tuple[Item, ...]
    steps: Tuple[str, ...]
    held_after: Held
    until: Optional[Until] = None


def _split(text: str) -> List[str]:
    """The non-empty steps of ``text``: ``#`` ends a line's content, ``;`` and a newline separate steps."""
    out: List[str] = []
    for line in text.replace("\r", "\n").split("\n"):
        for part in line.split("#", 1)[0].split(";"):
            part = part.strip()
            if part:
                out.append(part)
    return out


def _number(word: str, what: str, low: int = 1, high: Optional[int] = None) -> int:
    if not _INT.match(word):
        raise ArgumentError(f"{what} {word!r} is not a whole number")
    value = int(word)
    if value < low or (high is not None and value > high):
        raise ArgumentError(f"{what} {value} must be {low}.." + (str(high) if high is not None else "up"))
    return value


def _keys(word: str) -> int:
    """``A+B`` as a button mask; an unknown name is an error."""
    mask = 0
    for name in word.upper().split("+"):
        if name not in KEY_NAMES:
            raise ArgumentError(f"unknown key {name!r} (keys: {' '.join(KEY_NAMES)})")
        mask |= int(Buttons[name])
    return mask


def _arity(words: List[str], low: int, high: int, usage: str) -> None:
    if not low <= len(words) - 1 <= high:
        raise ArgumentError(f"{words[0].lower()} takes {usage}")


class _Builder:
    """The state of one compile: the frame cursor, the items so far and the held mask."""

    def __init__(self, held: Held) -> None:
        self.frame = 1                              # the next frame a step would use
        self.held = held
        self.items: List[Tuple[int, Item]] = []
        self.shots: List[int] = []
        self.shot_at_start = False
        self.until: Optional[Until] = None

    def mask(self, frame: int, mask: int) -> None:
        """The whole held button mask becomes ``mask`` at ``frame`` (nothing when it already is)."""
        if mask == self.held.buttons:
            return
        self.held = replace(self.held, buttons=mask)
        if self.items and self.items[-1][0] == frame and isinstance(self.items[-1][1], Buttons):
            self.items.pop()                        # two changes on one frame fold into the last one
        self.items.append((frame, Buttons(mask)))

    def touch(self, frame: int, item: Item) -> None:
        self.items.append((frame, item))

    def shoot(self) -> None:
        last = self.frame - 1
        if last == 0:
            self.shot_at_start = True
        elif last not in self.shots:
            self.shots.append(last)


def _step(build: _Builder, words: List[str]) -> int:
    """Apply one step; returns the frames it uses."""
    verb, frame = words[0].lower(), build.frame
    held = build.held
    if build.until is not None:
        raise ArgumentError("until must be the last step")
    if verb == "press":
        _arity(words, 1, 2, "KEYS [N]")
        keys = _keys(words[1])
        length = _number(words[2], "frame count") if len(words) > 2 else DEFAULT_PRESS
        build.mask(frame, held.buttons | keys)
        build.mask(frame + length, held.buttons)
        return length + 1
    if verb == "home":
        _arity(words, 0, 1, "[N]")
        length = _number(words[1], "frame count") if len(words) > 1 else DEFAULT_PRESS
        build.mask(frame, held.buttons | int(Buttons.HOME))
        build.mask(frame + length, held.buttons)
        return length + 1
    if verb == "hold":
        _arity(words, 2, 2, "KEYS N")
        keys = _keys(words[1])
        length = _number(words[2], "frame count")
        build.mask(frame, held.buttons | keys)
        build.mask(frame + length, held.buttons)
        return length
    if verb in ("down", "up"):
        _arity(words, 1, 1, "KEYS" + (" or all" if verb == "up" else ""))
        if verb == "up" and words[1].lower() == "all":
            build.mask(frame, 0)
        else:
            keys = _keys(words[1])
            build.mask(frame, held.buttons | keys if verb == "down" else held.buttons & ~keys)
        return 0
    if verb == "touch":
        _arity(words, 2, 3, "X Y [N]")
        x, y = (_number(words[i], name, 0) for i, name in ((1, "touch x"), (2, "touch y")))
        check_touch(x, y)
        length = _number(words[3], "frame count") if len(words) > 3 else DEFAULT_TOUCH
        build.touch(frame, Touch(x, y))
        build.touch(frame + length, Touch.up)
        return length + 1
    if verb == "drag":
        _arity(words, 5, 5, "X1 Y1 X2 Y2 N")
        x1, y1, x2, y2 = (_number(words[i], name, 0) for i, name in
                          ((1, "drag x1"), (2, "drag y1"), (3, "drag x2"), (4, "drag y2")))
        check_touch(x1, y1)
        check_touch(x2, y2)
        length = _number(words[5], "frame count")
        for step in range(length + 1):              # N + 1 points: the first is the start, the last the end
            build.touch(frame + step, Touch(_lerp(x1, x2, step, length), _lerp(y1, y2, step, length)))
        build.touch(frame + length + 1, Touch.up)
        return length + 2
    if verb == "until":
        if len(words) < 4:
            raise ArgumentError("until takes FILE TEXT N")
        name, text = words[1], " ".join(words[2:-1])
        # a leading slash too: Windows Python 3.13+ no longer calls "/a.txt" absolute
        if name[:1] in ("/", "\\") or PureWindowsPath(name).drive or os.path.isabs(name) or ".." in Path(name).parts:
            raise ArgumentError(f"until file {name!r} must be a relative path inside the SD folder, without '..'")
        if not 1 <= len(text.encode()) <= 255:
            raise ArgumentError("until text must be 1..255 bytes")
        length = _number(words[-1], "frame count")
        build.until = Until(name, text, length)
        return length
    if verb == "circle":
        _arity(words, 3, 3, "X Y N")
        x, y = (_number(words[i], name, -32767, 32767) for i, name in ((1, "circle x"), (2, "circle y")))
        check_circle(x, y)
        length = _number(words[3], "frame count")
        build.touch(frame, Circle(x, y))
        build.touch(frame + length, Circle(0, 0))
        return length
    if verb == "cstick":
        _arity(words, 3, 3, "X Y N")
        x, y = (_number(words[i], name, -32767, 32767) for i, name in ((1, "cstick x"), (2, "cstick y")))
        check_cstick(x, y)
        length = _number(words[3], "frame count")
        build.touch(frame, CStick(x, y))
        build.touch(frame + length, CStick(0, 0))
        return length
    if verb == "path":
        return _path(build, words)
    if verb == "combo":
        return _combo(build, words)
    if verb == "motion":
        _arity(words, 7, 7, "AX AY AZ GX GY GZ N")
        values = [_number(words[i], name, -10**9, 10**9) for i, name in
                  enumerate(("accel x", "accel y", "accel z", "gyro x", "gyro y", "gyro z"), 1)]
        length = _number(words[7], "frame count")
        build.touch(frame, check_motion(Motion(*values)))
        build.touch(frame + length, Motion())
        return length
    if verb == "wait":
        _arity(words, 1, 1, "N")
        return _number(words[1], "frame count")
    if verb == "shot":
        _arity(words, 0, 0, "no arguments")
        build.shoot()
        return 0
    raise ArgumentError(f"unknown step {words[0]!r} (press, home, hold, down, up, touch, drag, until, circle, cstick, combo, motion, wait, shot, path)")


_COMBO_USAGE = "[touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N"
_COMBO_ARGS = {"touch": 2, "circle": 2, "cstick": 2, "keys": 1}


def _combo_parts(words: List[str]) -> dict:
    """The tagged parts of a ``combo`` step (``words`` without the verb and the frame count), each at most once."""
    parts: dict = {}
    index = 0
    while index < len(words):
        tag = words[index].lower()
        if tag not in _COMBO_ARGS:
            raise ArgumentError(f"combo takes {_COMBO_USAGE}")
        if tag in parts:
            raise ArgumentError(f"combo: {tag} given twice")
        count = _COMBO_ARGS[tag]
        values = words[index + 1:index + 1 + count]
        if len(values) < count:
            raise ArgumentError(f"combo takes {_COMBO_USAGE}")
        parts[tag] = values
        index += 1 + count
    return parts


def _combo(build: _Builder, words: List[str]) -> int:
    """``combo``: every given part goes down on frame f and lets go on f + N; a part left out is not touched."""
    if len(words) < 3:
        raise ArgumentError(f"combo takes {_COMBO_USAGE}")
    frame, held = build.frame, build.held
    parts = _combo_parts(words[1:-1])
    if not parts:
        raise ArgumentError(f"combo takes {_COMBO_USAGE}")
    length = _number(words[-1], "frame count")
    if "keys" in parts:
        build.mask(frame, held.buttons | _keys(parts["keys"][0]))
    if "touch" in parts:
        x, y = (_number(parts["touch"][i], name, 0) for i, name in enumerate(("touch x", "touch y")))
        check_touch(x, y)
        build.touch(frame, Touch(x, y))
    for tag, make, check in (("circle", Circle, check_circle), ("cstick", CStick, check_cstick)):
        if tag in parts:
            x, y = (_number(parts[tag][i], f"{tag} {axis}", -32767, 32767) for i, axis in enumerate("xy"))
            check(x, y)
            build.touch(frame, make(x, y))
    if "keys" in parts:
        build.mask(frame + length, held.buttons)
    if "touch" in parts:
        build.touch(frame + length, Touch.up)
    for tag, make in (("circle", Circle), ("cstick", CStick)):
        if tag in parts:
            build.touch(frame + length, make(0, 0))
    return length


_PATH_USAGE = "path takes circle X0 Y0 X1 Y1 and/or cstick X0 Y0 X1 Y1, then N; or @FILE"
_STICKS = {"circle": (Circle, check_circle), "cstick": (CStick, check_cstick)}


def _path(build: _Builder, words: List[str]) -> int:
    """``path``: one stick value a frame from f, and the used sticks centre on f + N."""
    kind = words[1].lower() if len(words) > 1 else ""
    if kind.startswith("@"):
        raise ArgumentError("path @FILE is not possible here")
    tracks = _path_rows(words) if kind == "rows" else _path_lines(words)
    length = len(tracks[0][1])
    items: List[Tuple[int, Item]] = []
    for make, values in tracks:
        items += stick_items(values, build.frame, make)
        items.append((build.frame + length, make(0, 0)))
    for frame, item in sorted(items, key=lambda pair: pair[0]):
        build.touch(frame, item)
    return length


def _path_rows(words: List[str]) -> list:
    """The ``(stick, values)`` of ``path rows NAME CX,CY ...``."""
    if not 4 <= len(words) <= MAX_FRAMES + 3:
        raise ArgumentError(f"path rows takes NAME and 1..{MAX_FRAMES} rows")
    rows = [parse_row(word.split(",")) for word in words[3:]]
    if len({len(row) for row in rows}) != 1:
        raise ArgumentError("path rows: every row has the same number of values")
    return [(make, [(row[at], row[at + 1]) for row in rows])
            for at, make in zip(range(0, len(rows[0]), 2), (Circle, CStick))]


def _path_lines(words: List[str]) -> list:
    """The ``(stick, values)`` of ``path circle|cstick X0 Y0 X1 Y1 ... N``."""
    body = words[1:-1]
    if not body or len(body) % 5:
        raise ArgumentError(_PATH_USAGE)
    tags = [word.lower() for word in body[::5]]
    if len(set(tags)) != len(tags) or not set(tags) <= set(_STICKS):
        raise ArgumentError(_PATH_USAGE)
    length = _number(words[-1], "frame count", 1, MAX_FRAMES)
    tracks = []
    for at, tag in enumerate(tags):
        make, check = _STICKS[tag]
        x0, y0, x1, y1 = (_number(word, f"{tag} value", -32767, 32767) for word in body[at * 5 + 1:at * 5 + 5])
        check(x0, y0)
        check(x1, y1)
        values = [(x1, y1)] if length == 1 else \
            [(_lerp(x0, x1, step, length - 1), _lerp(y0, y1, step, length - 1)) for step in range(length)]
        tracks.append((make, values))
    return tracks


def _lerp(start: int, end: int, step: int, length: int) -> int:
    """``start`` to ``end`` in ``length`` steps, rounded half up; step 0 is ``start`` and step ``length`` is ``end``."""
    return (start * (length - step) + end * step + length // 2) // length


def _held_by(held: Held, items: List[Tuple[int, Item]]) -> Held:
    from .inputs import apply_item
    for _, item in items:
        held = apply_item(held, item, home=True)   # the holder refuses a HOME press without --home
    return held


def compile_steps(text: str, held: Optional[Held] = None, auto_shot: bool = True) -> Compiled:
    """Compile ``text`` for one batch that starts with ``held`` input already held (default: nothing).

    ``auto_shot`` adds a shot of the last frame, unless the last step shot that frame already. Raises ArgumentError
    ``step N: <reason>`` for a bad step, and for a limit passed (36,000 frames, 4,096 steps, 64 shots counting the
    automatic one); ``no steps`` for empty text.
    """
    steps = _split(text)
    if not steps:
        raise ArgumentError("no steps")
    start = Held() if held is None else held
    build = _Builder(start)
    used = 0
    done: List[str] = []
    for number, step in enumerate(steps, 1):
        if number > MAX_STEPS:
            raise ArgumentError(f"step {number}: more than {MAX_STEPS} steps")
        words = step.split()
        try:
            used += _step(build, words)
        except ArgumentError as exc:
            raise ArgumentError(f"step {number}: {exc}") from None
        if used > MAX_FRAMES:
            raise ArgumentError(f"step {number}: the steps run {used} frames, over the limit of {MAX_FRAMES}")
        build.frame = 1 + used
        done.append(short_steps(" ".join([words[0].lower(), *words[1:]])))
        if len(build.shots) + build.shot_at_start > MAX_SHOTS:
            raise ArgumentError(f"step {number}: more than {MAX_SHOTS} shots")
    frames = used
    if auto_shot and frames > 0 and frames not in build.shots:
        if len(build.shots) + build.shot_at_start + 1 > MAX_SHOTS:
            raise ArgumentError(f"step {len(steps)}: more than {MAX_SHOTS} shots (the automatic last shot counts)")
        build.shots.append(frames)
    inside = [pair for pair in build.items if pair[0] <= frames]
    trailing = tuple(item for frame, item in build.items if frame > frames)
    return Compiled(frames=frames, items=tuple(inside), shots=tuple(sorted(build.shots)),
                    shot_at_start=build.shot_at_start, trailing=trailing, steps=tuple(done),
                    held_after=_held_by(start, build.items), until=build.until)
