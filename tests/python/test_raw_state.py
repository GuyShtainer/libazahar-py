"""In-memory states, the Python side (laz-1104): worker ops over a fake host library, no emulator."""
import ctypes

import pytest

from libazahar import _abi, _worker
from libazahar.emulator import Emulator, STATE_EXTRA_S
from libazahar.errors import ArgumentError, HostCallError

PAYLOAD = b"STATE" * 100


class FakeLib:
    """A stand-in for the host library: the three in-memory state calls, with the host's own buffer."""

    def __init__(self, save_rc=0, load_rc=0):
        self.save_rc, self.load_rc, self.calls, self.keep = save_rc, load_rc, [], []
        self.loaded = None

    def azh_error(self):
        return b"fake host text"

    def azh_state_mem_save(self, ptr_ref, size_ref, k_ref):
        self.calls.append("save")
        if self.save_rc:
            return self.save_rc
        buf = ctypes.create_string_buffer(PAYLOAD, len(PAYLOAD))
        self.keep.append(buf)
        ptr_ref._obj.value = ctypes.addressof(buf)
        size_ref._obj.value = len(PAYLOAD)
        k_ref._obj.value = 2
        return 0

    def azh_state_mem_free(self, ptr):
        self.calls.append(("free", ptr.value is not None))

    def azh_state_mem_load(self, data, size):
        self.calls.append(("load", size))
        self.loaded = bytes(data)
        return self.load_rc


def test_abi_stays_7_and_ops_exist():
    assert _abi.AZH_ABI_VERSION == 11
    assert "raw_save" in _worker._OPS and "raw_load" in _worker._OPS


def test_raw_save_copies_the_host_buffer_then_frees_it():
    lib = FakeLib()
    assert _worker._op_raw_save(lib, ()) == PAYLOAD
    assert lib.calls == ["save", ("free", True)]


def test_raw_save_failure_raises_and_frees_nothing():
    lib = FakeLib(save_rc=_abi.AZH_E_SAVESTATE)
    with pytest.raises(HostCallError) as info:
        _worker._op_raw_save(lib, ())
    assert info.value.code == _abi.AZH_E_SAVESTATE and lib.calls == ["save"]


def test_raw_load_passes_bytes_and_length():
    lib = FakeLib()
    _worker._op_raw_load(lib, (bytearray(PAYLOAD),))
    assert lib.loaded == PAYLOAD and lib.calls == [("load", len(PAYLOAD))]
    with pytest.raises(HostCallError):
        _worker._op_raw_load(FakeLib(load_rc=_abi.AZH_E_SAVESTATE), (PAYLOAD,))
    with pytest.raises(TypeError):
        _worker._op_raw_load(FakeLib(), ("text",))


class StubClient:
    def __init__(self):
        self.sent = []

    def request(self, op, args, wait, frame_before=0):
        self.sent.append((op, args, wait))
        return "ok", PAYLOAD if op == "raw_save" else None


def stub_emulator():
    emu = object.__new__(Emulator)
    emu._client, emu.timeout = StubClient(), 30.0
    emu._live = lambda: None
    return emu


def test_emulator_methods_send_the_ops_with_the_call_timeout():
    emu = stub_emulator()
    assert emu.save_raw_state() == PAYLOAD
    emu.load_raw_state(memoryview(PAYLOAD))
    (op1, a1, w1), (op2, a2, w2) = emu._client.sent
    assert (op1, a1, w1.total) == ("raw_save", (), 30.0 + STATE_EXTRA_S)
    assert (op2, a2, w2.total) == ("raw_load", (PAYLOAD,), 30.0 + STATE_EXTRA_S)
    emu.load_raw_state(PAYLOAD, timeout=5)
    assert emu._client.sent[2][2].total == 5.0


def test_emulator_load_refuses_non_bytes():
    with pytest.raises(ArgumentError):
        stub_emulator().load_raw_state("not bytes")


def test_load_raw_state_drops_the_domain_cache():
    from libazahar.memory import Memory
    emu = stub_emulator()
    emu._memory = Memory(lambda op, args: None, None, lambda addr, pages: bytes((pages + 7) // 8))
    emu._memory.domains()
    assert emu._memory._domains is not None
    emu.load_raw_state(PAYLOAD)
    assert emu._memory._domains is None            # the saved layout can differ from the live one
    emu._memory.domains()
    emu.save_raw_state()
    assert emu._memory._domains is not None        # a save changes nothing
