"""Lane p12-stereo-py (laz-1113, L3a), emulator tier: the right eye through the Python API and the CLI. The test app's
stereo hook draws the left eye 0x202020 and the right eye 0x203060 (testapp/source/draw2d.h)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import check_testapp as cta
import stereo_check
import testapp_log
from conftest import need_source_app
from libazahar import ArgumentError, Emulator, Touch

pytestmark = pytest.mark.slow

FRAMES = 120
BG_LEFT, BG_RIGHT = (0x20, 0x20, 0x20), (0x20, 0x30, 0x60)


@pytest.fixture
def folder(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    env = os.environ.get("LAZ_P12_RUN_DIR")
    base = Path(env) if env else tmp_path_factory.mktemp("p12-stereo-py")
    path = base / request.node.name.replace("[", "_").replace("]", "")
    import shutil
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    return path


def boot(host_paths, folder: Path, **kwargs) -> Emulator:
    need_source_app(host_paths.app.with_suffix(".elf"))      # the stereo hook is in the source-built app only
    seed = folder / "seed"
    testapp_log.write_control(seed, stereo=1)
    return Emulator(host_paths.app, folder / "w", sd_seed=seed, core=host_paths.core, **kwargs)


def px(image, x: int, y: int):
    w, _, data = image
    i = (y * w + x) * 4
    return tuple(data[i:i + 3])


def test_the_right_eye_colour_through_python(host_paths, folder):
    with boot(host_paths, folder, stereo=True) as emu:
        result = emu.run(FRAMES, shots=[FRAMES])
        shot = result.shots[FRAMES]
        assert shot.right is not None and shot.right.is_file() and shot.right.name.endswith("_right.png")
        screens_before = tuple(a.copy() for a in emu.screens())
        uncopied_top = emu.screens()[0]
        eye = emu.right_eye()
        assert (uncopied_top == eye).all(), "documented: an earlier screens() array shows the right eye"
        assert eye.shape == (240, 400, 4)
        paths = emu.shot(folder / "p")
        assert [q.name for q in paths] == ["p_top.png", "p_bottom.png", "p_right.png"] and all(q.is_file() for q in paths)
        assert tuple(eye[60, 100, :3]) == BG_RIGHT and tuple(screens_before[0][60, 100, :3]) == BG_LEFT
        after = tuple(a.copy() for a in emu.screens())
        emu.right_eye()
        assert (after[0] == screens_before[0]).all() and (after[1] == screens_before[1]).all()
        eye_before = eye.copy()
        emu.run(7)
        emu.right_eye()
        assert (eye == eye_before).all(), "right_eye() returned a copy: a later shot does not change it"
        emu.set_input(touch=Touch(10, 20))                  # accepted under stereo since lane p13-p
        emu.run(2, inputs=[(1, Touch(200, 100))])
    left, right = cta.read_png_rgba(str(shot.top)), cta.read_png_rgba(str(shot.right))
    assert left[:2] == (400, 240) and right[:2] == (400, 240)
    assert stereo_check.check_eye(left, "left") == [] and stereo_check.check_eye(right, "right") == []
    assert px(right, 100, 60) == BG_RIGHT and px(left, 100, 60) == BG_LEFT
    assert cta.read_png_rgba(str(paths[2]))[:2] == (400, 240)
    # the array and the PNG are the same picture
    data = right[2]
    assert bytes(eye_before.tobytes()[:400 * 4]) == bytes(data[:400 * 4])


def test_default_run_has_no_right_eye(host_paths, folder):
    with boot(host_paths, folder) as emu:
        result = emu.run(30, shots=[30])
        assert result.shots[30].right is None
        assert len(emu.shot(folder / "p")) == 2
        with pytest.raises(ArgumentError, match="stereo=True"):
            emu.right_eye()
        emu.set_input(touch=Touch(10, 20))


def test_cli_run_stereo_saves_the_right_png(host_paths, folder):
    need_source_app(host_paths.app.with_suffix(".elf"))
    seed = folder / "seed"
    testapp_log.write_control(seed, stereo=1)
    done = subprocess.run([sys.executable, "-m", "libazahar", "run", str(host_paths.app), "--frames", "30", "--shot", "30",
                           "--stereo", "--sd-seed", str(seed), "--json", "--workdir", str(folder / "w")],
                          capture_output=True, text=True, timeout=300, env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "python"), "LAZ_CORE": str(host_paths.core)})
    assert done.returncode == 0, done.stderr
    body = json.loads(done.stdout)
    right = Path(body["result"]["shots"]["30"]["right"])
    assert right.is_file() and stereo_check.check_eye(cta.read_png_rgba(str(right)), "right") == []
