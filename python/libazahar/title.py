"""Title information of a 3DS app: the names in its SMDH, and the ids of an NCCH (docs/USING.md section 2a, ``info``).

Standard library only. A ``.3dsx`` carries an SMDH when its extended header says so; a ``.cia`` carries one in its
meta block; a ``.cxi`` or ``.3ds`` is read best effort from the NCCH header (the names of an encrypted ExeFS stay
unread). The file is untrusted input: nothing in it runs, and every offset and size is checked against the file
before a slice is taken. An unreadable or unknown file is an ``ArgumentError`` that names the path.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from .errors import ArgumentError

__all__ = ["TitleInfo", "title_info"]

SMDH_MAGIC = b"SMDH"
SMDH_HEADER = 8                      # magic, version u16, reserved u16
SMDH_ENTRY = 0x200                   # short title 0x80, long title 0x100, publisher 0x80 (UTF-16LE)
SMDH_SHORT, SMDH_LONG, SMDH_PUBLISHER = 0x80, 0x100, 0x80
SMDH_LANGUAGES = 16
SMDH_ENGLISH = 1                     # the language index tried first; then the first non-empty one
SMDH_MIN_BYTES = SMDH_HEADER + SMDH_LANGUAGES * SMDH_ENTRY
_3DSX_MAGIC = b"3DSX"
_3DSX_BASE_HEADER = 0x20             # a header this long has no SMDH
_3DSX_EXT_HEADER = 0x2C              # then: smdh offset u32, smdh size u32, romfs offset u32 (at 0x20, 0x24, 0x28)
_NCCH_MAGIC_AT = 0x100
_NCCH_MIN = 0x200
_NCSD_PART_TABLE = 0x120             # partition 0: offset and size in media units of 0x200
_MEDIA_UNIT = 0x200
_CIA_META_SMDH = 0x400               # the SMDH sits this far into the CIA meta block
_CIA_ALIGN = 64
_CIA_HEADER_SIZE = 0x2020
_MAX_HEAD = 64 << 20                  # bytes read from the start of the file: every field sits in them


@dataclass(frozen=True)
class TitleInfo:
    """What one app file says about itself. Empty strings and ``None`` mean the file does not carry that field.

    ``kind`` is ``3dsx``, ``cia``, ``ncch`` (``.cxi``) or ``ncsd`` (``.3ds`` / ``.cci``). ``short_title`` and
    ``long_title`` and ``publisher`` come from the SMDH (English, else the first language that has a title);
    ``title_id`` and ``product_code`` come from an NCCH header.
    """

    path: Path
    kind: str
    short_title: str = ""
    long_title: str = ""
    publisher: str = ""
    title_id: Optional[int] = None
    product_code: str = ""

    def as_dict(self) -> dict:
        """The fields as a JSON-ready dict (path as text, title id as ``0x`` hex or ``None``)."""
        return {"path": str(self.path), "kind": self.kind, "short_title": self.short_title,
                "long_title": self.long_title, "publisher": self.publisher,
                "title_id": None if self.title_id is None else f"0x{self.title_id:016X}",
                "product_code": self.product_code}


def _text(raw: bytes) -> str:
    """A UTF-16LE field up to its first NUL; bad pairs become U+FFFD."""
    return raw.decode("utf-16-le", errors="replace").split("\0", 1)[0].strip()


def _smdh_titles(blob: bytes) -> tuple:
    """(short, long, publisher) from an SMDH blob; ``("", "", "")`` when it is not a whole SMDH."""
    if len(blob) < SMDH_MIN_BYTES or blob[:4] != SMDH_MAGIC:
        return "", "", ""
    for language in (SMDH_ENGLISH, *range(SMDH_LANGUAGES)):
        at = SMDH_HEADER + language * SMDH_ENTRY
        short = _text(blob[at:at + SMDH_SHORT])
        if short:
            long_at = at + SMDH_SHORT
            return (short, _text(blob[long_at:long_at + SMDH_LONG]),
                    _text(blob[long_at + SMDH_LONG:long_at + SMDH_LONG + SMDH_PUBLISHER]))
    return "", "", ""


def _slice(data: bytes, offset: int, size: int) -> bytes:
    """``data[offset:offset+size]`` or ``b""`` when it does not lie inside ``data``."""
    if offset < 0 or size < 0 or offset + size > len(data):
        return b""
    return data[offset:offset + size]


def _from_3dsx(path: Path, data: bytes) -> TitleInfo:
    header_size = struct.unpack_from("<H", data, 4)[0] if len(data) >= 6 else 0
    if header_size < _3DSX_EXT_HEADER or len(data) < _3DSX_EXT_HEADER:
        return TitleInfo(path, "3dsx")
    smdh_offset, smdh_size = struct.unpack_from("<II", data, 0x20)
    short, long_, publisher = _smdh_titles(_slice(data, smdh_offset, smdh_size))
    return TitleInfo(path, "3dsx", short, long_, publisher)


def _from_ncch(path: Path, data: bytes, kind: str = "ncch") -> TitleInfo:
    if len(data) < _NCCH_MIN or data[_NCCH_MAGIC_AT:_NCCH_MAGIC_AT + 4] != b"NCCH":
        raise ArgumentError(f"{path} has no NCCH header")
    title_id = struct.unpack_from("<Q", data, 0x118)[0]
    code = data[0x150:0x160].split(b"\0", 1)[0].decode("ascii", errors="replace")
    return TitleInfo(path, kind, title_id=title_id, product_code=code)


def _from_ncsd(path: Path, data: bytes) -> TitleInfo:
    if len(data) < _NCSD_PART_TABLE + 8:
        raise ArgumentError(f"{path} is too short for an NCSD header")
    units, size_units = struct.unpack_from("<II", data, _NCSD_PART_TABLE)
    inner = _slice(data, units * _MEDIA_UNIT, min(size_units * _MEDIA_UNIT, _NCCH_MIN))
    found = _from_ncch(path, inner)
    return TitleInfo(path, "ncsd", title_id=found.title_id, product_code=found.product_code)


def _align(value: int) -> int:
    return (value + _CIA_ALIGN - 1) // _CIA_ALIGN * _CIA_ALIGN


def _from_cia(path: Path, data: bytes) -> TitleInfo:
    if len(data) < 0x20:
        raise ArgumentError(f"{path} is too short for a CIA header")
    header, _type, _version, certs, ticket, tmd, meta = struct.unpack_from("<IHHIIII", data, 0)
    at = _align(header)
    for part in (certs, ticket, tmd):
        at = _align(at + part)
    short, long_, publisher = "", "", ""
    if meta >= _CIA_META_SMDH + SMDH_MIN_BYTES:
        content = _align(at + meta)
        short, long_, publisher = _smdh_titles(_slice(data, at + _CIA_META_SMDH, content - at - _CIA_META_SMDH))
    return TitleInfo(path, "cia", short, long_, publisher)


def title_info(app: Union[str, Path]) -> TitleInfo:
    """Read ``app`` and return its :class:`TitleInfo`.

    Reads the first 64 MiB only. Raises ``ArgumentError`` when the file is missing or neither a 3DSX, a CIA, a CXI nor a 3DS file
    (an ``.elf`` has no title: it is refused too). A known file with no SMDH gives empty titles, not an error.
    """
    path = Path(app)
    if not path.is_file():
        raise ArgumentError(f"app {path} is not a file")
    with path.open("rb") as handle:
        data = handle.read(_MAX_HEAD)
    if data[:4] == _3DSX_MAGIC:
        return _from_3dsx(path, data)
    if data[_NCCH_MAGIC_AT:_NCCH_MAGIC_AT + 4] == b"NCCH":
        return _from_ncch(path, data)
    if data[_NCCH_MAGIC_AT:_NCCH_MAGIC_AT + 4] == b"NCSD":
        return _from_ncsd(path, data)
    if len(data) >= 4 and struct.unpack_from("<I", data, 0)[0] == _CIA_HEADER_SIZE:
        return _from_cia(path, data)
    raise ArgumentError(f"{path} is not a 3DSX, CIA, CXI or 3DS file")
