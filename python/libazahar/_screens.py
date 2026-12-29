"""The rule for "the same screen", over two 3DS screens cut into 432 cells of 20x20 pixels (top 20x12, bottom 16x12).

A *look* is three pictures taken a few frames apart. Cells that differ between them are moving and do not count.
Two looks are the same screen when at most 10 % of the cells that hold still in both differ; a look with under 25 %
still cells is busy and never a new screen. Standard library only: a screen is any buffer of RGBA bytes (``bytes``
or a numpy ``(240, width, 4)`` uint8 array, as ``Emulator.screens()`` returns them).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Tuple

from .errors import ArgumentError

CELL = 20                   # pixels
CELLS = 432                 # top 20x12 = 240, bottom 16x12 = 192
POINTS = 16                 # sample points of a cell, a 4x4 grid
COLOUR_APART = 32           # two cells differ when a colour of their means is more than this apart (of 255)
SAME_SHARE = 0.10           # same screen: at most this share of the cells still in both differ
STILL_SHARE = 0.25          # under this share of still cells a look is "busy"
LOOK_GAP = 20               # frames before each of a look's three pictures
_HEIGHT = 240
_WIDTHS = (400, 320)        # top, bottom

Cells = Tuple[int, ...]     # 432 * 3 sums of the POINTS samples of one colour (red, green, blue per cell)


@dataclass(frozen=True)
class Look:
    """``pics``: the cells of the three pictures of one look, oldest first."""
    pics: Tuple[Cells, Cells, Cells]

    @property
    def picture(self) -> Cells:
        """The cells two looks are compared by: the first picture's."""
        return self.pics[0]


def _screen_sums(image: object, width: int) -> List[int]:
    """The sample sums of one screen, row by row of cells; ArgumentError when the buffer is not such a screen."""
    view = memoryview(image).cast("B")
    if len(view) != _HEIGHT * width * 4:
        raise ArgumentError(f"a screen of {width}x{_HEIGHT} RGBA is {_HEIGHT * width * 4} bytes, not {len(view)}")
    step = CELL // 4        # pixels between two sample points; the first one is at CELL // 8
    columns = width // CELL
    out = [0] * (_HEIGHT // CELL * columns * 3)
    for y in range(CELL // 8, _HEIGHT, step):
        row = y // CELL * columns * 3
        for colour in range(3):
            line = view[(y * width + CELL // 8) * 4 + colour:(y + 1) * width * 4:step * 4].tolist()
            for column in range(columns):
                out[row + column * 3 + colour] += sum(line[column * 4:column * 4 + 4])
    return out


def cells(top: object, bottom: object) -> Cells:
    """The cells of one picture of both screens: the top screen's 240, then the bottom's 192."""
    return tuple(_screen_sums(top, _WIDTHS[0]) + _screen_sums(bottom, _WIDTHS[1]))


def differ(a: Cells, b: Cells, colour_apart: int = COLOUR_APART) -> List[bool]:
    """Per cell: a colour of the two means is more than ``colour_apart`` apart."""
    limit = colour_apart * POINTS
    return [any(abs(a[i + c] - b[i + c]) > limit for c in range(3)) for i in range(0, CELLS * 3, 3)]


def still(look: Look) -> List[bool]:
    """Per cell: no two of the three pictures differ there."""
    a, b, c = look.pics
    return [not (x or y or z) for x, y, z in zip(differ(a, b), differ(a, c), differ(b, c))]


def busy(look: Look) -> bool:
    """Too little holds still to say which screen this is."""
    return sum(still(look)) < STILL_SHARE * CELLS


def apart(a: Look, b: Look) -> float:
    """The share of the cells still in both that differ (0.0 when no cell is still in both)."""
    both = [x and y for x, y in zip(still(a), still(b))]
    moved = sum(d and s for d, s in zip(differ(a.picture, b.picture), both))
    return moved / max(sum(both), 1)


def same(a: Look, b: Look) -> bool:
    """The two looks show the same screen."""
    return apart(a, b) <= SAME_SHARE


def unknown(look: Look, known: Iterable[Look]) -> bool:
    """Not busy and the same as no known screen."""
    return not busy(look) and not any(same(look, k) for k in known)


def confirmed(first: Look, second: Look, known: Iterable[Look]) -> bool:
    """A new screen: the second look, taken straight after the first, is unknown too and equals the first."""
    seen = tuple(known)
    return unknown(first, seen) and unknown(second, seen) and same(first, second)
