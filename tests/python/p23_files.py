"""Synthetic ``.cxi``, ``.cia`` and ``.3ds`` files for the phase 23 tests, made in memory.

Only the fields libazahar reads are filled; signatures and header hashes are zero.
"""
from __future__ import annotations

import hashlib
import struct
from typing import Iterable, Optional, Sequence

TITLE_ID = 0x000400000FF3FE00
UNIT = 0x200
EXHEADER_BYTES = 0x800


def _pad(data: bytes, border: int) -> bytes:
    return data + bytes(-len(data) % border)


def make_smdh(short: str = "lazpy test app") -> bytes:
    """An SMDH (icon) whose English short title is ``short``."""
    blob = bytearray(0x36C0)
    blob[:4] = b"SMDH"
    raw = short.encode("utf-16-le")
    blob[0x208:0x208 + len(raw)] = raw
    return bytes(blob)


def _exefs(sections: Sequence[tuple]) -> bytes:
    """An ExeFS of (name, bytes) sections: 8 entries of 16 bytes, then the data from byte 0x200."""
    head, body = bytearray(UNIT), b""
    for number, (name, data) in enumerate(sections):
        struct.pack_into("<8sII", head, number * 16, name, len(body), len(data))
        body += _pad(data, UNIT)
    return bytes(head) + body


def make_ncch(code: bytes, *, romfs: Optional[bytes] = None, flags: int = 0x07, compress: bool = False,
              icon: bytes = b"", banner: bytes = b"", title_id: int = TITLE_ID,
              product: str = "CTR-P-LAZF") -> bytes:
    """An NCCH: header, exheader, ExeFS (``.code``, ``icon``, ``banner``) and, when given, the RomFS region.

    ``code`` is stored as given (``pack_code`` it first and set ``compress`` for a compressed one); the exheader's
    page counts fit the unpacked code. ``romfs`` is the whole region, its first 0x1000 bytes before level 3.
    """
    exheader = bytearray(EXHEADER_BYTES)
    exheader[0x0D] = 1 if compress else 0
    size = len(code) + (struct.unpack_from("<I", code, len(code) - 4)[0] if compress else 0)
    struct.pack_into("<I", exheader, 0x14, (size + 0xFFF) // 0x1000)
    sections = [(b".code", code)] + [(name, data) for name, data in ((b"icon", icon), (b"banner", banner)) if data]
    exefs = _exefs(sections)
    header = bytearray(UNIT)
    header[0x100:0x104] = b"NCCH"
    struct.pack_into("<Q", header, 0x118, title_id)
    header[0x150:0x150 + len(product)] = product.encode()
    struct.pack_into("<I", header, 0x180, 0x400)
    header[0x18F] = flags
    start = UNIT + EXHEADER_BYTES
    struct.pack_into("<II", header, 0x1A0, start // UNIT, len(exefs) // UNIT)
    body = bytes(exheader) + exefs
    if romfs is not None:
        struct.pack_into("<II", header, 0x1B0, (UNIT + len(body)) // UNIT, len(_pad(romfs, UNIT)) // UNIT)
        body += _pad(romfs, UNIT)
    struct.pack_into("<I", header, 0x104, (UNIT + len(body)) // UNIT)
    return bytes(header) + body


def make_cia(contents: Sequence[bytes], *, meta: bytes = b"", present: Optional[Iterable[int]] = None,
             encrypted: Iterable[int] = (), title_id: int = TITLE_ID, certs: int = 0xA01,
             ticket: int = 0x351) -> bytes:
    """A CIA of ``contents`` (index = position). ``present`` lists the indexes that are in the file (default: all),
    ``encrypted`` those whose title-metadata record says so. Section sizes are odd, so each needs its alignment."""
    present = set(range(len(contents)) if present is None else present)
    tmd = bytearray(0x140 + 0x9C4)
    struct.pack_into(">I", tmd, 0, 0x10004)
    struct.pack_into(">Q", tmd, 0x140 + 0x4C, title_id)
    struct.pack_into(">H", tmd, 0x140 + 0x9E, len(contents))
    for index, data in enumerate(contents):
        tmd += struct.pack(">IHHQ32s", index, index, 1 if index in set(encrypted) else 0, len(data),
                           hashlib.sha256(data).digest())
    tmd += bytes(1)
    stored = b"".join(data for index, data in enumerate(contents) if index in present)
    header = bytearray(0x2020)
    struct.pack_into("<IHHIIIIQ", header, 0, 0x2020, 0, 0, certs, ticket, len(tmd), len(meta), len(stored))
    for index in present:
        header[0x20 + (index >> 3)] |= 0x80 >> (index & 7)
    out = _pad(bytes(header), 64)
    for part in (bytes(certs), b"\xEE" * ticket, bytes(tmd), stored):
        out += _pad(part, 64)
    return out + meta


def make_ncsd(ncch: bytes) -> bytes:
    """A ``.3ds``: an NCSD header whose partition 0 is ``ncch``."""
    header = bytearray(0x4000)
    header[0x100:0x104] = b"NCSD"
    struct.pack_into("<II", header, 0x120, len(header) // UNIT, (len(ncch) + UNIT - 1) // UNIT)
    return bytes(header) + ncch


def pack_code(data: bytes, keep: int = 16) -> bytes:
    """Backward LZSS as an NCCH holds compressed code: the first ``keep`` bytes stay as they are, the rest is packed
    from the end, with literals and matches; the 8-byte footer is last."""
    pos, stream = len(data), bytearray()         # ``stream`` in the order the unpacker reads it (downward)
    while pos > keep:
        control_at, control = len(stream), 0
        stream.append(0)
        for bit in range(8):
            if pos <= keep:
                break
            length, distance = 0, 0
            for trial in range(3, min(len(data) - pos, 0x1002) + 1):
                run = 0
                while run < min(18, pos - keep) and data[pos - 1 - run] == data[pos - 1 - run + trial]:
                    run += 1
                if run > length:
                    length, distance = run, trial
                if length == 18:
                    break
            if length >= 3:
                word = (length - 3) << 12 | (distance - 3)
                stream += bytes((word >> 8, word & 0xFF))
                control |= 0x80 >> bit
                pos -= length
            else:
                pos -= 1
                stream.append(data[pos])
        stream[control_at] = control
    packed = data[:pos] + bytes(reversed(stream))
    size = len(packed) + 8
    return packed + struct.pack("<II", 8 << 24 | (len(stream) + 8), len(data) - size)
