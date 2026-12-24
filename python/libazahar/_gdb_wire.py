"""The bytes of GDB's remote serial protocol: packets in and out, and the ARM register layout (docs/plans/phase-22.md
3.1). No socket and no emulator: GDB's side of the protocol is described in docs/research/gdb-packets.md."""
from __future__ import annotations

import struct
from typing import List, Tuple

from .results import Registers

PACKET_SIZE = 0x4000            # advertised as PacketSize; a longer unfinished packet ends the connection
PACKET, INTERRUPT, NAK, TOO_LONG = "packet", "interrupt", "nak", "too_long"
_SPECIAL = b"#$}*"
Event = Tuple[str, bytes]


def escape(data: bytes) -> bytes:
    """``data`` with ``# $ } *`` written as ``}`` and the byte XOR 0x20."""
    out = bytearray()
    for byte in data:
        if byte in _SPECIAL:
            out += bytes((0x7D, byte ^ 0x20))
        else:
            out.append(byte)
    return bytes(out)


def unescape(data: bytes) -> bytes:
    """The inverse of :func:`escape`; a ``}`` with nothing behind it is dropped."""
    out = bytearray()
    rest = iter(data)
    for byte in rest:
        if byte != 0x7D:
            out.append(byte)
            continue
        escaped = next(rest, None)
        if escaped is not None:
            out.append(escaped ^ 0x20)
    return bytes(out)


def frame(payload: bytes) -> bytes:
    """``$payload#cc``, escaped, with its checksum."""
    body = escape(payload)
    return b"$" + body + b"#%02x" % (sum(body) & 0xFF)


class Framer:
    """Cuts what GDB sends into events. Until ``no_ack`` is set, :meth:`feed` also gives the ``+`` or ``-`` to send back."""

    def __init__(self) -> None:
        self.no_ack = False
        self._buffer = bytearray()

    def feed(self, data: bytes) -> Tuple[bytes, List[Event]]:
        """(bytes to send now, events). An event is (PACKET, unescaped payload), (INTERRUPT, b""), (NAK, b"") or
        (TOO_LONG, b""); after TOO_LONG the buffer is empty and the connection should be closed."""
        self._buffer += data
        acks = bytearray()
        events: List[Event] = []
        buf = self._buffer
        at = 0
        while at < len(buf):
            byte = buf[at]
            if byte != ord("$"):                 # between packets: 0x03, "-", "+" and noise
                if byte == 0x03:
                    events.append((INTERRUPT, b""))
                elif byte == ord("-") and not self.no_ack:
                    events.append((NAK, b""))
                at += 1
                continue
            end = buf.find(b"#", at + 1)
            if end < 0 or end + 3 > len(buf):
                if len(buf) - at > PACKET_SIZE + 4:
                    events.append((TOO_LONG, b""))
                    at = len(buf)
                break
            body = bytes(buf[at + 1:end])
            good = bytes(buf[end + 1:end + 3]).lower() == b"%02x" % (sum(body) & 0xFF)
            at = end + 3
            if not self.no_ack:
                acks += b"+" if good else b"-"
            if good:
                events.append((PACKET, unescape(body)))
        del buf[:at]
        return bytes(acks), events


# ---- registers ----
def _target_xml() -> bytes:
    core = [f'<reg name="r{n}" bitsize="32"/>' for n in range(13)]
    core += ['<reg name="sp" bitsize="32" type="data_ptr"/>', '<reg name="lr" bitsize="32"/>',
             '<reg name="pc" bitsize="32" type="code_ptr"/>', '<reg name="cpsr" bitsize="32"/>']
    vfp = [f'<reg name="d{n}" bitsize="64" type="ieee_double"/>' for n in range(16)]
    vfp.append('<reg name="fpscr" bitsize="32" type="int" group="float"/>')
    lines = ['<?xml version="1.0"?>', '<!DOCTYPE target SYSTEM "gdb-target.dtd">', '<target version="1.0">',
             '<architecture>arm</architecture>', '<feature name="org.gnu.gdb.arm.core">', *core, '</feature>',
             '<feature name="org.gnu.gdb.arm.vfp">', *vfp, '</feature>', '</target>', '']
    return "\n".join(lines).encode()


TARGET_XML = _target_xml()


def pack_g(regs: Registers) -> bytes:
    """The 200 bytes of a ``g`` answer (not hex): r0-r15, cpsr, d0-d15 (low word first), fpscr, little-endian."""
    return struct.pack("<50I", *regs.r, regs.cpsr, *regs.vfp[:32], regs.fpscr)


def reg_index(number: int) -> Tuple[int, ...]:
    """The ``Emulator.set_reg`` indexes of GDB's register ``number``, low word first; () for a number we have not."""
    if 0 <= number <= 16:
        return (number,)
    if 17 <= number <= 32:
        low = 17 + 2 * (number - 17)
        return (low, low + 1)
    return (81,) if number == 33 else ()
