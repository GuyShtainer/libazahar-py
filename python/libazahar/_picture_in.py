"""Read a picture a user hands in for the camera: a PNG path, a numpy array or a (width, height, rgb) tuple.

Standard library only; numpy is looked at through ``shape`` and ``dtype`` and never imported. Every mistake is an
``ArgumentError`` that names the picture, says what is wrong and how to fix it.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import Any, Tuple

from .errors import ArgumentError
from .images import _SIGNATURE, _chunks

__all__ = ["load_picture", "WHICH", "camera_ids", "MAX_SIDE"]

MAX_SIDE = 2048
WHICH = ("all", "outer", "outer_right", "outer_left", "inner")
_IDS = {"all": (0, 1, 2), "outer": (0, 2), "outer_right": (0,), "inner": (1,), "outer_left": (2,)}
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def camera_ids(which: str) -> Tuple[int, ...]:
    """The camera ids a ``which`` name stands for. Unknown name: ``ArgumentError`` listing the names."""
    try:
        return _IDS[which]
    except (KeyError, TypeError):
        raise ArgumentError(f"unknown camera {which!r}: use one of {', '.join(WHICH)}") from None


def load_picture(source: Any) -> Tuple[int, int, bytes]:
    """``(width, height, rgb)``: ``rgb`` is width*height*3 bytes, rows top to bottom. Sides are 1..2048."""
    if isinstance(source, (str, Path)):
        return _from_png(Path(source))
    if isinstance(source, tuple):
        return _from_tuple(source)
    if hasattr(source, "shape") and hasattr(source, "dtype"):
        return _from_array(source)
    raise ArgumentError("the picture must be a PNG path, a numpy array (H, W, 3 or 4) of uint8, or a tuple "
                        f"(width, height, rgb_bytes), not {type(source).__name__}")


def _check_sides(name: str, width: int, height: int) -> None:
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        raise ArgumentError(f"{name} is {width}x{height}: each side must be 1 to {MAX_SIDE}, resize it first")


def _from_tuple(source: tuple) -> Tuple[int, int, bytes]:
    name = "the picture tuple"
    if len(source) != 3:
        raise ArgumentError(f"{name} must be (width, height, rgb_bytes), it has {len(source)} items")
    width, height, rgb = source
    if not (isinstance(width, int) and isinstance(height, int)) or isinstance(width, bool) or isinstance(height, bool):
        raise ArgumentError(f"{name}: width and height must be whole numbers")
    _check_sides(name, width, height)
    if not isinstance(rgb, (bytes, bytearray, memoryview)):
        raise ArgumentError(f"{name}: the pixels must be bytes, not {type(rgb).__name__}")
    rgb = bytes(rgb)
    if len(rgb) != width * height * 3:
        raise ArgumentError(f"{name} is {width}x{height} so it needs {width * height * 3} bytes of RGB, "
                            f"it has {len(rgb)}")
    return width, height, rgb


def _from_array(array: Any) -> Tuple[int, int, bytes]:
    name = "the picture array"
    shape = tuple(array.shape)
    if str(array.dtype) != "uint8":
        raise ArgumentError(f"{name} has dtype {array.dtype}: convert it with .astype('uint8') (values 0 to 255)")
    if len(shape) != 3 or shape[2] not in (3, 4):
        raise ArgumentError(f"{name} has shape {shape}: it must be (height, width, 3) or (height, width, 4)")
    height, width = int(shape[0]), int(shape[1])
    _check_sides(name, width, height)
    rgb = array[:, :, :3]
    return width, height, bytes(rgb.tobytes())


def _unfilter(name: str, raw: bytes, width: int, height: int, bpp: int) -> bytearray:
    stride = width * bpp
    out = bytearray(stride * height)
    zero = bytes(stride)
    for y in range(height):
        start = y * (stride + 1)
        kind = raw[start]
        line = raw[start + 1:start + 1 + stride]
        prev = memoryview(out)[(y - 1) * stride:y * stride] if y else zero
        if kind == 0:
            row = bytearray(line)
        elif kind == 1:
            row = bytearray(line)
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 255
        elif kind == 2:
            row = bytearray((x + u) & 255 for x, u in zip(line, prev))
        elif kind == 3:
            row = bytearray(line)
            for c in range(bpp):
                left = 0
                for i, up in zip(range(c, stride, bpp), prev[c::bpp]):
                    left = row[i] = (row[i] + ((left + up) >> 1)) & 255
        elif kind == 4:
            row = bytearray(line)
            for c in range(bpp):
                left = upleft = 0
                for i, up in zip(range(c, stride, bpp), prev[c::bpp]):
                    p = left + up - upleft
                    pa, pb, pc = abs(p - left), abs(p - up), abs(p - upleft)
                    if pa <= pb and pa <= pc:
                        guess = left
                    elif pb <= pc:
                        guess = up
                    else:
                        guess = upleft
                    left = row[i] = (row[i] + guess) & 255
                    upleft = up
        else:
            raise ArgumentError(f"{name} uses PNG row filter {kind}, which does not exist: the file is damaged, "
                                "save it again")
        out[y * stride:(y + 1) * stride] = row
    return out


def _from_png(path: Path) -> Tuple[int, int, bytes]:
    name = path.name
    try:
        data = path.read_bytes()
    except (OSError, ValueError) as exc:                        # ValueError: a NUL character in the path
        reason = getattr(exc, "strerror", None) or exc
        raise ArgumentError(f"cannot read the picture {str(path)!r}: {reason}: check the path") from exc
    if data[:8] != _SIGNATURE:
        raise ArgumentError(f"{name} is not a PNG: save the picture as an 8-bit PNG")
    try:
        chunks = _chunks(data)
    except ArgumentError as exc:
        raise ArgumentError(f"{name}: {exc}: the file is damaged, save it again") from None
    if not chunks or chunks[0][0] != b"IHDR" or len(chunks[0][1]) != 13:
        raise ArgumentError(f"{name} has no valid PNG header: save it again")
    width, height, depth, colour, compression, filtering, interlace = struct.unpack(">IIBBBBB", chunks[0][1])
    _check_sides(name, width, height)
    if depth != 8:
        raise ArgumentError(f"{name} is a {depth}-bit PNG: save it as 8-bit")
    if interlace != 0:
        raise ArgumentError(f"{name} is an interlaced PNG: save it without interlacing")
    if colour not in _CHANNELS:
        raise ArgumentError(f"{name} has PNG colour type {colour}, which is unknown: save it as RGB or RGBA")
    if compression != 0 or filtering != 0:
        raise ArgumentError(f"{name} uses an unknown PNG compression or filter method: save it again")
    palette = b"".join(body for kind, body in chunks if kind == b"PLTE")
    if colour == 3 and (not palette or len(palette) % 3):
        raise ArgumentError(f"{name} is a palette PNG with no usable palette: save it as RGB")
    bpp = _CHANNELS[colour]
    size = (width * bpp + 1) * height
    packed = b"".join(body for kind, body in chunks if kind == b"IDAT")
    try:
        raw = zlib.decompressobj().decompress(packed, size + 1)
    except zlib.error as exc:
        raise ArgumentError(f"{name} has damaged pixel data ({exc}): save it again") from exc
    if len(raw) < size:
        raise ArgumentError(f"{name} is cut short: its pixel data has {len(raw)} bytes, the header needs {size}")
    if len(raw) > size:
        raise ArgumentError(f"{name} has more pixel data than its header says ({width}x{height}): save it again")
    pixels = _unfilter(name, raw, width, height, bpp)
    if colour == 2:
        return width, height, bytes(pixels)
    if colour == 6:
        rgb = bytearray(width * height * 3)
        for c in range(3):
            rgb[c::3] = pixels[c::4]
        return width, height, bytes(rgb)
    if colour == 0:
        rgb = bytearray(width * height * 3)
        for c in range(3):
            rgb[c::3] = pixels
        return width, height, bytes(rgb)
    if colour == 4:
        grey = pixels[0::2]
        rgb = bytearray(width * height * 3)
        for c in range(3):
            rgb[c::3] = grey
        return width, height, bytes(rgb)
    count = len(palette) // 3
    if pixels and max(pixels) >= count:
        raise ArgumentError(f"{name} has a palette index {max(pixels)} but the palette has {count} colours: "
                            "save it again")
    rgb = bytearray(width * height * 3)
    for c in range(3):
        rgb[c::3] = pixels.translate(bytes(palette[i * 3 + c] if i < count else 0 for i in range(256)))
    return width, height, bytes(rgb)
