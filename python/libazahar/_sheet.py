"""The results of the texture viewer and the depth picture, and the sheet that holds all textures of a frame.

The pictures show memory as it is now: an app may have overwritten a texture or cleared a target after using it. The
pictures belong to the app's author. Standard library only; the PNG files are written by ``images``.
"""
from __future__ import annotations

from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, List, NamedTuple, Sequence, Tuple, Union

from . import _textures
from .errors import ArgumentError, GuestMemoryError, StateError
from .images import _write_png_rows

__all__ = ["Picture", "Sheet", "DepthImage", "draw"]

EMPTY_TEXT = "no texture was used yet: run a frame first"
OVER_LIMIT = "over the limit"
OVER_BUDGET = "over the texel budget"

_SHEET_WIDTH = 2048
_SIDE = 512                     # a longer side is shown smaller
_GAP = 4
_GLYPH_HEIGHT = 7
_ADVANCE = 6                    # 5 pixels of a letter and 1 between letters
_BACK = bytes((40, 40, 40, 255))
_INK = bytes((255, 255, 255, 255))
_DARK = 64                      # the smallest depth value other than 0
_FACES = ("", "+X", "-X", "+Y", "-Y", "+Z", "-Z")

# A 5x7 font drawn for this file: seven rows of five dots each.
_FONT = {
    " ": "..... ..... ..... ..... ..... ..... .....",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": "####. ....# ....# .###. ....# ....# ####.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .###.",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# ##..# #.#.# #..## #..## #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "#": ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    "x": "..... ..... #...# .#.#. ..#.. .#.#. #...#",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "-": "..... ..... ..... ##### ..... ..... .....",
    "/": "..... ....# ...#. ..#.. .#... #.... .....",
}


def _save(path: Union[str, Path], width: int, rows: Sequence[bytes]) -> Path:
    out = Path(path)
    try:
        _write_png_rows(out, width, rows)
    except OSError as exc:
        raise ArgumentError(f"cannot write {out}: {exc.strerror or exc}") from exc
    return out


def _rows(width: int, rgba: bytes) -> List[bytes]:
    return [rgba[at:at + width * 4] for at in range(0, len(rgba), width * 4)]


@dataclass(frozen=True)
class Picture:
    """One texture or target as ``width * height * 4`` RGBA bytes, the first row on top, alpha as in memory."""

    width: int
    height: int
    rgba: bytes

    def save(self, path: Union[str, Path]) -> Path:
        """Write a PNG and return its path. Raises ``ArgumentError`` when it cannot be written."""
        return _save(path, self.width, _rows(self.width, self.rgba))


@dataclass(frozen=True)
class Sheet:
    """A written sheet. ``drawn``: ``(number, row, box)``, ``number`` the row's index in the list given to the sheet and
    in its label, ``box`` the ``(x, y, width, height)`` of its picture. ``skipped``: ``(row, reason)``. ``dropped``: how
    many textures the core's list had no room for."""

    path: Path
    drawn: Tuple[Tuple[int, Any, Tuple[int, int, int, int]], ...]
    skipped: Tuple[Tuple[Any, str], ...]
    dropped: int


@dataclass(frozen=True)
class DepthImage:
    """A depth target: ``values`` an ``array('I')`` of ``width * height`` raw numbers of ``bits`` bits."""

    width: int
    height: int
    bits: int
    values: array

    def save(self, path: Union[str, Path]) -> Path:
        """Write a grey PNG and return its path: 0 is black, the smallest to the largest other value go from dark grey
        to white, so larger is brighter. Raises ``ArgumentError`` when it cannot be written."""
        used = set(self.values) - {0}
        low, high = min(used, default=0), max(used, default=0)
        greys = {value: _DARK + (value - low) * (255 - _DARK) // (high - low) if high > low else 255
                 for value in used}
        greys[0] = 0
        pixels = {value: bytes((grey, grey, grey, 255)) for value, grey in greys.items()}
        return _save(path, self.width, _rows(self.width, b"".join(map(pixels.__getitem__, self.values))))


class _Row(NamedTuple):
    """The fields of one texture row of phase 25."""

    kind: int
    face: int
    address: int
    width: int
    height: int
    format: Union[int, str]
    levels: int
    stride: int
    uses: int
    flipped: bool
    viewport: Any


def _fields(row: Any) -> _Row:
    """The one place that knows the names of phase 25's row."""
    return _Row(row.kind, row.face, row.address, row.width, row.height, row.format, row.levels, row.stride, row.uses,
                row.flipped, row.viewport)


class _Cell(NamedTuple):
    number: int
    row: Any
    label: str
    width: int
    height: int
    rgba: bytes


def _shrink(width: int, height: int, rgba: bytes) -> Tuple[int, int, int, bytes]:
    """``(factor, width, height, rgba)``: every factor-th texel of a picture with a side over 512."""
    factor = 1
    while max(width, height) // factor > _SIDE and factor < 8:
        factor *= 2
    if factor == 1:
        return 1, width, height, rgba
    texels = array("I")
    texels.frombytes(rgba)
    small = array("I")
    for y in range(0, height, factor):
        small += texels[y * width:(y + 1) * width:factor]
    return factor, width // factor, height // factor, small.tobytes()


def _label(number: int, row: _Row, factor: int) -> str:
    text = (f"#{number} {row.width}x{row.height} {_textures.format_name(row.format, row.kind)} "
            f"{row.address:08X} x{row.uses}")
    if row.face:
        text += f" {_FACES[row.face]}"
    if factor > 1:
        text += f" 1/{factor}"
    return text


def _write_text(rows: List[bytearray], x: int, y: int, text: str) -> None:
    for at, letter in enumerate(text):
        for line, dots in enumerate(_FONT[letter].split()):
            for column, dot in enumerate(dots):
                if dot == "#":
                    start = (x + at * _ADVANCE + column) * 4
                    rows[y + line][start:start + 4] = _INK


def _layout(cells: Sequence[_Cell]) -> Tuple[int, int, List[Tuple[int, int]]]:
    """``(width, height, places)``: the cells left to right, a new row where the sheet would pass 2048 pixels."""
    places, x, y, tallest, widest = [], _GAP, _GAP, 0, 0
    for cell in cells:
        wide = max(cell.width, len(cell.label) * _ADVANCE)
        if x > _GAP and x + wide + _GAP > _SHEET_WIDTH:
            x, y, tallest = _GAP, y + tallest + _GAP, 0
        places.append((x, y))
        x += wide + _GAP
        widest = max(widest, x)
        tallest = max(tallest, _GLYPH_HEIGHT + _GAP + cell.height)
    return max(widest, _GAP), y + tallest + _GAP, places


def draw(rows: Sequence[Any], read: Callable[[int, int], bytes], path: Union[str, Path], *, limit: int = 256,
         alpha: bool = False, dropped: int = 0, budget: int = 4_194_304) -> Sheet:
    """Write one PNG with every texture of ``rows`` (in their order) under a label, and return what is in it.

    ``read(address, size)`` gives guest memory. A texture that cannot be read or decoded is listed in ``skipped`` with
    the error text, and the others are still drawn. At most ``limit`` textures and ``budget`` texels are decoded; a
    texture that would pass the budget is skipped and smaller ones after it are still tried. ``alpha=False`` draws every
    texel opaque. Raises ``StateError`` for an empty list (no file is written) and ``ArgumentError`` when the PNG
    cannot be written.
    """
    if not rows:
        raise StateError(EMPTY_TEXT)
    cells: List[_Cell] = []
    skipped: List[Tuple[Any, str]] = []
    texels = 0
    for number, row in enumerate(rows):
        fields = _fields(row)
        area = fields.width * fields.height
        if len(cells) >= limit:
            skipped.append((row, OVER_LIMIT))
            continue
        if texels + area > budget:
            skipped.append((row, OVER_BUDGET))
            continue
        shape = (fields.width, fields.height, fields.stride, fields.format, fields.kind)
        try:
            data = read(fields.address, _textures.size_of(*shape))
            rgba = _textures.decode(data, *shape)
        except (ValueError, GuestMemoryError) as exc:       # ArgumentError is a ValueError
            skipped.append((row, str(exc)))
            continue
        texels += area
        factor, width, height, rgba = _shrink(fields.width, fields.height, rgba)
        if not alpha:
            opaque = bytearray(rgba)
            opaque[3::4] = b"\xff" * (width * height)
            rgba = bytes(opaque)
        cells.append(_Cell(number, row, _label(number, fields, factor), width, height, rgba))

    sheet_width, sheet_height, places = _layout(cells)
    canvas = [bytearray(_BACK * sheet_width) for _ in range(sheet_height)]
    drawn = []
    for cell, (x, y) in zip(cells, places):
        _write_text(canvas, x, y, cell.label)
        top = y + _GLYPH_HEIGHT + _GAP
        for line, pixels in enumerate(_rows(cell.width, cell.rgba)):
            canvas[top + line][x * 4:(x + cell.width) * 4] = pixels
        drawn.append((cell.number, cell.row, (x, top, cell.width, cell.height)))
    out = _save(path, sheet_width, canvas)
    return Sheet(out, tuple(drawn), tuple(skipped), dropped)
