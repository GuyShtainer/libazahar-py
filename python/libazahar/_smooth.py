"""A number for smooth motion: how even are the steps of a scrolling picture (docs/plans/phase-61.md section 5.4).

It judges the pictures the emulator made. It does not say that a console draws them in time. Standard library only, no
clock, no emulator class: the live cutter and the reader of our own recordings feed the same code.

What the wiring calls (``Emulator.smooth``, ``live smooth``, the command table)
---------------------------------------------------------------------------
``start(emu, box, small=None, max_shift=16) -> Smoothing``
    Attaches the cutter. ``box`` and ``small`` are (x, y, width, height) on the top screen. Refuses, with our errors,
    a closed emulator, a call inside a callback, a picture factor record() refuses and a Wireless link.
``Smoothing``
    A context manager. ``result`` (a :class:`Result`, any time, also while running), ``stop()`` (safe twice).
    ``with emu.smooth(...) as s:`` needs nothing more than ``return _smooth.start(self, ...)``.
``Result``
    ``rows`` (of :class:`Row`, one per new picture), ``jump``, ``jump_frame``, ``mean`` (pixels a frame), ``holds``
    ({frames held: how often}), ``untold`` ({reason: rows}), ``check(limit, holds=None) -> Check``, ``to_dict()``.
``Check``
    ``answer`` ("pass", "fail" or "cannot tell"), ``reasons`` (tuple of str); ``str()`` is the answer's line.
``Analysis``
    The same without an emulator: ``feed(frame, top_rgba, frames=1)``, ``changed()``, ``result``.

The sign of a shift: the picture now at (x, y) was at (x - dx, y - dy) before.
"""
from __future__ import annotations

import dataclasses
import math
import operator
from collections import Counter
from operator import mul, sub
from pathlib import Path
from statistics import median
from typing import TYPE_CHECKING, Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

from . import _abi, _split
from ._apng import ApngReader
from ._client import Wait
from .errors import ArgumentError, HostError

if TYPE_CHECKING:
    from .emulator import Emulator
    from .results import RunResult

__all__ = ["Analysis", "Check", "Result", "Row", "Smoothing", "SmoothCutter", "start", "analyse_file", "raw_shot", "drop_shot"]

SCREEN_W, SCREEN_H = 400, 240
TOP_BYTES = SCREEN_W * SCREEN_H * 4

# ---- the constants step 0 fixed (plan section 6); none of them is the caller's to change but MAX_SHIFT ----
MAX_SHIFT = 16        # how far a shift is searched, pixels; one at the end of the search is a cut, so up to 15 is told
MAX_MAX_SHIFT = 32    # the largest a caller may ask for
FLAT_STD = 1.5        # a tile whose row or column means vary less than this (grey levels) has nothing to match
CUT_LIMIT = 0.5       # best fit left over, as a share of the profile's variance, above which the tile is another scene
SMALL_CUT_LIMIT = 0.2  # ... and the small box's: it is one tile that nothing outvotes, so it says None sooner
REPEAT_FACTOR = 1.5   # a second fit within best * factor + add of the best one is a repeating pattern ...
REPEAT_ADD = 0.02
REPEAT_AWAY = 2       # ... if it is further than this many pixels from the best one
STILL_PX = 0.25       # layers: a tile that moved at most this far stands still
MOVE_PX = 1.0         # layers: a tile that moved further than this moves
MIN_TOLD = 4          # fewer tiles with a shift than this: the row has no number
REST_FRAMES = 20      # a picture held longer than this rests; the start after it is not a jump
UNTOLD_SHARE = 10     # check: more than one row in this many without a number is "cannot tell"
TILES_X, TILES_Y = 4, 3
MIN_TILE = 8          # a tile or a small box narrower than this has no room to be searched

CUT_KINDS = ("load", "raw_load", "reset")      # the changes after which the picture is another past
ADVICE = {"flat": "put the box on something with a pattern", "layers": "choose a smaller box, on one layer",
          "repeats": "put the box on something that does not repeat"}   # what to do about rows without a number


# ---- arguments ----
def _whole(value: object, message: str) -> int:
    if isinstance(value, bool):
        raise ArgumentError(message)
    try:
        return operator.index(value)       # type: ignore[arg-type]
    except TypeError:
        raise ArgumentError(message) from None


def _rectangle(value: object, name: str, least_w: int, least_h: int) -> Tuple[int, int, int, int]:
    message = f"{name} must be four whole numbers x, y, width, height on the {SCREEN_W}x{SCREEN_H} top screen"
    try:
        parts = tuple(value)               # type: ignore[arg-type]
    except TypeError:
        raise ArgumentError(f"{message}, got {value!r}") from None
    if len(parts) != 4:
        raise ArgumentError(f"{message}, got {value!r}")
    x, y, w, h = (_whole(part, f"{message}, got {value!r}") for part in parts)
    if x < 0 or y < 0 or w < 1 or h < 1 or x + w > SCREEN_W or y + h > SCREEN_H:
        raise ArgumentError(f"{message}, got {value!r}")
    if w < least_w or h < least_h:
        raise ArgumentError(f"{name} must be at least {least_w} wide and {least_h} high, got {w}x{h}")
    return x, y, w, h


def _max_shift(value: object) -> int:
    message = f"max_shift must be a whole number 1..{MAX_MAX_SHIFT}, got {value!r}"
    number = _whole(value, message)
    if not 1 <= number <= MAX_MAX_SHIFT:
        raise ArgumentError(message)
    return number


# ---- the matcher ----
class _Tile:
    """One rectangle of the picture's green values, with the small box's pixels left out."""

    def __init__(self, x0: int, y0: int, x1: int, y1: int, hole: Optional[Tuple[int, int, int, int]]) -> None:
        hx0, hy0, hx1, hy1 = hole if hole else (0, 0, 0, 0)
        self._rows: List[List[slice]] = []
        self._cols: List[List[slice]] = []
        for y in range(y0, y1):
            left, right = max(x0, hx0), min(x1, hx1)
            parts = [(x0, left), (right, x1)] if hy0 <= y < hy1 and left < right else [(x0, x1)]
            self._rows.append([slice(y * SCREEN_W + a, y * SCREEN_W + b) for a, b in parts if b > a])
        for x in range(x0, x1):
            top, bottom = max(y0, hy0), min(y1, hy1)
            parts = [(y0, top), (bottom, y1)] if hx0 <= x < hx1 and top < bottom else [(y0, y1)]
            self._cols.append([slice(a * SCREEN_W + x, b * SCREEN_W + x, SCREEN_W) for a, b in parts if b > a])

    @staticmethod
    def _profile(picture: bytes, lines: List[List[slice]]) -> List[float]:
        out: List[float] = []
        last = 0.0
        for parts in lines:
            total = count = 0
            for part in parts:
                piece = picture[part]
                total += sum(piece)
                count += len(piece)
            last = total / count if count else last     # a line wholly in the hole repeats its neighbour
            out.append(last)
        return out

    def profiles(self, picture: bytes) -> Tuple[List[float], List[float]]:
        """(mean of every column, mean of every row)."""
        return self._profile(picture, self._cols), self._profile(picture, self._rows)

    def equal(self, first: bytes, second: bytes) -> bool:
        return all(first[part] == second[part] for parts in self._rows for part in parts)


def _variance(profile: Sequence[float]) -> float:
    mean = sum(profile) / len(profile)
    return sum((value - mean) ** 2 for value in profile) / len(profile)


def _match_axis(previous: List[float], current: List[float], max_shift: int,
                cut_limit: float = CUT_LIMIT) -> Tuple[Optional[float], Optional[str]]:
    """(shift in pixels, to a quarter, None) or (None, "flat" | "cut" | "repeats") for one tile and one axis."""
    size = len(current)
    variance = _variance(current)
    if variance < FLAT_STD ** 2:
        return None, "flat"
    reach = min(max_shift, size // 2)
    costs = []
    for shift in range(-reach, reach + 1):
        low, high = max(0, shift), min(size, size + shift)
        diff = list(map(sub, current[low:high], previous[low - shift:high - shift]))
        offset = sum(diff) / len(diff)                  # an even change of light does no harm
        costs.append((sum(map(mul, diff, diff)) / len(diff) - offset * offset) / variance)
    best = min(range(len(costs)), key=lambda i: (costs[i], abs(i - reach)))
    if costs[best] > cut_limit or best in (0, len(costs) - 1):     # at the end of the search: further than we looked
        return None, "cut"
    limit = max(costs[best], 0.0) * REPEAT_FACTOR + REPEAT_ADD
    for i, cost in enumerate(costs):
        if abs(i - best) > REPEAT_AWAY and cost <= limit and cost <= costs[max(i - 1, 0)] \
                and cost <= costs[min(i + 1, len(costs) - 1)]:
            return None, "repeats"
    before, at, after = costs[best - 1], costs[best], costs[best + 1]
    curve = before - 2 * at + after
    part = (before - after) / (2 * curve) if curve > 0 else 0.0
    part = max(-0.5, min(0.5, part))
    return round((best - reach + part) * 4) / 4, None


class Row(NamedTuple):
    """One new picture. ``held``: frames the picture before it was on. ``dx, dy``: the middle shift of the told tiles,
    ``spread`` (least dx, most dx, least dy, most dy), ``speed`` pixels a frame (x, y), ``jump`` how much the tiles'
    own speed changed. ``why`` names the reason there is no number (flat, repeats, cut, layers), and then ``groups``
    holds, for layers, ((still tiles, (dx, dy)), (moving tiles, (dx, dy))). ``rested``: the picture before rested.
    ``whole``: ``held`` was seen from its start, so it counts and a speed can be told. ``stretch``: rows of one unbroken
    motion have one number. ``own``: a cut of our own making (``load_state``, ``back``,
    ``reset``, frames that ran unseen): ``check`` does not count it as a row without a number."""

    frame: int
    held: int
    dx: Optional[float]
    dy: Optional[float]
    spread: Optional[Tuple[float, float, float, float]]
    speed: Optional[Tuple[float, float]]
    jump: Optional[float]
    small_dx: Optional[float]
    small_dy: Optional[float]
    why: Optional[str]
    groups: Optional[Tuple[Tuple[int, Tuple[float, float]], ...]] = None
    rested: bool = False
    whole: bool = True
    stretch: int = 0
    own: bool = False


class Check(NamedTuple):
    answer: str                     # "pass", "fail" or "cannot tell"
    reasons: Tuple[str, ...]

    def __str__(self) -> str:
        return "; ".join((self.answer, *self.reasons))


class Result(NamedTuple):
    """The rows of one film and what they add up to. ``every``: frames per picture of a recording; None when unknown
    (live films take one a frame and pass 1). ``max_shift`` and ``half_tile`` (half the smallest tile's width and
    height) bound the step this look could tell."""

    rows: Tuple[Row, ...]
    every: Optional[int] = 1
    max_shift: int = MAX_SHIFT
    half_tile: Tuple[int, int] = (MAX_MAX_SHIFT, MAX_MAX_SHIFT)

    @property
    def jump(self) -> Optional[float]:
        told = [row.jump for row in self.rows if row.jump is not None]
        return max(told) if told else None

    @property
    def jump_frame(self) -> Optional[int]:
        worst = self.jump
        return None if worst is None else next(row.frame for row in self.rows if row.jump == worst)

    @property
    def mean(self) -> Optional[float]:
        """The told distance divided by the frames it took."""
        told = [row for row in self.rows if row.speed is not None]
        if not told:
            return None
        return sum(math.hypot(row.dx, row.dy) for row in told) / sum(row.held for row in told)

    @property
    def holds(self) -> Dict[int, int]:
        return dict(sorted(Counter(row.held for row in self.rows if row.whole).items()))

    @property
    def untold(self) -> Dict[str, int]:
        return dict(sorted(Counter(row.why for row in self.rows if row.why is not None).items()))

    def check(self, limit: float, holds: Optional[int] = None) -> Check:
        """``limit``: the largest jump allowed, pixels a frame. ``holds``: how far the longest and shortest hold of one
        stretch may differ; without it the holds are not judged, and the answer names them. Every answer names the
        rests and our own cuts."""
        message = f"limit must be a number 0 or more, got {limit!r}"
        if isinstance(limit, bool) or not isinstance(limit, (int, float)) or not limit >= 0:
            raise ArgumentError(message)
        if holds is not None:
            text = f"holds must be a whole number 0 or more, got {holds!r}"
            holds = _whole(holds, text)
            if holds < 0:
                raise ArgumentError(text)
        over = []
        if self.jump is not None and self.jump > limit:
            over.append(f"jump {self.jump:g} at frame {self.jump_frame} is over {limit:g}")
        seen = list(self.holds)
        if holds is None:
            note = [f"held {seen[0]} to {seen[-1]} frames"] if seen else []
        else:
            note = []
            stretches: Dict[int, List[int]] = {}
            for row in self.rows:
                if row.whole:
                    stretches.setdefault(row.stretch, []).append(row.held)
            worst = max(stretches.values(), key=lambda held: max(held) - min(held), default=[0])
            if max(worst) - min(worst) > holds:
                over.append(f"holds of {min(worst)} to {max(worst)} frames differ by more than {holds}")
        rests = [row.frame for row in self.rows if row.rested]
        if rests:
            times = f"{len(rests)} times, first" if len(rests) > 1 else "1 time,"
            note.append(f"rested {times} before frame {rests[0]}")
        own = [row.frame for row in self.rows if row.own]
        if own:
            note.append(f"not judged at a load, a reset or unseen frames ({len(own)}, first at frame {own[0]})")
        if over:
            return Check("fail", (*over, *note))
        judged = [row for row in self.rows if not row.own]     # our own cut is no failure to measure
        untold = Counter(row.why for row in judged if row.why is not None)
        why_not = self._why_not(judged, untold)
        if why_not is not None:
            return Check("cannot tell", (why_not, *note))
        if untold:
            note.append("no number for: " + ", ".join(f"{why} {count}" for why, count in sorted(untold.items())))
        return Check("pass", tuple(note))

    def _why_not(self, judged: List[Row], untold: Dict[str, int]) -> Optional[str]:
        """Why these rows cannot pass, with what to do about it; None when they can."""
        cuts = [row.frame for row in judged if row.why == "cut"]
        if cuts:                        # any one of them may be the worst jerk of all
            across, down = (min(self.max_shift, half) - 1 for half in self.half_tile)
            reach = f"{across} pixels" if across == down else f"{across} pixels sideways or {down} up and down"
            if self.max_shift >= min(self.half_tile):
                advice = "use a larger box, or judge one scene at a time"
            else:
                advice = "raise max_shift" if self.max_shift < MAX_MAX_SHIFT else "judge one scene at a time"
            more = f" ({len(cuts)} such rows)" if len(cuts) > 1 else ""
            return f"frame {cuts[0]}: another scene, or a step too large to tell (at most {reach} here){more}: {advice}"
        count = sum(untold.values())
        if count * UNTOLD_SHARE > len(judged):
            why = max(sorted(untold), key=untold.__getitem__)
            return f"{count} of {len(judged)} rows have no number, most are {why}: {ADVICE[why]}"
        if self.rows and not judged:
            return "no row to judge: only our own loads, resets and unseen frames"
        if not any(row.dx or row.dy for row in self.rows):
            return "nothing moved"
        return "nothing moved long enough to tell a jump" if self.jump is None else None

    def to_dict(self) -> Dict[str, Any]:
        return {"rows": [row._asdict() for row in self.rows], "jump": self.jump, "jump_frame": self.jump_frame,
                "mean": self.mean, "holds": self.holds, "untold": self.untold, "every": self.every}


class Analysis:
    """Rows from pictures: the state between two of them. Feed it (frame number, raw top picture) in order."""

    def __init__(self, box: object, small: object = None, max_shift: object = MAX_SHIFT) -> None:
        x, y, w, h = _rectangle(box, "box", TILES_X * MIN_TILE, TILES_Y * MIN_TILE)
        hole = None
        if small is not None:
            sx, sy, sw, sh = _rectangle(small, "small", MIN_TILE, MIN_TILE)
            hole = (sx, sy, sx + sw, sy + sh)
        self._max_shift = _max_shift(max_shift)
        self._half_tile = (w // TILES_X // 2, h // TILES_Y // 2)
        self._tiles = [_Tile(x + w * i // TILES_X, y + h * j // TILES_Y,
                             x + w * (i + 1) // TILES_X, y + h * (j + 1) // TILES_Y, hole)
                       for j in range(TILES_Y) for i in range(TILES_X)]
        self._small = None if hole is None else _Tile(*hole, None)
        self._rows: List[Row] = []
        self._picture: Optional[bytes] = None       # the green values of the frame before
        self._profiles: List[Tuple[List[float], List[float]]] = []
        self._speeds: Optional[List[Optional[Tuple[float, float]]]] = None   # per tile, of the last row
        self._frame = 0                             # the last frame fed
        self._held = 0                              # frames the picture has been on
        self._whole = False                         # ... and whether we saw it appear
        self._changed = False
        self._stretch = 0

    @property
    def result(self) -> Result:
        return Result(tuple(self._rows), max_shift=self._max_shift, half_tile=self._half_tile)

    def changed(self) -> None:
        """A load, back or reset happened: the next picture is from another past."""
        self._changed = self._picture is not None

    def feed(self, frame: int, picture: bytes, frames: int = 1) -> Optional[Row]:
        """``picture`` (the top screen, 400x240 RGBA) is on from ``frame`` for ``frames`` frames. Returns the row when
        it is a new picture. The same frame number again is ignored; a gap in the numbers is a cut."""
        if len(picture) != TOP_BYTES:
            raise ArgumentError(f"a picture is the raw top screen, {TOP_BYTES} bytes, got {len(picture)}")
        if frames < 1:
            raise ArgumentError("a picture is on for at least one frame")
        if self._picture is not None and not self._changed and frame == self._frame:
            return None
        green = bytes(picture[1::4])
        row = None
        if self._picture is None:
            self._restart(green)
        elif self._changed or frame != self._frame + 1:
            row = self._cut_row(frame)
            self._restart(green)
        elif green == self._picture:
            self._held += 1
        else:
            row = self._compare(frame, green)
        if row is not None:
            self._rows.append(row)
        self._frame = frame + frames - 1
        self._held += frames - 1
        return row

    def _restart(self, green: bytes) -> None:
        """``green`` is the first picture of a film, or of what follows a load."""
        self._picture, self._profiles = green, [tile.profiles(green) for tile in self._tiles]
        self._speeds, self._held, self._whole, self._changed = None, 1, False, False

    def _cut_row(self, frame: int) -> Row:
        """A load, a back, a reset or frames that ran unseen: always our own doing."""
        row = Row(frame, self._held, None, None, None, None, None, None, None, "cut", whole=False,
                  stretch=self._stretch, own=True)
        self._stretch += 1
        return row

    def _compare(self, frame: int, green: bytes) -> Optional[Row]:
        """The row of a new picture, or None when the picture before is still held."""
        profiles = [tile.profiles(green) for tile in self._tiles]
        shifts: List[Optional[Tuple[float, float]]] = []
        reasons: List[str] = []
        still: List[bool] = []
        for tile, before, now in zip(self._tiles, self._profiles, profiles):
            equal = tile.equal(self._picture, green)
            shift, reason = None, None
            if equal:
                if any(_variance(profile) < FLAT_STD ** 2 for profile in now):
                    reason = "flat"
                else:
                    shift = (0.0, 0.0)
            else:
                dx, why_x = _match_axis(before[0], now[0], self._max_shift)
                dy, why_y = _match_axis(before[1], now[1], self._max_shift)
                reason = why_x or why_y
                shift = None if reason else (dx, dy)
            shifts.append(shift)
            if reason:
                reasons.append(reason)
            still.append(equal or (shift == (0.0, 0.0) and before == now))
        previous, self._picture, self._profiles = self._picture, green, profiles
        told = [i for i, shift in enumerate(shifts) if shift is not None]
        lost = reasons.count("cut")                 # as many as are told: those few must not speak for the picture
        lost = lost if lost >= max(MIN_TOLD, len(told)) else 0
        judged = told or range(len(shifts))
        if not lost and 2 * sum(still[i] for i in judged) > len(judged):
            self._held += 1
            return None
        held, rested, whole = self._held, self._held > REST_FRAMES, self._whole and self._held <= REST_FRAMES
        self._held, self._whole = 1, True
        if rested:
            self._stretch += 1
        row = self._row(frame, held, shifts, [] if lost else told, ["cut"] if lost else reasons, previous, green,
                        whole)._replace(
            rested=rested, whole=whole, stretch=self._stretch)
        if row.why == "cut":                        # another scene: what follows is a motion of its own
            self._stretch += 1
        return row

    def _row(self, frame: int, held: int, shifts: List[Optional[Tuple[float, float]]], told: List[int],
             reasons: List[str], previous: bytes, green: bytes, whole: bool) -> Row:
        small_dx = small_dy = None
        if self._small is not None and self._small.equal(previous, green):
            small_dx = small_dy = 0.0               # not one pixel changed: it stayed, textured or not
        elif self._small is not None:
            old, new = self._small.profiles(previous), self._small.profiles(green)
            small_dx = _match_axis(old[0], new[0], self._max_shift, SMALL_CUT_LIMIT)[0]
            small_dy = _match_axis(old[1], new[1], self._max_shift, SMALL_CUT_LIMIT)[0]
        row = Row(frame, held, None, None, None, None, None, small_dx, small_dy, None)
        before, self._speeds = self._speeds, None
        if len(told) < MIN_TOLD:
            return row._replace(why=max(sorted(set(reasons)), key=reasons.count))
        lengths = {i: math.hypot(*shifts[i]) for i in told}
        standing = [i for i in told if lengths[i] <= STILL_PX]
        moving = [i for i in told if lengths[i] > MOVE_PX]
        if 3 * len(standing) >= len(told) and 3 * len(moving) >= len(told):
            groups = tuple((len(group), (median(shifts[i][0] for i in group), median(shifts[i][1] for i in group)))
                           for group in (standing, moving))
            return row._replace(why="layers", groups=groups)
        xs, ys = [shifts[i][0] for i in told], [shifts[i][1] for i in told]
        row = row._replace(dx=median(xs), dy=median(ys), spread=(min(xs), max(xs), min(ys), max(ys)))
        if not whole:                               # we did not see it appear: no speed, and no jump next time
            return row
        speeds = [None if shift is None else (shift[0] / held, shift[1] / held) for shift in shifts]
        self._speeds = speeds
        row = row._replace(speed=(median(speeds[i][0] for i in told), median(speeds[i][1] for i in told)))
        if before is None:
            return row
        both = [i for i in told if before[i] is not None]
        if len(both) < MIN_TOLD:
            return row
        return row._replace(jump=median(math.hypot(speeds[i][0] - before[i][0], speeds[i][1] - before[i][1])
                                        for i in both))


# ---- one raw picture of one cut, for the recorder and for us ----
def raw_shot(emu: "Emulator", reuse: bool = True) -> Any:
    """The host map holding the raw pixels of the frame the guest is at. With ``reuse``, a picture another cutter took
    of this frame serves and no ``shot`` is asked for (the recorder, which cuts first, always asks). :func:`drop_shot`
    forgets it, as the same frame number can come again after a load."""
    client = emu._client
    hostmap = client.host_map()
    taken = getattr(emu, "_shot_frame", None)
    if not reuse or taken is None or hostmap is None or hostmap.px_frame() != taken or hostmap.frame_total() != taken:
        client.request("shot", (_abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_RAW, None), Wait(total=emu.timeout))
        hostmap = client.host_map()
        if hostmap is None or hostmap.px_frame() != hostmap.frame_total():
            raise client.annotate(HostError("the map's pixel frame does not match frame_total after a raw shot"))
        emu._shot_frame = hostmap.frame_total()
    return hostmap


def drop_shot(emu: "Emulator") -> None:
    emu._shot_frame = None


# ---- the live side ----
class SmoothCutter(_split.Cutter):
    """Looks at the top screen after every frame. Order 11: right after a recorder, so both see one picture."""

    order = 11

    def __init__(self, emu: "Emulator", analysis: Analysis) -> None:
        self.done = False
        self._emu, self.analysis = emu, analysis
        drop_shot(emu)                              # a load before we were attached told us nothing

    def next_cut(self, frame: int) -> int:
        return _split.NEVER if self.done else frame + 1

    def at_cut(self, frame: int, stopped: bool) -> None:
        if not self.done:
            self.analysis.feed(frame, bytes(raw_shot(self._emu).pixels(_abi.AZH_SCREEN_TOP)))

    def changed(self, kind: str, args: tuple) -> None:
        drop_shot(self._emu)
        if kind in CUT_KINDS:
            self.analysis.changed()

    def run_ended(self, result: "Optional[RunResult]", samples: Any, rate: int) -> None:
        if self._emu._client.closed:                # the worker died: nothing more will come
            self.finish()

    def emulator_closing(self) -> None:
        self.finish()

    def finish(self) -> None:
        if not self.done:
            self.done = True
            _split.detach(self._emu, self)


class Smoothing:
    """A running look at the motion. ``result`` at any time; ``stop()``, or leaving the ``with`` block, ends it."""

    def __init__(self, cutter: SmoothCutter) -> None:
        self._cutter = cutter

    @property
    def result(self) -> Result:
        return self._cutter.analysis.result

    def stop(self) -> None:
        _split.refuse_in_callback(self._cutter._emu, "Smoothing.stop")
        self._cutter.finish()

    def __enter__(self) -> "Smoothing":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self._cutter.finish()


def start(emu: "Emulator", box: object, small: object = None, max_shift: object = MAX_SHIFT) -> Smoothing:
    """``Emulator.smooth``."""
    from ._record import check_resolution           # _record imports the emulator class; here there is one
    emu._live()
    _split.refuse_in_callback(emu, "smooth")
    check_resolution(getattr(emu, "_option_pairs", ()), "smooth")
    cutter = SmoothCutter(emu, Analysis(box, small, max_shift))
    _split.attach(emu, cutter)                      # refuses a copy in a Wireless link
    return Smoothing(cutter)


# ---- our own recordings ----
def analyse_file(path: Path, box: object, small: object = None, max_shift: object = MAX_SHIFT) -> Result:
    """The rows of an animated PNG that ``record`` wrote; of a film of both screens the upper one is used."""
    analysis = Analysis(box, small, max_shift)
    with ApngReader(path) as film:
        if film.size == (320, SCREEN_H):
            raise ArgumentError(f"{path} holds the bottom screen only: smooth needs the top screen")
        if film.size not in ((SCREEN_W, SCREEN_H), (SCREEN_W, 2 * SCREEN_H)):
            stereo = " (side by side stereo cannot be read)" if film.size[0] == 2 * SCREEN_W else ""
            raise ArgumentError(f"{path} is {film.size[0]}x{film.size[1]}, not a recording of the top screen{stereo}")
        frame = 1
        for units, pixels in film:
            analysis.feed(frame, pixels[:TOP_BYTES], units)
            frame += units
        every = film.every
    return analysis.result._replace(every=every)
