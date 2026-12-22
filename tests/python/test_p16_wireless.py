"""Local wireless below the ``Wireless`` class, without an emulator: the packet router (row N5), the worker ops on a fake
host, a slot already held, a copy's boot in a link, and what a copy in a link refuses."""
from __future__ import annotations

import struct

import pytest

from libazahar import ArgumentError, HostError
from libazahar import _net_router as router


# ---- the router (N5) ----
def taken(frame: int, sender: int, dst: bytes, data: bytes, kind: int = 1, zero: int = 0) -> bytes:
    """One record as ``azh_net_take`` gives it."""
    return (struct.pack("<iIBB", frame, len(data), kind, 11) + router.address(sender) + dst + struct.pack("<H", zero)
            + data)


def contents(inbox: bytes) -> list:
    """The data of every packet in one copy's delivery."""
    out, at = [], 0
    while at < len(inbox):
        (size,) = struct.unpack_from("<I", inbox, at)
        out.append(inbox[at + 20:at + 20 + size])
        at += 20 + size
    return out


def test_an_address_per_copy_and_no_other_index():
    addresses = [router.address(index) for index in range(8)]
    assert len(set(addresses)) == 8 and {len(one) for one in addresses} == {6}
    assert [one[-1] for one in addresses] == list(range(1, 9)), "the last byte is the copy index plus 1"
    assert all(one[0] & 3 == 2 for one in addresses), "a made-up address: locally administered, for one receiver"
    for bad in (-1, 8, True, "0"):
        with pytest.raises(ArgumentError, match="0..7"):
            router.address(bad)


def test_a_taken_record_reads_back_and_goes_on_without_its_frame():
    record = taken(3, 1, router.address(0), b"hello", kind=2)
    (packet,) = router.parse(1, record)
    assert packet == router.Packet(3, 1, 0, 2, 11, router.address(1), router.address(0), b"hello")
    assert packet.raw == record[4:]
    assert router.parse(1, b"") == []


def test_the_delivery_order_is_frame_then_copy_then_send_order():
    everyone, unknown = router.BROADCAST, router.address(6)
    first = taken(1, 0, everyone, b"0a") + taken(1, 0, router.address(2), b"0b") + taken(3, 0, unknown, b"0c")
    second = taken(1, 1, everyone, b"1a") + taken(2, 1, router.address(0), b"1b") + taken(2, 1, router.address(1), b"1c")
    third = taken(1, 2, everyone, b"2a")
    late_first = router.parse(2, third) + router.parse(1, second) + router.parse(0, first)      # copy 0 answers last
    inbox, ordered = router.route(late_first, 3)
    assert [packet.data for packet in ordered] == [b"0a", b"0b", b"1a", b"2a", b"1b", b"1c", b"0c"]
    assert contents(inbox[0]) == [b"1a", b"2a", b"1b"]
    assert contents(inbox[1]) == [b"0a", b"2a"], "neither its own broadcast nor a packet to itself comes back"
    assert contents(inbox[2]) == [b"0a", b"0b", b"1a"]
    in_turn = router.parse(0, first) + router.parse(1, second) + router.parse(2, third)
    assert router.route(in_turn, 3) == (inbox, ordered)
    assert router.route([], 2) == ([b"", b""], [])


def test_a_cut_or_wrong_record_is_a_host_error():
    good = taken(1, 0, router.BROADCAST, b"data")
    cases = {"header is cut": good + good[:23], "4 data bytes, 3 left": good + good[:-1],
             "frame 0": taken(0, 0, router.BROADCAST, b""), "type 6": taken(1, 0, router.BROADCAST, b"", kind=6),
             "last field 1": taken(1, 0, router.BROADCAST, b"", zero=1),
             "4097 data bytes": taken(1, 0, router.BROADCAST, bytes(4097))}
    for text, data in cases.items():
        with pytest.raises(HostError, match=text) as err:
            router.parse(4, data)
        assert "copy 4" in str(err.value)
