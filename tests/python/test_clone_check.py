"""tools/clone_check.sh --dry-run: the --app-dir deviation prints its copy on both routes. No clone, no emulator."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
# the Windows route checks the PC's venv (LAZ_WIN_PY, else C:\lazpy\venv) before the dry run prints anything
NO_PC_VENV = sys.platform == "win32" and not os.environ.get("LAZ_WIN_PY") \
    and not Path(r"C:\lazpy\venv\Scripts\python.exe").exists()
need_pc_venv = pytest.mark.skipif(NO_PC_VENV, reason="no PC venv: clone_check's Windows route needs LAZ_WIN_PY; the PC runs it")


def dry_run(tmp_path: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(["sh", str(REPO / "tools" / "clone_check.sh"), "--repo", "r", "--branch", "b", "--out",
                           str(tmp_path / "out"), "--dry-run", *extra], capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("route", [[], ["--no-build"]], ids=["build", "no-build"])
@need_pc_venv
def test_app_dir_copies_the_source_app_over_the_release_app(tmp_path: Path, route: list) -> None:
    done = dry_run(tmp_path, "--app-dir", "/apps/src", *route)
    assert done.returncode == 0, done.stderr
    copy = [line for line in done.stdout.splitlines() if line.startswith("step app-dir:")]
    # MSYS turns an absolute argument into a Windows path (/apps/src -> D:/.../msys64/apps/src): only its end is fixed
    pair = r'"[^"]*/apps/src/testapp\.3dsx" "[^"]*/apps/src/testapp\.elf"'
    assert len(copy) == 1 and re.search(pair, copy[0]) and "/build/" in copy[0], done.stdout
    assert "note: --app-dir:" in done.stdout
    assert done.stdout.index("step app-dir:") < done.stdout.index("step pytest:")


@need_pc_venv
def test_without_app_dir_nothing_is_copied(tmp_path: Path) -> None:
    done = dry_run(tmp_path)
    assert done.returncode == 0 and "app-dir" not in done.stdout


def test_app_dir_needs_a_value(tmp_path: Path) -> None:
    assert dry_run(tmp_path, "--app-dir").returncode == 2


@pytest.mark.parametrize("route,named", [([], False), (["--no-build"], True)], ids=["build", "no-build"])
@need_pc_venv
def test_only_the_no_compiler_route_skips_the_compiled_helper(tmp_path: Path, route: list, named: bool) -> None:
    done = dry_run(tmp_path, *route)
    assert done.returncode == 0, done.stderr
    assert ("note: pytest gets LAZ_OPTIONAL_INPUTS=mic_gate:" in done.stdout) == named, done.stdout[-1500:]
