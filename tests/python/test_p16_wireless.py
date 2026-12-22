"""Local wireless below the ``Wireless`` class, without an emulator: the packet router (row N5), the worker ops on a fake
host, a slot already held, a copy's boot in a link, and what a copy in a link refuses."""
from __future__ import annotations

import ctypes
import struct
from typing import Any, List

import pytest

from libazahar import ArgumentError, HostError, _cfg
from libazahar import _abi, _net_router as router, _worker
from libazahar._client import Wait
from libazahar.errors import HostCallError

from test_client import started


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


# ---- the console ids ----
def config_bytes(blocks: dict) -> bytes:
    """A made-up config file: ``{block id: data}`` in the core's layout, the data after the table and a gap."""
    at = 4 + 12 * len(blocks) + 16
    table, body = struct.pack("<HH", len(blocks), at), b""
    for block_id, data in blocks.items():
        field = int.from_bytes(data, "little") if len(data) <= 4 else at + len(body)
        table += struct.pack("<IIHH", block_id, field, len(data), 14)
        body += data if len(data) > 4 else b""
    return table + bytes(range(1, 17)) + body + b"tail"


BLOCKS = {0xA0000: b"name" * 7, 0x90000: b"\x11" * 8, 0x90002: b"\x33" * 4, 0x90001: b"\x22" * 8, 0xB0000: b"\x44" * 4}


def test_console_ids_replace_the_three_blocks_and_no_other_byte(tmp_path):
    path, seen = tmp_path / "config", []
    for index in (0, 1, 7):
        path.write_bytes(config_bytes(BLOCKS))
        _cfg.set_console_ids(path, index)
        ids = _cfg.console_ids(index)
        assert path.read_bytes() == config_bytes({**BLOCKS, **ids}), "the three blocks read back, all else is the same"
        assert ids[0x90000] == ids[0x90001] and int.from_bytes(ids[0x90002], "little") <= 0xFFFF
        assert ids[0x90000][6:] == ids[0x90002][:2], "the shape the core gives its own ids"
        seen.extend((ids[0x90000], ids[0x90002]))
    assert len(set(seen)) == 6, "every copy has its own"


def test_a_config_without_the_id_blocks_is_refused_and_not_changed(tmp_path):
    path = tmp_path / "config"
    without = {key: value for key, value in BLOCKS.items() if key != 0x90002}
    for blocks, text in ((without, "no block 0x90002"), ({**BLOCKS, 0x90001: bytes(12)}, "0x90001 is 12 bytes, not 8")):
        path.write_bytes(config_bytes(blocks))
        with pytest.raises(HostError, match=text):
            _cfg.set_console_ids(path, 0)
        assert path.read_bytes() == config_bytes(blocks)
    with pytest.raises(HostError, match="cannot patch"):
        _cfg.set_console_ids(tmp_path / "none", 0)


# ---- the worker ops ----
class NetLib:
    """The wireless part of libazhost and ``azh_run``: keeps the calls; ``fails`` maps a call's name to its return code."""

    def __init__(self, sent: bytes = b"") -> None:
        self.calls: List[tuple] = []
        self.sent = sent
        self.fails: dict = {}

    def _done(self, name: str, *args: Any) -> int:
        self.calls.append((name, *args))
        return self.fails.get(name, 0)

    def azh_error(self) -> bytes:
        return b"wireless: refused"

    def azh_net_enable(self, mac: Any) -> int:
        return self._done("enable", ctypes.string_at(mac, 6) if mac else None)

    def azh_net_put(self, packets: Any, length: int) -> int:
        return self._done("put", ctypes.string_at(packets, length))

    def azh_run(self, records: Any, count: int, batch: Any, result: Any) -> int:
        result._obj.frames_run = 60
        return self._done("run", count)

    def azh_net_take(self, out: Any, room: int, length: Any) -> int:
        assert room == len(out) == 8 * 1024 * 1024
        ctypes.memmove(out, self.sent, len(self.sent))
        length._obj.value = len(self.sent)
        return self._done("take")

    def azh_net_state(self, out: Any) -> int:
        out[0], out[1], out[2], out[3] = 1, 1, 9, 2
        return self._done("state")


def op(lib: NetLib, name: str, *args: Any) -> Any:
    return _worker._OPS[name](lib, args)


def test_net_run_puts_runs_and_takes_bytes_with_zeros():
    lib, record = NetLib(taken(1, 0, router.BROADCAST, b"\0a\0")), bytes(4 * _abi.AZH_INPUT_INTS)
    result, out = op(lib, "net_run", record * 2, bytes(_abi.Batch()), b"\0pack\0et\0")
    assert _abi.Result.from_buffer_copy(result).frames_run == 60 and out == lib.sent
    assert lib.calls == [("put", b"\0pack\0et\0"), ("run", 2), ("take",)]
    lib.sent, lib.calls = b"", []
    assert op(lib, "net_run", b"", bytes(_abi.Batch()), b"")[1] == b"", "nothing left over from the take before"
    assert lib.calls == [("run", 0), ("take",)], "no packets, no put: an open frame refuses even an empty one"


@pytest.mark.parametrize("failing, made", [("put", ["put"]), ("run", ["put", "run"])])
def test_a_net_run_that_fails_stops_there(failing, made):
    lib = NetLib()
    lib.fails = {failing: _abi.AZH_E_CORE}
    with pytest.raises(HostCallError, match="wireless: refused"):
        op(lib, "net_run", b"", bytes(_abi.Batch()), b"packet")
    assert [call[0] for call in lib.calls] == made


def test_net_enable_and_net_state():
    lib = NetLib()
    op(lib, "net_enable", router.address(3))
    op(lib, "net_enable", None)
    assert lib.calls == [("enable", router.address(3)), ("enable", None)]
    for bad in (bytes(6), b"", b"12345", b"1234567"):
        with pytest.raises(ValueError, match="6 bytes and not all zero"):
            op(lib, "net_enable", bad)
    assert len(lib.calls) == 2, "a refused address never reaches the host"
    assert op(lib, "net_state") == (1, 1, 9, 2)


def test_a_guest_exit_during_net_run_is_an_outcome(tmp_path):
    client = started(tmp_path / "exits", "exit10")
    kind, info = client.request("net_run", (b"", b"", b"x"), Wait(total=10.0))
    assert kind == "exited" and info["frames"] == 7 and client.closed
    client = started(tmp_path / "runs", "ok")
    assert client.request("net_run", (b"", b"", b"x"), Wait(total=10.0)) == ("ok", (b"result", b"x"))
    client.close()
