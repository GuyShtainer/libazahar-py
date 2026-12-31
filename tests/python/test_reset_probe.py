"""Reset and the probe worker ops (laz-1103, laz-1101): fakes only, no emulator."""
import ctypes
import os
from pathlib import Path

import pytest

from libazahar import _abi, _worker
from libazahar._client import Wait
from libazahar.emulator import Emulator
from libazahar.errors import BootError, HostCallError
from test_client import started
from fakeemu import FakeEmu


class FakeLib:
    """A stand-in for the host library: the two ABI 7 calls."""

    def __init__(self, reset_rc=0, mapped=()):
        self.reset_rc, self.mapped, self.calls = reset_rc, set(mapped), []

    def azh_error(self):
        return b"fake host text"

    def azh_reset(self):
        self.calls.append("reset")
        return self.reset_rc

    def azh_mem_probe(self, addr, pages, buf):
        self.calls.append(("probe", addr, pages))
        raw = (ctypes.c_uint8 * ((pages + 7) // 8)).from_address(ctypes.addressof(buf))
        for i in range(pages):
            if addr // 4096 + i in self.mapped:
                raw[i // 8] |= 1 << (i % 8)
        return 0


def test_abi_and_ops():
    assert _abi.AZH_ABI_VERSION == 18
    assert "reset" in _worker._OPS and "probe" in _worker._OPS


def test_reset_op_calls_the_host_and_raises_boot_failures():
    lib = FakeLib()
    assert _worker._op_reset(lib, ()) is None and lib.calls == ["reset"]
    with pytest.raises(HostCallError) as info:
        _worker._op_reset(FakeLib(reset_rc=_abi.AZH_E_BOOT), ())
    assert info.value.code == _abi.AZH_E_BOOT


def test_probe_op_packs_bits_lsb_first():
    lib = FakeLib(mapped={0x100, 0x102, 0x108})
    raw = _worker._op_probe(lib, (0x100 * 4096, 9))
    assert raw == bytes([0b00000101, 0b00000001])
    assert _worker._op_probe(FakeLib(), (0, 8)) == b"\x00"


class StubClient:
    def __init__(self):
        self.sent = []

    def request(self, op, args, wait, frame_before=0):
        self.sent.append((op, args, wait))
        return "ok", bytes((args[1] + 7) // 8) if op == "probe" else None


def stub_emulator():
    emu = object.__new__(Emulator)
    emu._client, emu.boot_timeout, emu.timeout = StubClient(), 123.0, 30.0
    emu._live = lambda: None
    return emu


def test_emulator_reset_waits_boot_timeout():
    emu = stub_emulator()
    emu.reset()
    op, args, wait = emu._client.sent[0]
    assert op == "reset" and args == () and wait.total == 123.0


def test_emulator_probe_uses_the_call_timeout():
    emu = stub_emulator()
    assert emu._probe(0, 16) == b"\x00\x00"
    assert emu._client.sent[0][2].total == 30.0


def test_fake_worker_answers_reset_and_probe(tmp_path):
    client = started(tmp_path, "ok")
    assert client.request("reset", (), Wait(total=5.0)) == ("ok", None)
    assert client.request("probe", (0, 20), Wait(total=5.0)) == ("ok", bytes(3))
    client.close(2.0)


def test_fake_emulator_reset_keeps_the_counter(tmp_path):
    emu = FakeEmu("app.3dsx", tmp_path)
    emu.frame_total = 40
    emu.reset()
    assert emu.frame_total == 40 and "reset at frame 40" in (tmp_path / "host.log").read_text()
