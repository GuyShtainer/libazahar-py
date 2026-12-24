"""Title information of a 3DS app: the names in its SMDH, and the ids of an NCCH (docs/USING.md section 2a, ``info``).

Standard library only. A ``.3dsx`` carries an SMDH when its extended header says so; a ``.cia`` carries one in its
meta block, else its first program's icon is used; a ``.cxi`` or ``.3ds`` gives the ids of its NCCH header and the
names of its icon (an encrypted program gives ids only: nothing is decrypted). The file is untrusted input: nothing
in it runs, and every offset and size is checked against the file before it is used. An unreadable or unknown file
is an ``ArgumentError`` that names the path; a damaged part of a known one leaves its fields empty.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from ._ncch import Cia, Ncch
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
_NCSD_PART_TABLE = 0x120             # partition 0: offset and size in media units of 0x200
_MEDIA_UNIT = 0x200
_CIA_META_SMDH = 0x400               # the SMDH sits this far into the CIA meta block
_CIA_HEADER_SIZE = 0x2020
_MAX_HEAD = 64 << 20                  # bytes of a .3dsx read from its start: its fields sit in them
_HEAD = _NCSD_PART_TABLE + 8         # enough to know the kind, and an NCSD's partition 0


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


def _names(ncch: Ncch) -> tuple:
    """(short, long, publisher) from the program's icon; empty for an encrypted or damaged one."""
    try:
        return _smdh_titles(ncch.icon())
    except ArgumentError:
        return "", "", ""


def _from_ncch(path: Path, kind: str = "ncch", at: int = 0) -> TitleInfo:
    ncch = Ncch(path, at)
    return TitleInfo(path, kind, *_names(ncch), title_id=ncch.title_id, product_code=ncch.product_code)


def _from_ncsd(path: Path, head: bytes) -> TitleInfo:
    if len(head) < _NCSD_PART_TABLE + 8:
        raise ArgumentError(f"{path} is too short for an NCSD header")
    units, size_units = struct.unpack_from("<II", head, _NCSD_PART_TABLE)
    if not size_units:
        raise ArgumentError(f"{path} has no NCCH header")
    return _from_ncch(path, "ncsd", units * _MEDIA_UNIT)


def _meta_smdh(cia: Cia) -> bytes:
    """The SMDH of the meta block behind the contents; ``b""`` when the file does not hold one."""
    at = cia.meta_offset + _CIA_META_SMDH
    if cia.meta_size < _CIA_META_SMDH + SMDH_MIN_BYTES or at + SMDH_MIN_BYTES > cia.path.stat().st_size:
        return b""
    with cia.path.open("rb") as handle:
        handle.seek(at)
        return handle.read(SMDH_MIN_BYTES)


def _from_cia(path: Path) -> TitleInfo:
    if path.stat().st_size < 0x20:
        raise ArgumentError(f"{path} is too short for a CIA header")
    try:
        cia = Cia(path)
    except ArgumentError:
        return TitleInfo(path, "cia")
    names = _smdh_titles(_meta_smdh(cia))
    title_id, product_code = None, ""
    try:
        title_id = cia.title_id
        program = Ncch(path, cia.program_offset)
        title_id, product_code = program.title_id, program.product_code
        if not names[0] and not any(c.encrypted for c in cia.contents if c.index == 0):
            names = _names(program)
    except ArgumentError:
        pass                          # a broken title metadata or program: what was read so far stands
    return TitleInfo(path, "cia", *names, title_id=title_id, product_code=product_code)


def title_info(app: Union[str, Path]) -> TitleInfo:
    """Read ``app`` and return its :class:`TitleInfo`.

    Reads only the parts it needs (of a ``.3dsx``, the first 64 MiB). Raises ``ArgumentError`` when the file is
    missing or neither a 3DSX, a CIA, a CXI nor a 3DS file (an ``.elf`` has no title: it is refused too). A known
    file with no SMDH gives empty titles, not an error.
    """
    path = Path(app)
    if not path.is_file():
        raise ArgumentError(f"app {path} is not a file")
    with path.open("rb") as handle:
        data = handle.read(_HEAD)
        if data[:4] == _3DSX_MAGIC:
            data += handle.read(_MAX_HEAD - len(data))
            return _from_3dsx(path, data)
    if data[_NCCH_MAGIC_AT:_NCCH_MAGIC_AT + 4] == b"NCCH":
        return _from_ncch(path)
    if data[_NCCH_MAGIC_AT:_NCCH_MAGIC_AT + 4] == b"NCSD":
        return _from_ncsd(path, data)
    if len(data) >= 4 and struct.unpack_from("<I", data, 0)[0] == _CIA_HEADER_SIZE:
        return _from_cia(path)
    raise ArgumentError(f"{path} is not a 3DSX, CIA, CXI or 3DS file")
