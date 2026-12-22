"""Who gets which wireless packet: the pure part of a link between copies (docs/plans/phase-16-b.md 4.3).

No emulator, no process and no clock: bytes from ``azh_net_take`` go in, bytes for ``azh_net_put`` come out, and the same
packets always give the same delivery order, whichever copy answered first. A taken record is ``i32 frame`` and then the
packet; a packet to put has no frame number (host/azhost.h).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from operator import attrgetter
from typing import List, Sequence, Tuple

from .errors import ArgumentError, HostError

__all__ = ["MAX_COPIES", "BROADCAST", "Packet", "address", "parse", "route"]

MAX_COPIES = 8
BROADCAST = b"\xff" * 6
MAX_DATA = 4096                 # the host's own limits (host/netframe.c)
MAX_TYPE = 5
_ADDRESS_PREFIX = bytes((0x02, 0x4C, 0x5A, 0x00, 0x00))     # locally administered: made up by us, never a console's
_FRAME = struct.Struct("<i")
_HEADER = struct.Struct("<IBB6s6sH")        # data size, type, channel, source, destination, zero


@dataclass(frozen=True)
class Packet:
    """One wireless packet a copy sent: ``frame`` is the batch frame it was sent in, ``copy`` the sender's index and
    ``order`` its place among that copy's packets of the same take."""

    frame: int
    copy: int
    order: int
    type: int
    channel: int
    src: bytes
    dst: bytes
    data: bytes

    @property
    def raw(self) -> bytes:
        """The packet as ``azh_net_put`` takes it (no frame number)."""
        return _HEADER.pack(len(self.data), self.type, self.channel, self.src, self.dst, 0) + self.data


def address(index: int) -> bytes:
    """The six address bytes of copy ``index`` (0 to 7); ArgumentError outside that."""
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < MAX_COPIES:
        raise ArgumentError(f"copy index {index!r} must be an integer 0..{MAX_COPIES - 1}")
    return _ADDRESS_PREFIX + bytes((index + 1,))


def parse(copy: int, data: bytes) -> List[Packet]:
    """The packets of one ``azh_net_take`` of copy ``copy``, in the order they were sent. A record that is cut or breaks the
    format is a HostError that names its number."""
    packets: List[Packet] = []
    at = 0
    while at < len(data):
        packet, at = _record(copy, len(packets), data, at)
        packets.append(packet)
    return packets


def _record(copy: int, order: int, data: bytes, at: int) -> Tuple[Packet, int]:
    """The record at offset ``at`` and the offset after it."""
    where = f"copy {copy} sent a wireless packet that cannot be read (record {order})"
    body = at + _FRAME.size + _HEADER.size
    if body > len(data):
        raise HostError(f"{where}: its header is cut")
    (frame,) = _FRAME.unpack_from(data, at)
    size, kind, channel, src, dst, zero = _HEADER.unpack_from(data, at + _FRAME.size)
    if frame < 1 or size > MAX_DATA or kind > MAX_TYPE or zero != 0:
        raise HostError(f"{where}: frame {frame}, {size} data bytes, type {kind}, last field {zero}")
    if body + size > len(data):
        raise HostError(f"{where}: {size} data bytes, {len(data) - body} left")
    return Packet(frame, copy, order, kind, channel, src, dst, bytes(data[body:body + size])), body + size


def route(packets: Sequence[Packet], copies: int) -> Tuple[List[bytes], List[Packet]]:
    """``(what each copy gets, the packets in delivery order)`` for a link of ``copies`` copies.

    The order is frame, then sender, then the sender's own order, so it never depends on which copy finished first. A
    broadcast goes to every copy but its sender, any other packet to the copy with that address; nothing goes back to its
    sender and a packet for an unknown address is dropped (it stays in the returned list).
    """
    ordered = sorted(packets, key=attrgetter("frame", "copy", "order"))
    addresses = [address(index) for index in range(copies)]
    inbox: List[List[bytes]] = [[] for _ in addresses]
    for packet in ordered:
        for index, own in enumerate(addresses):
            if index != packet.copy and packet.dst in (own, BROADCAST):
                inbox[index].append(packet.raw)
    return [b"".join(parts) for parts in inbox], ordered
