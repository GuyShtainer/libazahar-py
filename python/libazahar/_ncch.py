"""Read unencrypted homebrew ``.cxi`` (NCCH) and ``.cia`` files, and write a copy of an NCCH with new code or RomFS.

Written from public format descriptions: NCCH and CIA after the 3dbrew wiki, with Azahar's source (GPLv2 or later)
where a detail comes from it (2026-12-24).

Encrypted files are refused: there is no key and no decryption here. The ticket of a CIA is stepped over by its
length. Signatures and hashes of the headers are not checked (a CIA's program is compared with its recorded sha256).
The files are untrusted input: every offset and size is checked against the real file before it is used. A broken
file is an ``ArgumentError`` "<file> is damaged: ...". Standard library only.
"""
from __future__ import annotations

import hashlib
import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Iterator, Optional, Tuple

from .errors import ArgumentError, BootError

__all__ = ["ENCRYPTED_TEXT", "encrypted_error", "is_refusal", "check_plain", "Content", "Cia", "Ncch"]

ENCRYPTED_TEXT = "{} is encrypted. libazahar runs unencrypted homebrew only."
_REFUSAL_MARK = "_encrypted_refusal"

_PIECE = 1 << 20                     # large files are read and copied in pieces of this size
_UNIT = 0x200                        # offsets and sizes of an NCCH and an NCSD count in these
_MAGIC_AT = 0x100
_FLAGS_AT = 0x18F                    # bit 0x04 set: the program is stored plain
_FLAG_PLAIN = 0x04
_NCSD_PART_TABLE = 0x120             # partition 0: offset and size in units

_CIA_HEADER = 0x2020
_CIA_ALIGN = 64
_CIA_BITS_AT = 0x20                  # one bit per content index, index 0 is 0x80 of the first byte
_SIGNATURE_BODY = {0x10003: 0x240, 0x10004: 0x140, 0x10005: 0x80}     # where the title metadata's body starts
_TMD_TITLE_ID, _TMD_COUNT, _TMD_RECORDS = 0x4C, 0x9E, 0x9C4
_TMD_RECORD = struct.Struct(">IHHQ32s")
_TYPE_ENCRYPTED = 0x0001


def encrypted_error(shown: Path) -> BootError:
    """The one refusal of an encrypted file, naming ``shown``; :func:`is_refusal` knows it again."""
    error = BootError(ENCRYPTED_TEXT.format(shown))
    setattr(error, _REFUSAL_MARK, True)
    return error


def is_refusal(exc: BaseException) -> bool:
    """True for an error made by :func:`encrypted_error`."""
    return getattr(exc, _REFUSAL_MARK, False) is True


def _damaged(path: Path, what: str) -> ArgumentError:
    return ArgumentError(f"{path} is damaged: {what}")


def _size_of(handle: BinaryIO) -> int:
    return os.fstat(handle.fileno()).st_size


def _read_at(handle: BinaryIO, path: Path, offset: int, count: int, what: str) -> bytes:
    """``count`` bytes at ``offset``; "damaged" when they do not all lie inside the file."""
    if offset < 0 or count < 0 or offset + count > _size_of(handle):
        raise _damaged(path, f"{what} lies past the end of the file")
    handle.seek(offset)
    data = handle.read(count)
    if len(data) != count:
        raise _damaged(path, f"{what} is cut short")
    return data


def _pieces(handle: BinaryIO, path: Path, offset: int, size: int, what: str) -> Iterator[bytes]:
    """The ``size`` bytes at ``offset``, 1 MiB at a time; "damaged" before the first one if they do not fit."""
    if offset < 0 or size < 0 or offset + size > _size_of(handle):
        raise _damaged(path, f"{what} lies past the end of the file")
    handle.seek(offset)
    while size:
        piece = handle.read(min(size, _PIECE))
        if not piece:
            raise _damaged(path, f"{what} is cut short")
        size -= len(piece)
        yield piece


def _check_target(out: Path, source: Path) -> None:
    """Refuse to write onto the file that is being read."""
    if out.exists() and os.path.samefile(out, source):
        raise ArgumentError(f"{out} is the file being read")


def _align(value: int, border: int) -> int:
    return (value + border - 1) // border * border


class Ncch:
    """One NCCH program, ``at`` bytes into ``path``. The constructor reads its header and tests nothing but the magic."""

    def __init__(self, path: Path, at: int = 0) -> None:
        self.path = Path(path)
        self.at = at
        with self.path.open("rb") as handle:
            header = _read_at(handle, self.path, at, _UNIT, "the NCCH header")
        if header[_MAGIC_AT:_MAGIC_AT + 4] != b"NCCH":
            raise _damaged(self.path, "there is no NCCH header")
        self._header = header
        self.title_id: int = struct.unpack_from("<Q", header, 0x118)[0]
        self.product_code: str = header[0x150:0x160].split(b"\0", 1)[0].decode("ascii", errors="replace")
        self.plain: bool = bool(header[_FLAGS_AT] & _FLAG_PLAIN)


@dataclass(frozen=True)
class Content:
    """One record of a CIA's title metadata. ``offset`` and ``size`` are in bytes; an absent one takes no room."""

    index: int
    encrypted: bool
    present: bool
    offset: int
    size: int
    sha256: bytes


class Cia:
    """A CIA file. The constructor reads its header; the title metadata is read at first use."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        with self.path.open("rb") as handle:
            header = _read_at(handle, self.path, 0, _CIA_HEADER, "the CIA header")
        length, _type, _version, certs, ticket, tmd, meta, content = struct.unpack_from("<IHHIIIIQ", header, 0)
        if length != _CIA_HEADER:
            raise _damaged(self.path, "this is no CIA header")
        self._present = header[_CIA_BITS_AT:]
        at = _align(_CIA_HEADER, _CIA_ALIGN)
        at = _align(at + certs, _CIA_ALIGN)
        self._tmd_at = _align(at + ticket, _CIA_ALIGN)          # the ticket is only stepped over
        self._tmd_size = tmd
        self._content_at = _align(self._tmd_at + tmd, _CIA_ALIGN)
        self.meta_offset: int = _align(self._content_at + content, _CIA_ALIGN)
        self.meta_size: int = meta
        self._tmd: Optional[Tuple[int, Tuple[Content, ...]]] = None

    def _title_metadata(self) -> Tuple[int, Tuple[Content, ...]]:
        if self._tmd is None:
            self._tmd = self._read_title_metadata()
        return self._tmd

    def _read_title_metadata(self) -> Tuple[int, Tuple[Content, ...]]:
        outside = "the title metadata does not hold its records"
        with self.path.open("rb") as handle:
            def part(offset: int, count: int) -> bytes:
                if offset + count > self._tmd_size:
                    raise _damaged(self.path, outside)
                return _read_at(handle, self.path, self._tmd_at + offset, count, "the title metadata")

            body = _SIGNATURE_BODY.get(struct.unpack(">I", part(0, 4))[0])
            if body is None:
                raise _damaged(self.path, "the title metadata has an unknown signature type")
            head = part(body, _TMD_RECORDS)
            title_id = struct.unpack_from(">Q", head, _TMD_TITLE_ID)[0]
            count = struct.unpack_from(">H", head, _TMD_COUNT)[0]
            records = part(body + _TMD_RECORDS, count * _TMD_RECORD.size)
        contents = []
        offset = self._content_at
        for _id, index, kind, size, sha256 in _TMD_RECORD.iter_unpack(records):
            present = bool(self._present[index >> 3] & (0x80 >> (index & 7)))
            contents.append(Content(index, bool(kind & _TYPE_ENCRYPTED), present, offset, size, sha256))
            if present:
                offset += size
        return title_id, tuple(contents)

    @property
    def title_id(self) -> int:
        return self._title_metadata()[0]

    @property
    def contents(self) -> Tuple[Content, ...]:
        return self._title_metadata()[1]

    def _first(self) -> Optional[Content]:
        """The content with index 0 when the file holds it."""
        return next((c for c in self.contents if c.index == 0 and c.present), None)

    @property
    def program_offset(self) -> int:
        """Where the first program (content index 0) starts."""
        first = self._first()
        if first is None:
            raise _damaged(self.path, "its first program is missing")
        return first.offset

    def write_program(self, out: Path) -> None:
        """Write the first program (content index 0) to ``out`` and compare its sha256.

        Raises ``ArgumentError`` when it is missing or damaged, :func:`encrypted_error` when its record says
        encrypted. ``out`` is removed when anything fails.
        """
        out = Path(out)
        offset = self.program_offset
        first = self._first()
        if first.encrypted:
            raise encrypted_error(self.path)
        _check_target(out, self.path)
        digest = hashlib.sha256()
        with self.path.open("rb") as source:
            try:
                with out.open("wb") as target:
                    for piece in _pieces(source, self.path, offset, first.size, "the first program"):
                        digest.update(piece)
                        target.write(piece)
                if digest.digest() != first.sha256:
                    raise _damaged(self.path, "the first program does not match its sha256")
            except BaseException:
                out.unlink(missing_ok=True)
                raise


def _encrypted_ncch(handle: BinaryIO, at: int) -> bool:
    """True when an NCCH header starts at ``at`` and does not say "plain". Anything else is False."""
    if at + _FLAGS_AT >= _size_of(handle):
        return False
    handle.seek(at)
    head = handle.read(_FLAGS_AT + 1)
    return head[_MAGIC_AT:_MAGIC_AT + 4] == b"NCCH" and not head[_FLAGS_AT] & _FLAG_PLAIN


def check_plain(path: Path, shown: Optional[Path] = None) -> None:
    """Raise :func:`encrypted_error` (naming ``shown``, else ``path``) when ``path`` holds an encrypted program.

    The kind is known by content: NCCH (``.cxi``), NCSD (``.3ds``: partition 0) or CIA (the flags of its present
    contents, then its first program). Any other file passes. Only the bytes needed are read.
    """
    path = Path(path)
    shown = path if shown is None else Path(shown)
    with path.open("rb") as handle:
        head = handle.read(_NCSD_PART_TABLE + 8)
        magic = head[_MAGIC_AT:_MAGIC_AT + 4]
        if magic == b"NCCH":
            if _encrypted_ncch(handle, 0):
                raise encrypted_error(shown)
        elif magic == b"NCSD":
            if len(head) == _NCSD_PART_TABLE + 8:
                units = struct.unpack_from("<I", head, _NCSD_PART_TABLE)[0]
                if _encrypted_ncch(handle, units * _UNIT):
                    raise encrypted_error(shown)
        elif head[:4] == struct.pack("<I", _CIA_HEADER):
            cia = Cia(path)
            if any(c.encrypted and c.present for c in cia.contents):
                raise encrypted_error(shown)
            first = cia._first()
            if first is not None and _encrypted_ncch(handle, first.offset):
                raise encrypted_error(shown)
