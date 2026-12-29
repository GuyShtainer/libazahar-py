"""Phase 46 part 1: ``speed`` on the real core: the test app's 3D scene, then the same with 16 more quads (view=1) and twice
the plain arithmetic (load=), so the busy ticks of core 0 rise too.

Needs our core lazpy.9 (LAZ_CORE) and the test app in build/."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import testapp_log
from conftest import _exports, _missing, need_source_app
from libazahar import _cli

pytestmark = pytest.mark.slow


def test_speed_warns_when_a_scene_draws_more(host_paths: Any, tmp_path: Path, capfd: Any) -> None:
    if not _exports(host_paths.core, "lazpy_busy"):
        _missing(host_paths.core, "set LAZ_CORE to a lazpy.9 core", "lazpy_core")
    need_source_app(host_paths.app.with_suffix(".elf"))      # view=1 is in the source-built app only
    ini = tmp_path / "lib.ini"
    ini.write_text(f"[library]\napp = {host_paths.app.as_posix()}\n[place]\nshows = the 3D scene\n"
                   "seed = seed\nsteps = wait 90\n")
    saved = tmp_path / "numbers.json"
    command = ["speed", str(ini), "--frames", "60"]
    testapp_log.write_control(tmp_path / "seed", draw="3d", load=100)
    assert _cli.main(command + ["--save", str(saved)]) == 0, capfd.readouterr()
    numbers = json.loads(saved.read_text())["scenes"]["place"]
    assert numbers["drawn"] == 60 and numbers["draws"] >= 1 and numbers["to_place"] >= 90
    testapp_log.write_control(tmp_path / "seed", draw="3d", view=1, load=200)
    capfd.readouterr()
    assert _cli.main(command + ["--against", str(saved)]) == 1
    printed = capfd.readouterr().out
    assert "MORE in place: draws per frame" in printed and "not speed on a real 3DS" in printed
    assert "busy ticks per frame on core 0" in printed.split("MORE in place:")[1].splitlines()[0]
