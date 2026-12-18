"""Lane p11-app (laz-1109): the test app's title and its three opt-in hooks, on the emulator.

Each hook logs only when its control key is set: ``cheatword`` (``g_cheat_word`` = 0x1A2B3C4D, logged every 30
frames), ``kbd`` (the software keyboard opens once, its text is logged) and ``motion`` (accelerometer and gyroscope
enabled, raw values logged every 10 frames). A default run has none of those lines.
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import List

import pytest

import testapp_log
from libazahar import Emulator
from libazahar.title import title_info

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
HOOK_LINE = re.compile(r"^(cheat|kbd|motion) ")
CHEAT_WORD = 0x1A2B3C4D


@pytest.fixture
def workdir(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A fresh folder under ``$LAZ_P11_RUN_DIR`` (the lane's run folder in the main checkout), else a pytest temp folder."""
    env = os.environ.get("LAZ_P11_RUN_DIR")
    base = Path(env) if env else tmp_path_factory.mktemp("p11-app")
    path = base / re.sub(r"[^A-Za-z0-9_.-]", "_", request.node.name)
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    return path


def run_log(host_paths, folder: Path, frames: int, **control: object) -> List[str]:
    """Boot the test app with the control keys, run ``frames`` frames, return the app's log lines."""
    if folder.exists():
        shutil.rmtree(folder)
    seed = folder / "seed"
    testapp_log.write_control(seed, **control)
    elf = host_paths.app.with_suffix(".elf")
    if control:
        from conftest import need_source_app
        need_source_app(elf)                                  # the control keys are hooks of the source-built app
    with Emulator(host_paths.app, folder / "work", sd_seed=seed, core=host_paths.core,
                  elf=elf if elf.is_file() else None) as emu:
        emu.run(frames)
        log = emu.sd / "testapp" / "log.txt"
        lines = log.read_text(errors="replace").splitlines()
    shutil.rmtree(folder, ignore_errors=True)
    return lines


def test_title_of_the_built_app(host_paths):
    assert title_info(host_paths.app).short_title == "lazpy test app"


def test_default_run_has_no_hook_lines(host_paths, workdir):
    lines = run_log(host_paths, workdir / "default", 70)
    assert lines and not [row for row in lines if HOOK_LINE.match(row)]


def test_cheatword_hook(host_paths, workdir):
    lines = run_log(host_paths, workdir / "cheat", 70, cheatword=1)
    cheats = [row for row in lines if row.startswith("cheat ")]
    assert cheats[:2] == ["cheat f=30 word=1a2b3c4d", "cheat f=60 word=1a2b3c4d"]
    assert not [row for row in lines if row.startswith(("kbd ", "motion "))]


def test_kbd_hook_logs_once(host_paths, workdir):
    lines = run_log(host_paths, workdir / "kbd", 90, kbd=1)
    rows = [row for row in lines if row.startswith("kbd ")]
    assert len(rows) == 1 and re.match(r"^kbd f=\d+ button=-?\d+ text=", rows[0])
    assert not [row for row in lines if row.startswith(("cheat ", "motion "))]


def test_motion_hook(host_paths, workdir):
    lines = run_log(host_paths, workdir / "motion", 70, motion=1)
    rows = [row for row in lines if row.startswith("motion ")]
    assert [row.split()[1] for row in rows[:3]] == ["f=10", "f=20", "f=30"]
    assert all(len(row.split()) == 8 for row in rows)
    # The host refuses the libretro sensor interface (host/env.c), so the core hands the app zeros today. Once the host
    # feeds motion, run with LAZ_P11_MOTION_VALUES=1: the enable calls then decide zero (missing) against non-zero.
    if os.environ.get("LAZ_P11_MOTION_VALUES") == "1":
        values = [int(token.split("=")[1]) for row in rows for token in row.split()[2:]]
        assert any(values), "every raw accelerometer and gyroscope value is zero: the enable calls did nothing"
    assert not [row for row in lines if row.startswith(("cheat ", "kbd "))]
