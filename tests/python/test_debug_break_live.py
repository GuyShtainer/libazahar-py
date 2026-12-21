"""examples/debug_break.py stops at a breakpoint and on a write watch, and prints its last line (needs core lazpy.4)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _source_app() -> None:
    """Every test here needs the source-built test app (phase-14.md D3): the release app has no ELF for the example's symbols."""
    from conftest import need_source_app
    need_source_app()

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def debug_core(lazpy_core: Path) -> Path:
    """Our core with the debug exports (skip, or fail under LAZ_REQUIRE_EMULATOR=1, on an older one)."""
    from conftest import _exports, _missing
    if not _exports(lazpy_core, "lazpy_break", "lazpy_watch", "lazpy_step", "lazpy_regs"):
        _missing(lazpy_core, "this core has no debug exports: it is older than lazpy.4")
    return lazpy_core


def test_debug_break_example_runs(host_paths, debug_core, repo_root):
    script = repo_root / "examples" / "debug_break.py"
    # -I ignores PYTHONPATH, so put this tree's package first by hand (as test_verdict_live.py does).
    boot = ("import runpy, sys; sys.path.insert(0, sys.argv.pop(1)); sys.argv[0] = sys.argv[1]; "
            "runpy.run_path(sys.argv[0], run_name='__main__')")
    done = subprocess.run([sys.executable, "-I", "-c", boot, str(repo_root / "python"), str(script)], cwd=repo_root,
                          env=dict(os.environ, LAZ_CORE=str(debug_core)), capture_output=True, text=True, timeout=180,
                          check=False)
    assert done.returncode == 0, done.stderr
    lines = done.stdout.strip().splitlines()
    assert lines[0].startswith("stopped by breakpoint: pc="), lines
    assert lines[-1] == "debug_break ok"
