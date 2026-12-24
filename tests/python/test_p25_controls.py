"""Rows P1 to P3 of docs/plans/phase-25.md: each control sends the right request, the Emulator refuses it at the wrong
moment, and rewind repeats and undoes it (a fake request function and a fake client, no emulator)."""
import pytest
import test_p21_rewind

from libazahar import _abi, _controls, _rewind, _split, _worker
from libazahar.emulator import Emulator
from libazahar.errors import CONTROL_OPS, HostError, StateError, from_code


def test_each_call_sends_its_request():
    sent, told = [], []
    replies = {"lid_get": 0, "battery_get": (3, 1, 0), "cycles": 7, "voice_table": b"", "tex_list": (b"", 0),
               "read_phys": b"\0\0\0\0", "cheat_count": 1, "cheat_get": (b"inf", 1)}

    def request(op, *args):
        sent.append((op, *args))
        return replies.get(op)

    def changed(kind, args):
        told.append((kind, *args))

    _controls.set_lid(request, changed, False)
    _controls.lid(request)
    _controls.set_battery(request, changed, 3)                            # None means leave: -1, never 0
    _controls.set_battery(request, changed, charging=False, adapter=True)
    _controls.battery(request)
    _controls.press_power(request, changed)
    _controls.set_slider(request, changed, 0.25)
    _controls.set_slider(request, changed, None)
    _controls.set_steps(request, changed, 900)
    _controls.set_steps(request, changed, 900, per_hour=None)
    _controls.cycles(request)
    voices = _controls.Voices(request, changed)
    voices.mute(0, 2)
    voices.unmute(2)
    voices.solo(1)
    voices.unmute()
    voices.table()
    gpu = _controls.Gpu(request, changed)
    gpu.watch()
    gpu.textures()
    gpu.read(0x18000000, 4)
    _controls.Cheats(request, changed)["inf"].enabled = False

    changes = [("lid_set", 0), ("battery_set", 3, -1, -1), ("battery_set", -1, 0, 1), ("power_press",),
               ("slider", 25), ("slider", -1), ("steps", 900, 0), ("steps", 900, -1),
               ("voice_mask", 0b101), ("voice_mask", 0b001), ("voice_mask", 0xFFFFFD), ("voice_mask", 0),
               ("tex_watch", 1), ("cheat_set", 0, 0)]
    assert told == changes
    assert sent == [changes[0], ("lid_get",), *changes[1:3], ("battery_get",), *changes[3:8], ("cycles",),
                    *changes[8:12], ("voice_table",), changes[12], ("tex_list",), ("read_phys", 0x18000000, 4),
                    ("cheat_count",), ("cheat_get", 0), changes[13]]
    assert {call[0] for call in sent} <= set(_worker._OPS)


class Client:
    """The worker client's part that a control uses."""

    def __init__(self):
        self.closed, self.sent = False, []

    def request(self, op, args, wait):
        self.sent.append((op, *args))
        return "ok", None

    def annotate(self, exc):
        return exc


class Listener(_split.Cutter):
    def __init__(self):
        self.told, self.before = [], None

    def before_part(self, frame, is_open):
        if self.before:
            self.before()

    def changed(self, kind, args):
        self.told.append((kind, *args))


def test_the_emulator_tells_its_cutters_and_refuses_at_the_wrong_moment():
    emu = object.__new__(Emulator)
    emu.timeout, emu._client, listener = 30.0, Client(), Listener()
    emu._cutters = (listener,)

    emu.close_lid()
    emu.set_slider(0.5)
    assert listener.told == [("lid_set", 0), ("slider", 50)] == emu._client.sent
    assert emu.slider == 0.5

    def in_callback():
        with pytest.raises(StateError, match="open_lid inside a callback"):
            emu.open_lid()
        emu.voices.mute(3)                                  # allowed there, and the cutters are told

    listener.before = in_callback
    _split._call(emu, emu._cutters, "before_part", 0, False)
    assert listener.told[2:] == [("voice_mask", 0b1000)] == emu._client.sent[2:]
    assert emu.voices.muted == 0b1000                       # one object holds the mask

    held_voices, held_gpu, held_cheats = emu.voices, emu.gpu, emu.cheats
    emu._in_group = True
    with pytest.raises(StateError, match="in a Wireless group"):
        emu.press_power()
    for call in (lambda: held_voices.mute(3), held_gpu.watch, lambda: held_cheats["inf"]):
        with pytest.raises(StateError, match="in a Wireless group"):     # an object fetched before the link
            call()
    emu._in_group = False

    emu._client.closed = True
    with pytest.raises(HostError, match="closed"):
        emu.set_battery(3)
    assert len(emu._client.sent) == 3                       # a refused call sends nothing


def test_an_order_refusal_of_a_control_is_a_state_error():
    for op in CONTROL_OPS:
        assert op in _worker._OPS
        assert isinstance(from_code(_abi.AZH_E_ORDER, "lid closed", op=op), StateError), op


class ControlClient(test_p21_rewind.FakeClient):
    """Phase 21's fake host with a lid, which a state holds, and the getters of the battery and of two cheats."""

    lid = 1

    def request(self, op, args, wait, frame_before=0):
        if op == "lid_set":
            self.lid = args[0]
        elif op == "save_state":
            self.lids = {**getattr(self, "lids", {}), args[0]: self.lid}
        elif op == "load_state":
            self.lid = self.lids[args[0]]
        reply = super().request(op, args, wait, frame_before)
        if op == "cheat_get":
            return "ok", (b"cheat", 1)
        got = {"lid_get": self.lid, "battery_get": (5, 0, 0), "cheat_count": 2}
        return ("ok", got[op]) if op in got else reply


def test_p3_back_repeats_a_control_at_its_frame_and_undoes_a_later_one(tmp_path):
    emu, fake = test_p21_rewind.make(tmp_path)
    fake.__class__ = ControlClient
    _rewind.attach(emu, _rewind.Rewind(every=100))

    class Watcher(_split.Cutter):
        """Ordered after rewind: its change comes while rewind has a part pending."""

        def before_part(self, frame, is_open):
            if frame == 20:
                emu.gpu.watch()

    emu.set_slider(0.25)
    emu.run(10)                                             # the one point, at frame 1
    emu.close_lid()
    emu.set_battery(3)
    emu.set_battery(charging=True)                          # in two parts: kept as one
    emu.press_power()
    emu.cheats[0].enabled = False
    emu.cheats[1].enabled = False
    emu.run(10)
    emu.set_slider(0.5)
    emu.set_steps(900)
    emu.voices.mute(3)
    watcher = Watcher()
    _split.attach(emu, watcher)
    emu.run(10)
    _split.detach(emu, watcher)
    point = emu._rewind.ring.points[0]

    def sent():
        return [(op, _abi.Batch.from_buffer_copy(args[1]).frames if op == "run" else args)
                for op, args in fake.requests]

    del fake.requests[:]
    assert _rewind.back(emu, 15) == 15
    changes = [("lid_set", (0,)), ("battery_set", (3, -1, -1)), ("battery_set", (-1, 1, -1)), ("power_press", ()),
               ("cheat_set", (0, 0)), ("cheat_set", (1, 0))]
    assert sent() == [("load_state", (str(point.path),)), ("slider", (25,)), ("steps", (-1, -1)),
                      ("voice_mask", (0,)), ("tex_watch", (0,)), ("battery_set", (5, 0, 0)), ("cheat_set", (0, 1)),
                      ("cheat_set", (1, 1)), ("run", 9), *changes, ("run", 5)]
    assert emu.lid == "closed" and emu.slider == 0.25 and emu.voices.muted == 0

    emu.run(5)                                              # to 20: then the same changes again, and back past none
    emu.set_slider(0.5)
    emu.set_steps(900)
    _split.attach(emu, watcher)
    emu.run(10)
    _split.detach(emu, watcher)
    del fake.requests[:]
    assert _rewind.back(emu, 5) == 25
    assert [call for call in sent() if call[0] != "run"][-9:] == [
        *changes, ("slider", (50,)), ("steps", (900, 0)), ("tex_watch", (1,))]
    assert emu.slider == 0.5
    emu.run(100)                                            # a second point: it holds the merged battery
    assert emu._rewind.ring.points[-1].controls[("battery_set",)] == (3, 1, 0)

    def refuse(self, kind, args):
        if kind == "load":
            raise HostError("cannot read the log")

    emu.breakpoints.add(0x100)
    _split.attach(emu, type("Raises", (_split.Cutter,), {"changed": refuse})())
    del fake.requests[:]
    with pytest.raises(HostError, match="cannot read the log"):
        _rewind.back(emu, 1)
    assert fake.requests[-1] == ("break", (_abi.AZH_DBG_ADD, 0x100))        # armed again although a listener raised
