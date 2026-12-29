"""``hunt --map`` with real emulators (plan docs/plans/phase-41.md, E2)."""
from __future__ import annotations

import os
from array import array
from pathlib import Path

import pytest
from conftest import need_source_app

from libazahar import _huntmap, hunt
from libazahar.images import _decode_png
from libazahar.library import StateLibrary

pytestmark = pytest.mark.slow

LIBRARY = """[library]
app = {app}
folder = states
seed = seed
links = big.bin=testapp/big.bin

[start]
shows = room 1
steps = wait 60
"""


def half(path: Path) -> bytes:
    """A state's 400x480 picture, half as large: every second pixel of every second row."""
    width, height, rgba = _decode_png(path)
    return b"".join(array("I", rgba[y * width * 4:(y + 1) * width * 4])[::2].tobytes() for y in range(0, height, 2))


def tile(path: Path, column: int) -> bytes:
    """One picture of a map's sheet (one row of them)."""
    width, _, rgba = _decode_png(path)
    left = 6 + column * 206
    return b"".join(rgba[(y * width + left) * 4:(y * width + left + 200) * 4] for y in range(17, 17 + 240))


def test_e2_a_map_of_three_rooms_leads_to_the_same_pictures(host_paths, tmp_path, monkeypatch):
    need_source_app()                       # ``rooms=`` is a key of the source-built app
    if os.environ.get("LAZ_TEST_PLANT_RED") == "1":         # the map file forgets which button was pressed
        real = _huntmap._ini_text
        monkeypatch.setattr(_huntmap, "_ini_text",
                            lambda *a: (real(*a)[0].replace("press A", "press Y"), real(*a)[1]))
    control = tmp_path / "seed" / "testapp" / "control.txt"
    control.parent.mkdir(parents=True)
    control.write_text("draw=2d\nrooms=3\n", encoding="utf-8")
    (tmp_path / "big.bin").write_bytes(bytes(range(256)) * 16)
    ini = tmp_path / "lib.ini"
    ini.write_text(LIBRARY.format(app=host_paths.app), encoding="utf-8")
    user = StateLibrary(ini)
    out = tmp_path / "out"

    found, _ = hunt.hunt(user, ini, sessions=1, frames=3600, keys=("A", "B"), touch=False, out=out, map_screens=True)

    assert found == 0
    made = StateLibrary(out / "map.ini")
    assert list(made._states) == ["start", "screen1", "screen2"]        # rooms 2 and 3; room 1 is the start
    results = made.make(["screen2"])
    assert [(r.name, r.result) for r in results] == [("start", "made"), ("screen2", "made")]
    folder = out / "map"
    assert half(folder / "screen2" / "state.png") == tile(out / "map.png", 2) != tile(out / "map.png", 1)
    user.make(["start"])
    assert (folder / "start" / "state.png").read_bytes() == (tmp_path / "states" / "start" / "state.png").read_bytes()
