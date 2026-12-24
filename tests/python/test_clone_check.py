"""tools/clone_check.sh: what --app-dir, --p16-apps and --old4-core do, mostly by --dry-run; and the full PowerShell path of
a live test a clone runs. Nothing is cloned and no emulator runs."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import test_p16_wireless_live as wireless_live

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


@pytest.mark.skipif(sys.platform == "win32", reason="Windows only: the route has its own Python rule")
@pytest.mark.parametrize("version_ok", [True, False])
def test_the_linux_route_takes_the_python_on_the_path(tmp_path: Path, version_ok: bool) -> None:
    """A made-up Linux: ``uname`` says so, and the ``python3`` first on PATH is (or is not) 3.10 or newer."""
    tools = tmp_path / "bin"
    tools.mkdir()
    for name, body in (("uname", "echo Linux"), ("python3", f"exit {0 if version_ok else 1}")):
        (tools / name).write_text(f"#!/bin/sh\n{body}\n")
        (tools / name).chmod(0o755)
    done = subprocess.run(["sh", str(REPO / "tools" / "clone_check.sh"), "--repo", "r", "--branch", "b", "--out",
                           str(tmp_path / "out"), "--dry-run"], capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}"})
    assert "Frameworks" not in done.stdout + done.stderr
    if version_ok:
        assert done.returncode == 0 and "step pytest:" in done.stdout, done.stderr
    else:
        assert done.returncode == 2 and "3.10 or newer" in done.stderr


def test_app_dir_needs_a_value(tmp_path: Path) -> None:
    assert dry_run(tmp_path, "--app-dir").returncode == 2


@pytest.mark.parametrize("route,named", [([], False), (["--no-build"], True)], ids=["build", "no-build"])
@need_pc_venv
def test_only_the_no_compiler_route_skips_the_compiled_helper(tmp_path: Path, route: list, named: bool) -> None:
    done = dry_run(tmp_path, *route)
    assert done.returncode == 0, done.stderr
    assert ("note: pytest gets LAZ_OPTIONAL_INPUTS=mic_gate:" in done.stdout) == named, done.stdout[-1500:]


P16_FILES = [f"testapp-{app}.{kind}" for app in ("camnfc", "uds", "sdopen") for kind in ("3dsx", "elf")]
P16_FILES += ["testapp-files.cia", "testapp-files.elf"]


def real_run(tmp_path: Path, *extra: str) -> subprocess.CompletedProcess:
    """Not a dry run: the file checks are live, and the clone step then fails on a repo that does not exist."""
    return subprocess.run(["sh", str(REPO / "tools" / "clone_check.sh"), "--repo", str(tmp_path / "no-repo"), "--branch",
                           "b", "--out", str(tmp_path / "out"), *extra], capture_output=True, text=True, timeout=60)


def app_folder(tmp_path: Path, without: str = "") -> Path:
    folder = tmp_path / "apps"
    folder.mkdir()
    for name in P16_FILES:
        if name != without:
            (folder / name).write_bytes(b"x")
    return folder


@pytest.mark.parametrize("route", [[], ["--no-build"]], ids=["build", "no-build"])
@need_pc_venv
def test_p16_apps_copies_the_eight_files_before_pytest(tmp_path: Path, route: list) -> None:
    done = dry_run(tmp_path, "--p16-apps", "/apps/p16", *route)
    assert done.returncode == 0, done.stderr
    copy = [line for line in done.stdout.splitlines() if line.startswith("step p16-apps:")]
    assert len(copy) == 1 and "/build/" in copy[0], done.stdout
    assert sorted(re.findall(r'"[^"]*/apps/p16/([^"/]*)"', copy[0])) == sorted(P16_FILES), copy[0]  # no more, no fewer
    built = "step host-files:" if route else ("step host-tests:" if sys.platform == "win32" else "step quickstart-built:")
    assert done.stdout.index(built) < done.stdout.index("step p16-apps:") < done.stdout.index("step pytest:")


@need_pc_venv
def test_without_the_p16_options_nothing_of_them_shows(tmp_path: Path) -> None:
    done = dry_run(tmp_path)
    assert done.returncode == 0 and "p16-apps" not in done.stdout and "old4" not in done.stdout


@need_pc_venv
def test_old4_core_shows_in_the_dry_run(tmp_path: Path) -> None:
    done = dry_run(tmp_path, "--old4-core", "/cores/lazpy4")
    assert done.returncode == 0, done.stderr
    assert re.search(r"note: --old4-core: .*LAZ_CORE_OLD4=\S*/cores/lazpy4", done.stdout), done.stdout


@need_pc_venv
def test_old4_core_reaches_the_clean_environment(tmp_path: Path) -> None:
    core = tmp_path / "a core"
    core.write_bytes(b"x")
    done = real_run(tmp_path, "--old4-core", str(core))
    assert done.returncode == 1 and "step clone failed" in done.stderr, done.stderr
    seen = subprocess.run(["sh", str(tmp_path / "out" / "cenv.sh"), "sh", "-c", 'printf %s "$LAZ_CORE_OLD4"'],
                          capture_output=True, text=True, timeout=60, check=True).stdout
    assert seen and Path(seen).samefile(core), seen


@pytest.mark.parametrize("what", ["absent", "folder"])
def test_old4_core_refuses_what_is_not_a_file(tmp_path: Path, what: str) -> None:
    core = tmp_path / what
    if what == "folder":
        core.mkdir()
    done = real_run(tmp_path, "--old4-core", str(core))
    assert done.returncode == 2 and f"{what} is not a file" in done.stderr, done.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", P16_FILES)
def test_p16_apps_refuses_a_folder_that_lacks_one_file(tmp_path: Path, name: str) -> None:
    done = real_run(tmp_path, "--p16-apps", str(app_folder(tmp_path, without=name)))
    assert done.returncode == 2 and f"lacks {name}" in done.stderr, done.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("option", ["--p16-apps", "--old4-core"])
def test_the_p16_options_need_a_value(tmp_path: Path, option: str) -> None:
    assert dry_run(tmp_path, option).returncode == 2


def test_the_socket_query_starts_powershell_by_its_full_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []

    def fake_run(argv: list, **_: object) -> subprocess.CompletedProcess:
        seen.append(argv[0])
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setenv("SYSTEMROOT", str(tmp_path))
    monkeypatch.setattr(wireless_live.subprocess, "run", fake_run)
    assert wireless_live.windows_sockets(1) == ""
    full = str(tmp_path / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    assert seen == [full] * len(wireless_live.WINDOWS_QUERIES)
