"""Phase 58, the load of a frame (core lazpy.14): the command words the GPU reads and the pixels it fills, against hand
values (testapp/source/cmdwords.c and pixels.c), and the mark of a figure that is too low. Needs the test app in build/."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Tuple

import pytest

import testapp_log
from conftest import _exports, _missing, need_source_app
from libazahar import _cli
from test_p54_words import DONE, boot, peek, places

pytestmark = pytest.mark.slow

# G1: 6 words of the first list, up to its jump, and the 12 of the second one.
WORDS, LISTS = 6 + 12, 2
# G2: the area of every draw of testapp/source/pixels.c, in order, in pixels of the 240 x 400 target.
FULL = 240 * 400
EVEN = 5000 * 60 * 50 // 2                   # 5,000 triangles with legs of 60 and 50
SCENES = (("list", [FULL]), ("strip", [FULL]), ("fan", [FULL]), ("indexed", [FULL]), ("half_off", [FULL // 2]),
          ("near", [36000]),                 # 48,000, a quarter of it cut by the near plane
          ("culled", [0]), ("scissor", [FULL // 2]), ("w0", [0]), ("math", [FULL]), ("layers4", [FULL] * 4),
          ("layers16", [FULL] * 16), ("small", [1000 * 3 * 3 // 2]), ("even", [EVEN]),
          ("uneven", [5000 * 2 * 4 // 2 + 2 * 48000]),        # every triangle, both large ones
          ("nine", [EVEN] * 9), ("ten", [EVEN] * 10))
BIG = 20000 * 3 * 3 // 2                     # bigdraw=1


def need_load(paths: Any) -> None:
    if not _exports(paths.core, "lazpy_gpu_load"):
        _missing(paths.core, "set LAZ_CORE to a lazpy.14 core", "lazpy_core")
    need_source_app(paths.app.with_suffix(".elf"))


def frames_of(emu: Any, after: int = 5, limit: int = 2400) -> List[Tuple[Any, Any]]:
    """``(load, rows)`` of every frame from boot, until ``after`` frames after the boot measurements are done."""
    seen: List[Tuple[Any, Any]] = []
    left = after
    for _ in range(limit):
        emu.run(1)
        seen.append((emu.gpu.load(), emu.gpu.draws()))
        found = places(emu)
        if all(name in found and peek(emu, found[name])[0] == DONE for name in ("cmdwords", "pixels")):
            left -= 1
            if left == 0:
                return seen
    raise AssertionError(f"the measurements did not end in {limit} frames: {sorted(places(emu))}")


@pytest.fixture(scope="module")
def measured(host_paths: Any, tmp_path_factory: Any) -> List[Tuple[Any, Any]]:
    need_load(host_paths)
    work = tmp_path_factory.mktemp("load")
    with boot(host_paths, work, "cmdwords=1\npixels=1\nbigdraw=1\n", model="new") as emu:
        emu.gpu.watch(pixels=True)
        return frames_of(emu)


def test_g1_the_words_of_a_list_that_jumps(measured: List[Tuple[Any, Any]]) -> None:
    load = next(load for load, _ in measured if load.words)          # the first list of this boot
    assert (load.words, load.lists) == (WORDS, LISTS)
    assert load.pixels == 0 and load.not_followed == 0


def test_g2_the_pixels_of_every_scene(measured: List[Tuple[Any, Any]]) -> None:
    rows = [row for _, draws in measured for row in draws if row.kind == "draw"]
    scenes = [row for row in rows if row.vertices != 3 * 20000]
    want = [(name, pixels) for name, each in SCENES for pixels in each]
    assert len(scenes) == len(want), f"{len(scenes)} draws of the scenes, {len(want)} by hand"
    got = [(name, row.pixels) for (name, _), row in zip(want, scenes)]
    assert got == want, f"(scene, counted) that differ: {[g for g, w in zip(got, want) if g != w]}"
    assert all(row.followed for row in rows)
    big = [row.pixels for row in rows if row.vertices == 3 * 20000]
    assert big and set(big) == {BIG}
    assert BIG == 90000
    for load, draws in measured:                                     # the frame's own total, not only its rows
        assert load.pixels == sum(row.pixels for row in draws if row.kind == "draw"), load
        assert load.not_followed == 0
    assert max(load.pixels for load, _ in measured) >= EVEN


def test_g3_a_triangle_sent_vertex_by_vertex_marks_its_row(host_paths: Any, tmp_path: Path) -> None:
    need_load(host_paths)
    with boot(host_paths, tmp_path, "bigdraw=8\n", model="new") as emu:
        emu.gpu.watch(pixels=True)
        for _ in range(600):
            emu.run(1)
            draws = [row for row in emu.gpu.draws() if row.kind == "draw"]
            if draws:
                break
        load = emu.gpu.load()
    assert [(row.vertices, row.pixels, row.followed) for row in draws] == [(3000, 4500, True), (3, None, False)]
    assert (load.pixels, load.not_followed) == (4500, 1)


def test_g3_speed_says_at_least_and_stays_at_0(host_paths: Any, tmp_path: Path, capfd: Any) -> None:
    need_load(host_paths)
    ini = tmp_path / "lib.ini"
    ini.write_text(f"[library]\napp = {host_paths.app.as_posix()}\n[place]\nshows = two draws\n"
                   "seed = seed\nsteps = wait 90\n")
    saved = tmp_path / "numbers.json"
    command = ["speed", str(ini), "--frames", "30", "--pixels"]
    testapp_log.write_control(tmp_path / "seed", bigdraw=8)
    assert _cli.main(command + ["--save", str(saved)]) == 0, capfd.readouterr()
    numbers = json.loads(saved.read_text())["scenes"]["place"]
    assert numbers["marks"] == {"pixels": "at least"}
    assert numbers["pixels"] and numbers["pixels"] <= 4500 and numbers["words"] > 0
    capfd.readouterr()
    assert _cli.main(command + ["--against", str(saved)]) == 0, capfd.readouterr()
    printed = capfd.readouterr().out
    assert "pixels filled per frame at least " in printed and "MORE in" not in printed
