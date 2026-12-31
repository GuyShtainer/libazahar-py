"""The draw list of core lazpy.7: what the last frame drew, filled and copied, and in which order.

The row is ``azh_draw_row`` (host/azhost.h), 32 words. Format numbers are the PICA200's own; the names of the textures'
and targets' formats are passed in by ``_controls``, so that both lists name them alike.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Tuple

__all__ = ["Draw", "DrawTexture", "Draws", "GpuLoad"]

_ROW = struct.Struct("<32I")
_KINDS = {1: "draw", 2: "fill", 3: "copy", 4: "texture copy"}
_TOPOLOGIES = ("list", "strip", "fan", "geometry")
_TESTS = ((1, "depth"), (2, "alpha"), (4, "stencil"))
_SCREENS = {1: "top", 2: "bottom"}
_COUNTED, _NOT_FOLLOWED = 0x80000000, 0x40000000     # the high word of a row's pixels
_FILL_BITS = {0: "16-bit", 1: "24-bit", 2: "32-bit", 3: "32-bit"}
_PIXEL_FORMATS = ("RGBA8", "RGB8", "RGB565", "RGB5A1", "RGBA4")        # a display transfer's numbers differ
NO_DRAWS = "no draws in the last frame (an app at 30 frames a second draws every second frame: run one more frame)"


@dataclass(frozen=True)
class DrawTexture:
    """A texture a draw has switched on: its ``unit`` (0..2), physical ``address``, size and format name."""

    unit: int
    address: int
    width: int
    height: int
    format: str


@dataclass(frozen=True)
class Draw:
    """One row of the list, read from the GPU registers when it started. ``kind`` is ``"draw"``, ``"fill"``, ``"copy"``
    (a display transfer) or ``"texture copy"``; a field its kind does not use is 0, empty or None.

    ``address`` is the physical address written: the colour buffer of a draw, the start of a fill, the destination of a
    copy. ``width`` and ``height`` are the target's, in pixels; for a fill and a texture copy ``width`` counts bytes.
    A copy also has ``source_address``, ``source_width``, ``source_height``, ``source_format`` and, when a screen
    shows its destination, ``screen`` (``"top"`` or ``"bottom"``). ``vertices`` and ``topology`` (``"list"``,
    ``"strip"``, ``"fan"`` or ``"geometry"``) belong to a draw; vertices sent one by one with the same state are one
    draw. ``blend_function`` is the blend register, ``tests`` the names of the tests that are on, ``*_function`` their
    compare function (0..7), ``depth_address`` the depth buffer a draw tests or writes, ``value`` a fill's value.

    With ``watch(pixels=True)`` a draw has ``pixels``: the area of its triangles in pixels, after clipping, culling and
    the scissor box. ``followed`` is False for a draw whose pixels cannot be known; ``pixels`` is then None, as it is
    while pixels are not counted."""

    number: int
    kind: str
    vertices: int
    topology: str
    address: int
    width: int
    height: int
    format: str
    source_address: int
    source_width: int
    source_height: int
    source_format: str
    textures: Tuple[DrawTexture, ...]
    blend: bool
    blend_function: int
    tests: Tuple[str, ...]
    depth_function: int
    alpha_function: int
    stencil_function: int
    depth_address: int
    value: int
    screen: Optional[str]
    pixels: Optional[int] = None
    followed: bool = True

    def __str__(self) -> str:
        head = f"{self.kind} {self.number}"
        if self.kind == "fill":
            return (f"{head}  0x{self.address:08X}, {self.width} bytes = 0x{self.value:08X} ({self.format})")
        if self.kind != "draw":
            size = f", {self.width} bytes" if self.kind == "texture copy" else ""
            screen = f"  ({self.screen} screen)" if self.screen else ""
            return f"{head}  0x{self.source_address:08X} -> 0x{self.address:08X}{size}{screen}"
        textures = "".join(f"  texture 0x{t.address:08X} {t.width}x{t.height} {t.format}" for t in self.textures)
        return (f"{head}  {self.topology}, {self.vertices} vertices  -> colour 0x{self.address:08X} "
                f"{self.width}x{self.height} {self.format}{textures}  blend {'on' if self.blend else 'off'}  "
                f"depth {'on' if 'depth' in self.tests else 'off'}"
                + ("" if self.pixels is None else f"  {self.pixels} pixels")
                + ("" if self.followed else "  pixels not known"))


class Draws(Tuple[Draw, ...]):
    """The rows of one frame, in order. ``dropped`` counts the rows that found the list full (2048 rows)."""

    dropped: int

    def __new__(cls, rows: Tuple[Draw, ...] = (), dropped: int = 0) -> "Draws":
        self = super().__new__(cls, rows)
        self.dropped = dropped
        return self

    def __str__(self) -> str:
        if not self:
            return NO_DRAWS
        lines = [str(row) for row in self]
        if self.dropped:
            lines.append(f"{self.dropped} more did not fit")
        return "\n".join(lines)


@dataclass(frozen=True)
class GpuLoad:
    """How much the GPU had to do in one frame (core lazpy.14). ``lists`` is the command lists read (a jump starts
    another), ``words`` the words of them that were read. ``pixels`` is the area of all triangles of the frame, None
    while pixels are not counted; ``not_followed`` draws are not in it, so it is then too low."""

    frame: int
    lists: int
    words: int
    pixels: Optional[int]
    not_followed: int


def load(words: Tuple[int, ...]) -> GpuLoad:
    """The worker's ``gpu_load`` reply."""
    frame_low, frame_high, lists, missed, words_low, words_high, low, high, flags = words
    return GpuLoad(frame_low | frame_high << 32, lists, words_low | words_high << 32,
                   low | high << 32 if flags & 1 else None, missed)


def texture_changes(rows: Tuple[Draw, ...]) -> int:
    """How often a draw of one frame uses another texture than the draw before it, per texture unit. The frame starts
    with none, so its first texture counts; a unit that is off keeps its last one; fills and copies do not count."""
    last: Dict[int, Tuple[int, int, int, str]] = {}
    changes = 0
    for row in rows:
        if row.kind != "draw":
            continue
        for used in row.textures:
            texture = (used.address, used.width, used.height, used.format)
            if last.get(used.unit) != texture:
                last[used.unit] = texture
                changes += 1
    return changes


def _name(names: Mapping[int, str], number: int) -> str:
    return names.get(number, f"0x{number:02x}")


def _row(words: Tuple[int, ...], textures: Mapping[int, str], colours: Mapping[int, str]) -> Draw:
    number, kind, vertices, topology, address, width, height, target_format = words[:8]
    source_address, source_width, source_height, source_format = words[8:12]
    used = tuple(DrawTexture(unit, words[12 + unit], words[15 + unit] >> 16, words[15 + unit] & 0xFFFF,
                             _name(textures, words[18 + unit]))
                 for unit in range(3) if words[15 + unit])
    blend_on, blend, tests, depth_func, alpha_func, stencil_func, depth_address, value, screen = words[21:30]
    name = _KINDS.get(kind, f"0x{kind:x}")
    low, high = words[30:32]
    followed = not high & _NOT_FOLLOWED
    covered = low | (high & ~(_COUNTED | _NOT_FOLLOWED)) << 32 if high & _COUNTED and followed else None
    pixels = dict(enumerate(_PIXEL_FORMATS))
    format_name, source_name = "", ""
    if name == "draw":
        format_name = _name(colours, target_format)
    elif name == "fill":
        format_name = _FILL_BITS[target_format & 3]
    elif name == "copy":
        format_name, source_name = _name(pixels, target_format), _name(pixels, source_format)
    return Draw(number, name, vertices, _TOPOLOGIES[topology & 3] if name == "draw" else "", address, width, height,
                format_name, source_address, source_width, source_height, source_name, used, bool(blend_on), blend,
                tuple(test for bit, test in _TESTS if tests & bit), depth_func, alpha_func, stencil_func,
                depth_address, value, _SCREENS.get(screen), covered, followed)


def rows(data: bytes, dropped: int, textures: Mapping[int, str], colours: Mapping[int, str]) -> Draws:
    """The worker's ``draw_list`` reply as rows."""
    return Draws(tuple(_row(words, textures, colours) for words in _ROW.iter_unpack(data)), dropped)
