"""tools/clone_check.sh: what --app-dir, --p16-apps, --old4-core, --old6-core, --fixture, --tests and --until do, mostly by --dry-run; and the full PowerShell path of
a live test a clone runs. Nothing is cloned and no emulator runs."""
from __future__ import annotations

import json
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


APP_DIR_APPS = ("testapp", "testapp-shift", "testapp-moved")   # the last two: tests/python/test_p42_compare_live.py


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
    apps = " ".join(rf'"[^"]*/apps/src/{app}\.{kind}"' for app in APP_DIR_APPS for kind in ("3dsx", "elf"))
    assert len(copy) == 1 and re.search(apps, copy[0]) and "/build/" in copy[0], done.stdout
    assert "note: --app-dir:" in done.stdout
    assert done.stdout.index("step app-dir:") < done.stdout.index("step pytest:")


@pytest.mark.parametrize("absent", ["testapp-shift.3dsx", "testapp-moved.elf"])
@need_pc_venv
def test_app_dir_without_a_second_build_is_refused(tmp_path: Path, absent: str) -> None:
    """A real run (no --dry-run) stops before it clones anything."""
    for app in APP_DIR_APPS:
        for kind in ("3dsx", "elf"):
            (tmp_path / f"{app}.{kind}").write_bytes(b"x")
    (tmp_path / absent).unlink()
    done = subprocess.run(["sh", str(REPO / "tools" / "clone_check.sh"), "--repo", str(tmp_path / "none"), "--branch", "b",
                           "--out", str(tmp_path / "out"), "--no-build", "--app-dir", str(tmp_path)],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 2 and absent in done.stderr, done.stderr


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
P16_FILES += ["testapp-files.cia", "testapp-files.elf", "testapp-tone.3dsx", "testapp-tone.elf"]
P16_FILES += ["testapp-connect.3dsx", "testapp-connect.elf"]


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
def test_p16_apps_copies_the_ten_files_before_pytest(tmp_path: Path, route: list) -> None:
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
    assert done.returncode == 0 and "p16-apps" not in done.stdout and "old4" not in done.stdout and "old6" not in done.stdout


KEPT_CORES = [("--old4-core", "LAZ_CORE_OLD4"), ("--old6-core", "LAZ_CORE_OLD6")]


@pytest.mark.parametrize("option,variable", KEPT_CORES)
@need_pc_venv
def test_kept_core_shows_in_the_dry_run(tmp_path: Path, option: str, variable: str) -> None:
    done = dry_run(tmp_path, option, "/cores/kept")
    assert done.returncode == 0, done.stderr
    assert re.search(rf"note: {option}: .*{variable}=\S*/cores/kept", done.stdout), done.stdout


@pytest.mark.parametrize("option,variable", KEPT_CORES)
@need_pc_venv
def test_kept_core_reaches_the_clean_environment(tmp_path: Path, option: str, variable: str) -> None:
    core = tmp_path / "a core"
    core.write_bytes(b"x")
    done = real_run(tmp_path, option, str(core))
    assert done.returncode == 1 and "step clone failed" in done.stderr, done.stderr
    seen = subprocess.run(["sh", str(tmp_path / "out" / "cenv.sh"), "sh", "-c", f'printf %s "${variable}"'],
                          capture_output=True, text=True, timeout=60, check=True).stdout
    assert seen and Path(seen).samefile(core), seen


@pytest.mark.parametrize("option,variable", KEPT_CORES)
@pytest.mark.parametrize("what", ["absent", "folder"])
def test_kept_core_refuses_what_is_not_a_file(tmp_path: Path, what: str, option: str, variable: str) -> None:
    core = tmp_path / what
    if what == "folder":
        core.mkdir()
    done = real_run(tmp_path, option, str(core))
    assert done.returncode == 2 and f"{option} " in done.stderr and f"{what} is not a file" in done.stderr, done.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", P16_FILES)
def test_p16_apps_refuses_a_folder_that_lacks_one_file(tmp_path: Path, name: str) -> None:
    done = real_run(tmp_path, "--p16-apps", str(app_folder(tmp_path, without=name)))
    assert done.returncode == 2 and f"lacks {name}" in done.stderr, done.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("option", ["--p16-apps", "--old4-core", "--old6-core"])
def test_the_p16_options_need_a_value(tmp_path: Path, option: str) -> None:
    assert dry_run(tmp_path, option).returncode == 2


@pytest.mark.parametrize("route", [[], ["--no-build"]], ids=["build", "no-build"])
@need_pc_venv
def test_the_fixture_is_copied_on_this_system(tmp_path: Path, route: list) -> None:
    done = dry_run(tmp_path, "--fixture", "/fix/v9.9.9", *route)
    assert done.returncode == 0, done.stderr
    copy = [line for line in done.stdout.splitlines() if line.startswith("step fixture:")]
    assert len(copy) == 1 and "/runs/release-fixtures/v9.9.9" in copy[0], done.stdout
    assert done.stdout.index("step fixture:") < done.stdout.index("step pytest:")


@pytest.mark.parametrize("name", ["tests/test_a.py", "tests/python/test_a.txt", "tests/python/sub/test_a.py",
                                  "tests/python/test_a.py::test_b", "tests/python/test a.py"])
def test_tests_refuses_a_bad_name(tmp_path: Path, name: str) -> None:
    done = dry_run(tmp_path, "--tests", name)
    assert done.returncode == 2 and "--tests takes" in done.stderr, done.stderr


@need_pc_venv
def test_tests_leads_to_the_files_the_junit_file_and_must_run(tmp_path: Path) -> None:
    done = dry_run(tmp_path, "--tests", "tests/python/test_a.py", "--tests", "tests/python/test_b.py")
    assert done.returncode == 0, done.stderr
    lines = done.stdout.splitlines()
    note = [line for line in lines if line.startswith("note: --tests:")]
    assert len(note) == 1 and re.search(r'--junitxml="[^"]*/junit\.xml" tests/python/test_a\.py tests/python/test_b\.py$',
                                        note[0]), done.stdout
    listed = "w7" if sys.platform == "win32" else "mac"
    skips = [line for line in lines if line.startswith("step skips:")]
    assert len(skips) == 1 and skips[0].endswith(f"--list {listed} --must-run test_a.py --must-run test_b.py"), done.stdout


@need_pc_venv
def test_until_quickstart_stops_before_pytest(tmp_path: Path) -> None:
    done = dry_run(tmp_path, "--until", "quickstart", "--no-build", "--fixture", "/fix/v9.9.9")
    assert done.returncode == 0, done.stderr
    assert "step steps:" in done.stdout and "step pytest" not in done.stdout and "step fixture:" not in done.stdout


def test_a_fixture_of_another_system_is_refused(tmp_path: Path) -> None:
    fixture = tmp_path / "v9.9.9"
    fixture.mkdir()
    other = "darwin" if sys.platform == "win32" else "win32"
    (fixture / "fixture.json").write_text(json.dumps({"tag": "v9.9.9", "platform": other}, indent=1))
    done = real_run(tmp_path, "--fixture", str(fixture))
    assert done.returncode == 2 and f"is a {other} fixture" in done.stderr, done.stderr
    assert not (tmp_path / "out").exists()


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
