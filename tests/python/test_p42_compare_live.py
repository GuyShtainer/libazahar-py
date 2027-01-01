"""Phase 42: ``compare`` on the real core, with the test app built three ways (as is, ``VARIANT=shift``, ``moved``).

Needs our core lazpy.7 (LAZ_CORE) and the three test apps in build/."""
from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

import pytest

import testapp_log
from conftest import REPO, _exports, _missing
from libazahar import _cli

pytestmark = pytest.mark.slow


def test_compare_shows_what_a_build_changed(host_paths: Any, tmp_path: Path, capfd: Any) -> None:
    if not _exports(host_paths.core, "lazpy_draw_watch"):
        _missing(host_paths.core, "set LAZ_CORE to a lazpy.7 core", "lazpy_core")
    builds = {name: REPO / "build" / f"testapp-{name}.3dsx" for name in ("shift", "moved")}
    for name, path in builds.items():
        if not path.is_file():
            _missing(path, f"run make -C testapp VARIANT={name}", "source_app")
    testapp_log.write_control(tmp_path / "seed", draw="3d")
    ini = tmp_path / "lib.ini"
    ini.write_text(f"[library]\napp = {host_paths.app.as_posix()}\n[place]\nshows = the 3D scene\n"
                   "seed = seed\nsteps = wait 90\n")
    reports = {}
    for name, app in builds.items():
        out = tmp_path / f"out-{name}"       # a folder with a report in it is refused
        code = _cli.main(["compare", str(ini), "--old", str(host_paths.app), "--new", str(app), "--frames", "120",
                          "--out", str(out)])
        assert code == 0, capfd.readouterr()
        reports[name] = (out / "report.md").read_text()
    assert "## 1. place: 0 cells differ" in reports["shift"]
    assert "frames with draw calls per 60 60 -> 5" in reports["shift"]            # 58.5: the loop lets a VBlank pass
    assert "0 cells differ" not in reports["moved"] and "first at frame 1" in reports["moved"]
    side = (tmp_path / "out-moved" / "places" / "place" / "side.png").read_bytes()
    assert struct.unpack(">II", side[16:24]) == (808, 480)
