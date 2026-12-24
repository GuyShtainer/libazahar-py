"""IPS and BPS patches, applied in memory (docs/plans/phase-23.md, steps A1 to A3).

Written from public format descriptions, 2026-12-24. BPS: byuu's public domain specification of the BPS format.
IPS: the facts of the format, in our own words. Standard library only.

Both inputs are untrusted: every offset and length is compared with the bytes that are there before a slice is
taken, every loop moves forward, and a size that a patch claims is never allocated.
"""
from __future__ import annotations

import struct
import zlib
from typing import Tuple

from .errors import ArgumentError

__all__ = ["MAX_BYTES", "PatchError", "apply_patch"]

MAX_BYTES = 1 << 30                   # the largest patch file, and the largest output a BPS may claim
_IPS_MAGIC = b"PATCH"
_IPS_END = b"EOF"
_BPS_MAGIC = b"BPS1"
_BPS_FOOTER = 12                      # CRC32 of the source, of the target and of the patch before itself
_BPS_NUMBER_BYTES = 10
_SOURCE_READ, _TARGET_READ, _SOURCE_COPY, _TARGET_COPY = range(4)
_WRONG_FILE = "This patch was made for a different file (the checksum does not match)."


class PatchError(ArgumentError):
    """A patch that cannot be applied: an unknown format, a damaged file, or one made for another file."""


def apply_patch(source: bytes, patch: bytes, name: str) -> bytes:
    """The bytes of ``source`` with the IPS or BPS ``patch`` applied; the format is known by the first bytes.

    ``name`` is the patch file, for the error texts. ``source`` is not changed. Every failure is a ``PatchError``.
    An IPS carries no checksum, so one made for another file, or with a changed byte, is not noticed.
    """
    if len(patch) > MAX_BYTES:
        raise PatchError(f"patch {name} is {len(patch)} bytes; the limit is {MAX_BYTES}")
    if patch[:len(_IPS_MAGIC)] == _IPS_MAGIC:
        return _apply_ips(source, patch, name)
    if patch[:len(_BPS_MAGIC)] == _BPS_MAGIC:
        return _apply_bps(source, patch, name)
    raise PatchError(f"patch {name} is neither an IPS nor a BPS file")


def _damaged(name: str, what: str, at: int) -> PatchError:
    return PatchError(f"patch {name} is damaged ({what} at byte {at})")


def _apply_ips(source: bytes, patch: bytes, name: str) -> bytes:
    """IPS: records of a 3-byte offset and a 2-byte size (big-endian); size 0 starts a run of one value."""
    out = bytearray(source)
    pos = len(_IPS_MAGIC)
    while True:
        start = pos
        head = patch[pos:pos + 3]
        if len(head) < 3:
            raise _damaged(name, "record", start)
        pos += 3
        # A record's offset may spell "EOF": it ends the file only with nothing, or a new length, behind it.
        if head == _IPS_END and len(patch) - pos in (0, 3):
            break
        offset = int.from_bytes(head, "big")
        if len(patch) - pos < 2:
            raise _damaged(name, "record", start)
        size = int.from_bytes(patch[pos:pos + 2], "big")
        pos += 2
        if size:
            data = patch[pos:pos + size]
            pos += size
            if len(data) < size:
                raise _damaged(name, "record", start)
        else:
            run = patch[pos:pos + 3]
            pos += 3
            if len(run) < 3:
                raise _damaged(name, "record", start)
            data = run[2:] * int.from_bytes(run[:2], "big")
        if offset > len(out):
            out += bytes(offset - len(out))
        out[offset:offset + len(data)] = data
    if pos < len(patch):
        del out[int.from_bytes(patch[pos:], "big"):]
    return bytes(out)


def _number(patch: bytes, pos: int, end: int, name: str) -> Tuple[int, int]:
    """The BPS number at ``pos`` that must stop before ``end``, and the position behind it."""
    value, shift = 0, 1
    for at in range(pos, min(end, pos + _BPS_NUMBER_BYTES)):
        byte = patch[at]
        value += (byte & 0x7F) * shift
        if byte & 0x80:
            return value, at + 1
        shift <<= 7
        value += shift
    raise _damaged(name, "number", pos)


def _apply_bps(source: bytes, patch: bytes, name: str) -> bytes:
    """BPS: sizes, metadata, then actions that build the output from the source, the patch and the output itself."""
    end = len(patch) - _BPS_FOOTER              # the actions stop where the footer starts
    if end < len(_BPS_MAGIC):
        raise _damaged(name, "the file is too short", len(patch))
    source_crc, target_crc, patch_crc = struct.unpack_from("<III", patch, end)
    if zlib.crc32(memoryview(patch)[:-4]) != patch_crc:
        raise _damaged(name, "wrong checksum of the patch", len(patch) - 4)
    source_size, pos = _number(patch, len(_BPS_MAGIC), end, name)
    claim_at = pos
    target_size, pos = _number(patch, pos, end, name)
    if target_size > MAX_BYTES:
        raise _damaged(name, f"claims {target_size} bytes", claim_at)
    metadata_at = pos
    metadata_size, pos = _number(patch, pos, end, name)
    if metadata_size > end - pos:
        raise _damaged(name, f"metadata of {metadata_size} bytes", metadata_at)
    pos += metadata_size
    if len(source) != source_size or zlib.crc32(source) != source_crc:
        raise PatchError(_WRONG_FILE)

    out = bytearray()
    source_view, patch_view = memoryview(source), memoryview(patch)
    source_pos = target_pos = 0                 # where the next SourceCopy and TargetCopy count from
    while pos < end:
        start = pos
        action, pos = _number(patch, pos, end, name)
        kind, length = action & 3, (action >> 2) + 1
        if length > target_size - len(out):
            raise _damaged(name, f"output passes the claimed size {target_size}", start)
        if kind == _SOURCE_READ:
            if len(out) + length > len(source):
                raise _damaged(name, f"source read at offset {len(out)}", start)
            out += source_view[len(out):len(out) + length]
        elif kind == _TARGET_READ:
            if length > end - pos:
                raise _damaged(name, f"data of {length} bytes", start)
            out += patch_view[pos:pos + length]
            pos += length
        else:
            relative, pos = _number(patch, pos, end, name)
            step = -(relative >> 1) if relative & 1 else relative >> 1
            if kind == _SOURCE_COPY:
                source_pos += step
                if source_pos < 0 or source_pos + length > len(source):
                    raise _damaged(name, f"source copy at offset {source_pos}", start)
                out += source_view[source_pos:source_pos + length]
                source_pos += length
            else:
                target_pos += step
                if not 0 <= target_pos < len(out):
                    raise _damaged(name, f"target copy at offset {target_pos}", start)
                # The copy may read what it writes: take what exists so far, which doubles from turn to turn.
                left = length
                while left:
                    piece = out[target_pos:target_pos + min(len(out) - target_pos, left)]
                    out += piece
                    left -= len(piece)
                target_pos += length
    if len(out) != target_size:
        raise _damaged(name, f"output ends after {len(out)} of {target_size} bytes", end)
    if zlib.crc32(out) != target_crc:
        raise _damaged(name, "wrong checksum of the output", end + 4)
    return bytes(out)
