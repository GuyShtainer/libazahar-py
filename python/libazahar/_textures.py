"""GPU memory as pictures: textures, colour targets and depth targets of the PICA200, as pure functions on bytes.

Written from Azahar's source (2126.2, read on 2026-12-24): ``video_core/texture/texture_decode.cpp``, ``etc1.cpp``,
``video_core/utils.h``, ``common/color.h`` and ``renderer_software/sw_framebuffer.cpp``. The notices of those files
stand here:

    Copyright 2014, 2017 Citra Emulator Project
    Copyright 2017-2026 Citra Emulator Project / Azahar Emulator Project
    Licensed under GPLv2 or any later version

Memory holds tiles of 8x8 texels, row
by row; inside a tile the index interleaves ``x0 y0 x1 y1 x2 y2``. ``stride`` counts pixels.

Kinds: 0 texture, 1 cube face, 2 shadow, 3 colour target, 4 depth target. ``format`` is the number of its kind or its
name. Standard library only.
"""
from __future__ import annotations

import sys
from array import array
from functools import lru_cache
from typing import Callable, List, Tuple, Union

from .errors import ArgumentError

__all__ = ["KIND_TEXTURE", "KIND_CUBE", "KIND_SHADOW", "KIND_COLOUR", "KIND_DEPTH", "format_name", "bits_of",
           "size_of", "decode", "depth_values", "upright"]

KIND_TEXTURE, KIND_CUBE, KIND_SHADOW, KIND_COLOUR, KIND_DEPTH = range(5)
Format = Union[int, str]

_TEXTURE_NAMES = ("RGBA8", "RGB8", "RGB5A1", "RGB565", "RGBA4", "IA8", "RG8", "I8", "A8", "IA4", "I4", "A4", "ETC1",
                  "ETC1A4")
_TEXTURE_BITS = (32, 24, 16, 16, 16, 16, 16, 8, 8, 8, 4, 4, 4, 8)
_DEPTH_NAMES = {0: "D16", 2: "D24", 3: "D24S8"}
_DEPTH_STORED_BITS = {"D16": 16, "D24": 24, "D24S8": 32}

# Index inside a tile of the texel at (x, y), listed row by row.
_MORTON = tuple(xbits + ybits for ybits in (0, 2, 8, 10, 32, 34, 40, 42) for xbits in (0, 1, 4, 5, 16, 17, 20, 21))

_ETC_MODIFIERS = ((2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183))


def _etc_order(flip: int) -> Tuple[Tuple[int, int], ...]:
    """For the 16 texels of a 4x4 block in memory (Z) order: (bit number 4x+y, half of the block)."""
    places = [(x, y) for y4 in (0, 2) for x4 in (0, 2) for y in (y4, y4 + 1) for x in (x4, x4 + 1)]
    places.sort(key=lambda place: _MORTON[place[1] * 8 + place[0]])
    return tuple((4 * x + y, int((y if flip else x) >= 2)) for x, y in places)


_ETC_ORDER = (_etc_order(0), _etc_order(1))


def format_name(format: Format, kind: int) -> str:
    """The name of a format of this kind (``"RGB565"``, ``"D24S8"``). Raises ``ArgumentError`` for an unknown kind or
    format."""
    if kind not in range(5):
        raise ArgumentError(f"unknown texture kind {kind!r}")
    if kind == KIND_DEPTH:
        names = _DEPTH_NAMES
    else:
        count = 5 if kind == KIND_COLOUR else len(_TEXTURE_NAMES)
        names = dict(enumerate(_TEXTURE_NAMES[:count]))
    if format in names:
        return names[format]
    if format in names.values():
        return str(format)
    raise ArgumentError(f"unknown texture format {format!r} for kind {kind}")


def _stored_bits(format: Format, kind: int) -> int:
    name = format_name(format, kind)
    if kind == KIND_DEPTH:
        return _DEPTH_STORED_BITS[name]
    if kind == KIND_SHADOW:
        return 32
    return _TEXTURE_BITS[_TEXTURE_NAMES.index(name)]


def bits_of(format: Format) -> int:
    """The bits of one value of a depth target format: 16 or 24 (a stencil byte does not count)."""
    return min(_stored_bits(format, KIND_DEPTH), 24)


def size_of(width: int, height: int, stride: int, format: Format, kind: int) -> int:
    """The bytes to read for this picture: ``stride * height * bits / 8``. Raises ``ArgumentError`` for an unknown kind
    or format, or a width, height or stride that is not a positive multiple of 8 (the stride at least the width)."""
    bits = _stored_bits(format, kind)
    for name, value in (("width", width), ("height", height), ("stride", stride)):
        if value <= 0 or value % 8:
            raise ArgumentError(f"texture {name} {value} is not a positive multiple of 8")
    if stride < width:
        raise ArgumentError(f"texture stride {stride} is smaller than the width {width}")
    return stride * height * bits // 8


def _checked(data: bytes, width: int, height: int, stride: int, format: Format, kind: int) -> bytes:
    size = size_of(width, height, stride, format, kind)
    if len(data) < size:
        raise ArgumentError(f"a {width}x{height} {format_name(format, kind)} picture needs {size} bytes, "
                            f"got {len(data)}")
    return bytes(data[:size])


def _numbers(typecode: str, data: bytes) -> array:
    """``data`` as little-endian numbers."""
    numbers = array(typecode)
    numbers.frombytes(data)
    if sys.byteorder == "big":
        numbers.byteswap()
    return numbers


def _detile(tiled: array, width: int, height: int, stride: int) -> array:
    """One 32-bit item per texel: from tile order (``stride * height`` items) to rows of ``width``, first row first."""
    out = array(tiled.typecode, bytes(width * height * tiled.itemsize))
    run = width // 8 * 64                           # items of the tiles that are inside the width
    for tile_row in range(height // 8):
        source = tile_row * stride * 8
        for y in range(8):
            target = (tile_row * 8 + y) * width
            for x in range(8):
                out[target + x:target + width:8] = tiled[source + _MORTON[y * 8 + x]:source + run:64]
    return out


def _split_565(w: int) -> Tuple[int, int, int, int]:
    r, g, b = w >> 11, (w >> 5) & 63, w & 31
    return r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2, 255


def _split_5551(w: int) -> Tuple[int, int, int, int]:
    r, g, b = w >> 11, (w >> 6) & 31, (w >> 1) & 31
    return r << 3 | r >> 2, g << 3 | g >> 2, b << 3 | b >> 2, (w & 1) * 255


def _split_4444(w: int) -> Tuple[int, int, int, int]:
    return (w >> 12) * 17, ((w >> 8) & 15) * 17, ((w >> 4) & 15) * 17, (w & 15) * 17


_SPLITS: dict = {"RGB5A1": _split_5551, "RGB565": _split_565, "RGBA4": _split_4444}


@lru_cache(maxsize=None)
def _table(name: str) -> Tuple[bytes, ...]:
    """The RGBA bytes of all 65,536 words of a 16-bit format, built at first use."""
    split: Callable = _SPLITS[name]
    return tuple(bytes(split(word)) for word in range(65536))


_HIGH = bytes((value >> 4) * 17 for value in range(256))
_LOW = bytes((value & 15) * 17 for value in range(256))


def _rgba(count: int, red: bytes, green: bytes, blue: bytes, alpha: bytes) -> bytearray:
    out = bytearray(count * 4)
    out[0::4], out[1::4], out[2::4], out[3::4] = red, green, blue, alpha
    return out


def _plain(data: bytes, name: str) -> bytes:
    """RGBA of an uncompressed format, still in tile order."""
    if name in _SPLITS:
        return b"".join(map(_table(name).__getitem__, _numbers("H", data)))
    if name == "RGBA8":
        return _rgba(len(data) // 4, data[3::4], data[2::4], data[1::4], data[0::4])
    if name == "RGB8":
        count = len(data) // 3
        return _rgba(count, data[2::3], data[1::3], data[0::3], b"\xff" * count)
    if name == "IA8":
        intensity = data[1::2]
        return _rgba(len(data) // 2, intensity, intensity, intensity, data[0::2])
    if name == "RG8":
        count = len(data) // 2
        return _rgba(count, data[1::2], data[0::2], bytes(count), b"\xff" * count)
    if name == "IA4":
        intensity = data.translate(_HIGH)
        return _rgba(len(data), intensity, intensity, intensity, data.translate(_LOW))
    if name in ("I4", "A4"):                        # two texels per byte, the even one in the low nibble
        wide = bytearray(len(data) * 2)
        wide[0::2], wide[1::2] = data.translate(_LOW), data.translate(_HIGH)
        data, name = bytes(wide), name[0] + "8"
    count = len(data)
    if name == "I8":
        return _rgba(count, data, data, data, b"\xff" * count)
    black = bytes(count)                            # A8
    return _rgba(count, black, black, black, data)


def _etc_palette(word: int) -> List[List[bytes]]:
    """The eight colours of one ETC1 block, ``[half][sign bit * 2 + size bit]``, alpha 255."""
    high = word >> 32
    if high & 2:                                    # differential: 5 bits and a signed 3-bit delta
        first = [(high >> shift) & 31 for shift in (27, 19, 11)]
        deltas = [((high >> shift) & 7 ^ 4) - 4 for shift in (24, 16, 8)]
        second = [(base + delta) & 255 for base, delta in zip(first, deltas)]
        bases = [[(c << 3 | c >> 2) & 255 for c in five] for five in (first, second)]
    else:                                           # two colours of 4 bits each
        bases = [[((high >> shift) & 15) * 17 for shift in shifts] for shifts in ((28, 20, 12), (24, 16, 8))]
    palette = []
    for base, table in zip(bases, ((high >> 5) & 7, (high >> 2) & 7)):
        small, large = _ETC_MODIFIERS[table]
        palette.append([bytes([min(max(c + modifier, 0), 255) for c in base] + [255])
                        for modifier in (small, large, -small, -large)])
    return palette


def _etc(data: bytes, has_alpha: bool) -> bytes:
    """RGBA of ETC1 or ETC1A4, in tile order: the four blocks of a tile and the texels of a block follow Z order."""
    words = _numbers("Q", data)
    colours = words[1::2] if has_alpha else words
    texels: List[bytes] = []
    for word in colours:
        palette = _etc_palette(word)
        texels.extend([palette[half][(word >> bit & 1) + 2 * (word >> (bit + 16) & 1)]
                       for bit, half in _ETC_ORDER[word >> 32 & 1]])
    out = bytearray(b"".join(texels))
    if has_alpha:                                   # a nibble per texel before each colour word, index 4x + y
        out[3::4] = bytes((alphas >> 4 * bit & 15) * 17 for alphas, word in zip(words[0::2], colours)
                          for bit, _ in _ETC_ORDER[0])
    return bytes(out)


def depth_values(data: bytes, width: int, height: int, stride: int, format: Format) -> array:
    """The raw numbers of a depth target as ``array('I')``, ``width * height`` values, first row of memory first. The
    stencil byte of D24S8 is dropped. Raises ``ArgumentError`` as ``size_of`` does, or for too few bytes."""
    data = _checked(data, width, height, stride, format, KIND_DEPTH)
    step = _stored_bits(format, KIND_DEPTH) // 8
    wide = bytearray(len(data) // step * 4)
    for byte in range(min(step, 3)):                # D16 two bytes, D24 and D24S8 three, low first
        wide[byte::4] = data[byte::step]
    return _detile(_numbers("I", bytes(wide)), width, height, stride)


def decode(data: bytes, width: int, height: int, stride: int, format: Format, kind: int) -> bytes:
    """RGBA bytes, ``width * height * 4``, the first row of memory on top. A shadow texture and a depth target give
    grey: the top 8 bits of each depth value, alpha 255. Raises ``ArgumentError`` for an unknown kind or format, a
    size that is not a multiple of 8, or too few bytes."""
    if kind == KIND_DEPTH:
        values = depth_values(data, width, height, stride, format)
        shift = bits_of(format) - 8
        grey = bytes(value >> shift for value in values)
        return bytes(_rgba(len(grey), grey, grey, grey, b"\xff" * len(grey)))
    data = _checked(data, width, height, stride, format, kind)
    name = format_name(format, kind)
    if kind == KIND_SHADOW:                         # three depth bytes, high first, then stencil
        grey = data[0::4]
        tiled = bytes(_rgba(len(grey), grey, grey, grey, b"\xff" * len(grey)))
    elif name in ("ETC1", "ETC1A4"):
        tiled = _etc(data, name == "ETC1A4")
    else:
        tiled = bytes(_plain(data, name))
    texels = array("I")
    texels.frombytes(tiled)                         # four bytes move as one item, so byte order does not matter
    return _detile(texels, width, height, stride).tobytes()


def upright(width: int, height: int, items, item_bytes: int):
    """Turn a picture of ``width x height`` items (1, 2 or 4 bytes each) the way ``shot()`` turns a screen: the result
    is ``height`` wide and ``width`` high, ``out(x, y) = memory(column width - 1 - y, row x)``. ``items`` is bytes (gives
    bytes) or an ``array`` (gives an array of the same type)."""
    view = memoryview(items).cast("B")
    if len(view) != width * height * item_bytes:
        raise ArgumentError(f"upright: {len(view)} bytes are not {width}x{height} items of {item_bytes} bytes")
    cells = view.cast({1: "B", 2: "H", 4: "I"}[item_bytes])
    turned = b"".join(cells[column::width].tobytes() for column in range(width - 1, -1, -1))
    if isinstance(items, array):
        out = array(items.typecode)
        out.frombytes(turned)
        return out
    return turned
