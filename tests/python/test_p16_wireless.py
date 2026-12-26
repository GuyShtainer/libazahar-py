"""Local wireless without an emulator: the packet router (row N5), the worker ops on a fake host, a slot already held, a
copy's boot in a link, what a copy in a link refuses, and the ``Wireless`` class on copies whose worker is a fake."""
from __future__ import annotations

import ctypes
import struct
import threading
from array import array
from pathlib import Path
from typing import Any, List

import pytest

from libazahar import ArgumentError, Buttons, GuestError, HostCrashed, HostError, NeedsLazpyCore, StateError
from libazahar import _abi, _cfg, _slots, _worker
from libazahar import _net_router as router
from libazahar import wireless as wireless_module
from libazahar._client import Wait
from libazahar._slots import Slot
from libazahar.emulator import Emulator, _Group
from libazahar.errors import HostCallError, from_code
from libazahar.wireless import Wireless

from test_client import started
from test_p16_py import DeviceClient, boot, result_bytes  # noqa: F401 (boot is a fixture)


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


# ---- the boot of a copy that Wireless opens ----
class CoreClient(DeviceClient):
    """A client whose ``start`` does what the core's boot does to the folders: makes a config file with ids of its own when
    there is none and leaves a file on the SD card. ``seen`` is what the boot found there."""

    def __init__(self, work: Path) -> None:
        super().__init__()
        self.work, self.seen = work, {}

    def request(self, op: str, args: tuple, wait: Any, frame_before: int = 0) -> tuple:
        if op == "start":
            system, config = self.work / "sys" / "Azahar", _cfg.config_file(self.work)
            mac = system / "sysdata" / "mac.txt"
            self.seen = {"sd": sorted(path.name for path in (system / "sdmc").iterdir()),
                         "mac": mac.read_text() if mac.exists() else None,
                         "config": config.read_bytes() if config.exists() else None}
            if not config.exists():
                config.parent.mkdir(parents=True, exist_ok=True)
                config.write_bytes(config_bytes(BLOCKS))
            (system / "sdmc" / "by-the-boot.txt").write_text("x")
        return super().request(op, args, wait, frame_before)


@pytest.fixture
def boots(boot, monkeypatch):
    """The ``boot`` of test_p16_py with a CoreClient per boot (``boots.clients``) and a seed folder."""
    def new_client(self: Emulator) -> CoreClient:
        boot.clients.append(CoreClient(self.workdir))
        return boot.clients[-1]
    monkeypatch.setattr(Emulator, "_new_client", new_client)
    boot.seed, boot.work = boot.tmp / "seed", boot.tmp / "w"
    boot.seed.mkdir()
    (boot.seed / "seed.txt").write_text("s")
    return boot


def group(index: int) -> _Group:
    """A group argument with a slot that holds nothing."""
    return _Group(index, Slot(0, -1, Path("none"), 0.0))


def config_with_ids(index: int) -> bytes:
    return config_bytes({**BLOCKS, **_cfg.console_ids(index)})


def test_a_fresh_copy_boots_twice_with_its_address_and_ids(boots):
    boots(_group=group(1), sd_seed=boots.seed)
    first, second = [client.seen for client in boots.clients]
    assert [int(part, 16) for part in first["mac"].split(":")] == list(router.address(1)) and len(first["mac"]) == 17
    assert first["mac"].isupper() and second["mac"] == first["mac"]
    assert first["config"] is None and second["config"] == config_with_ids(1)
    assert first["sd"] == second["sd"] == ["seed.txt"], "an SD card that was empty is filled twice from empty"
    assert boots.clients[0].closed and not boots.clients[1].closed


def test_the_second_boot_keeps_a_file_that_was_on_the_sd_card(boots):
    sd = boots.work / "sys" / "Azahar" / "sdmc"
    sd.mkdir(parents=True)
    (sd / "save.bin").write_bytes(b"mine")
    boots(_group=group(0), sd_seed=boots.seed)
    assert boots.clients[1].seen["sd"] == ["by-the-boot.txt", "save.bin", "seed.txt"]
    assert (sd / "save.bin").read_bytes() == b"mine"


def test_fresh_sd_empties_the_card_before_both_boots(boots):
    sd = boots.work / "sys" / "Azahar" / "sdmc"
    sd.mkdir(parents=True)
    (sd / "old.bin").write_bytes(b"old")
    boots(_group=group(0), sd_seed=boots.seed, fresh_sd=True)
    assert [client.seen["sd"] for client in boots.clients] == [["seed.txt"]] * 2


def test_an_sd_card_that_is_a_symlink_is_never_emptied(boots, monkeypatch):
    sd, real = boots.work / "sys" / "Azahar" / "sdmc", Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: self == sd or real(self))     # not every Windows user may link
    boots(_group=group(0), sd_seed=boots.seed)
    assert boots.clients[1].seen["sd"] == ["by-the-boot.txt", "seed.txt"]


def test_one_second_boot_serves_the_name_and_the_ids(boots):
    boots(_group=group(2), keyboard_text="Copy")
    assert len(boots.clients) == 2
    data = boots.clients[1].seen["config"]
    start, _ = _cfg.find_block(data)
    assert data[start:start + 20] == _cfg.encode("Copy")
    assert data[:start] + BLOCKS[0xA0000] + data[start + 28:] == config_with_ids(2)


def test_a_folder_with_a_config_keeps_its_ids_and_boots_once(boots):
    path = _cfg.config_file(boots.work)
    path.parent.mkdir(parents=True)
    path.write_bytes(config_bytes(BLOCKS))
    boots(_group=group(3))
    (client,) = boots.clients
    assert path.read_bytes() == config_bytes(BLOCKS) and client.seen["mac"].endswith(":04")


def test_a_state_boot_writes_neither_address_nor_config(boots):
    (boots.tmp / "s.state").write_bytes(b"state")
    boots(_group=group(1), state=boots.tmp / "s.state")
    (client,) = boots.clients
    assert client.seen["mac"] is None and _cfg.config_file(boots.work).read_bytes() == config_bytes(BLOCKS)


def test_a_copy_outside_a_link_boots_once_as_before(boots):
    boots()
    (client,) = boots.clients
    assert client.seen["mac"] is None and client.seen["config"] is None


def test_a_copy_hands_its_held_slot_to_the_worker(tmp_path):
    emu = Emulator.__new__(Emulator)
    emu._workdir, emu._env, held = tmp_path, {}, group(0)
    assert emu._new_client()._take_slot, "outside a link the client takes its own slot"
    emu._group = held
    client = emu._new_client()
    assert client._given_slot is held.slot and not client._take_slot


# ---- what a copy in a link refuses ----
REFUSED = {
    "run": lambda emu: emu.run(1), "run_frame": lambda emu: emu.run_frame(),
    "run_until": lambda emu: emu.run_until("a.txt", "x", 5), "load_state": lambda emu: emu.load_state("s"),
    "load_raw_state": lambda emu: emu.load_raw_state(b"s"), "reset": lambda emu: emu.reset(),
    "step": lambda emu: emu.step(),
}


@pytest.mark.parametrize("name", REFUSED)
def test_a_copy_in_a_link_refuses_before_anything_is_sent(boot, name):
    emu = boot()
    emu._set_group_member(True)
    before = list(emu._client.calls)
    with pytest.raises(StateError) as err:
        REFUSED[name](emu)
    assert str(err.value) == "this copy is in a Wireless group: use link.run, or link.close() first"
    assert emu._client.calls == before
    emu._set_group_member(False)
    if name != "step":
        REFUSED[name](emu)                  # out of the link it works again (a fake step reply has no result)


def test_a_wait_for_an_nfc_search_is_refused_through_run(boot):
    emu = boot()
    emu._client.states = [1]
    emu._set_group_member(True)
    with pytest.raises(StateError, match="use link.run"):
        emu.nfc_wait_searching()
    assert emu._client.ops("run") == []


def test_a_stopped_copy_in_a_link_may_step_and_be_looked_at(boot, monkeypatch):
    emu = boot()
    emu._client.runs = [result_bytes(3, _abi.AZH_STOP_BREAKPOINT, 1)]
    emu.run(10)
    emu._set_group_member(True)
    replies = {"step": (result_bytes(0), 1), "regs": (0,) * _abi.AZH_REGS_N}
    monkeypatch.setattr(emu._client, "request", lambda op, args, wait: ("ok", replies.get(op, 1)))
    assert emu.step().reason == "frames"
    assert emu.step().reason == "frames", "after a step it still counts as stopped"
    assert emu.regs().tid == 0
    emu.breakpoints.add(0x100000)
    with pytest.raises(StateError, match="use link.run"):
        emu.run(1)
    emu.close()
    assert emu.closed


def test_the_two_refused_saves_are_told_apart():
    link = "this copy is in a Wireless group and a state cannot hold the link: link.close() first"
    for op_name in ("save_state", "raw_save"):
        in_link = from_code(_abi.AZH_E_ORDER, "wireless: switched on for this copy", op=op_name)
        stopped = from_code(_abi.AZH_E_ORDER, "the guest is stopped", op=op_name)
        assert isinstance(in_link, StateError) and str(in_link) == link
        assert isinstance(stopped, StateError) and "breakpoint" in str(stopped) and "Wireless" not in str(stopped)


def test_wireless_ops_at_the_wrong_moment_and_a_wireless_fault():
    for op_name in ("net_enable", "net_run", "net_state"):
        exc = from_code(_abi.AZH_E_ORDER, "wireless is off", op=op_name)
        assert type(exc) is StateError and str(exc) == "wireless is off"
    for code in (_abi.AZH_E_IO, _abi.AZH_E_CORE):
        assert type(from_code(code, "wireless: refused", op="net_run")) is HostError
    assert type(from_code(_abi.AZH_E_ORDER, "wireless is off", op="read")) is HostError


def test_a_first_open_that_fails_leaves_no_config_with_random_ids(boots, monkeypatch):
    """The first boot makes the config with random ids; a failure before ours are in must not leave it for the next open."""
    real = _cfg.set_console_ids

    def broken(path: Path, index: int) -> None:
        raise HostError("stopped between the two boots")
    monkeypatch.setattr(_cfg, "set_console_ids", broken)
    with pytest.raises(HostError, match="between the two boots"):
        boots(_group=group(1))
    assert not _cfg.config_file(boots.work).exists()
    monkeypatch.setattr(_cfg, "set_console_ids", real)
    boots(_group=group(1))
    assert _cfg.config_file(boots.work).read_bytes() == config_with_ids(1)


# ---- the Wireless class, on real Emulators whose worker is a fake ----
class LinkClient(DeviceClient):
    """The worker of one copy of a link. ``script`` holds one reply per ``net_run``: None (all frames, one broadcast in
    each), ``(frames, stop, frame_open, packets)``, an exception, or a callable that gives one of these. ``got`` keeps what
    each ``net_run`` was given: frames, inputs as {frame: buttons}, shot frames, packets put."""

    def __init__(self, index: int) -> None:
        super().__init__()
        self.index, self.script, self.got, self.steps = index, [], [], []
        self.state, self.version, self.on, self.fails = (0, 0, 1, 0), "lazpy.5", None, {}

    def request(self, op: str, args: tuple, wait: Any, frame_before: int = 0) -> tuple:
        if op == "net_run":
            self.calls.append((op, args))
            return self._net_run(args)
        if op in self.fails:
            self.calls.append((op, args))
            raise self.fails[op]
        reply = super().request(op, args, wait, frame_before)
        if op == "net_enable":
            (self.on,) = args
        answers = {"net_state": self.state, "stats": dict(frames=0, wall_s=0.0, user_s=0.0, sys_s=0.0, peak_rss=0,
                   core_name="Azahar", core_version=self.version, is_lazpy_core=True)}
        if op == "step":
            frames, is_open = self.steps.pop(0)
            self.final_frame_total += frames
            return "ok", (result_bytes(0, _abi.AZH_STOP_FRAMES, is_open), 1)
        return ("ok", answers[op]) if op in answers else reply

    def _net_run(self, args: tuple) -> tuple:
        assert self.on is not None, "net_run on a copy whose wireless is off"
        batch, records = _abi.Batch.from_buffer_copy(args[1]), array("i", args[0])
        self.got.append((batch.frames, {records[at]: records[at + 1] for at in range(0, len(records), _abi.AZH_INPUT_INTS)},
                         [batch.shots[n].frame for n in range(batch.n_shots)], contents(args[2])))
        reply = self.script.pop(0) if self.script else None
        reply = reply() if callable(reply) else reply
        if isinstance(reply, BaseException):
            raise reply
        if reply is None:
            at = self.final_frame_total
            reply = (batch.frames, _abi.AZH_STOP_FRAMES, 0,
                     b"".join(self.packet(frame, f"{self.index}:{at + frame}") for frame in range(1, batch.frames + 1)))
        frames, stop, frame_open, packets = reply
        self.final_frame_total += frames
        raw = _abi.Result.from_buffer_copy(result_bytes(frames, stop, frame_open))
        raw.shots_done = sum(batch.shots[n].frame <= frames for n in range(batch.n_shots))
        return "ok", (bytes(raw), packets)

    def packet(self, frame: int, text: str) -> bytes:
        return taken(frame, self.index, router.BROADCAST, text.encode())


@pytest.fixture
def link_of(boot, monkeypatch):
    """``link_of(n)`` gives n open Emulators in folders dir_a, dir_b, ... with a LinkClient each (``emu._client``)."""
    made: List[LinkClient] = []

    def new_client(self: Emulator) -> LinkClient:
        client = LinkClient(ord(self.workdir.name[-1]) - ord("a"))
        made.append(client)
        return client
    monkeypatch.setattr(Emulator, "_new_client", new_client)

    def make(count: int) -> List[Emulator]:
        return [Emulator(boot.tmp / "a.3dsx", boot.tmp / f"dir_{letter}") for letter in "abcdefghi"[:count]]
    make.tmp, make.clients = boot.tmp, made
    return make


def texts(result: Any) -> list:
    """The packets of a WirelessResult as (frame, copy, text)."""
    return [(frame, copy, raw[20:].decode()) for frame, copy, raw in result.packets]


BREAK, EXIT, ERROR = _abi.AZH_STOP_BREAKPOINT, _abi.AZH_STOP_GUEST_EXITED, _abi.AZH_STOP_GUEST_ERROR


def test_a_join_checks_its_arguments_before_anything_changes(link_of):
    emus = link_of(9)
    a, b, c = emus[:3]
    emus[3].close()
    emus[4]._set_group_member(True)
    emus[5]._client.version = "lazpy.6"
    cases = [([a], "2 to 8 copies, not 1"), (emus, "not 9"), ([a, b, a], "copy 2 is the same Emulator as copy 0"),
             ([a, emus[3]], "copy 1 is closed"), ([a, emus[4]], "copy 1 is already in a Wireless group"),
             ([a, emus[5]], "copy 1 runs on core Azahar lazpy.6, copy 0 on Azahar lazpy.5"), ([a, "b"], "copy 1 is not")]
    for copies, text in cases:
        with pytest.raises(ArgumentError, match=text):
            Wireless(copies)
    for step in (0, 31, 1.5, True):
        with pytest.raises(ArgumentError, match="step must be an integer 1..30"):
            Wireless([a, b], step=step)
    assert all(not emu._client.ops("net_enable", "net_state") for emu in emus) and not a._in_group


def test_two_copies_with_the_same_fixed_ids_are_refused(link_of):
    a, b, c = link_of(3)
    a._fixed_ids = c._fixed_ids = True
    with pytest.raises(ArgumentError, match="^copies 0 and 2 were both made with fixed_ids=True"):
        Wireless([a, b, c])
    assert not any(emu._in_group or emu._client.ops("net_enable") for emu in (a, b, c))
    Wireless([a, b]).close()        # one of them alone clashes with nothing


def test_a_refused_join_changes_no_copy(link_of):
    a, b = link_of(2)
    b._client.state = (1, 1, 9, 1)
    with pytest.raises(StateError, match="^copy 1 already has local wireless open: join before the app opens it"):
        Wireless([a, b])
    b._client.state = (0, 0, 1, 0)
    b._client.fails = {"net_state": NeedsLazpyCore("local wireless needs core lazpy.5")}
    with pytest.raises(NeedsLazpyCore):
        Wireless([a, b])
    b._client.fails = {}
    b._client.runs = [result_bytes(3, BREAK, 1)]
    b.run(10)
    with pytest.raises(StateError, match="copy 1: a frame is open: run on first"):
        Wireless([a, b])
    assert not a._client.ops("net_enable") and not b._client.ops("net_enable")
    b.run(1)
    b._client.fails = {"net_enable": StateError("no")}
    with pytest.raises(StateError, match="no"):
        Wireless([a, b])
    assert [args for _, args in a._client.ops("net_enable")] == [(router.address(0),), (None,)], "switched off again"
    assert not a._in_group and not b._in_group
    b._client.fails = {}
    with Wireless([a, b]):
        assert a._in_group and b._in_group and b._client.on == router.address(1)


def test_close_lets_the_copies_go_and_may_be_called_twice(link_of):
    a, b, c = link_of(3)
    link = Wireless([a, b, c])
    link.run(2)
    b.close()
    link.close()
    link.close()
    assert [emu._client.on for emu in (a, c)] == [None, None] and len(a._client.ops("net_enable")) == 2
    assert not a._in_group and not a.closed and a.run(1).frames == 1
    with pytest.raises(StateError, match="the link is closed"):
        link.run(1)
    assert Wireless([a, c]).run(1).frames == 1, "nothing of the old link is left"


def test_steps_split_a_run_and_packets_arrive_one_step_later(link_of):
    a, b = link_of(2)
    link = Wireless([a, b], step=4)
    result = link.run(10, inputs={a: [(1, Buttons.A), (4, 0), (5, Buttons.B), (10, Buttons.X)]}, shots={b: [4, 5, 10]})
    assert (result.frames, result.stopped_by, result.stopped) == (10, "frames", None)
    assert [got[0] for got in a._client.got] == [4, 4, 2], "a run that is no multiple of step ends in a short step"
    assert [got[1] for got in a._client.got] == [{1: Buttons.A, 4: 0}, {1: Buttons.B}, {2: Buttons.X}]
    assert a._held.buttons == Buttons.X and b._held.buttons == 0
    assert [got[2] for got in b._client.got] == [[4], [1], [2]]
    assert {frame: (shot.frame, shot.frame_total) for frame, shot in result.shots[b].items()} == {4: (4, 4), 5: (5, 5), 10: (10, 10)}
    assert result.shots[a] == {}
    assert [got[3] for got in b._client.got] == [[], [b"0:1", b"0:2", b"0:3", b"0:4"], [b"0:5", b"0:6", b"0:7", b"0:8"]]
    assert texts(result) == [(frame, copy, f"{copy}:{frame}") for frame in range(1, 11) for copy in (0, 1)]
    again = link.run(1, shots={b: [1]})
    assert texts(again) == [(1, 0, "0:11"), (1, 1, "1:11")] and again.shots[b][1].frame_total == 11
    assert b._client.got[-1][3] == [b"0:9", b"0:10"], "the packets of the last step wait for the next call"


def test_wrong_inputs_and_shots_are_refused_before_the_first_step(link_of):
    a, b, other = link_of(3)
    link = Wireless([a, b])
    for kwargs, text in ((dict(inputs={other: []}), "inputs: .* is not a copy of this link"),
                         (dict(shots={0: [1]}), "shots: 0 is not a copy"), (dict(shots=[1]), "shots must be a dict"),
                         (dict(inputs={a: [(6, Buttons.A)]}), "input frame 6 is outside 1..5"),
                         (dict(inputs={b: [(0, Buttons.A)]}), "input frame 0"), (dict(inputs={b: [(1, "A")]}), "input"),
                         (dict(shots={a: [6]}), "within 1..5"), (dict(shots={a: [0]}), "within 1..5"),
                         (dict(timeout="soon"), "timeout")):
        with pytest.raises(ArgumentError, match=text):
            link.run(5, **kwargs)
    for frames in (0, True, 2.0):
        with pytest.raises(ArgumentError, match="frames must be an integer"):
            link.run(frames)
    assert not a._client.got and not b._client.got
    assert link.run(5).frames == 5


def cut(link_of, frame_open: int):
    """A link whose copy 1 stopped in the second step (frames 5 to 8 of the call) after 2 finished frames."""
    a, b = link_of(2)
    link = Wireless([a, b], step=4)
    client = b._client
    client.script = [None, (2, BREAK, frame_open, client.packet(1, "one") + client.packet(2, "two"))]
    inputs = {b: [(5, Buttons.A), (7, Buttons.B), (8, Buttons.X)]}
    result = link.run(12, inputs=inputs, shots={a: [8], b: [6, 7, 8]})
    assert (result.frames, result.stopped_by, result.stopped) == (4, "breakpoint", 1)
    assert {frame for frame, _, _ in texts(result)} == {1, 2, 3, 4}, "the cut step is not delivered yet"
    assert list(result.shots[a]) == [8] and list(result.shots[b]) == [6]
    return link, a, b


@pytest.mark.parametrize("frame_open", [1, 0])
def test_the_next_run_first_finishes_a_cut_step(link_of, frame_open):
    link, a, b = cut(link_of, frame_open)
    assert b._held.buttons == (Buttons.B if frame_open else Buttons.A), "an open frame has its inputs"
    for call, text in ((lambda: link.run(3), "frames must be at least 4"),
                       (lambda: link.run(9, inputs={a: [(4, Buttons.A)]}), "copy 0, frame 4: frames 1..4 finish the step"),
                       (lambda: link.run(9, shots={b: [2]}), "copy 1, frame 2")):
        with pytest.raises(ArgumentError, match=text):
            call()
    result = link.run(6, inputs={b: [(5, Buttons.Y)]}, shots={b: [6]})
    assert (result.frames, result.stopped_by) == (6, "frames")
    finish, after = b._client.got[2:]
    assert finish == (2, {2: Buttons.X} if frame_open else {1: Buttons.B, 2: Buttons.X}, [1, 2], []), "nothing is put"
    assert after == (2, {1: Buttons.Y}, [2], [b"0:5", b"0:6", b"0:7", b"0:8"])
    assert a._client.got[2:] == [(2, {}, [], [b"one", b"two", b"1:7", b"1:8"])], "copy 0 waited, then got all four"
    assert texts(result) == [(1, 0, "0:5"), (1, 1, "one"), (2, 0, "0:6"), (2, 1, "two"), (3, 0, "0:7"), (3, 1, "1:7"),
                             (4, 0, "0:8"), (4, 1, "1:8"), (5, 0, "0:9"), (5, 1, "1:9"), (6, 0, "0:10"), (6, 1, "1:10")]
    assert {frame: shot.frame_total for frame, shot in result.shots[b].items()} == {3: 7, 4: 8, 6: 10}


def test_a_cut_step_that_stops_again_keeps_everything(link_of):
    link, a, b = cut(link_of, 1)
    client = b._client
    client.script = [(1, BREAK, 1, client.packet(1, "three"))]
    result = link.run(4)
    assert (result.frames, result.stopped, result.packets) == (0, 1, ()) and list(result.shots[b]) == [3]
    result = link.run(4)
    assert client.got[-1] == (1, {}, [1], []), "the open frame 8 had its inputs from the batch before"
    assert [text for _, copy, text in texts(result) if copy == 1] == ["one", "two", "three", "1:8"]
    assert [frame for frame, copy, _ in texts(result) if copy == 1] == [1, 2, 3, 4]


def test_a_stop_on_the_last_frame_of_a_step_cuts_nothing(link_of):
    a, b = link_of(2)
    link = Wireless([a, b], step=4)
    b._client.script = [(4, BREAK, 0, b"")]
    result = link.run(8)
    assert (result.frames, result.stopped_by, result.stopped) == (4, "breakpoint", 1)
    assert link.run(1).frames == 1 and b._client.got[-1][3] == [b"0:1", b"0:2", b"0:3", b"0:4"]


def test_a_debug_step_that_finishes_a_frame_is_counted(link_of):
    link, a, b = cut(link_of, 1)
    b._client.steps = [(0, 1), (1, 0)]                  # frame 7 of the call is done by hand
    b.step()
    b.step()
    link.run(4)
    assert b._client.got[-1] == (1, {1: Buttons.X}, [1], []) and link.run(1).frames == 1


def test_debug_steps_past_the_cut_step_hold_packets_until_no_frame_is_open(link_of):
    link, a, b = cut(link_of, 1)
    b._client.steps = [(2, 1)]                          # frames 7 and 8, and into frame 9
    b.step()
    b._client.script = [(4, _abi.AZH_STOP_FRAMES, 0, b._client.packet(1, "by hand"))]
    result = link.run(12, inputs={b: [(5, Buttons.Y)]})
    assert (result.frames, a.frame_total, b.frame_total) == (12, 16, 16)
    first, second = b._client.got[2:]
    assert first == (4, {1: Buttons.Y}, [], []), "the frame was entered by hand: its inputs go in late, no packet is put"
    assert second[3] == [f"0:{frame}".encode() for frame in range(5, 13)], "both steps, in order"
    assert (5, 1, "by hand") in texts(result), "they count to the next step"


def test_two_copies_stop_and_the_lowest_is_named(link_of):
    a, b, c = link_of(3)
    link = Wireless([a, b, c], step=2)
    c._client.script, b._client.script = [(0, BREAK, 1, b"")], [(1, _abi.AZH_STOP_WATCHPOINT, 1, b"")]
    result = link.run(4)
    assert (result.frames, result.stopped_by, result.stopped) == (0, "watchpoint", 1)
    assert link.run(4).frames == 4
    assert [got[0] for got in a._client.got] == [2, 2] and [got[0] for got in c._client.got] == [2, 2, 2]


def test_a_guest_exit_delivers_and_ends_the_link(link_of):
    a, b = link_of(2)
    link = Wireless([a, b], step=4)
    b._client.script = [None, (2, EXIT, 0, b._client.packet(1, "bye"))]
    result = link.run(20)
    assert (result.frames, result.stopped_by, result.stopped) == (4, "guest_exited", 1)
    assert texts(result)[-5:] == [(5, 0, "0:5"), (5, 1, "bye"), (6, 0, "0:6"), (7, 0, "0:7"), (8, 0, "0:8")]
    assert b.closed and not a.closed and a.frame_total == 8
    with pytest.raises(StateError, match=r"the link has ended \(the app of copy 1 \(dir_b\) exited\)"):
        link.run(1)
    link.close()
    assert a.run(3).frames == 3


def test_a_dead_worker_is_raised_after_the_others_finished(link_of):
    a, b, c = link_of(3)
    link = Wireless([a, b, c], step=4)
    link.run(4)
    died, went_on = threading.Event(), []

    def dies() -> BaseException:
        b._client.closed = True
        died.set()
        return HostCrashed(-6, 6, "last words", "log tail")

    def runs_on() -> None:
        went_on.append(died.wait(10.0))
    b._client.script, a._client.script = [None, dies], [None, runs_on]
    with pytest.raises(HostCrashed, match=r"^copy 1 \(dir_b\), step from frame 5: the worker died \(signal 6\)") as err:
        link.run(20)
    assert err.value.signal == 6 and "log tail" in str(err.value)
    assert went_on == [True] and a.frame_total == 12 and not a.closed
    with pytest.raises(StateError, match="has ended"):
        link.run(1)
    link.close()
    assert a._client.on is None and a.run(1).frames == 1


def test_a_fatal_guest_error_of_two_copies_names_the_lowest(link_of):
    a, b, c = link_of(3)
    link = Wireless([a, b, c])
    b._client.script, c._client.script = [(1, ERROR, 0, b"")], [HostCrashed(-6, 6)]
    with pytest.raises(GuestError, match=r"^copy 1 \(dir_b\), step from frame 1: ") as err:
        link.run(2)
    assert err.value.result.stopped_by == "guest_error" and not b.closed


@pytest.mark.parametrize("host_text, text", [
    ("wireless: sent more than 512 packets or 1 MiB in frame 2", "^wireless: copy 0 sent more than 512 packets or 1 MiB in frame 6$"),
    ("wireless: more than 8 MiB in one batch by frame 2", "^wireless: copy 0 sent more than 8 MiB in one step by frame 6$")])
def test_too_many_packets_end_the_link_and_name_the_frame(link_of, host_text, text):
    a, b = link_of(2)
    link = Wireless([a, b], step=4)
    a._client.script = [None, from_code(_abi.AZH_E_IO, host_text, op="net_run")]
    with pytest.raises(HostError, match=text) as err:
        link.run(12, inputs={a: [(6, Buttons.A), (7, Buttons.B)]})
    assert type(err.value) is HostError and a._held.buttons == Buttons.A, "the guest has the inputs up to that frame"
    with pytest.raises(StateError, match="has ended"):
        link.run(1)
    assert len(a._client.got) == 2, "nothing is sent again"


def test_a_copy_closed_between_two_runs_is_named(link_of):
    a, b = link_of(2)
    link = Wireless([a, b])
    link.run(1)
    b.close()
    with pytest.raises(StateError, match=r"^copy 1 \(dir_b\) is closed"):
        link.run(1)
    assert len(a._client.got) == 1


def test_ctrl_c_waits_for_the_step_and_the_link_goes_on(link_of, monkeypatch):
    a, b = link_of(2)
    link, real, pressed = Wireless([a, b], step=2), wireless_module._wait_for_all, []

    def wait(futures: Any) -> Any:
        assert real(futures) is None
        return KeyboardInterrupt() if not pressed and not pressed.append(1) else None
    monkeypatch.setattr(wireless_module, "_wait_for_all", wait)
    with pytest.raises(KeyboardInterrupt):
        link.run(4)
    assert (a.frame_total, b.frame_total) == (2, 2)
    link.run(2)
    assert a._client.got[-1][3] == [b"1:1", b"1:2"], "no packet of the interrupted step is lost"


def test_waiting_outlasts_a_ctrl_c():
    class Pressed:
        """A future whose first wait is broken by Ctrl-C."""
        waits = 0

        def done(self) -> bool:
            return self.waits == 2

        def exception(self) -> None:
            self.waits += 1
            if self.waits == 1:
                raise KeyboardInterrupt
    first, second = Pressed(), Pressed()
    assert isinstance(wireless_module._wait_for_all([first, second]), KeyboardInterrupt)
    assert first.waits == second.waits == 2


# ---- Wireless.open ----
@pytest.fixture
def slot_dir(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("LAZ_SLOT_DIR", str(tmp_path / "slots"))
    monkeypatch.setenv("LAZ_MAX_INSTANCES", "3")
    return tmp_path / "slots"


def free_slots(folder: Path) -> int:
    return sum(_slots.probe_free(path) for path in folder.glob("slot-*.lock"))


@pytest.fixture
def opens(link_of, monkeypatch, slot_dir):
    """``link_of`` whose clients also make a config file, as the first boot of a copy does."""
    real = Emulator._boot

    def booted(self: Emulator, *args: Any) -> None:
        real(self, *args)
        config = _cfg.config_file(self.workdir)
        if not config.exists():
            config.parent.mkdir(parents=True)
            config.write_bytes(config_bytes(BLOCKS))
    monkeypatch.setattr(Emulator, "_boot", booted)
    link_of.app, link_of.slots = link_of.tmp / "a.3dsx", slot_dir
    return link_of


def test_open_boots_joins_and_closes_the_copies(opens):
    folders = [opens.tmp / "dir_a", opens.tmp / "dir_b"]
    with Wireless.open(opens.app, folders, each=[{}, {"timeout": 7.0}], step=2, timeout=5.0) as link:
        a, b = link.copies
        assert (a.timeout, b.timeout) == (5.0, 7.0), "a key of each wins"
        assert [emu._group.index for emu in (a, b)] == [0, 1]
        for index, emu in enumerate((a, b)):
            assert _cfg.config_file(emu.workdir).read_bytes() == config_with_ids(index)
        assert free_slots(opens.slots) == len(list(opens.slots.glob("slot-*.lock"))), "the opener keeps none"
        assert link.run(4).frames == 4
    assert a.closed and b.closed and a._client.on is None


def test_an_open_that_fails_at_copy_2_leaves_nothing(opens, monkeypatch):
    real = Emulator._boot

    def boot_fails(self: Emulator, *args: Any) -> None:
        if self.workdir.name == "dir_c":
            raise HostError("no third copy")
        real(self, *args)
    monkeypatch.setattr(Emulator, "_boot", boot_fails)
    with pytest.raises(HostError, match="no third copy"):
        Wireless.open(opens.app, [opens.tmp / f"dir_{letter}" for letter in "abc"])
    assert len(opens.clients) == 5 and all(client.closed for client in opens.clients)
    assert free_slots(opens.slots) == 3


def test_open_checks_its_arguments_before_it_takes_a_slot(opens):
    a, b = opens.tmp / "dir_a", opens.tmp / "dir_b"
    for folders, kwargs, text in (([a], {}, "2 to 8 folders, not 1"), ([a, a], {}, "a folder of its own"),
                                  ([a, b], {"each": [{}]}, "each has 1 dicts for 2 folders"), ([a, b], {"step": 0}, "step must be")):
        with pytest.raises(ArgumentError, match=text):
            Wireless.open(opens.app, folders, **kwargs)
    assert not opens.clients and not opens.slots.exists()


# ---- a close that Ctrl-C interrupts ----
def interrupted_once(real: Any) -> Any:
    """``real``, but its first call raises KeyboardInterrupt and does nothing."""
    pressed: List[int] = []

    def call(*args: Any, **kwargs: Any) -> Any:
        if not pressed:
            pressed.append(1)
            raise KeyboardInterrupt
        return real(*args, **kwargs)
    return call


def all_free(folder: Path) -> bool:
    """Both slots that two copies took are free again."""
    return free_slots(folder) == len(list(folder.glob("slot-*.lock"))) == 2


def refuses_after_interrupt(link: Wireless) -> None:
    with pytest.raises(StateError, match="its close was interrupted"):
        link.run(1)


def test_ctrl_c_while_copy_0_closes_still_closes_copy_1(opens):
    link = Wireless.open(opens.app, [opens.tmp / "dir_a", opens.tmp / "dir_b"])
    a, b = link.copies
    a.close = interrupted_once(a.close)
    with pytest.raises(KeyboardInterrupt):
        link.close()
    assert b.closed
    refuses_after_interrupt(link)
    link.close()
    assert a.closed and all_free(opens.slots)
    with pytest.raises(StateError, match="the link is closed"):
        link.run(1)


@pytest.mark.parametrize("owned", [True, False])
def test_ctrl_c_in_the_pool_shutdown_is_finished_by_the_next_close(opens, owned):
    if owned:
        link = Wireless.open(opens.app, [opens.tmp / "dir_a", opens.tmp / "dir_b"])
    else:
        link = Wireless(opens(2))
    a, b = link.copies
    link._threads.shutdown = interrupted_once(link._threads.shutdown)
    with pytest.raises(KeyboardInterrupt):
        link.close()
    assert b.closed is owned
    refuses_after_interrupt(link)
    link.close()
    assert not a._in_group and not b._in_group
    if owned:
        assert a.closed and b.closed and all_free(opens.slots)
    else:
        assert a._client.on is None and b._client.on is None and not a.closed


def test_an_open_whose_cleanup_is_interrupted_leaves_nothing(opens, monkeypatch):
    real_boot, real_close, armed = Emulator._boot, Emulator.close, []

    def boot_fails(self: Emulator, *args: Any) -> None:
        if self.workdir.name == "dir_b":
            armed.append(1)
            raise HostError("no second copy")
        real_boot(self, *args)

    def close(self: Emulator) -> None:
        if armed and self.workdir.name == "dir_a" and armed.pop():
            raise KeyboardInterrupt
        real_close(self)
    monkeypatch.setattr(Emulator, "_boot", boot_fails)
    monkeypatch.setattr(Emulator, "close", close)
    with pytest.raises(KeyboardInterrupt):
        Wireless.open(opens.app, [opens.tmp / "dir_a", opens.tmp / "dir_b"])
    assert all(client.closed for client in opens.clients)
    assert all_free(opens.slots)
