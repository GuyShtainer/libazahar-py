"""Where two builds show other pictures (phase 42 section 3), on scenes of ``_scene``. No verdict: gate G2 missed
(docs/research/hunt-trial.md), so a difference found here is something to look at.

Pure functions: no emulator. The older build is ``old``, the newer ``new``.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from . import _screens
from ._scene import WINDOW, Look, Scene

DIFFER_FROM = 8         # of 255: two cells differ from this much on (the start check uses _screens' 32)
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


def look_cells(old: Look, new: Look, differ_from: int = DIFFER_FROM) -> Tuple[int, ...]:
    """The cells that differ between these two looks, or ``()``.

    None do when the older build's picture (``MIDDLE`` frames before the look) is one of the newer build's last
    ``WINDOW`` frames; else the cells that hold still in both builds are compared."""
    old_digests, new_digests = old.digests[-WINDOW:], new.digests[-WINDOW:]
    at = max(len(old_digests) - 1 - MIDDLE, 0)
    if old_digests[at] in new_digests:
        return ()
    old_cells, new_cells = old.cells[-WINDOW:], new.cells[-WINDOW:]
    both = [a and b for a, b in zip(_still(old_cells, differ_from), _still(new_cells, differ_from))]
    at_new = max(len(new_cells) - 1 - MIDDLE, 0)
    return tuple(index for index, (moved, still) in
                 enumerate(zip(_differs(old_cells[at], new_cells[at_new], differ_from), both)) if moved and still)


def moving_cells(old: Look, new: Look, differ_from: int = DIFFER_FROM) -> int:
    """How many cells :func:`look_cells` could not compare: 0 when the pictures are equal, else those that do not hold
    still in both builds."""
    old_digests, new_digests = old.digests[-WINDOW:], new.digests[-WINDOW:]
    if old_digests[max(len(old_digests) - 1 - MIDDLE, 0)] in new_digests:
        return 0
    return sum(not (a and b) for a, b in zip(_still(old.cells[-WINDOW:], differ_from),
                                             _still(new.cells[-WINDOW:], differ_from)))


def most(old: Scene, new: Scene) -> Tuple[int, Tuple[int, ...]]:
    """``(look index, cells)`` of the look where most cells differ (the first of equals; the last look when none
    does)."""
    found = [look_cells(a, b) for a, b in zip(old.looks, new.looks)]
    if not any(found):
        return len(found) - 1, ()
    index = max(range(len(found)), key=lambda i: (len(found[i]), -i))
    return index, found[index]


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


def first_frame(old: Look, new: Look, differ_from: int = DIFFER_FROM) -> Optional[int]:
    """Two looks that kept every frame up to the same one: the first frame of the piece with a differing cell, or None.

    The cells that hold still are those of the last ``WINDOW`` frames."""
    still = [a and b for a, b in zip(_still(old.cells[-WINDOW:], differ_from), _still(new.cells[-WINDOW:], differ_from))]
    for index, (a, b) in enumerate(zip(old.cells, new.cells)):
        if old.digests[index] != new.digests[index] \
                and any(m and s for m, s in zip(_differs(a, b, differ_from), still)):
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
