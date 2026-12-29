"""The camera and NFC calls of the Emulator without an emulator (laz-1630, laz-1640): the arguments, the event list of
``run``, the error mapping, the held state and the debug stop after a refused batch, and the worker ops on a fake host.
The live tests are test_p16_camera_live.py and test_p16_nfc_live.py."""
from __future__ import annotations

import ctypes
from typing import Any, Callable, List, Optional

import pytest

from libazahar import ArgumentError, HostError, NeedsLazpyCore, NfcState, StateError, _abi, _paths, _worker, make_test_tag
from libazahar import emulator as emulator_module
from libazahar._picture_in import WHICH
from libazahar.emulator import EVENT_CAMERA, EVENT_NFC_PLACE, EVENT_NFC_REMOVE, Emulator
from libazahar.errors import from_code
from libazahar.inputs import Buttons, Held, held_after
from libazahar.nfc import STATE_NAMES

from test_picture_in import png as encode_png

RED, BLUE = (2, 1, b"\xff\0\0" * 2), (1, 1, b"\0\0\xff")
SEARCHING, READY = STATE_NAMES.index("searching"), STATE_NAMES.index("ready")
OUTER_RIGHT, INNER, OUTER_LEFT = 0, 1, 2
STOPPED = "azh_run: event 0: a frame is open: run on first"


def result_bytes(frames: int, stop: int = _abi.AZH_STOP_FRAMES, frame_open: int = 0) -> bytes:
    """An ``azh_result`` as the worker sends it."""
    raw = _abi.Result()
    raw.frames_run, raw.stop_reason, raw.frame_open = frames, stop, frame_open
    return bytes(raw)


class DeviceClient:
    """Records every request; ``runs`` are the scripted ``run`` replies: bytes, an exception, or None for "all frames"."""

    def __init__(self) -> None:
        self.proc, self.closed, self.final_frame_total = None, False, 0
        self.calls: List[tuple] = []
        self.runs: List[Any] = []
        self.states: List[int] = []             # the reader states ``nfc_state`` gives, the last one for ever
        self.refuse: Optional[Exception] = None     # raised by the camera and NFC ops

    def spawn(self, timeout: float) -> None:
        pass

    def annotate(self, exc: BaseException) -> BaseException:
        return exc

    def host_map(self) -> None:
        return None

    def close(self, graceful: float) -> None:
        self.closed = True

    def request(self, op: str, args: tuple, wait: Any, frame_before: int = 0) -> tuple:
        if op == "running":                      # every boot asks it; not what these tests count
            return "ok", None
        self.calls.append((op, args))
        if op == "start":
            return "ok", {"is_lazpy_core": 1}
        if op == "run":
            return self._run_reply(args)
        if self.refuse is not None and op.startswith(("camera", "nfc")):
            raise self.refuse
        if op == "nfc_state":
            return "ok", (self.states.pop(0) if len(self.states) > 1 else self.states[0], 0)
        return "ok", bytes(540) if op in ("nfc_read", "nfc_remove") else None

    def _run_reply(self, args: tuple) -> tuple:
        reply = self.runs.pop(0) if self.runs else None
        if isinstance(reply, BaseException):
            raise reply
        if isinstance(reply, dict):
            return "exited", reply
        return "ok", reply or result_bytes(_abi.Batch.from_buffer_copy(args[1]).frames)

    def ops(self, *names: str) -> list:
        return [call for call in self.calls if call[0] in names]


@pytest.fixture
def boot(tmp_path, monkeypatch) -> Callable[..., Emulator]:
    """``boot(**kwargs)`` makes an Emulator on a DeviceClient; ``boot.clients`` holds every client made."""
    for name in ("core.dylib", "a.3dsx", "empty.profile"):
        (tmp_path / name).write_bytes(b"x" if name != "empty.profile" else b"")
    monkeypatch.setattr(_paths, "core_path", lambda value=None: tmp_path / "core.dylib")
    monkeypatch.setattr(_paths, "profile_path", lambda: tmp_path / "empty.profile")
    monkeypatch.setattr(_paths, "lazpy_profile", lambda: None)
    monkeypatch.setattr(_paths, "host_path", lambda: tmp_path / "host")
    monkeypatch.setattr(_paths, "mvk_path", lambda: tmp_path / "mvk")
    monkeypatch.setattr(emulator_module, "reap_process", lambda proc: None)
    clients: List[DeviceClient] = []

    def new_client(self: Emulator) -> DeviceClient:
        clients.append(DeviceClient())
        return clients[-1]
    monkeypatch.setattr(Emulator, "_new_client", new_client)

    def make(**kwargs: Any) -> Emulator:
        return Emulator(tmp_path / "a.3dsx", tmp_path / "w", **kwargs)
    make.clients, make.tmp = clients, tmp_path
    return make


# ---- the boot arguments ----
def test_one_boot_picture_goes_to_every_lens_after_the_start(boot):
    emu = boot(camera=RED)
    assert [op for op, _ in emu._client.calls] == ["start", "camera", "camera", "camera"]
    assert [args for _, args in emu._client.ops("camera")] == [(cam, RED[2], 2, 1) for cam in (0, 1, 2)]


def test_boot_pictures_by_name_then_the_tag(boot):
    tag = make_test_tag()
    emu = boot(camera={"outer": RED, "inner": BLUE}, nfc=tag)
    sent = {args[0]: args[1] for _, args in emu._client.ops("camera")}
    assert sent == {OUTER_RIGHT: RED[2], OUTER_LEFT: RED[2], INNER: BLUE[2]}
    assert emu._client.calls[-1] == ("nfc_place", (tag,)), "the tag goes on after the pictures"


def test_nothing_given_sends_nothing(boot):
    assert [op for op, _ in boot()._client.calls] == ["start"]
    assert [op for op, _ in boot(camera={})._client.calls] == ["start"]


@pytest.mark.parametrize("camera", [{"all": RED, "inner": BLUE}, {"outer": RED, "outer_left": BLUE}])
def test_a_lens_named_twice_is_refused_before_the_boot(boot, camera):
    with pytest.raises(ArgumentError, match="twice") as err:
        boot(camera=camera)
    assert all(name in str(err.value) for name in WHICH)
    assert boot.clients == []


def test_bad_boot_arguments_are_refused_before_the_boot(boot):
    missing_tag, short = boot.tmp / "no-such.bin", boot.tmp / "short.bin"
    short.write_bytes(bytes(539))
    cases = [({"camera": "no-such.png"}, "no-such.png"), ({"camera": {"front": RED}}, "front"),
             ({"camera": (2, 2, b"abc")}, "12 bytes"), ({"nfc": missing_tag}, "no-such.bin"),
             ({"nfc": str(missing_tag)}, "no-such.bin"), ({"nfc": short}, "short.bin.*540 bytes, this has 539"),
             ({"nfc": bytes(540)}, "not a plain"), ({"nfc": 540}, "bytes or the path")]
    for kwargs, text in cases:
        with pytest.raises(ArgumentError, match=text):
            boot(**kwargs)
    assert boot.clients == [] and not (boot.tmp / "w").exists()


def test_a_device_refused_at_boot_closes_the_emulator(boot, monkeypatch):
    refusal = StateError("a tag is on the reader: nfc_remove() first")
    monkeypatch.setattr(Emulator, "_place_boot_devices", lambda self: (_ for _ in ()).throw(refusal))
    with pytest.raises(StateError, match="nfc_remove"):
        boot(nfc=make_test_tag())
    assert boot.clients[0].closed


# ---- the calls ----
def test_set_camera_picks_the_lenses_and_none_is_black(boot):
    emu = boot()
    picture_file = boot.tmp / "p.png"
    picture_file.write_bytes(encode_png(2, 1, [RED[2]]))
    emu.set_camera(picture_file, which="outer")
    emu.set_camera(None, which="inner")
    assert [args for _, args in emu._client.ops("camera")] == [
        (OUTER_RIGHT, RED[2], 2, 1), (OUTER_LEFT, RED[2], 2, 1), (INNER, None, 0, 0)]
    for picture, which in ((RED, "front"), (boot.tmp / "none.png", "all"), (7, "all")):
        with pytest.raises(ArgumentError):
            emu.set_camera(picture, which=which)
    assert len(emu._client.ops("camera")) == 3, "a refused picture sends nothing"


def test_nfc_calls_and_a_tag_file_that_is_only_read(boot):
    emu, path = boot(), boot.tmp / "t.bin"
    tag = make_test_tag(path)
    emu.nfc_place(path)
    emu.nfc_place(bytearray(tag))
    assert [args for _, args in emu._client.ops("nfc_place")] == [(tag,), (tag,)]
    assert path.read_bytes() == tag
    assert emu.nfc_read() == emu.nfc_remove() == bytes(540)
    emu._client.states = [SEARCHING]
    assert emu.nfc_state() == NfcState("searching", False)
    with pytest.raises(ArgumentError, match="540 bytes, this has 3"):
        emu.nfc_place(b"abc")
    assert len(emu._client.ops("nfc_place")) == 2


# ---- the event list of run ----
def events_of(emu: Emulator) -> tuple:
    """The fourth argument of the last ``run`` request."""
    return emu._client.ops("run")[-1][1][3]


def test_events_are_merged_by_frame_camera_first_one_per_lens(boot):
    emu, tag = boot(), make_test_tag()
    emu.run(10, camera=[(2, RED, "outer"), (5, None), (5, BLUE, "inner")], nfc=[(1, tag), (5, None), (10, tag)])
    events = events_of(emu)
    assert [(frame, kind, cam) for frame, kind, cam, *_ in events] == [
        (1, EVENT_NFC_PLACE, 0), (2, EVENT_CAMERA, OUTER_RIGHT), (2, EVENT_CAMERA, OUTER_LEFT),
        (5, EVENT_CAMERA, 0), (5, EVENT_CAMERA, 1), (5, EVENT_CAMERA, 2), (5, EVENT_CAMERA, INNER),
        (5, EVENT_NFC_REMOVE, 0), (10, EVENT_NFC_PLACE, 0)]
    assert events[1][3:] == (2, 1, RED[2]) and events[1][5] is events[2][5], "both lenses share one bytes object"
    assert events[3][3:] == (0, 0, None) and events[7][5] is None and events[0][5] == events[8][5] == tag


def test_a_batch_without_events_keeps_its_request(boot):
    emu = boot()
    emu.run(3)
    assert len(emu._client.ops("run")[-1][1]) == 2
    emu.run_until("log.txt", "x", 9, camera=[(9, RED, "inner")])
    assert events_of(emu) == ((9, EVENT_CAMERA, INNER, 2, 1, RED[2]),) and emu._client.calls[-1][1][2] is None


@pytest.mark.parametrize("lists, text", [
    ({"camera": [(0, RED)]}, "camera: frame 0 is outside 1..10"), ({"nfc": [(11, None)]}, "nfc: frame 11 is outside 1..10"),
    ({"camera": [(4, RED), (3, RED)]}, "frame 3 comes after frame 4"), ({"nfc": [(2, None), (1, None)]}, "frame order"),
    ({"camera": [(1.5, RED)]}, "integer"), ({"nfc": [(True, None)]}, "integer"), ({"camera": [(1,)]}, r"\(frame, picture"),
    ({"camera": RED}, r"\(frame, picture"), ({"camera": 5}, "must be a list"), ({"nfc": None}, "must be a list"),
    ({"nfc": [(1, None, "all")]}, r"\(frame, tag"), ({"camera": [(1, RED, "front")]}, "front"),
    ({"camera": [(1, "gone.png")]}, "gone.png"), ({"nfc": [(1, bytes(540))]}, "not a plain")])
def test_bad_event_lists_are_refused_before_the_request(boot, lists, text):
    emu = boot()
    emu._stop = stop = object()
    with pytest.raises(ArgumentError, match=text):
        emu.run(10, **lists)
    assert not emu._client.ops("run") and emu._stop is stop


def test_the_same_frame_twice_is_in_order(boot):
    emu = boot()
    emu.run(4, nfc=[(3, None), (3, make_test_tag())])
    assert [event[1] for event in events_of(emu)] == [EVENT_NFC_REMOVE, EVENT_NFC_PLACE]


# ---- the errors ----
@pytest.mark.parametrize("code, op, text, kind", [
    (_abi.AZH_E_ORDER, "camera", "a frame is open: run on first", StateError),
    (_abi.AZH_E_ORDER, "nfc_place", "a tag is on the reader: nfc_remove() first", StateError),
    (_abi.AZH_E_ORDER, "nfc_remove", "no tag on the reader", StateError),
    (_abi.AZH_E_ORDER, "nfc_read", "no tag on the reader", StateError),
    (_abi.AZH_E_ORDER, "nfc_state", "a frame is open: run on first", StateError),
    (_abi.AZH_E_ORDER, "run", "frame 12: no tag on the reader", StateError),
    (_abi.AZH_E_ORDER, "run", STOPPED, StateError),
    (_abi.AZH_E_ORDER, "run", "azh_run before azh_boot", HostError),
    (_abi.AZH_E_ORDER, "run", "the frame 12: is not at the start", HostError),
    (_abi.AZH_E_ORDER, "read", "frame 12: x", HostError),
    (_abi.AZH_E_ARG, "run", "frame 12: not a plain tag", ArgumentError),
    (_abi.AZH_E_ARG, "nfc_place", "a tag is 540 bytes", ArgumentError),
    (_abi.AZH_E_NEEDS_LAZPY_CORE, "camera", "camera / nfc needs core lazpy.5", NeedsLazpyCore)])
def test_error_mapping(code, op, text, kind):
    exc = from_code(code, text, op=op)
    assert type(exc) is kind and str(exc) == text


PRESSES = [(1, Buttons.A), (3, Buttons.B), (4, Buttons.X), (9, Buttons.Y)]


def expected_held(frames: int) -> Held:
    records, _ = emulator_module.fold(PRESSES, 10, Held(), False)
    return held_after(records, frames, Held())


@pytest.mark.parametrize("kind", [StateError, ArgumentError])
def test_an_event_refused_at_frame_n_leaves_that_frames_inputs_held(boot, kind):
    emu = boot()
    emu._stop = object()
    emu._client.runs = [kind("frame 3: refused")]
    with pytest.raises(kind, match="^frame 3: refused$"):
        emu.run(10, inputs=PRESSES, nfc=[(3, None)])
    assert emu._held == expected_held(3) and emu._held.buttons == int(Buttons.B)
    assert emu._stop is None, "the guest ran on: the old stop is over"


@pytest.mark.parametrize("refusal", [StateError(STOPPED), ArgumentError("azh_run: event 0: bad"), NeedsLazpyCore("old core")])
def test_a_batch_that_never_ran_changes_nothing(boot, refusal):
    emu = boot()
    emu._held, emu._stop = before = Held(buttons=int(Buttons.A)), object()
    emu._client.runs = [refusal]
    with pytest.raises(type(refusal)):
        emu.run(10, inputs=PRESSES, camera=[(1, RED)])
    assert (emu._held, emu._stop) == before


@pytest.mark.parametrize("frames, frame_open", [(3, 1), (3, 0), (0, 1)])
def test_the_open_frame_counts_for_the_held_state(boot, frames, frame_open):
    emu = boot()
    emu._client.runs = [result_bytes(frames, _abi.AZH_STOP_BREAKPOINT, frame_open)]
    result = emu.run(10, inputs=PRESSES)
    assert (result.frames, result.frame_open, result.stopped_by) == (frames, frame_open, "breakpoint")
    assert emu._held == expected_held(frames + frame_open)


# ---- nfc_wait_searching ----
def test_wait_searching_returns_the_frames_run(boot):
    emu = boot()
    emu._client.states = [SEARCHING]
    assert emu.nfc_wait_searching() == 0 and not emu._client.ops("run")
    emu._client.states = [0, READY, READY, SEARCHING]
    assert emu.nfc_wait_searching(max_frames=3) == 3 and len(emu._client.ops("run")) == 3


def test_wait_searching_runs_out_with_the_last_state(boot):
    emu = boot()
    emu._client.states = [0, READY]
    with pytest.raises(StateError, match="within 4 frames.*ready"):
        emu.nfc_wait_searching(max_frames=4)
    assert len(emu._client.ops("run")) == 4
    for bad in (-1, 1.5, True):
        with pytest.raises(ArgumentError, match="max_frames"):
            emu.nfc_wait_searching(max_frames=bad)


@pytest.mark.parametrize("last, why", [
    (result_bytes(0, _abi.AZH_STOP_BREAKPOINT, 1), "breakpoint"),
    ({"frames": 0, "frame_total": 2, "vblanks": 0, "message": ""}, "guest_exited")])
def test_wait_searching_ends_at_a_stop_or_an_exit(boot, last, why):
    emu = boot()
    emu._client.states, emu._client.runs = [READY], [None, last]
    with pytest.raises(StateError, match=f"after 1 frames \\({why}\\).*ready"):
        emu.nfc_wait_searching()
    assert len(emu._client.ops("nfc_state")) == 2, "no state is read after the stop: the frame is open"


# ---- the worker ops on a fake host ----
class DeviceLib:
    """The camera and NFC part of libazhost: keeps what it was given; ``events_rc`` is the reply of ``azh_events``."""

    def __init__(self) -> None:
        self.calls: List[tuple] = []
        self.pending: Any = None
        self.events_rc = 0

    def azh_error(self) -> bytes:
        return b"refused"

    def azh_camera(self, cam, rgb, width, height):
        self.calls.append(("camera", cam, ctypes.string_at(rgb, width * height * 3) if rgb else None, width, height))
        return 0

    def azh_nfc_place(self, tag, length):
        self.calls.append(("place", ctypes.string_at(tag, length)))
        return 0

    def azh_nfc_read(self, out, length):
        self.calls.append(("read", length))
        ctypes.memmove(out, b"\0tag" * 135, length)
        return 0

    def azh_nfc_remove(self):
        self.calls.append(("remove",))
        return 0

    def azh_nfc_state(self, out):
        out[0], out[1] = 5, 1
        return 0

    def azh_audio_capture(self, path):
        self.calls.append(("audio", path))
        return 0

    def azh_audio_info(self, frames, rate):
        return 0

    def azh_events(self, events, count):
        self.pending = [events[i] for i in range(count)]
        return self.events_rc

    def azh_run(self, records, count, batch, result):
        self.calls.append(("run", [(e.frame, e.kind, e.cam, e.w, e.h, e.len, ctypes.string_at(e.data, e.len) if e.data else None)
                                   for e in self.pending or ()]))
        return 0


def test_worker_ops_pass_the_bytes_with_their_zeros():
    lib, tag = DeviceLib(), make_test_tag()
    _worker._OPS["camera"](lib, (2, b"\0\1\2\0\0\0", 2, 1))
    _worker._OPS["camera"](lib, (1, None, 0, 0))
    _worker._OPS["nfc_place"](lib, (tag,))
    assert _worker._OPS["nfc_state"](lib, ()) == (5, 1)
    assert _worker._OPS["nfc_remove"](lib, ()) == b"\0tag" * 135
    assert lib.calls == [("camera", 2, b"\0\1\2\0\0\0", 2, 1), ("camera", 1, None, 0, 0), ("place", tag),
                         ("read", 540), ("remove",)]


def test_worker_run_hands_the_events_over_right_before_the_batch():
    lib, tag, batch = DeviceLib(), make_test_tag(), bytes(_abi.Batch())
    events = ((1, EVENT_CAMERA, 2, 2, 1, RED[2]), (4, EVENT_CAMERA, 1, 0, 0, None), (7, EVENT_NFC_PLACE, 0, 0, 0, tag),
              (9, EVENT_NFC_REMOVE, 0, 0, 0, None))
    assert _worker._op_run(lib, (b"", batch, None, events)) == bytes(_abi.Result())
    assert lib.calls == [("run", [(1, 1, 2, 2, 1, 6, RED[2]), (4, 1, 1, 0, 0, 0, None), (7, 2, 0, 0, 0, 540, tag),
                                  (9, 3, 0, 0, 0, 0, None)])]
    lib = DeviceLib()
    _worker._op_run(lib, (b"", batch))
    assert lib.pending is None, "a batch without events makes no extra call"


def test_worker_run_with_refused_events_never_runs_and_ends_the_capture():
    lib = DeviceLib()
    lib.events_rc = _abi.AZH_E_NEEDS_LAZPY_CORE
    with pytest.raises(_worker.HostCallError, match="refused"):
        _worker._op_run(lib, (b"", bytes(_abi.Batch()), "a.raw", ((1, EVENT_NFC_REMOVE, 0, 0, 0, None),)))
    assert lib.calls == [("audio", b"a.raw"), ("audio", None)]
