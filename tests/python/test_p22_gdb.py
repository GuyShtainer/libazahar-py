"""The GDB server of phase 22 without a boot: framing (row U5), the answers GDB needs and what reaches the core (row U6),
and every end of a session (row U7). The emulator is a fake that keeps the core's rules for registers, steps and stops."""
from __future__ import annotations

import struct

from libazahar import _gdb_wire as wire
from libazahar.results import Registers


def raw_packet(body: bytes) -> bytes:
    """A packet as it is on the wire, its body taken as it is (already escaped)."""
    return b"$" + body + b"#%02x" % (sum(body) & 0xFF)


# ---- U5: framing ----
def test_framer_cuts_checks_unescapes_and_acks() -> None:
    framer = wire.Framer()
    packet = raw_packet(b"m100000,4")
    assert framer.feed(packet[:3]) == (b"", [])
    assert framer.feed(packet[3:-1]) == (b"", [])
    assert framer.feed(packet[-1:]) == (b"+", [(wire.PACKET, b"m100000,4")])
    assert framer.feed(b"+$g#00") == (b"-", [])                                  # a bad checksum
    body = b"X100,4:" + b"}\x03}\x5d}\x04\x03"                                   # # } $ escaped, 0x03 as data
    assert framer.feed(raw_packet(body)) == (b"+", [(wire.PACKET, b"X100,4:#}$\x03")])
    assert framer.feed(b"\x03-") == (b"", [(wire.INTERRUPT, b""), (wire.NAK, b"")])
    framer.no_ack = True
    assert framer.feed(packet) == (b"", [(wire.PACKET, b"m100000,4")])
    assert framer.feed(b"$g#00-") == (b"", [])
    assert framer.feed(b"$" + b"a" * (wire.PACKET_SIZE + 8)) == (b"", [(wire.TOO_LONG, b"")])
    assert framer.feed(packet) == (b"", [(wire.PACKET, b"m100000,4")])
    assert wire.frame(b"a}#") == raw_packet(b"a}\x5d}\x03")


def test_pack_g_keeps_the_order_of_the_registers() -> None:
    regs = Registers(r=tuple(range(0x100, 0x110)), cpsr=0x200, fpscr=0x300, fpexc=0x400,
                     vfp=tuple(range(0x500, 0x540)), tid=1)
    data = wire.pack_g(regs)
    assert len(data) == 200
    assert struct.unpack("<50I", data) == (*range(0x100, 0x110), 0x200, *range(0x500, 0x520), 0x300)
    assert [wire.reg_index(n) for n in (0, 15, 16, 17, 32, 33, 34)] == [(0,), (15,), (16,), (17, 18), (47, 48), (81,), ()]
