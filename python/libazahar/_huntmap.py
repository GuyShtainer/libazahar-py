"""``hunt --map``: the screens random play met, as ``map.png``, ``map.md`` and ``map.ini`` (docs/USING.md 10c, plan
docs/plans/phase-41.md section 9). Standard library only.

A session looks at its start and after every ``EVERY`` frames of moves. A look is two waits of 60 frames that are part of
the session's steps, with a picture each 20 frames, so the steps up to a look lead to exactly its last picture. Looking
never depends on what other sessions saw, and the looks are folded in session order: ``--copies`` changes nothing.
"""
from __future__ import annotations

import zlib
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, NamedTuple, Optional, Sequence, Tuple

from . import _screens, _sheet
from ._live_steps import compile_steps
from .images import _write_png_rows
from ._paths import write_whole
from .library import StateLibrary, _ini_text, _screen_prefix

__all__ = ["with_looks", "Looker", "Seen", "fold", "write_map"]

EVERY = 300                             # frames of moves between two looks
_HALF = ("wait 60", "wait 60")          # one look: three pictures, and three more 60 frames later
LOOK_FRAMES = 6 * _screens.LOOK_GAP     # what a look adds to a session
_TILE_W, _TILE_H, _LABEL, _GAP, _COLUMNS = 200, 240, 11, 6, 6
_EDGE = b"\x00\x00\x00\xff" * 40        # beside the bottom screen, as in a state's picture
FILES = ("map.png", "map.md", "map.ini")


class Mark(NamedTuple):
    frame: int                          # movie frame at which the look begins
    events: int                         # how many events of the session end with this look


def with_looks(events: Sequence[str]) -> Tuple[List[str], List[Mark]]:
    """``events`` with a look before the first one and after each that passes the next ``EVERY`` frames of moves."""
    out: List[str] = list(_HALF)
    marks = [Mark(0, len(out))]
    moved, frame, due = 0, LOOK_FRAMES, EVERY
    for event in events:
        length = compile_steps(event, auto_shot=False).frames
        out.append(event)
        moved, frame = moved + length, frame + length
        if moved >= due:
            out += _HALF
            marks.append(Mark(frame, len(out)))
            frame += LOOK_FRAMES
            due = (moved // EVERY + 1) * EVERY
    return out, marks


@dataclass(frozen=True)
class Seen:
    """One finished look: the two halves, the events that lead to its last picture, and that picture (compressed)."""

    first: _screens.Look
    second: _screens.Look
    events: int
    top: bytes
    bottom: bytes


class Looker:
    """Takes the pictures of one session's looks. The runner asks ``after(done)`` where to stop next."""

    def __init__(self, marks: Sequence[Mark]) -> None:
        self._due = {mark.frame + k * _screens.LOOK_GAP: (mark, k) for mark in marks for k in range(1, 7)}
        self._order = sorted(self._due)
        self._cells: List[_screens.Cells] = []
        self.seen: List[Seen] = []

    def after(self, done: int) -> Optional[int]:
        """The next movie frame with a picture, or None."""
        return next((frame for frame in self._order if frame > done), None)

    def see(self, done: int, screens: Any) -> None:
        """Take the picture ``screens()`` gives at movie frame ``done``, when one is due there."""
        if done not in self._due:
            return
        mark, k = self._due[done]
        top, bottom = (bytes(memoryview(screen)) for screen in screens())
        self._cells.append(_screens.cells(top, bottom))
        if k == 6:
            first, second = _screens.Look(tuple(self._cells[-6:-3])), _screens.Look(tuple(self._cells[-3:]))
            self.seen.append(Seen(first, second, mark.events, zlib.compress(top, 1), zlib.compress(bottom, 1)))
            self._cells.clear()


class Screen(NamedTuple):
    number: int
    state: str                          # the start state of the session that met it first
    session: int
    steps: Tuple[str, ...]              # from that state to the picture
    seen: Seen


def _in_order(sessions: Sequence[Any]) -> List[Any]:
    """Session order, whatever order they finished in."""
    return sorted(sessions, key=lambda session: session.number)


def fold(sessions: Sequence[Any]) -> Tuple[List[Screen], List[Tuple[str, Seen]]]:
    """``(screens, starts)``: every screen once, in the order of sessions and of their looks, and the picture of each
    start state. A look at a start is known and never a screen."""
    known: List[_screens.Look] = []
    screens: List[Screen] = []
    starts: dict = {}
    for session in _in_order(sessions):
        for index, seen in enumerate(session.looks):
            new = _screens.confirmed(seen.first, seen.second, known)
            if index == 0:
                starts.setdefault(session.state, seen)
            elif new:
                steps = tuple(step.strip() for event in session.events[:seen.events] for step in event.split(";"))
                screens.append(Screen(len(screens) + 1, session.state, session.number, steps, seen))
            if new:
                known.append(seen.first)
    return screens, list(starts.items())


def _tile(seen: Seen) -> List[bytes]:
    """Both screens of a look as they stand in a state's picture, half as large."""
    top, bottom = zlib.decompress(seen.top), zlib.decompress(seen.bottom)
    rows = [top[y * 1600:(y + 1) * 1600] for y in range(0, 240, 2)]
    rows += [_EDGE + bottom[y * 1280:(y + 1) * 1280] + _EDGE for y in range(0, 240, 2)]
    return [array("I", row)[::2].tobytes() for row in rows]


def _draw(cells: Sequence[Tuple[str, Seen]], path: Path) -> None:
    lines = -(-len(cells) // _COLUMNS) or 1
    width = _GAP + min(len(cells) or 1, _COLUMNS) * (_TILE_W + _GAP)
    height = _GAP + lines * (_LABEL + _TILE_H + _GAP)
    canvas = [bytearray(_sheet._BACK * width) for _ in range(height)]
    for at, (label, seen) in enumerate(cells):
        x = _GAP + at % _COLUMNS * (_TILE_W + _GAP)
        y = _GAP + at // _COLUMNS * (_LABEL + _TILE_H + _GAP)
        text = "".join(c if c in _sheet._FONT else "-" for c in label.upper())
        _sheet._write_text(canvas, x, y, text[:_TILE_W // _sheet._ADVANCE])
        for line, pixels in enumerate(_tile(seen)):
            canvas[y + _LABEL + line][x * 4:(x + _TILE_W) * 4] = pixels
    _write_png_rows(path, width, canvas)


def _text(app: str, names: Sequence[str], screens: Sequence[Screen], prefix: str, sessions: int) -> str:
    lines = ["# Map of screens", "", f"App: {app}", f"Screens: {len(screens)}, met in {sessions} session(s)",
             f"Start states: {', '.join(names)}", "",
             "A map of what random play met, not of the whole app. About half of its pictures can be the same room from",
             "another spot. The pictures are in map.png; they belong to the app's author.", "",
             "Make the state of one screen: `python -m libazahar states make map.ini NAME`", "",
             "| Screen | Name in map.ini | From state | Met in session | Steps |", "|---|---|---|---|---|"]
    lines += [f"| {s.number} | {prefix}screen{s.number} | {s.state} | {s.session} | {len(s.steps)} |" for s in screens]
    return "\n".join(lines) + "\n"


def write_map(lib: StateLibrary, names: Sequence[str], out: Path, sessions: Sequence[Any]) -> Tuple[int, List[str]]:
    """Write ``map.png``, ``map.md`` and ``map.ini`` of ``sessions`` into ``out``; ``names`` are the hunt's start
    states. Returns (screens, the paths ``map.ini`` had to take whole)."""
    screens, starts = fold(sessions)
    prefix = _screen_prefix(lib)
    entries = [(f"{prefix}screen{s.number}", s.state, s.steps, f"screen {s.number}") for s in screens]
    ini, whole = _ini_text(lib, names, out, entries)
    cells = [(f"start {name}", seen) for name, seen in starts]
    cells += [(f"{prefix}screen {s.number}", s.seen) for s in screens]
    _draw(cells, out / "map.png")
    write_whole(out / "map.md", _text(lib.app.name, names, screens, prefix, len(sessions)).encode("utf-8"))
    write_whole(out / "map.ini", ini.encode("utf-8"))
    return len(screens), whole
