"""An animated PNG written picture by picture from RGBA bytes, standard library only (docs/plans/phase-20.md step 2.1).

Time is counted in source frames of 100/5983 s. A picture equal to the one before it makes that one last longer; a delay
has 16 bits, so one PNG frame covers at most ``MAX_UNITS`` source frames and a longer stillness takes several. The frame
count in ``acTL`` is written when the file is closed. A private chunk ``lzEv`` after it says how many source frames one
recorded picture stands for (``every``).
"""
from __future__ import annotations

import contextlib
import struct
import zlib
from pathlib import Path
from typing import BinaryIO, Optional

__all__ = ["ApngWriter", "FPS_NUM", "FPS_DEN", "MAX_UNITS"]

FPS_NUM, FPS_DEN = 5983, 100            # the console's frame rate is FPS_NUM / FPS_DEN per second
MAX_UNITS = 0xFFFF // FPS_DEN           # 655: the longest delay, units * FPS_DEN / FPS_NUM s, that fits 16 bits
_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_EVERY = b"lzEv"                        # ancillary, private, safe to copy


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


class ApngWriter:
    """Writes ``width`` x ``height`` RGBA pictures to ``path`` as an animated PNG that loops for ever."""

    def __init__(self, path: Path, width: int, height: int, every: Optional[int] = None) -> None:
        self._width, self._height = width, height
        self._pixels: Optional[bytes] = None        # the picture that is not fully written yet
        self._data = b""                            # its compressed scanlines
        self._units = 0                             # source frames it still has to cover
        self._frames = 0                            # PNG frames written
        self._sequence = 0                          # shared by fcTL and fdAT chunks
        self._file: BinaryIO = open(path, "wb")
        self._file.write(_SIGNATURE + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
        self._actl_at = self._file.tell()
        self._file.write(self._actl())
        if every is not None:
            self._file.write(_chunk(_EVERY, struct.pack(">I", every)))

    def _actl(self) -> bytes:
        return _chunk(b"acTL", struct.pack(">II", self._frames, 0))

    def add(self, pixels: bytes, units: int) -> None:
        """Show ``pixels`` (width * height * 4 bytes, top row first) for the next ``units`` source frames."""
        if pixels != self._pixels:
            self._flush()
            row = self._width * 4
            view = memoryview(pixels)
            raw = b"".join(part for y in range(self._height) for part in (b"\x00", view[y * row:(y + 1) * row]))
            self._pixels, self._data = bytes(pixels), zlib.compress(raw, 1)
        self._units += units
        while self._units > MAX_UNITS:
            self._emit(MAX_UNITS)

    def _flush(self) -> None:
        if self._units:
            self._emit(self._units)

    def _emit(self, units: int) -> None:
        """One PNG frame of the current picture. The first frame is also the plain PNG picture (IDAT)."""
        control = struct.pack(">IIIIIHHBB", self._sequence, self._width, self._height, 0, 0, units * FPS_DEN, FPS_NUM, 0, 0)
        self._file.write(_chunk(b"fcTL", control))
        self._sequence += 1
        if self._frames == 0:
            self._file.write(_chunk(b"IDAT", self._data))
        else:
            self._file.write(_chunk(b"fdAT", struct.pack(">I", self._sequence) + self._data))
            self._sequence += 1
        self._frames += 1
        self._units -= units

    def close(self) -> None:
        """Write what is pending, the end and the frame count. Needs at least one picture. Safe to call twice."""
        if self._file.closed:
            return
        self._flush()
        self._file.write(_chunk(b"IEND", b""))
        self._file.seek(self._actl_at)
        self._file.write(self._actl())
        self._file.close()

    def abort(self) -> None:
        """Close the file without finishing it (the caller removes it). Never raises OSError."""
        with contextlib.suppress(OSError):          # a full disk: the flush fails again, the file is closed all the same
            self._file.close()
