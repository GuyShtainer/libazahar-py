"""Read unencrypted homebrew ``.cxi`` (NCCH) and ``.cia`` files, and write a copy of an NCCH with new code or RomFS.

Written from public format descriptions: NCCH and CIA after the 3dbrew wiki, with Azahar's source (GPLv2 or later)
where a detail comes from it (2026-12-24).

The LZSS decompression is ported from Azahar's ``src/core/file_sys/ncch_container.cpp``:
Copyright 2017-2026 Citra Emulator Project / Azahar Emulator Project
Licensed under GPLv2 or any later version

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
from typing import BinaryIO, Iterator, List, Optional, Tuple

from .errors import ArgumentError, BootError

__all__ = ["ENCRYPTED_TEXT", "encrypted_error", "is_refusal", "check_plain", "Content", "Cia", "Ncch"]

ENCRYPTED_TEXT = "{} is encrypted. libazahar runs unencrypted homebrew only."
_REFUSAL_MARK = "_encrypted_refusal"

_PIECE = 1 << 20                     # large files are read and copied in pieces of this size
_UNIT = 0x200                        # offsets and sizes of an NCCH and an NCSD count in these
_MAGIC_AT = 0x100
_FLAGS_AT = 0x18F                    # bit 0x04 set: the program is stored plain
_FLAG_PLAIN = 0x04
_FLAG_NO_ROMFS = 0x02
_CONTENT_SIZE_AT = 0x104             # in units
_COPY_LIMIT = 1 << 32                # the core's RomFS offset has 32 bits
_EXHEADER_SIZE_AT = 0x180
_EXEFS_AT, _ROMFS_AT = 0x1A0, 0x1B0  # offset and size of the region, in units
_EXH_HEAD = 0x40                     # the part of the exheader read here: the code set
_EXH_FLAGS, _EXH_PAGES = 0x0D, (0x14, 0x24, 0x34)     # bit 0: compressed code; page counts of text, ro, data
_PAGE = 0x1000
_EXEFS_ENTRY = struct.Struct("<8sII")
_EXEFS_ENTRIES = 8                   # the header is one unit; section data follows it
_MAX_SECTION = 128 << 20             # no ExeFS section, packed or unpacked, is read beyond this
_ROMFS_LEAD = 0x1000                 # bytes of a RomFS region before its level-3 block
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


def _unpack_code(packed: bytes, size: int) -> Optional[bytearray]:
    """Backward LZSS: ``size`` bytes out of ``packed`` (``len(packed) <= size``), or None for a bad stream.

    Ported from Azahar (see the head of this file); every index is checked, and ``index`` only moves down.
    """
    word = struct.unpack_from("<I", packed, len(packed) - 8)[0]
    top, bottom = word >> 24, word & 0xFFFFFF
    if top > len(packed) or bottom > len(packed):
        return None
    data = bytearray(size)
    data[:len(packed)] = packed
    out, index, stop = size, len(packed) - top, len(packed) - bottom
    while index > stop:
        index -= 1
        control = packed[index]
        for _ in range(8):
            if index <= stop or index <= 0 or out <= 0:
                break
            if control & 0x80:
                if index < 2:
                    return None
                index -= 2
                segment = packed[index] | packed[index + 1] << 8
                length, distance = (segment >> 12) + 3, (segment & 0x0FFF) + 2
                if out < length:
                    return None
                for _ in range(length):
                    if out + distance >= size:
                        return None
                    out -= 1
                    data[out] = data[out + 1 + distance]
            else:
                index -= 1
                out -= 1
                data[out] = packed[index]
            control <<= 1
    return data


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

    def _region(self, field: int, what: str) -> Optional[Tuple[int, int]]:
        """(offset in the file, size) of the region named at ``field`` of the header; None when there is none."""
        offset, size = struct.unpack_from("<II", self._header, field)
        if not size:
            return None
        if not offset:
            raise _damaged(self.path, f"{what} lies inside the header")
        return self.at + offset * _UNIT, size * _UNIT

    def _sections(self, handle: BinaryIO) -> List[Tuple[bytes, int, int]]:
        """The ExeFS as (8-byte name, offset in the file, size), in the order of its header."""
        region = self._region(_EXEFS_AT, "the ExeFS")
        if region is None:
            return []
        start, length = region
        if start + length > _size_of(handle):
            raise _damaged(self.path, "the ExeFS lies past the end of the file")
        head = _read_at(handle, self.path, start, _UNIT, "the ExeFS header")
        found = []
        for number in range(_EXEFS_ENTRIES):
            name, offset, size = _EXEFS_ENTRY.unpack_from(head, number * _EXEFS_ENTRY.size)
            if not size and name == bytes(8):
                continue
            if _UNIT + offset + size > length:
                raise _damaged(self.path, "an ExeFS section lies outside the ExeFS")
            found.append((name, start + _UNIT + offset, size))
        return found

    def _section(self, handle: BinaryIO, name: bytes) -> Optional[Tuple[int, int]]:
        wanted = name.ljust(8, b"\0")
        return next(((offset, size) for found, offset, size in self._sections(handle) if found == wanted), None)

    def _exheader(self, handle: BinaryIO) -> bytes:
        if not struct.unpack_from("<I", self._header, _EXHEADER_SIZE_AT)[0]:
            raise _damaged(self.path, "there is no extended header")
        return _read_at(handle, self.path, self.at + _UNIT, _EXH_HEAD, "the extended header")

    def icon(self) -> bytes:
        """The ExeFS icon (an SMDH) of a plain program; ``b""`` when it has none or is not plain."""
        if not self.plain:
            return b""
        with self.path.open("rb") as handle:
            found = self._section(handle, b"icon")
            if found is None or found[1] > _MAX_SECTION:
                return b""
            return _read_at(handle, self.path, *found, "the icon")

    def code(self) -> bytes:
        """The program code (ExeFS ``.code``), unpacked when the exheader says it is compressed."""
        with self.path.open("rb") as handle:
            exheader = self._exheader(handle)
            found = self._section(handle, b".code")
            if found is None:
                raise _damaged(self.path, "there is no code")
            offset, size = found
            if size > _MAX_SECTION:
                raise _damaged(self.path, f"the code claims {size} bytes")
            if not exheader[_EXH_FLAGS] & 1:
                return _read_at(handle, self.path, offset, size, "the code")
            if size < 8:
                raise _damaged(self.path, "the compressed code is too short")
            # the unpacked size stands in the last 4 bytes: judge it before anything of that size is made
            unpacked = size + struct.unpack("<I", _read_at(handle, self.path, offset + size - 4, 4, "the code"))[0]
            pages = sum(struct.unpack_from("<I", exheader, at)[0] for at in _EXH_PAGES)
            if unpacked > min(pages * _PAGE, _MAX_SECTION):
                raise _damaged(self.path, f"the code claims {unpacked} bytes")
            packed = _read_at(handle, self.path, offset, size, "the code")
        data = _unpack_code(packed, unpacked)
        if data is None:
            raise _damaged(self.path, "the compressed code is broken")
        return bytes(data)

    def romfs(self) -> Optional[Tuple[int, int]]:
        """(offset in the file, size) of the RomFS level-3 block, or None when there is no RomFS."""
        offset, size = struct.unpack_from("<II", self._header, _ROMFS_AT)
        if not offset or not size:
            return None
        start, length = self.at + offset * _UNIT, size * _UNIT
        with self.path.open("rb") as handle:
            if length <= _ROMFS_LEAD or start + length > _size_of(handle):
                raise _damaged(self.path, "the RomFS does not fit in the file")
        return start + _ROMFS_LEAD, length - _ROMFS_LEAD

    def write(self, out: Path, code: Optional[bytes], romfs: Optional[Path]) -> None:
        """Write a copy of this program to ``out`` with new ``code`` and/or a new RomFS; None keeps the old one.

        ``code`` is stored uncompressed, in a new ExeFS that holds the other sections as they are. ``romfs`` is a
        file with the whole region (its first 0x1000 bytes stand before the level-3 block). Both are appended, so
        every other byte of the program stays; the header hashes go stale, which the core does not check (a console
        would refuse the copy). ``ArgumentError`` when the program does not start the file, is damaged, or the copy
        would reach 4 GiB; :func:`encrypted_error` when it is not plain. ``out`` is removed when anything fails.
        """
        out = Path(out)
        if self.at:
            raise ArgumentError(f"{self.path}: only a program at the start of its file can be rewritten")
        if not self.plain:
            raise encrypted_error(self.path)
        _check_target(out, self.path)
        with self.path.open("rb") as source:
            old_size = _size_of(source)
            end = _align(old_size, _UNIT)
            header = bytearray(self._header)
            sections: list = []              # (name, offset, size) in the old file; offset None for the new code
            if code is not None:
                flags = self._exheader(source)[_EXH_FLAGS]
                sections = self._sections(source)
                names = [name for name, _, _ in sections]
                if b".code".ljust(8, b"\0") not in names:
                    raise _damaged(self.path, "there is no code")
                number = names.index(b".code".ljust(8, b"\0"))
                sections[number] = (names[number], None, len(code))
                exefs_size = _UNIT + sum(_align(size, _UNIT) for _, _, size in sections)
                struct.pack_into("<II", header, _EXEFS_AT, end // _UNIT, exefs_size // _UNIT)
                exefs_head = bytearray(_read_at(source, self.path, self._region(_EXEFS_AT, "the ExeFS")[0], _UNIT,
                                                "the ExeFS header"))
                end += exefs_size
            romfs_size = 0
            if romfs is not None:
                romfs_size = Path(romfs).stat().st_size
                struct.pack_into("<II", header, _ROMFS_AT, end // _UNIT, _align(romfs_size, _UNIT) // _UNIT)
                header[_FLAGS_AT] &= ~_FLAG_NO_ROMFS & 0xFF
                end += _align(romfs_size, _UNIT)
            if end >= _COPY_LIMIT:
                raise ArgumentError(f"the copy of {self.path} would reach 4 GiB")
            struct.pack_into("<I", header, _CONTENT_SIZE_AT, end // _UNIT)
            try:
                with out.open("wb") as target:
                    def pad() -> None:
                        target.write(bytes(-target.tell() % _UNIT))

                    for piece in _pieces(source, self.path, 0, old_size, "the program"):
                        target.write(piece)
                    pad()
                    if code is not None:
                        exefs_head[:_EXEFS_ENTRIES * _EXEFS_ENTRY.size] = bytes(_EXEFS_ENTRIES * _EXEFS_ENTRY.size)
                        at = 0
                        for number, (name, _, size) in enumerate(sections):
                            _EXEFS_ENTRY.pack_into(exefs_head, number * _EXEFS_ENTRY.size, name, at, size)
                            at += _align(size, _UNIT)
                        target.write(exefs_head)
                        for _, offset, size in sections:
                            for piece in ((code,) if offset is None else
                                          _pieces(source, self.path, offset, size, "an ExeFS section")):
                                target.write(piece)
                            pad()
                    if romfs is not None:
                        with Path(romfs).open("rb") as block:
                            for piece in _pieces(block, Path(romfs), 0, romfs_size, "the RomFS"):
                                target.write(piece)
                        pad()
                    target.seek(0)
                    target.write(header)
                    if code is not None:
                        target.seek(_UNIT + _EXH_FLAGS)
                        target.write(bytes((flags & 0xFE,)))
            except BaseException:
                out.unlink(missing_ok=True)
                raise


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
