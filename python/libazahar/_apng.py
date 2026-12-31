"""An animated PNG written picture by picture from RGBA bytes, standard library only (docs/plans/phase-20.md step 2.1).

Time is counted in source frames of 100/5983 s. A picture equal to the one before it makes that one last longer; a delay
has 16 bits, so one PNG frame covers at most ``MAX_UNITS`` source frames and a longer stillness takes several. The frame
count in ``acTL`` is written when the file is closed. A private chunk ``lzEv`` after it says how many source frames one
recorded picture stands for (``every``). :class:`ApngReader` reads back our own files and nothing else.
"""
from __future__ import annotations

import contextlib
import struct
import zlib
from pathlib import Path
from typing import BinaryIO, Iterator, Optional, Tuple

from .errors import ArgumentError

__all__ = ["ApngReader", "ApngWriter", "FPS_NUM", "FPS_DEN", "MAX_UNITS"]

FPS_NUM, FPS_DEN = 5983, 100            # the console's frame rate is FPS_NUM / FPS_DEN per second
MAX_UNITS = 0xFFFF // FPS_DEN           # 655: the longest delay, units * FPS_DEN / FPS_NUM s, that fits 16 bits
_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_EVERY = b"lzEv"                        # ancillary, private, safe to copy
_MAX_W, _MAX_H = 800, 480               # no picture of ours is larger: checked before memory is taken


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


class ApngReader:
    """Our own animated PNG, one picture at a time: ``for units, rgba in film``. ``size`` is (width, height), ``every``
    None for a file of before ``every`` was written. ArgumentError for a file that is cut short or not one of ours."""

    def __init__(self, path: Path) -> None:
        self._path = path
        try:
            self._file: BinaryIO = open(path, "rb")
        except OSError as exc:
            raise ArgumentError(f"cannot open {path}: {exc.strerror}") from None
        try:
            self._read_head()
        except BaseException:
            self._file.close()
            raise

    def __enter__(self) -> "ApngReader":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self._file.close()

    def _foreign(self) -> ArgumentError:
        return ArgumentError(f"{self._path} is not an animated PNG that record() wrote")

    def _short(self) -> ArgumentError:
        return ArgumentError(f"{self._path} is cut short or damaged")

    def _take(self, count: int) -> bytes:
        data = self._file.read(count)
        if len(data) != count:
            raise self._short()
        return data

    def _next(self, largest: int) -> Tuple[bytes, bytes]:
        """(kind, body) of the next chunk; ``largest`` is the longest body it may have."""
        length, kind = struct.unpack(">I4s", self._take(8))
        if length > largest:
            raise self._foreign()
        body = self._take(length)
        if struct.unpack(">I", self._take(4))[0] != zlib.crc32(kind + body):
            raise self._short()
        return kind, body

    def _read_head(self) -> None:
        if self._file.read(len(_SIGNATURE)) != _SIGNATURE:
            raise self._foreign()
        kind, body = self._next(13)
        if kind != b"IHDR" or len(body) != 13:
            raise self._foreign()
        width, height, *form = struct.unpack(">IIBBBBB", body)
        if form != [8, 6, 0, 0, 0] or not (0 < width <= _MAX_W and 0 < height <= _MAX_H):
            raise self._foreign()
        self.size = (width, height)
        self._raw = height * (width * 4 + 1)                        # bytes of one picture with its filter bytes
        self._largest = self._raw + self._raw // 1000 + 1024        # of one compressed picture
        kind, body = self._next(8)
        if kind != b"acTL" or len(body) != 8:
            raise self._foreign()
        self._count = struct.unpack(">II", body)[0]
        self.every: Optional[int] = None
        at = self._file.tell()
        kind, body = self._next(self._largest)
        if kind == _EVERY and len(body) == 4 and struct.unpack(">I", body)[0] >= 1:
            self.every = struct.unpack(">I", body)[0]
        else:
            self._file.seek(at)

    def __iter__(self) -> Iterator[Tuple[int, bytes]]:
        width, height = self.size
        sequence = frames = 0
        while True:
            kind, body = self._next(self._largest)
            if kind == b"IEND":
                break
            if kind != b"fcTL" or len(body) != 26:
                raise self._foreign()
            number, w, h, x, y, delay, rate, dispose, blend = struct.unpack(">IIIIIHHBB", body)
            if (number, w, h, x, y, rate, dispose, blend) != (sequence, width, height, 0, 0, FPS_NUM, 0, 0) \
                    or delay == 0 or delay % FPS_DEN:
                raise self._foreign()
            sequence += 1
            kind, body = self._next(self._largest)
            if frames == 0:
                if kind != b"IDAT":
                    raise self._foreign()
            else:
                if kind != b"fdAT" or body[:4] != struct.pack(">I", sequence):
                    raise self._foreign()
                body, sequence = body[4:], sequence + 1
            yield delay // FPS_DEN, self._pixels(body)
            frames += 1
        if frames != self._count or not frames:
            raise self._short()

    def _pixels(self, data: bytes) -> bytes:
        unpack = zlib.decompressobj()
        try:
            raw = unpack.decompress(data, self._raw + 1)            # never more than one picture
        except zlib.error:
            raise self._short() from None
        row = self.size[0] * 4 + 1
        if len(raw) != self._raw or not unpack.eof or any(raw[::row]):
            raise self._foreign()
        view = memoryview(raw)
        return b"".join(view[y * row + 1:(y + 1) * row] for y in range(self.size[1]))
