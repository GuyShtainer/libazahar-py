# SPDX-License-Identifier: GPL-3.0-or-later
"""The free memory figures reach ``run`` and ``speed``, on the real core with the tone app (LAZ_CORE)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from dsp_component import write_component
from libazahar import _cli

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
TONE = REPO / "build" / "testapp-tone.3dsx"
TONE_ELF = REPO / "build" / "testapp-tone.elf"


@pytest.fixture
def tone_files():
    for path in (TONE, TONE_ELF):
        if not path.is_file():
            pytest.skip(f"needs {path}: run make testapp-tone")
    return TONE, TONE_ELF


def _seed(folder: Path, control: str = "") -> Path:
    write_component(folder)
    (folder / "tone").mkdir()
    (folder / "tone" / "control.txt").write_text(control)
    return folder


def _run(capfd: Any, *words: Any) -> str:
    """One command that must end with exit code 0; what it printed."""
    code = _cli.main([str(word) for word in words])
    printed = capfd.readouterr()
    assert code == 0, printed
    return printed.out


def test_run_and_speed_show_the_memory(tone_files: Any, tmp_path: Path, capfd: Any) -> None:
    app, elf = tone_files
    seed = _seed(tmp_path / "seed")
    # 120 frames are too few for a trend: "cannot tell", and still exit 0
    run = ("run", app, "--frames", "120", "--sd-seed", seed, "--free-memory")
    printed = _run(capfd, *run, "--elf", elf, "--workdir", tmp_path / "with")
    assert "heap: cannot tell" in printed and "linear memory: cannot tell" in printed
    assert "looks left out" not in printed
    printed = _run(capfd, *run, "--workdir", tmp_path / "without")
    assert "give --elf for the free bytes" in printed and "heap:" not in printed
    printed = _run(capfd, *run, "--elf", elf, "--json", "--workdir", tmp_path / "json")
    free = json.loads(printed)["free_memory"]
    assert free["heap"]["looks"] == free["linear"]["looks"] > 0

    # two libraries with the same state of the same app; the second one's app holds 1 MB of linear memory more
    _seed(tmp_path / "more", "hold=linear,1048576\n")
    for name, folder in (("lib", "seed"), ("held", "more")):
        (tmp_path / f"{name}.ini").write_text(f"[library]\napp = {app.as_posix()}\n[tone]\nshows = the tone\n"
                                              f"seed = {folder}\nsteps = wait 90\n")
    saved = tmp_path / "numbers.json"
    speed = ["--frames", "60", "--elf", str(elf)]
    _run(capfd, "speed", tmp_path / "lib.ini", *speed, "--save", saved)
    before = json.loads(saved.read_text())["scenes"]["tone"]
    assert before["heap_kb"] > 0 and before["linear_kb"] > 0
    code = _cli.main(["speed", str(tmp_path / "held.ini"), *speed, "--against", str(saved)])
    printed = capfd.readouterr()
    assert code == 1, printed
    worse = printed.out.split("MORE in tone:")[1].splitlines()[0]
    assert "linear memory used" in worse and "heap used" not in worse
