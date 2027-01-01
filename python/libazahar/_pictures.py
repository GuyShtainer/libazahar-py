"""``ScreenIs``: does a screen look like a stored picture (a PNG in the host's own layout)?

Used by ``Emulator.wait_until`` and by the pytest part. Exact limits need the standard library only; a tolerance and the
picture of the differences go through ``images.compare``, which needs numpy.
"""
from __future__ import annotations

import operator
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Sequence, Tuple, Union

from . import images
from .errors import ArgumentError, HostError

if TYPE_CHECKING:
    from .emulator import Emulator

Box = Tuple[int, int, int, int]
_SIZES = {"top": (400, 240), "bottom": (320, 240)}
_NO_PICTURE = "no frame has been delivered"      # the host's words (host/run.c): it has none until a frame ran


def _number(value: object, message: str) -> int:
    """``value`` as a whole number (numpy's too, no bool), else ArgumentError with ``message``."""
    if not isinstance(value, bool):
        try:
            return operator.index(value)            # type: ignore[arg-type]
        except TypeError:
            pass
    raise ArgumentError(f"{message}, not {value!r}")


def _rectangle(screen: str, box: Optional[Sequence[int]]) -> Box:
    """``box`` as (x, y, width, height) inside ``screen``; None is the whole screen."""
    if screen not in _SIZES:
        raise ArgumentError(f"screen must be 'top' or 'bottom', not {screen!r}")
    width, height = _SIZES[screen]
    if box is None:
        return 0, 0, width, height
    message = f"box must be four whole numbers x, y, width, height inside the {width}x{height} {screen} screen"
    try:
        parts = tuple(box)
    except TypeError:
        raise ArgumentError(f"{message}, not {box!r}") from None
    if len(parts) != 4:
        raise ArgumentError(f"{message}, not {box!r}")
    x, y, w, h = (_number(part, message) for part in parts)
    if x < 0 or y < 0 or w < 1 or h < 1 or x + w > width or y + h > height:
        raise ArgumentError(f"{message}, not {box!r}")
    return x, y, w, h


def _cut(data: bytes, full_width: int, box: Box) -> bytes:
    """The RGBA bytes of ``box`` out of a picture ``full_width`` pixels wide."""
    x, y, w, h = box
    stride = full_width * 4
    return b"".join(data[row * stride + x * 4:row * stride + (x + w) * 4] for row in range(y, y + h))


def _grab(emu: "Emulator", screen: str) -> Optional[bytes]:
    """A copy of the screen's RGBA bytes now; None when the host has no picture yet."""
    try:
        top, bottom = emu.screens()
    except HostError as exc:
        if _NO_PICTURE in str(exc):
            return None
        raise
    # screens() hands out views that change at the next shot
    return bytes(memoryview(top if screen == "top" else bottom).cast("B"))


def _write(path: Path, width: int, pixels: bytes) -> None:
    """Write RGBA bytes, ``width`` pixels a row, as a PNG in the host's own layout."""
    stride = width * 4
    images._write_png_rows(path, width, [pixels[at:at + stride] for at in range(0, len(pixels), stride)])


class ScreenIs:
    """A screen, or a ``box`` (x, y, width, height) of it, looks like the PNG at ``path``.

    The file is a cut of the box's size, or a whole screen, which is then cut the same way; another size is an
    ``ArgumentError``. It is read here, once. ``max_delta`` and ``max_pixels`` are as in ``images.compare``; the
    defaults demand identical pictures.
    """

    def __init__(self, path: Union[str, Path], *, screen: str = "top", box: Optional[Sequence[int]] = None,
                 max_delta: int = 0, max_pixels: int = 0) -> None:
        self.path = Path(path)
        self.screen = screen
        self.box = _rectangle(screen, box)
        self.max_delta = _number(max_delta, "max_delta must be a whole number from 0 to 255")
        self.max_pixels = _number(max_pixels, "max_pixels must be a whole number from 0")
        if not 0 <= self.max_delta <= 255:
            raise ArgumentError(f"max_delta must be a whole number from 0 to 255, not {max_delta!r}")
        if self.max_pixels < 0:
            raise ArgumentError(f"max_pixels must be a whole number from 0, not {max_pixels!r}")
        width, height, rgba = images._decode_png(self.path)
        full = _SIZES[screen]
        cut_size = self.box[2:]
        if (width, height) not in (cut_size, full):
            raise ArgumentError(f"{self.path} is {width}x{height}: it must be {cut_size[0]}x{cut_size[1]} (the box) "
                                f"or {full[0]}x{full[1]} (the whole {screen} screen)")
        self._whole_file = (width, height) == full != cut_size
        self._wanted = _cut(rgba, full[0], self.box) if self._whole_file else rgba

    def __repr__(self) -> str:
        return f"ScreenIs({str(self.path)!r}, screen={self.screen!r}, box={self.box})"

    def look(self, emu: "Emulator") -> Tuple[bool, Optional[Union[images.CompareResult, str]]]:
        """``(met, last)``. ``last`` is a ``CompareResult`` (one line of text without numpy), or None when the host has
        no picture yet (after a boot, a reset or a load, until a frame ran). Any other ``HostError`` goes through."""
        screen = _grab(emu, self.screen)
        if screen is None:
            return False, None
        return self._judge(self._found(screen))

    def _found(self, screen: bytes) -> bytes:
        """The box of a grabbed screen."""
        return _cut(screen, _SIZES[self.screen][0], self.box)

    def _judge(self, found: bytes) -> Tuple[bool, Union[images.CompareResult, str]]:
        exact = self.max_delta == 0 and self.max_pixels == 0
        try:
            import numpy
        except ImportError:
            if not exact:
                images._numpy()                 # raises the ImportError that names the extra
            differ = sum(found[at:at + 4] != self._wanted[at:at + 4] for at in range(0, len(found), 4))
            return differ == 0, f"{differ} of {len(found) // 4} pixels differ"
        shape = (self.box[3], self.box[2], 4)
        result = images.compare(numpy.frombuffer(found, dtype=numpy.uint8).reshape(shape),
                                numpy.frombuffer(self._wanted, dtype=numpy.uint8).reshape(shape),
                                max_delta=self.max_delta, max_pixels=self.max_pixels)
        return result.within, result

    def _keep(self, folder: Path, stem: str, found: bytes) -> None:
        """Write ``STEM.wanted.png`` and, with numpy, ``STEM.diff.png`` (white where ``found`` differs)."""
        _write(folder / f"{stem}.wanted.png", self.box[2], self._wanted)
        result = self._judge(found)[1]
        if isinstance(result, images.CompareResult):
            result.write_diff(folder / f"{stem}.diff.png")
