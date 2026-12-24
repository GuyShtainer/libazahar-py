"""The shared tools of phase 19 (tools/scenes.py, tools/quiet_run.py): no emulator."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
import quiet_run  # noqa: E402
import scenes  # noqa: E402
from libazahar import Buttons  # noqa: E402


def test_walk_repeats_and_ends_with_nothing_held():
    one = scenes.walk("testapp-3d", 360)
    assert one[:2] == [(1, Buttons.LEFT), (41, Buttons(0))] and one[-2:] == [(271, Buttons.UP), (311, Buttons(0))]
    long = scenes.walk("tone", 1800)
    assert len(long) == 5 * len(one) and long[len(one)] == (361, Buttons.LEFT)
    cut = scenes.walk("testapp-2d", 380)
    assert cut[-2:] == [(361, Buttons.LEFT), (380, Buttons(0))]
    assert all(1 <= frame <= 380 for frame, _ in cut)


def test_json_scene_is_read(tmp_path):
    scene = {"app": "app.3dsx", "seed": str(tmp_path / "seed"), "start": [{"frame": 5, "keys": "A", "length": 8}],
             "ready_file": "x.log", "ready_text": "ok", "ready_max": 100, "settle": 10,
             "walk": {"frames": 20, "presses": [{"frame": 1, "keys": "UP", "length": 4}], "shots": [20]}}
    path = tmp_path / "scene.json"
    path.write_text(json.dumps(scene))
    loaded = scenes.load_scene(path)
    assert loaded["app"] == str(tmp_path.resolve() / "app.3dsx") and loaded["seed"] == str(tmp_path / "seed")
    assert scenes.walk(str(path), 30) == [(1, Buttons.UP), (5, Buttons(0)), (21, Buttons.UP), (25, Buttons(0))]
    del scene["settle"]
    path.write_text(json.dumps(scene))
    with pytest.raises(KeyError, match="settle"):
        scenes.load_scene(path)


@pytest.mark.parametrize("sample, windows, quiet", [
    (quiet_run.Sample(5.9, "AC", 2, False), False, True),       # a Mac only notes other emulators
    (quiet_run.Sample(6.0, "AC", 0, False), False, False),
    (quiet_run.Sample(1.0, "battery", 0, False), False, False),
    (quiet_run.Sample(9.9, "AC", 0, False), True, True),
    (quiet_run.Sample(1.0, "AC", 1, False), True, False),
    (quiet_run.Sample(1.0, "AC", 0, True), True, False),
])
def test_quiet_rule(sample, windows, quiet):
    limit = 10.0 if windows else 6.0
    assert (quiet_run.why_loaded(sample, limit, windows) == []) is quiet


def test_own_tree_and_emulators():
    rows = [quiet_run.Process(10, 1, "python3", "quiet_run", 0), quiet_run.Process(11, 10, "python3", "x", 0),
            quiet_run.Process(12, 11, "Python", "-c from libazahar._worker import main", 0),
            quiet_run.Process(20, 1, "azahar", "", 0), quiet_run.Process(21, 1, "zsh", "cd libazahar-py", 0)]
    assert quiet_run.own_tree(rows, 10, {99}) == {10, 11, 12, 99}
    assert [p.pid for p in rows if quiet_run.is_emulator(p)] == [12, 20]


@pytest.mark.skipif(sys.platform == "win32", reason="the Mac branch")
def test_planted_fault_runs_at_once_and_says_loaded(tmp_path):
    log = tmp_path / "load.tsv"
    done = subprocess.run([sys.executable, "-I", str(REPO / "tools" / "quiet_run.py"), "--log", str(log), "--max-load",
                           "0", "--max-wait", "0", "--", sys.executable, "-c", "print('PASS'); raise SystemExit(3)"],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 3 and done.stdout == "PASS\n"
    assert done.stderr.startswith("quiet_run: loaded (not quiet within --max-wait")
    assert quiet_run.verdict_so_far(log) == "loaded"


def test_verdict_of_an_unfinished_and_a_finished_run(tmp_path):
    log = tmp_path / "load.tsv"
    row = "t\t{}\t1.0\tAC\t0\t0\t{}\tx:1\n"
    old = "# start a\n" + quiet_run.HEADER + "\n" + row.format("run", 0) + "# result loaded exit=0 x\n"
    head = old + "# start b\n" + quiet_run.HEADER + "\n" + row.format("wait", 0) + row.format("wait", 1)
    for tail, verdict in (("", "quiet"), (row.format("run", 1), "quiet"), (row.format("run", 0), "loaded"),
                          ("# waited out: x\n", "loaded"), ("# result loaded exit=0 x\n", "loaded")):
        log.write_text(head + tail)
        assert quiet_run.verdict_so_far(log) == verdict, tail
