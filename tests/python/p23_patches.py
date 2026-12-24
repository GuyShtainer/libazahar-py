"""Makes IPS and BPS patches for the tests of phase 23, in memory."""
from __future__ import annotations

import struct
import zlib
from typing import Dict, Iterable, Optional, Sequence, Tuple, Union

__all__ = ["bps_edits", "make_bps", "make_ips"]

IpsRecord = Tuple[int, Union[bytes, Tuple[int, int]]]       # (offset, data) or (offset, (count, value)) for a run


def make_ips(records: Iterable[IpsRecord], cut: Optional[int] = None) -> bytes:
    """An IPS patch of ``records``; ``cut`` is the length the output is shortened to."""
    out = bytearray(b"PATCH")
    for offset, what in records:
        out += offset.to_bytes(3, "big")
        if isinstance(what, tuple):
            count, value = what
            out += bytes(2) + count.to_bytes(2, "big") + bytes([value])
        else:
            out += len(what).to_bytes(2, "big") + what
    out += b"EOF"
    if cut is not None:
        out += cut.to_bytes(3, "big")
    return bytes(out)


def _number(value: int) -> bytes:
    out = bytearray()
    while True:
        low = value & 0x7F
        value >>= 7
        if not value:
            out.append(low | 0x80)
            return bytes(out)
        out.append(low)
        value -= 1


def make_bps(source: bytes, target: bytes, actions: Sequence[tuple], claimed: Optional[int] = None) -> bytes:
    """A BPS patch with correct checksums for ``source`` and ``target``. ``actions``, not checked, are
    ``("source_read", length)``, ``("target_read", data)``, ``("source_copy", offset, length)`` and
    ``("target_copy", offset, length)``, the offsets counted from the start. ``claimed`` replaces the target size."""
    body = bytearray(b"BPS1" + _number(len(source)) + _number(len(target) if claimed is None else claimed)
                     + _number(0))
    ends = {"source_copy": 0, "target_copy": 0}
    for action in actions:
        name = action[0]
        kind = ("source_read", "target_read", "source_copy", "target_copy").index(name)
        length = len(action[1]) if name == "target_read" else action[-1]
        body += _number((length - 1) << 2 | kind)
        if name == "target_read":
            body += action[1]
        elif name in ends:
            step = action[1] - ends[name]
            body += _number(abs(step) << 1 | (step < 0))
            ends[name] = action[1] + length
    body += struct.pack("<II", zlib.crc32(source), zlib.crc32(target))
    return bytes(body) + struct.pack("<I", zlib.crc32(body))


def bps_edits(source: bytes, edits: Dict[int, bytes]) -> bytes:
    """A BPS patch that writes ``edits`` (``{offset: bytes}``, inside ``source`` and apart) over ``source``."""
    target = bytearray(source)
    actions, done = [], 0
    for offset, data in sorted(edits.items()):
        if not data or offset < done or offset + len(data) > len(source):
            raise ValueError(f"the edit at {offset} is empty, overlaps or leaves the source")
        if offset > done:
            actions.append(("source_read", offset - done))
        actions.append(("target_read", data))
        target[offset:offset + len(data)] = data
        done = offset + len(data)
    if done < len(source):
        actions.append(("source_read", len(source) - done))
    return make_bps(source, bytes(target), actions)
