"""laz-904 in Python with no emulator: the new run() arguments, CStick, the fault in RunResult, the 9-int records,
and the refusals. The live checks are test_exact_inputs_live.py, test_fault_live.py and friends."""
from __future__ import annotations

import pytest

from libazahar import ArgumentError, CStick, Circle, MemoryFault, NeedsLazpyCore, Touch, _abi, _worker
from libazahar.emulator import Emulator
from libazahar.inputs import Held, fold, held_after


class FakeClient:
    closed = False
    final_frame_total = 0

    def __init__(self, result=None, error=None):
        self.requests, self.result, self.error = [], result or _abi.Result(), error

    def host_map(self):
        return None

    def annotate(self, exc):
        return exc

    def request(self, op, args, wait, frame_before=0):
        self.requests.append((op, args))
        if self.error is not None:
            raise self.error
        return "ok", bytes(self.result)


def make(tmp_path, client):
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout = 30.0, 300.0
    emu._workdir, emu._shots_dir = tmp_path, tmp_path / "shots"
    emu._held, emu._client = Held(), client
    return emu


def sent_batch(client):
    (op, args), = client.requests
    assert op == "run"
    return _abi.Batch.from_buffer_copy(args[1])


def test_flags_default_off_and_reach_the_batch(tmp_path):
    client = FakeClient()
    make(tmp_path, client).run(2)
    batch = sent_batch(client)
    assert (batch.exact_inputs, batch.stop_on_fault) == (0, 0)
    client = FakeClient()
    make(tmp_path, client).run(2, exact_inputs=True, stop_on_fault=True)
    batch = sent_batch(client)
    assert (batch.exact_inputs, batch.stop_on_fault) == (1, 1)


def test_run_until_passes_both_flags(tmp_path):
    client = FakeClient()
    make(tmp_path, client).run_until("a.txt", "x", 5, exact_inputs=True)
    batch = sent_batch(client)
    assert (batch.exact_inputs, batch.stop_on_fault) == (1, 0)
    client = FakeClient()
    make(tmp_path, client).run_until("a.txt", "x", 5, stop_on_fault=True)
    assert sent_batch(client).stop_on_fault == 1


@pytest.mark.parametrize("name", ["exact_inputs", "stop_on_fault"])
@pytest.mark.parametrize("bad", [1, 0, "yes", None, 1.0])
def test_a_non_bool_flag_is_refused_before_any_request(tmp_path, name, bad):
    client = FakeClient()
    with pytest.raises(ArgumentError, match=name):
        make(tmp_path, client).run(2, **{name: bad})
    assert client.requests == []


@pytest.mark.parametrize("name", ["exact_inputs", "stop_on_fault"])
def test_a_core_without_the_export_raises_needs_lazpy_core(tmp_path, name):
    client = FakeClient(error=NeedsLazpyCore("needs our core lazpy.3 or later (core: azahar 2126.2-lazpy.2)"))
    with pytest.raises(NeedsLazpyCore, match="lazpy.3"):
        make(tmp_path, client).run(2, **{name: True})


def fault_result(kind=2, count=3):
    raw = _abi.Result()
    raw.frames_run, raw.stop_reason = 5, _abi.AZH_STOP_FAULT
    raw.fault_frame, raw.fault_count, raw.fault_addr, raw.fault_pc = 42, count, 0xDEAD0000, 0x00100234
    raw.fault_kind, raw.fault_size = kind, 4
    return raw


def test_a_fault_result_reads_into_run_result(tmp_path):
    result = make(tmp_path, FakeClient(fault_result())).run(9, stop_on_fault=True)
    assert result.stopped_by == "fault" and result.frames == 5
    assert result.fault == MemoryFault(addr=0xDEAD0000, pc=0x00100234, kind="store", size=4, frame=42, count=3)
    assert make(tmp_path, FakeClient(fault_result(kind=1))).run(9, stop_on_fault=True).fault.kind == "load"


def test_no_fault_is_none(tmp_path):
    assert make(tmp_path, FakeClient()).run(2).fault is None


def test_cstick_validation():
    for bad in [(32768, 0), (0, -32768), (1.5, 0), (True, 0), ("1", 0)]:
        with pytest.raises(ArgumentError, match="cstick"):
            fold([(1, CStick(*bad))], 3, Held())
    out, held = fold([(1, CStick(-32767, 32767))], 3, Held())
    assert held.cstick_x == -32767 and held.cstick_y == 32767 and held.circle_x == 0


def test_records_are_fifteen_ints_and_each_item_changes_only_its_part():
    out, held = fold([(1, Circle(5, 6)), (1, CStick(7, 8)), (2, Touch(1, 2))], 3, Held())
    assert len(out) == 2 * _abi.AZH_INPUT_INTS == 30
    assert tuple(out[:15]) == (1, 0, 0, 0, 0, 5, 6, 7, 8, 0, 0, -1000, 0, 0, 0)
    assert tuple(out[15:]) == (2, 0, 1, 2, 1, 5, 6, 7, 8, 0, 0, -1000, 0, 0, 0)
    assert held_after(out, 1, Held()) == Held(circle_x=5, circle_y=6, cstick_x=7, cstick_y=8)


def test_set_input_sends_the_cstick_in_a_fifteen_int_record(tmp_path):
    client = FakeClient()
    emu = make(tmp_path, client)
    emu.set_input(cstick=CStick(100, -200))
    (op, args), = client.requests
    assert op == "set_input" and args[0] == (1, 0, 0, 0, 0, 0, 0, 100, -200, 0, 0, -1000, 0, 0, 0)
    emu.set_input(buttons=1)
    assert client.requests[1][1][0] == (1, 1, 0, 0, 0, 0, 0, 100, -200, 0, 0, -1000, 0, 0, 0)       # the C-stick stays held


def test_the_worker_builds_a_fifteen_int_record():
    calls = []

    class Lib:
        def __getattr__(self, name):
            def call(*args):
                calls.append((name, args))
                return 0
            return call

    _worker._op_set_input(Lib(), ((1, 0, 0, 0, 0, 0, 0, 3, 4, 0, 0, -1000, 0, 0, 0),))
    (name, (rec,)), = calls
    assert name == "azh_set_input" and list(rec) == [1, 0, 0, 0, 0, 0, 0, 3, 4, 0, 0, -1000, 0, 0, 0] and len(rec) == 15


def test_abi_structs_carry_the_new_fields():
    assert _abi.Batch.stop_on_fault.offset == _abi.Batch.exact_inputs.offset + 4
    assert _abi.Result.fault_frame.offset % 8 == 0 and _abi.STOP_NAMES[_abi.AZH_STOP_FAULT] == "fault"


def test_fault_kind_unknown_is_not_mislabelled():
    """N4: kind 1 is a load, 2 a store, any other code is "unknown" (never silently a load)."""
    import types
    from libazahar import _abi
    from libazahar.emulator import Emulator

    def raw(kind):
        return types.SimpleNamespace(fault_count=1, fault_kind=kind, fault_addr=4, fault_pc=8, fault_size=4,
                                     fault_frame=3)
    assert Emulator._fault(raw(_abi.AZH_FAULT_LOAD)).kind == "load"
    assert Emulator._fault(raw(_abi.AZH_FAULT_STORE)).kind == "store"
    assert Emulator._fault(raw(0)).kind == "unknown" and Emulator._fault(raw(9)).kind == "unknown"
    assert Emulator._fault(types.SimpleNamespace(fault_count=0)) is None
