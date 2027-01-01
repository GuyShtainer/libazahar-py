"""Phase 63, T7: the ``emu`` fixture on the real core. A state by name from a library, ``screen_is`` on the released
app's frame counter, and what a failure keeps. Three inner tests, each on an emulator that boots the library's state."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Tuple

import pytest

import libazahar
import testapp_log
from libazahar import images

COUNTER = (184, 118, 32, 5)         # the app's frame number: 8 digits of 3x5 on the top screen
STATE_FRAMES = 300

INNER = f'''
import re

import pytest


@pytest.mark.laz(state="counting")
@pytest.mark.parametrize("frames", [40, 41])
def test_counter(emu, screen_is, frames):
    emu.run(frames)
    seen = re.findall(r"\\bf=(\\d+)", (emu.sd / "testapp" / "log.txt").read_text(errors="replace"))
    assert int(seen[-1]) > {STATE_FRAMES}, "the app goes on from the state, not from a boot"
    screen_is("counter", box={COUNTER})
'''


def _pytest(root: Path, *words: str) -> Tuple[int, str]:
    env = {**os.environ, "PYTHONPATH": str(Path(libazahar.__file__).parents[1]), "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    env.pop("PYTEST_ADDOPTS", None)
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-c", str(root / "pytest.ini"), "--rootdir", str(root),
                           "-p", "no:cacheprovider", *words], cwd=root, env=env, capture_output=True, text=True,
                          timeout=900)
    return done.returncode, done.stdout + done.stderr


@pytest.mark.slow
def test_t7_the_fixture_on_the_real_core(host_paths, tmp_path: Path) -> None:
    shutil.copy(host_paths.app, tmp_path / "app.3dsx")
    testapp_log.write_control(tmp_path / "seed", draw="2d")
    (tmp_path / "states.ini").write_text("[library]\napp = app.3dsx\nseed = seed\n"
                                         f"[counting]\nshows = the counter\nsteps =\n    wait {STATE_FRAMES}\n")
    (tmp_path / "pytest.ini").write_text("[pytest]\nlaz_states = states.ini\n")
    (tmp_path / "conftest.py").write_text('pytest_plugins = ["libazahar.pytest_plugin"]\n')
    (tmp_path / "test_counter.py").write_text(INNER)

    code, output = _pytest(tmp_path, "--laz-update=missing", "test_counter.py::test_counter[40]")
    assert code == 0, output
    stored = tmp_path / "pictures" / "counter.png"
    assert str(stored) in output and images._decode_png(stored)[:2] == COUNTER[2:], output

    code, output = _pytest(tmp_path, "test_counter.py")
    assert code == 1 and "1 failed, 1 passed" in output, output
    assert "pixels differ" in output, output
    folders = list((tmp_path / "laz-failures").iterdir())
    assert len(folders) == 1 and re.search(r"test_counter_41_-[0-9a-f]{8}$", folders[0].name), folders
    assert sorted(path.name for path in folders[0].iterdir()) == [
        "bottom.png", "counter.diff.png", "counter.found.png", "counter.wanted.png", "host.log", "top.png"], output
    assert images._decode_png(folders[0] / "counter.wanted.png") == images._decode_png(stored)
    assert images._decode_png(folders[0] / "counter.found.png") != images._decode_png(stored)
    assert (folders[0] / "host.log").read_bytes()
