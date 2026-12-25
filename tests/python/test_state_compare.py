# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/state_compare.py tells faster, equal and slower apart (docs/plans/roadmap-3.md section 3.6). No emulator."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "tools" / "state_compare.py"
CALLS = ("raw save", "file save", "raw load", "file load")


def write(path: Path, save: float = 0.5, size: int = 300_000, rounds: int = 10) -> Path:
    """A state_times.json of two scenes; every time has 1 % between one round and the next."""
    scenes = []
    for name in ("testapp-3d", "real1"):
        rows = []
        for number in range(rounds):
            wobble = 1 + 0.01 * number
            seconds = {call: (save if call == "raw save" else 1.0) * wobble for call in CALLS}
            rows.append({"seconds": seconds, "run_after_s": 0.2 * wobble})
        scenes.append({"scene": name, "app_sha256": name, "rounds": rows, "host_log": {"raw bytes": [size] * rounds}})
    path.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
    return path


def run(old: list, new: list) -> subprocess.CompletedProcess:
    argv = [sys.executable, "-I", str(TOOL), "--old", *map(str, old), "--new", *map(str, new)]
    return subprocess.run(argv, capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("new, swap, code, word", [
    ({"save": 0.4}, False, 0, "PASS"),
    (None, False, 1, "EQUAL"),
    ({"save": 0.4}, True, 1, "FAIL"),
    ({"save": 0.4, "size": 360_000}, False, 1, "FAIL"),
], ids=["faster", "same-file", "swapped", "size-1.2"])
def test_verdict(tmp_path, new, swap, code, word):
    before = write(tmp_path / "old.json")
    after = before if new is None else write(tmp_path / "new.json", **new)
    if swap:
        before, after = after, before
    done = run([before], [after])
    assert (done.returncode, done.stdout.splitlines()[-1]) == (code, word), done.stdout + done.stderr


def test_rounds_of_all_files_count_and_nine_are_too_few(tmp_path):
    old = [write(tmp_path / f"old{i}.json", rounds=5) for i in range(2)]
    new = [write(tmp_path / f"new{i}.json", save=0.4, rounds=5) for i in range(2)]
    assert run(old, new).returncode == 0
    short = write(tmp_path / "short.json", rounds=9)
    done = run([short], [short])
    assert done.returncode == 2 and "9 rounds" in done.stderr
