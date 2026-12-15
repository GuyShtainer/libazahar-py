"""Phase 11 end-to-end script (tests/p11_e2e.py): its command line only; the checks themselves are slow and live."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "p11_e2e.py"


def run(*args: object) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=60)


def test_help_works():
    done = run("--help")
    assert done.returncode == 0
    for option in ("--out", "--core", "--host", "--app"):
        assert option in done.stdout


def test_a_missing_app_exits_2_with_a_clear_line(tmp_path):
    done = run("--app", tmp_path / "nope.3dsx", "--out", tmp_path / "out")
    assert done.returncode == 2
    assert "p11_e2e: app not found:" in done.stderr and "nope.3dsx" in done.stderr
    assert "E2E" not in done.stdout
