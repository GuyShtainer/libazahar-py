"""Phase 57 part 1 without a boot: the order of the debug history, its replay, and that nothing changes without debug=."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import _abi, _past, _rewind
from libazahar.errors import ArgumentError
from libazahar.inputs import Buttons

from test_p21_rewind import FakeClient, make


class DebugClient(FakeClient):
    """FakeClient that also answers the guest clock, the busy counts and a step."""

    def request(self, op, args, wait, frame_before=0):
        if op in ("cycles", "busy", "step"):
            self.requests.append((op, args))
            if op == "cycles":
                return "ok", self.final_frame_total * 100
            if op == "busy":
                return "ok", (self.final_frame_total, 0, 0, 0)
            return "ok", (bytes(_abi.Result(stop_pc=0x200, stop_tid=1)), args[0])
        return super().request(op, args, wait, frame_before)


def make_debug(tmp_path, options):
    emu, _ = make(tmp_path)
    emu._client = DebugClient(emu._sd)
    _rewind.attach(emu, options)
    return emu, emu._client


ROUND = ("break", "set_reg", "write", "run", "stop", "step", "set_input", "break")


def test_a1_the_history_is_one_list_in_the_order_things_happened(tmp_path):
    emu, fake = make_debug(tmp_path, _rewind.Rewind(every=100_000, debug=True))
    emu.run(1)
    emu.run(1)                                                  # the point of frame 1 is saved and loaded here
    point = emu._rewind.ring.points[0]
    del point.journal.ops[:], fake.requests[:]
    for i in range(10):
        emu.breakpoints.add(0x1000)
        emu.set_reg(0, i)
        emu._debug_request("write", (0x100, bytes([i])))
        fake.script = [{"frames": 1, "stop": _abi.AZH_STOP_BREAKPOINT}]
        emu.run(1)
        emu.step()
        emu.set_input(buttons=Buttons.A if i % 2 else Buttons.B)
        emu.breakpoints.remove(0x1000)
    assert [entry.kind for entry in point.journal.ops] == list(ROUND) * 10
    assert [entry.args[2] for entry in point.journal.ops if entry.kind == "set_reg"] == list(range(10))
    assert point.journal.broken_at is None                      # a register write is an entry, not a break

    # a replay sends the same requests in the same order
    changing = ("run", "break", "set_reg", "write", "step", "set_input")
    sent = [op for op, _ in fake.requests if op in changing]
    ops = list(point.journal.ops)
    walk = _past.Walk(emu._rewind, point)
    walk.enter()
    emu._rewind.recorder.quiet = True
    del fake.requests[:]
    fake.script = [{"frames": 1, "stop": _abi.AZH_STOP_BREAKPOINT} for _ in range(10)]
    emu._client.final_frame_total = point.frame
    walk.on_entry = lambda entry: None
    walk._compare_note = lambda entry: None                    # the fake's clock is not the guest's
    walk.play(ops)
    assert [op for op, _ in fake.requests if op in changing] == sent


def test_a10_without_debug_nothing_sent_changes(tmp_path):
    emu, fake = make_debug(tmp_path, _rewind.Rewind(every=20))
    assert "request" not in vars(fake)                          # no history stands before the worker
    emu.run(50)
    emu.set_reg(0, 1)
    emu.run(5)
    assert {op for op, _ in fake.requests} <= {"run", "save_state", "set_reg", "battery_get", "cheat_count"}
    # the parts are cut where the points are and nowhere else (debug mode cuts every 10 frames too)
    assert [_abi.Batch.from_buffer_copy(args[1]).frames for op, args in fake.requests if op == "run"] == [1, 19, 20, 10, 5]


@pytest.mark.parametrize("kwargs, said", [
    ({"times": "cpu"}, "waits are fixed when code is translated"),
    ({"options": {"citra_use_cpu_jit": "disabled"}}, "does not go with the interpreter"),
    ({"mic": "x.wav"}, "does not go with mic="),
])
def test_a10_what_debug_refuses_at_boot(tmp_path, kwargs, said):
    from libazahar import Emulator

    app = tmp_path / "app.3dsx"
    app.write_bytes(b"3DSX")
    with pytest.raises(ArgumentError, match=said):
        Emulator(app, tmp_path / "w", rewind=_rewind.Rewind(debug=True), **kwargs)


def test_the_first_difference_of_two_fingerprints():
    one = {"memory": {0x100000: [b"a", b"b"]}, "threads": {1: (0,)}, "cycles": 5}
    assert _past.differs(one, dict(one)) is None
    assert _past.differs(one, {**one, "memory": {0x100000: [b"a", b"c"]}}) == "memory differs in the MiB at 0x200000"
    assert _past.differs(one, {**one, "threads": {1: (1,)}}) == "the registers of thread 1 differ"
    assert _past.differs(one, {**one, "cycles": 6}) == "the guest clock differs"
