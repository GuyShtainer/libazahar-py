"""Phase 67: new pictures per screen on the real core. The test app's ``flip=4`` changes the top scene every 4 frames and
the bottom screen every 8, with all draw calls made every frame.

Needs our core (LAZ_CORE) and the source-built test app in build/."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import testapp_log
from conftest import need_source_app
from libazahar import Emulator, _cli

pytestmark = pytest.mark.slow


def test_the_count_is_exact_over_a_load(host_paths: Any, tmp_path: Path) -> None:
    need_source_app(host_paths.app.with_suffix(".elf"))      # flip= is in the source-built app only
    testapp_log.write_control(tmp_path / "seed", draw="3d", flip=4)
    with Emulator(host_paths.app, tmp_path / "w", sd_seed=tmp_path / "seed") as emu:
        emu.run(90)
        emu.save_state(tmp_path / "place.state")
        emu.load_state(tmp_path / "place.state")
        emu.run(1)
        with emu.count_pictures() as counted:
            emu.run(240)
            assert (counted.frames, counted.top, counted.bottom, counted.cuts) == (240, 60, 30, 0)
            assert (counted.longest_top[0], counted.longest_bottom[0]) == (4, 8)
            emu.run(4)                          # no read before the load: the cut itself looks at the last frame
            emu.load_state(tmp_path / "place.state")
            emu.run(8)
        assert (counted.frames, counted.top, counted.bottom, counted.cuts) == (251, 63, 31, 1)


def test_speed_warns_when_a_scene_shows_fewer_new_pictures(host_paths: Any, tmp_path: Path, capfd: Any) -> None:
    need_source_app(host_paths.app.with_suffix(".elf"))
    ini = tmp_path / "lib.ini"
    ini.write_text(f"[library]\napp = {host_paths.app.as_posix()}\n[place]\nshows = the 3D scene\n"
                   "seed = seed\nsteps = wait 90\n")
    saved, slower = tmp_path / "numbers.json", tmp_path / "slower.json"
    command = ["speed", str(ini), "--frames", "240"]
    testapp_log.write_control(tmp_path / "seed", draw="3d", flip=4)
    assert _cli.main(command + ["--save", str(saved)]) == 0, capfd.readouterr()
    testapp_log.write_control(tmp_path / "seed", draw="3d", flip=8)
    capfd.readouterr()
    code = _cli.main(command + ["--against", str(saved), "--save", str(slower)])
    printed = capfd.readouterr().out
    assert code == 1, printed
    more = printed.split("MORE in place:")[1].splitlines()
    assert "new top pictures per 60" in more[0] and "new bottom pictures per 60" in more[0]
    assert more[1].strip() == "fewer new pictures: slower, or stiller on purpose"
    old, new = (json.loads(path.read_text())["scenes"]["place"] for path in (saved, slower))
    assert old["drawn"] == 60 and new["drawn"] == 60
