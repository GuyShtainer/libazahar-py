"""Phase 30's row D1 (docs/plans/roadmap-3.md 4.4): every draw of a frame has its row in ``gpu.draws()``, in order, on
the real core. testapp's view=1 draws 14 textured quads (one a texture format) and then 2 depth quads.

Needs our core lazpy.7 (LAZ_CORE) and the source-built test app in build/. LAZ_P30_RUN names where the runs go
(default runs/p30/draws)."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict

import pytest

import testapp_log
from conftest import _exports, _missing, need_source_app
from libazahar import Emulator, _scene

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
ROWS = 25                                               # every row of the frame: 4 fills, 19 draws, 2 screen copies
FORMATS = ("RGBA8", "RGB8", "RGB5A1", "RGB565", "RGBA4", "IA8", "RG8", "I8", "A8", "IA4", "I4", "A4", "ETC1", "ETC1A4")


@pytest.fixture(scope="module")
def d1(host_lib: Path, lazpy_core: Path) -> Dict[str, Any]:
    """One boot: a state, two frames from it with the list on, then the same two frames again."""
    if not _exports(lazpy_core, "lazpy_draw_watch"):
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.7 core", "lazpy_core")
    need_source_app()           # view=1 is not in the released app
    app = REPO / "build" / "testapp.3dsx"
    work = Path(os.environ.get("LAZ_P30_RUN") or REPO / "runs" / "p30" / "draws").resolve()
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    testapp_log.write_control(work / "seed", draw="3d", view=1)
    seen: Dict[str, Any] = {}
    with Emulator(app, work / "w", core=lazpy_core, sd_seed=work / "seed") as emu:
        emu.run(90)
        emu.save_state(work / "view.state")
        emu.gpu.watch(draws=True)
        for name in ("first", "again"):
            emu.load_state(work / "view.state")
            seen[f"{name}_before"] = emu.gpu.draws()
            emu.run(2)
            seen[name] = emu.gpu.draws()
        seen["textures"] = emu.gpu.textures()
        seen["targets"] = emu.gpu.targets()
    return seen


def _quads(rows: Any) -> Any:
    """The 14 textured quads and the 2 depth quads: the rows from the first textured draw on."""
    start = next((i for i, row in enumerate(rows) if row.textures), len(rows))
    return rows[start:start + 14], rows[start + 14:start + 16]


def test_d1_textured_quads(d1: Dict[str, Any]) -> None:
    quads, _ = _quads(d1["first"])
    listed = [(t.address, t.width, t.height, t.format) for t in d1["textures"]]
    used = [(t.address, t.width, t.height, t.format) for row in quads for t in row.textures]
    assert [row[3] for row in used] == list(FORMATS), d1["first"]
    assert used == listed
    colour = d1["targets"][0]
    for row in quads:
        assert (row.kind, row.topology, row.vertices, row.blend, row.tests) == ("draw", "strip", 4, True, ()), row
        assert (row.address, row.width, row.height, row.format) == (colour.address, 240, 400, "RGBA8"), row


def test_d1_depth_quads(d1: Dict[str, Any]) -> None:
    _, depth = _quads(d1["first"])
    buffer = d1["targets"][1]
    assert buffer.format == "D16"
    assert [(row.kind, row.topology, row.vertices, row.tests, row.depth_address) for row in depth] == \
        [("draw", "strip", 4, ("depth",), buffer.address)] * 2, d1["first"]


def test_d1_texture_changes(d1: Dict[str, Any]) -> None:
    # 19 draws, by hand: the 14 quads bind 14 textures (14); the 2 depth quads keep the last one on (0); the triangle
    # and citro2d's 2 draws have none on (textures_draw unbinds, C2D_Prepare binds NULL)
    assert _scene._count(d1["first"]).texture_changes == 14


def test_d1_fills_and_copies(d1: Dict[str, Any]) -> None:
    rows = d1["first"]
    kinds = [row.kind for row in rows]
    assert kinds == ["fill"] * 4 + ["draw"] * (len(rows) - 6) + ["copy"] * 2, rows
    assert [row.screen for row in rows[-2:]] == ["bottom", "top"]
    assert [row.number for row in rows] == list(range(ROWS)) and rows.dropped == 0


def test_d1_after_a_load(d1: Dict[str, Any]) -> None:
    assert d1["first_before"] == () and d1["again_before"] == ()
    assert d1["again"] == d1["first"] and len(d1["first"]) == ROWS
