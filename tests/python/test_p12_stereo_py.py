"""Lane p12-stereo-py (laz-1113, L3a), fast tier: Emulator(stereo=), the 3-path shot, right_eye(), Shot.right, touch
refused under stereo, and `run --stereo`, all on a fake client (no emulator; the live checks are in
test_p12_stereo_py_live.py)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Tuple

import pytest

from libazahar import ArgumentError, Buttons, Emulator, Shot, Touch, _abi, _paths
from libazahar import emulator as emulator_module
from libazahar.inputs import Held
from libazahar.results import RunResult


class FakeMap:
    """A host map whose top slot holds a settable right eye."""

    def __init__(self) -> None:
        self.eye = bytearray(400 * 240 * 4)
        self.frame = 7

    def px_frame(self) -> int:
        return self.frame

    def frame_total(self) -> int:
        return self.frame

    def pixels(self, screen: int) -> memoryview:
        return memoryview(self.eye)


class FakeClient:
    """Records every request; answers ``start`` with a stats dict and shots with nothing."""

    def __init__(self) -> None:
        self.requests: List[Tuple[str, Tuple[Any, ...]]] = []
        self.proc = None
        self.closed = False
        self.map = FakeMap()

    def spawn(self, boot_timeout: float) -> None:
        return None

    def request(self, op: str, args: Any, wait: Any, frame_before: int = 0) -> Tuple[str, Any]:
        self.requests.append((op, tuple(args)))
        return "ok", ({"is_lazpy_core": True} if op == "start" else None)

    def host_map(self) -> FakeMap:
        return self.map

    def annotate(self, exc: BaseException) -> BaseException:
        return exc

    def close(self, *a: Any, **k: Any) -> None:
        self.closed = True


@pytest.fixture
def make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    app, core = tmp_path / "app.3dsx", tmp_path / "core.dylib"
    app.write_bytes(b"3DSX")
    core.write_bytes(b"x")
    monkeypatch.setattr(_paths, "host_path", lambda: tmp_path / "host")
    monkeypatch.setattr(_paths, "mvk_path", lambda: tmp_path / "mvk")
    (tmp_path / "profile.txt").write_text("")
    monkeypatch.setattr(_paths, "profile_path", lambda: tmp_path / "profile.txt")
    monkeypatch.setattr(_paths, "lazpy_profile", lambda: None)
    monkeypatch.setattr(Emulator, "_new_client", lambda self: FakeClient())
    monkeypatch.setattr(emulator_module, "reap_process", lambda proc: None)

    def build(**kwargs: Any) -> Emulator:
        return Emulator(app, tmp_path / "w", core=core, **kwargs)
    return build


def start_pairs(emu: Emulator) -> List[Tuple[str, str]]:
    op, args = emu._client.requests[0]
    assert op == "start"
    return list(args[4])


def test_stereo_sets_both_options(make):
    emu = make(stereo=True)
    assert [p for p in start_pairs(emu) if p[0].startswith("citra_")] == [
        ("citra_render_3d", "side-by-side-full"), ("citra_resolution_factor", "2")]


def test_default_sets_neither_option(make):
    assert start_pairs(make()) == []


@pytest.mark.parametrize("clash", ["citra_render_3d", "citra_resolution_factor"])
def test_options_clash_is_an_argument_error(make, clash):
    with pytest.raises(ArgumentError, match=clash):
        make(stereo=True, options={clash: "off"})
    make(stereo=False, options={clash: "off"})          # without stereo the same option is the caller's own


def test_stereo_must_be_a_bool(make):
    with pytest.raises(ArgumentError, match="stereo"):
        make(stereo="yes")


def test_shot_returns_three_paths_under_stereo(make, tmp_path):
    emu = make(stereo=True)
    paths = emu.shot(tmp_path / "p")
    assert [q.name for q in paths] == ["p_top.png", "p_bottom.png", "p_right.png"]
    assert emu._client.requests[-1] == ("shot", (_abi.AZH_SCREEN_ALL, _abi.AZH_FMT_PNG, str((tmp_path / "p").resolve())))


def test_shot_returns_two_paths_without_stereo(make, tmp_path):
    emu = make()
    paths = emu.shot(tmp_path / "p")
    assert [q.name for q in paths] == ["p_top.png", "p_bottom.png"]
    assert emu._client.requests[-1][1][0] == _abi.AZH_SCREEN_BOTH


@pytest.mark.parametrize("stereo", [True, False])
def test_batch_shots_ask_for_the_right_mask_and_fill_right(make, stereo):
    emu = make(stereo=stereo)
    batch, frames = emu._build_batch(5, [2, 4], None, None, 30, False, None, None)
    want = _abi.AZH_SCREEN_ALL if stereo else _abi.AZH_SCREEN_BOTH
    assert [batch.shots[i].screens for i in range(2)] == [want, want]
    raw = _abi.Result()
    raw.shots_done = 2
    result = emu._result(raw, frames, 100)
    for frame, shot in result.shots.items():
        assert shot.frame_total == 100 + frame
        assert (shot.right == Path(str(shot.top).replace("_top", "_right"))) if stereo else shot.right is None


def test_right_eye_needs_stereo(make):
    with pytest.raises(ArgumentError, match="stereo=True"):
        make().right_eye()


def test_right_eye_asks_for_a_raw_right_shot_and_returns_a_copy(make):
    emu = make(stereo=True)
    fake = emu._client.map
    fake.eye[0:4] = bytes((1, 2, 3, 4))
    first = emu.right_eye()
    assert emu._client.requests[-1] == ("shot", (_abi.AZH_SCREEN_RIGHT, _abi.AZH_FMT_RAW, None))
    assert tuple(first[0, 0]) == (1, 2, 3, 4) and first.shape == (240, 400, 4)
    fake.eye[0:4] = bytes((9, 9, 9, 9))                 # the next shot rewrites the map: the earlier array must not move
    assert tuple(first[0, 0]) == (1, 2, 3, 4)
    assert tuple(emu.right_eye()[0, 0]) == (9, 9, 9, 9)


def test_touch_is_refused_under_stereo(make):
    emu = make(stereo=True)
    with pytest.raises(ArgumentError, match="touch"):
        emu.set_input(touch=Touch(10, 20))
    with pytest.raises(ArgumentError, match="touch"):
        emu.run(5, inputs=[(1, Buttons.A), (2, Touch(10, 20))])
    with pytest.raises(ArgumentError, match="touch"):
        emu.run(5, inputs=iter([(2, Touch(1, 1))]))          # a one-shot iterator is checked too
    assert [op for op, _ in emu._client.requests] == ["start"], "nothing reached the worker"
    assert emu._held == Held()
    emu.set_input(buttons=Buttons.A, touch=Touch.up)         # lifting the stylus and buttons stay allowed
    assert emu._client.requests[-1][0] == "set_input"


def test_touch_is_accepted_without_stereo(make):
    emu = make()
    emu.set_input(touch=Touch(10, 20))
    assert emu._client.requests[-1][0] == "set_input"


def test_shot_dataclass_right_defaults_to_none():
    shot = Shot(5, Path("t.png"), Path("b.png"), 305)
    assert shot.right is None
    assert Shot(5, Path("t.png"), Path("b.png"), 305, Path("r.png")).right == Path("r.png")
