"""``hunt --map`` against a stand-in app of six screens (plan docs/plans/phase-41.md, E1). No emulator."""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from libazahar import _huntmap, hunt
from libazahar.images import _decode_png
from libazahar.inputs import Buttons
from libazahar.library import StateLibrary, _recipe

SCREENS = 6
COLOURS = (b"\x80\x20\x20\xff", b"\x20\x80\x20\xff", b"\x20\x20\x80\xff", b"\x80\x80\x20\xff", b"\x80\x20\x80\xff",
           b"\x20\x80\x80\xff")
USER = """[library]
app = app.3dsx
folder = states
seed = seed
links = big.bin=data/big.bin

[title]
shows = the title
steps = wait 60

[screen12]
shows = a state whose name the map would use
parent = title
steps = press A
"""


class Six:
    """An app of six screens in a ring: A goes one on, B one back. A corner of the top screen never holds still."""

    symbols: dict = {}
    wait_s = 0.0                            # what each session number is slower than the next by
    ended: list = []                        # session numbers, in the order they finished

    def __init__(self, _app, workdir, **_kw):
        self.number = int(Path(workdir).name[1:3]) if Path(workdir).name.startswith("s") else 0
        self.closed, self.at, self.frame, self.held = False, 0, 0, Buttons(0)
        time.sleep(self.wait_s * max(0, 3 - self.number))

    def set_input(self, **_kw):
        self.held = Buttons(0)

    def load_state(self, _path):
        self.at = self.frame = 0

    def press(self, buttons):
        if buttons & ~self.held & Buttons.A:
            self.at = (self.at + 1) % SCREENS
        if buttons & ~self.held & Buttons.B:
            self.at = (self.at - 1) % SCREENS
        self.held = buttons

    def run(self, count, *, inputs=(), **_kw):
        for _, item in inputs:
            if isinstance(item, Buttons):
                self.press(item)
        self.frame += count
        return type("Result", (), {"stopped_by": "frames", "frames": count})()

    def screens(self):
        back = COLOURS[self.at]
        corner = bytes([self.frame // 20 * 70 % 256] * 3 + [255])
        top = (corner * 200 + back * 200) * 120 + back * 400 * 120
        return top, back * 320 * 240

    def shot(self, _prefix):
        pass

    def threads(self):
        return []

    def close(self):
        self.closed = True
        self.ended.append(self.number)


@pytest.fixture(autouse=True)
def planted(monkeypatch):
    """LAZ_TEST_PLANT_RED=1: the looks are folded as the sessions finish, not in session order."""
    Six.ended = []
    if os.environ.get("LAZ_TEST_PLANT_RED") == "1":
        monkeypatch.setattr(_huntmap, "_in_order",
                            lambda sessions: sorted(sessions, key=lambda s: Six.ended.index(s.number)))


@pytest.fixture
def lib(tmp_path, monkeypatch):
    (tmp_path / "seed").mkdir()
    (tmp_path / "big.bin").write_bytes(b"big")
    (tmp_path / "app.3dsx").write_bytes(b"app")
    (tmp_path / "lib.ini").write_text(USER, encoding="utf-8")
    monkeypatch.setattr(hunt, "Emulator", Six)
    found = StateLibrary(tmp_path / "lib.ini")
    monkeypatch.setattr(found, "path", lambda name, make=False: tmp_path / "s.state")
    return found


def play(lib, tmp_path, copies):
    out = tmp_path / f"out{copies}"
    hunt.hunt(lib, tmp_path / "lib.ini", ["title"], sessions=4, frames=900, seed=3, copies=copies, keys=("A", "B"),
              touch=False, out=out, say=lambda _text: None, map_screens=True)
    return out


def shown(steps):
    """The screen the stand-in shows after ``steps`` from its start."""
    app = Six("app", "x")
    for _, item in hunt.compile_steps("\n".join(steps), auto_shot=False).items:
        if isinstance(item, Buttons):
            app.press(item)
    return app.at


def test_every_screen_once_and_the_same_map_with_one_copy_and_with_three(lib, tmp_path):
    one = play(lib, tmp_path, 1)
    Six.ended, Six.wait_s = [], 0.3                     # the last session finishes first
    try:
        three = play(lib, tmp_path, 3)
    finally:
        Six.wait_s = 0.0
    for name in _huntmap.FILES:
        assert (one / name).read_bytes() == (three / name).read_bytes(), name
    made = StateLibrary(one / "map.ini")
    reached = {name: shown(state.steps) for name, state in made._states.items() if name != "title"}
    assert sorted(reached.values()) == list(range(1, SCREENS))     # the start is screen 0, and no screen of the map
    width, height, _ = _decode_png(one / "map.png")
    assert (width, height) == (6 + 6 * 206, 6 + 257)               # the start and five screens in one row
    assert "Screens: 5, met in 4 session(s)" in (one / "map.md").read_text(encoding="utf-8")


def test_the_map_file_keeps_the_users_states_and_takes_no_name_of_theirs(lib, tmp_path):
    out = play(lib, tmp_path, 2)
    made = StateLibrary(out / "map.ini")
    assert list(made._states) == ["title", *(f"x-screen{n}" for n in range(1, SCREENS))]
    assert str(tmp_path) not in (out / "map.ini").read_text(encoding="utf-8")
    assert made._settings.app == lib.app and made._settings.links == lib._settings.links
    title, screen = made._states["title"], made._states["x-screen1"]
    assert _recipe(title, made._settings) == _recipe(lib._states["title"], lib._settings)     # their state, unchanged
    assert title.seed == lib._states["title"].seed
    assert screen.exact_inputs and screen.parent == "title"
    assert "exact_inputs=1" in _recipe(screen, made._settings).split("\n")
    (out / "report.md").unlink()                        # the map alone also keeps the folder from being taken
    with pytest.raises(hunt.ArgumentError, match="map.png"):
        play(lib, tmp_path, 2)
