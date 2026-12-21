"""Lane p12-stereo-host (laz-1113): the host's right eye under citra_render_3d=side-by-side-full at factor 2.

Drives the shot request directly (the Python API for it is lane L3a's): PNG shots of TOP, BOTTOM and RIGHT, the raw
right eye in the map's top slot, and every refusal. The test app's stereo hook draws the left eye 0x202020 and the
right eye 0x203060 (testapp/source/draw2d.h). The left eye and the bottom must equal the factor-1 shots of the same
app pixel for pixel; the right eye differs only in colour and in the frame counter box (the app draws the counter on
the left eye only: testapp/source/main.c:263).
"""
from __future__ import annotations

import shutil

from pathlib import Path

import pytest

import check_testapp as cta
import stereo_check
import testapp_log
from libazahar import Emulator, _abi
from libazahar._client import Wait
from libazahar.errors import LibAzaharError

pytestmark = pytest.mark.slow

STEREO = {"citra_render_3d": "side-by-side-full", "citra_resolution_factor": "2"}
FRAMES = 120
COUNTER = (184, 118, 215, 123)          # x0, y0, x1, y1 (exclusive) of the app's frame counter box on the left eye
BG_LEFT, BG_RIGHT = (0x20, 0x20, 0x20), (0x20, 0x30, 0x60)


@pytest.fixture
def folder(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory, monkeypatch) -> Path:
    import os
    env = os.environ.get("LAZ_P12_RUN_DIR")
    base = Path(env) if env else tmp_path_factory.mktemp("p12-stereo")
    path = base / request.node.name.replace("[", "_").replace("]", "")
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    return path


def boot(host_paths, folder: Path, name: str, options=None, **control) -> Emulator:
    seed = folder / f"seed-{name}"
    testapp_log.write_control(seed, **control)
    return Emulator(host_paths.app, folder / name, sd_seed=seed, core=host_paths.core, options=options)


def shot(emu: Emulator, screens: int, fmt: int, prefix=None) -> None:
    emu._client.request("shot", (screens, fmt, None if prefix is None else str(prefix)), Wait(total=60.0))


def png(path: Path):
    return cta.read_png_rgba(str(path))


def px(image, x: int, y: int):
    w, _, data = image
    i = (y * w + x) * 4
    return tuple(data[i:i + 3])


def same_pixels(a, b, skip=None) -> int:
    """Number of differing pixels between two images of the same size, outside the skip box (x0, y0, x1, y1)."""
    assert a[:2] == b[:2]
    bad = 0
    for y in range(a[1]):
        for x in range(a[0]):
            if skip and skip[0] <= x < skip[2] and skip[1] <= y < skip[3]:
                continue
            bad += px(a, x, y) != px(b, x, y)
    return bad


def test_stereo_shots_match_the_factor_one_shots(host_paths, folder):
    from conftest import need_source_app
    need_source_app()                       # the release app has no such feature (phase-14.md D3)
    with boot(host_paths, folder, "mono") as mono:
        mono.run(FRAMES)
        shot(mono, _abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_PNG, folder / "mono")
    with boot(host_paths, folder, "st", options=STEREO, stereo=1) as st:
        st.run(FRAMES)
        shot(st, _abi.AZH_SCREEN_ALL, _abi.AZH_FMT_PNG, folder / "st")
    top, bottom, right = png(folder / "st_top.png"), png(folder / "st_bottom.png"), png(folder / "st_right.png")
    assert top[:2] == (400, 240) and right[:2] == (400, 240) and bottom[:2] == (320, 240)
    assert stereo_check.check_eye(top, "left") == [] and stereo_check.check_eye(right, "right") == []
    mono_top, mono_bottom = png(folder / "mono_top.png"), png(folder / "mono_bottom.png")
    assert same_pixels(top, mono_top) == 0, "the left eye equals the factor-1 top"
    assert same_pixels(bottom, mono_bottom) == 0, "the bottom equals the factor-1 bottom"
    # the right eye: the same picture in the other background colour, counter box aside
    assert px(right, 100, 60) == BG_RIGHT and px(top, 100, 60) == BG_LEFT
    bad = 0
    for y in range(240):
        for x in range(400):
            if COUNTER[0] <= x < COUNTER[2] and COUNTER[1] <= y < COUNTER[3]:
                continue
            want = BG_RIGHT if px(mono_top, x, y) == BG_LEFT else px(mono_top, x, y)
            bad += px(right, x, y) != want
    assert bad == 0, "the right eye equals the factor-1 top, background colour and counter box aside"


def test_a_single_shot_writes_only_the_asked_screens(host_paths, folder):
    with boot(host_paths, folder, "st", options=STEREO, stereo=1) as st:
        st.run(30)
        shot(st, _abi.AZH_SCREEN_RIGHT, _abi.AZH_FMT_PNG, folder / "r")
        shot(st, _abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_PNG, folder / "b")
    assert (folder / "r_right.png").is_file() and not (folder / "r_top.png").exists()
    assert (folder / "b_top.png").is_file() and not (folder / "b_right.png").exists()


def test_raw_shots_under_stereo(host_paths, folder):
    from conftest import need_source_app
    need_source_app()                       # the release app has no such feature (phase-14.md D3)
    with boot(host_paths, folder, "st", options=STEREO, stereo=1) as st:
        st.run(FRAMES)
        shot(st, _abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_RAW)
        left_raw = bytes(st._client.host_map().pixels(_abi.AZH_SCREEN_TOP))
        bottom_raw = bytes(st._client.host_map().pixels(_abi.AZH_SCREEN_BOTTOM))
        shot(st, _abi.AZH_SCREEN_RIGHT, _abi.AZH_FMT_RAW)
        right_raw = bytes(st._client.host_map().pixels(_abi.AZH_SCREEN_TOP))
        for screens in (_abi.AZH_SCREEN_RIGHT | _abi.AZH_SCREEN_TOP, _abi.AZH_SCREEN_RIGHT | _abi.AZH_SCREEN_BOTTOM,
                        _abi.AZH_SCREEN_ALL):
            with pytest.raises(LibAzaharError, match="raw shot of the right eye"):
                shot(st, screens, _abi.AZH_FMT_RAW)
    assert len(left_raw) == 400 * 240 * 4 and len(bottom_raw) == 320 * 240 * 4
    assert tuple(left_raw[(60 * 400 + 100) * 4:][:3]) == BG_LEFT, "raw BOTH keeps the left eye in the top slot"
    assert tuple(right_raw[(60 * 400 + 100) * 4:][:3]) == BG_RIGHT, "raw RIGHT puts the right eye in the top slot"


def test_right_without_stereo_is_refused(host_paths, folder):
    with boot(host_paths, folder, "mono") as mono:
        mono.run(10)
        for fmt in (_abi.AZH_FMT_PNG, _abi.AZH_FMT_RAW):
            with pytest.raises(LibAzaharError, match="right eye needs stereo"):
                shot(mono, _abi.AZH_SCREEN_RIGHT, fmt, folder / "x")
        with pytest.raises(LibAzaharError, match="screens must be 1 to 7"):
            shot(mono, 8, _abi.AZH_FMT_PNG, folder / "x")
        with pytest.raises(LibAzaharError, match="screens must be 1 to 7"):
            shot(mono, 0, _abi.AZH_FMT_PNG, folder / "x")
    assert not list(folder.glob("x_*"))


@pytest.mark.parametrize("mode", ["side-by-side", "anaglyph", "interlaced", "reverse-interlaced", "cardboard"])
def test_other_render_modes_are_refused_at_boot(host_paths, folder, mode):
    opts = {"citra_render_3d": mode, "citra_resolution_factor": "2"}
    with pytest.raises(LibAzaharError, match="supports only off and side-by-side-full"):
        with boot(host_paths, folder, "bad", options=opts):
            pass


def test_stereo_needs_factor_two(host_paths, folder):
    with pytest.raises(LibAzaharError, match="needs citra_resolution_factor=2"):
        with boot(host_paths, folder, "f1", options={"citra_render_3d": "side-by-side-full"}):
            pass


def test_raw_shot_of_a_two_x_default_frame_is_still_refused(host_paths, folder):
    with boot(host_paths, folder, "f2", options={"citra_resolution_factor": "2"}) as emu:
        emu.run(10)
        with pytest.raises(LibAzaharError, match="400x240 top screen"):
            shot(emu, _abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_RAW)
