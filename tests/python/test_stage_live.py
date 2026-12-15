"""``tools/win/stage_live.py``: stage from HEAD, install into a folder with fake DLLs, run the staged launcher."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="macOS-side tool: needs git, a shell-script ssh and POSIX env")

REPO = Path(__file__).resolve().parents[2]
STAGER = REPO / "tools" / "win" / "stage_live.py"


def _run(*args: Any) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(STAGER), *map(str, args)], capture_output=True, text=True)


@pytest.fixture(scope="module")
def staged(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("stage")
    app = base / "testapp.3dsx"
    app.write_bytes(b"3dsx-stand-in")
    out = base / "out"
    done = _run("stage", "--out", out, "--testapp", app)
    assert done.returncode == 0, done.stdout + done.stderr
    return out


def _dlls(folder: Path) -> Tuple[Path, str, Path, str]:
    host, core = folder / "libazhost.dll", folder / "core.dll"
    host.write_bytes(b"fake host")
    core.write_bytes(b"fake core")
    return host, hashlib.sha256(b"fake host").hexdigest(), core, hashlib.sha256(b"fake core").hexdigest()


def _install(staged: Path, live: Path, host: Path, host_sha: str, core: Path, core_sha: str) -> subprocess.CompletedProcess:
    return _run("install", "--from", staged, "--live", live, "--host-dll", host, "--host-sha", host_sha,
                "--core-dll", core, "--core-sha", core_sha, "--python", sys.executable)


def test_the_stage_holds_the_code_the_manifest_and_the_sha(staged: Path) -> None:
    info = json.loads((staged / "stage.json").read_text())
    assert len(info["sha"]) == 10 and info["head"].startswith(info["sha"])
    assert (staged / "python" / "libazahar" / "live.py").is_file()
    assert (staged / "host" / "options-default.txt").is_file() and (staged / "core" / "options-lazpy.txt").is_file()
    assert (staged / "live_pc.py").is_file() and (staged / "build" / "testapp.3dsx").is_file()
    manifest = (staged / "MANIFEST.sha256").read_text()
    assert "python/libazahar/live.py" in manifest and "build/testapp.3dsx" in manifest
    assert not (staged / "tools").exists() and not list(staged.rglob("__pycache__"))


def test_install_writes_the_env_file_and_the_launcher_runs(staged: Path, tmp_path: Path) -> None:
    host, host_sha, core, core_sha = _dlls(tmp_path)
    live = tmp_path / "live"
    done = _install(staged, live, host, host_sha, core, core_sha)
    sha = json.loads((staged / "stage.json").read_text())["sha"]
    assert done.returncode == 0, done.stdout
    assert done.stdout.strip() == f"stage: ok sha={sha} host={host_sha[:8]} core={core_sha[:8]}"
    config: Dict[str, Any] = json.loads((live / "live.env.json").read_text())
    assert config["code"] == str(live / "code" / sha)
    assert config["env"] == {"LAZ_HOST": str(host), "LAZ_CORE": str(core), "LAZ_ROOT": str(live / "code" / sha),
                             "LAZ_LIVE_DIR": str(live / "sessions"), "LAZ_LIVE_MAX": "2",
                             "LAZ_LIVE_ALONE_FILE": "C:\\lazpy\\ALONE"}
    cmd = (live / "live.cmd").read_text()
    assert cmd.startswith(f'@"{sys.executable}" -X utf8 -I "%~dp0live_pc.py" %*') and "exit /b %ERRORLEVEL%" in cmd
    where = subprocess.run([sys.executable, "-I", str(live / "live_pc.py"), "where"], capture_output=True, text=True)
    assert where.returncode == 0 and json.loads(where.stdout)["code"] == config["code"]
    listed = subprocess.run([sys.executable, "-I", str(live / "live_pc.py"), "live", "list"], capture_output=True, text=True)
    assert listed.returncode == 0, listed.stdout + listed.stderr
    assert json.loads(listed.stdout.strip().splitlines()[-1])["ok"] is True


def test_a_wrong_dll_hash_is_exit_13_and_changes_nothing(staged: Path, tmp_path: Path) -> None:
    host, host_sha, core, core_sha = _dlls(tmp_path)
    live = tmp_path / "live"
    done = _install(staged, live, host, "0" * 64, core, core_sha)
    assert done.returncode == 13 and "host dll sha256" in done.stdout
    assert not (live / "live.env.json").exists() and not (live / "code").exists()
    done = _install(staged, live, host, host_sha, core, "f" * 64)
    assert done.returncode == 13 and "core dll sha256" in done.stdout


def test_a_changed_staged_file_is_exit_13(staged: Path, tmp_path: Path) -> None:
    host, host_sha, core, core_sha = _dlls(tmp_path)
    copy = tmp_path / "copy"
    subprocess.run(["cp", "-R", str(staged), str(copy)], check=True)
    (copy / "python" / "libazahar" / "live.py").write_text("changed")
    done = _install(copy, tmp_path / "live", host, host_sha, core, core_sha)
    assert done.returncode == 13 and "manifest mismatch" in done.stdout
    assert not (tmp_path / "live" / "live.env.json").exists()


def test_only_the_newest_three_code_folders_stay_and_a_named_one_is_kept(staged: Path, tmp_path: Path) -> None:
    import os
    host, host_sha, core, core_sha = _dlls(tmp_path)
    live = tmp_path / "live"
    for index in range(5):
        folder = live / "code" / f"old{index}"
        folder.mkdir(parents=True)
        os.utime(folder, (1000 + index, 1000 + index))
    session = live / "sessions" / "s1"
    session.mkdir(parents=True)
    (session / "session.json").write_text(json.dumps({"env": {"LAZ_ROOT": str(live / "code" / "old0")}}))
    assert _install(staged, live, host, host_sha, core, core_sha).returncode == 0
    left = sorted(p.name for p in (live / "code").iterdir())
    assert "old0" in left and "old4" in left and "old3" in left and "old1" not in left and "old2" not in left
