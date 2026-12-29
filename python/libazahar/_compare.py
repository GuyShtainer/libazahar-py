"""The rules that say whether two builds show the same thing (phase 42 section 3), on scenes of ``_scene``.

Pure functions: no emulator. The older build is ``old``, the newer ``new``.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from . import _screens
from ._scene import WINDOW, Look, Scene

DIFFER_FROM = 8         # of 255: two cells differ from this much on (the start check uses _screens' 32)
CELLS_ALLOWED = 3       # this many differing cells are still the same picture
MIDDLE = 4              # the picture of a look: this many frames before it, so a digest may match 4 frames either way
SHIFT_MAX = 30          # the start check looks for a shift of -SHIFT_MAX to +SHIFT_MAX frames
START_WINDOW = 30       # frames of the older build that are fitted
START_FRAMES = START_WINDOW + 2 * SHIFT_MAX      # frames both builds play without input for the start check


def _differs(a: _screens.Cells, b: _screens.Cells, differ_from: int) -> List[bool]:
    limit = differ_from * _screens.POINTS
    return [any(abs(a[i + c] - b[i + c]) >= limit for c in range(3)) for i in range(0, _screens.CELLS * 3, 3)]


def _still(frames: Sequence[_screens.Cells], differ_from: int) -> List[bool]:
    """Per cell: no frame differs there from the last one."""
    out = [True] * _screens.CELLS
    for cells in frames[:-1]:
        for index, moved in enumerate(_differs(cells, frames[-1], differ_from)):
            if moved:
                out[index] = False
    return out


def look_cells(old: Look, new: Look, differ_from: int = DIFFER_FROM,
               allowed: int = CELLS_ALLOWED) -> Tuple[int, ...]:
    """The cells that make these two looks different, or ``()``.

    Equal when the older build's picture (``MIDDLE`` frames before the look) is one of the newer build's frames; else
    the cells that hold still in both builds are compared, and up to ``allowed`` of them may differ."""
    at = max(len(old.digests) - 1 - MIDDLE, 0)
    if old.digests[at] in new.digests:
        return ()
    both = [a and b for a, b in zip(_still(old.cells, differ_from), _still(new.cells, differ_from))]
    at_new = max(len(new.cells) - 1 - MIDDLE, 0)
    found = tuple(index for index, (moved, still) in
                  enumerate(zip(_differs(old.cells[at], new.cells[at_new], differ_from), both)) if moved and still)
    return found if len(found) > allowed else ()


def piece_cells(old: Scene, new: Scene, differ_from: int = DIFFER_FROM,
                allowed: int = CELLS_ALLOWED) -> Optional[Tuple[int, Tuple[int, ...]]]:
    """``(look index, cells)`` of the first look of a difference, or None. A piece is different only when two looks in
    a row are, or the last one is; a run that ended in one build and not the other is different."""
    found = [look_cells(a, b, differ_from, allowed) for a, b in zip(old.looks, new.looks)]
    for index, cells in enumerate(found):
        if cells and (index + 1 == len(found) or found[index + 1]):
            return index, cells
    if old.ended != new.ended:
        return min(len(old.looks), len(new.looks)), ()
    return None


def start_shift(old: Look, new: Look) -> Optional[int]:
    """The start check, on one look of START_FRAMES frames without input from each build's place: the shift ``s`` in
    -SHIFT_MAX..SHIFT_MAX for which the newer build's frame ``t + s`` fits the older's frame ``t`` best, or None when
    even the best one differs in more than 10 % of the older build's still cells (``_screens.SAME_SHARE``).

    ``s`` > 0: the newer build is ``s`` frames behind (it shows the older one's picture ``s`` frames later), so the
    newer one waits ``s`` frames before its pieces; ``s`` < 0: the older one waits ``-s``."""
    first = SHIFT_MAX                           # index of the older build's first fitted frame
    window = range(first, first + START_WINDOW)
    still = _still([old.cells[t] for t in window], _screens.COLOUR_APART + 1)
    known: dict = {}

    def cells_apart(t: int, u: int) -> int:
        pair = (old.digests[t], new.digests[u])
        if pair not in known:
            moved = _screens.differ(old.cells[t], new.cells[u])
            known[pair] = sum(m and s for m, s in zip(moved, still))
        return known[pair]

    def score(shift: int) -> tuple:
        matches = sum(old.digests[t] == new.digests[t + shift] for t in window)
        return -matches, sum(cells_apart(t, t + shift) for t in window), abs(shift), shift

    matches, apart, _, shift = min(score(s) for s in range(-SHIFT_MAX, SHIFT_MAX + 1))
    share = apart / max(sum(still) * START_WINDOW, 1)
    return shift if share <= _screens.SAME_SHARE else None


def first_frame(old: Look, new: Look, differ_from: int = DIFFER_FROM,
                allowed: int = CELLS_ALLOWED) -> Optional[int]:
    """Two looks that kept every frame up to the same one: the first frame of the piece that differs, or None.

    The cells that hold still are those of the last ``WINDOW`` frames, as in the verdict."""
    still = [a and b for a, b in zip(_still(old.cells[-WINDOW:], differ_from), _still(new.cells[-WINDOW:], differ_from))]
    for index, (a, b) in enumerate(zip(old.cells, new.cells)):
        if old.digests[index] != new.digests[index] \
                and sum(m and s for m, s in zip(_differs(a, b, differ_from), still)) > allowed:
            return old.frame - len(old.digests) + 1 + index
    return None


def where(cells: Sequence[int]) -> str:
    """``"top screen, 14 cells, x 40-160, y 100-120"``, one part per screen."""
    parts = []
    for name, base, columns in (("top", 0, 20), ("bottom", 240, 16)):
        here = [c - base for c in cells if base <= c < base + columns * 12]
        if not here:
            continue
        xs, ys = [c % columns for c in here], [c // columns for c in here]
        size = _screens.CELL
        parts.append(f"{name} screen, {len(here)} cells, x {min(xs) * size}-{(max(xs) + 1) * size}, "
                     f"y {min(ys) * size}-{(max(ys) + 1) * size}")
    return "; ".join(parts)
