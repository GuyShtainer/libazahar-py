"""Stage the live-session code for the Windows PC and install it there (docs/plans/phase-10.md D3, laz-1003).

``stage --out DIR`` (any machine with git): ``git archive HEAD`` of ``python/libazahar/``, the two option files and the
launcher, plus the test app, with ``MANIFEST.sha256`` and ``stage.json``.
``install --from DIR --live LIVE --host-dll P --host-sha H --core-dll P --core-sha H`` (the PC): checks the manifest and
both DLL hashes (a mismatch is exit 13 and nothing changes), copies the code to ``LIVE/code/<sha>``, replaces
``LIVE/live.env.json``, ``LIVE/live_pc.py`` and ``LIVE/live.cmd``, and keeps the newest three code folders (never one a
live session names). Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Dict, List, Optional

EXIT_BAD = 13
KEEP_FOLDERS = 3
PATHS = ["python/libazahar", "host/options-default.txt", "core/options-lazpy.txt", "tools/win/live_pc.py"]
TOP_DIRS = ("python", "host", "core", "build")


class StageError(Exception):
    """A stage or install refusal; ``install`` turns it into exit 13."""


def sha256_file(path: Path) -> str:
    """The sha256 hex of a file, read in 1 MB pieces."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _files(root: Path) -> List[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file())


def write_manifest(folder: Path) -> None:
    """``MANIFEST.sha256`` of every file under ``folder`` (``HASH  relative/path``, forward slashes)."""
    lines = [f"{sha256_file(p)}  {p.relative_to(folder).as_posix()}" for p in _files(folder) if p.name != "MANIFEST.sha256"]
    (folder / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def check_manifest(folder: Path) -> Dict[str, str]:
    """Verify every manifest line against the files and that no file is missing from it; returns ``{path: hash}``."""
    listed: Dict[str, str] = {}
    for line in (folder / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        digest, _, rel = line.partition("  ")
        listed[rel] = digest
    for rel, digest in listed.items():
        path = folder / rel
        if not path.is_file() or sha256_file(path) != digest:
            raise StageError(f"manifest mismatch: {rel}")
    extra = {p.relative_to(folder).as_posix() for p in _files(folder) if p.name != "MANIFEST.sha256"} - set(listed)
    if extra:
        raise StageError(f"files not in the manifest: {sorted(extra)[:3]}")
    return listed


def stage(out: Path, repo: Path, testapp: Path) -> str:
    """Make the stage folder ``out`` from ``HEAD`` of ``repo``; returns the 10-hex sha."""
    if out.exists() and any(out.iterdir()):
        raise StageError(f"{out} is not empty")
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    archive = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", "HEAD", *PATHS], capture_output=True,
                             check=True).stdout
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            if member.name.startswith(("/", "..")) or ".." in Path(member.name).parts:
                raise StageError(f"unsafe name in the archive: {member.name}")
            tar.extract(member, out)
    shutil.move(str(out / "tools" / "win" / "live_pc.py"), str(out / "live_pc.py"))
    shutil.rmtree(out / "tools")
    if not testapp.is_file():
        raise StageError(f"test app {testapp} is not a file")
    (out / "build").mkdir()
    shutil.copy2(testapp, out / "build" / "testapp.3dsx")
    sha = head[:10]
    (out / "stage.json").write_text(json.dumps({"sha": sha, "head": head}), encoding="utf-8")
    write_manifest(out)
    return sha


def _session_roots(live: Path) -> List[str]:
    """The ``LAZ_ROOT`` every session folder's ``session.json`` names."""
    found = []
    for config in (live / "sessions").glob("*/session.json"):
        try:
            found.append(json.loads(config.read_text(encoding="utf-8")).get("env", {}).get("LAZ_ROOT", ""))
        except (OSError, ValueError):
            continue
    return found


def prune(live: Path, keep: Path) -> List[str]:
    """Remove all but the newest ``KEEP_FOLDERS`` code folders; ``keep`` and any a session names stay. Returns the names removed."""
    code = live / "code"
    folders = sorted((p for p in code.iterdir() if p.is_dir() and not p.name.endswith(".tmp")),
                     key=lambda p: p.stat().st_mtime, reverse=True)
    named = {os.path.normcase(os.path.abspath(r)) for r in _session_roots(live) if r}
    removed = []
    for folder in folders[KEEP_FOLDERS:]:
        if folder == keep or os.path.normcase(os.path.abspath(folder)) in named:
            continue
        shutil.rmtree(folder, ignore_errors=True)
        removed.append(folder.name)
    return removed


def _check_dll(label: str, path: str, want: str) -> str:
    file = Path(path)
    if not file.is_file():
        raise StageError(f"{label} {path} is not a file")
    got = sha256_file(file)
    if got != want.lower():
        raise StageError(f"{label} sha256 {got[:12]} is not the expected {want[:12]}")
    return got[:8]


def install(source: Path, live: Path, host_dll: str, host_sha: str, core_dll: str, core_sha: str,
            python: Optional[str] = None) -> str:
    """Install the stage ``source`` into ``live``; returns the ``stage: ok ...`` line."""
    check_manifest(source)
    host8 = _check_dll("host dll", host_dll, host_sha)
    core8 = _check_dll("core dll", core_dll, core_sha)
    sha = json.loads((source / "stage.json").read_text(encoding="utf-8"))["sha"]
    code = live / "code"
    code.mkdir(parents=True, exist_ok=True)
    target = code / sha
    if target.is_dir():
        try:
            check_manifest(target)
        except StageError:
            shutil.rmtree(target)
    if not target.is_dir():
        tmp = code / f"{sha}.tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        for top in TOP_DIRS:
            shutil.copytree(source / top, tmp / top)
        shutil.copy2(source / "MANIFEST.sha256", tmp / "MANIFEST.sha256")
        shutil.copy2(source / "stage.json", tmp / "stage.json")
        shutil.copy2(source / "live_pc.py", tmp / "live_pc.py")
        os.replace(tmp, target)
    env = {"LAZ_HOST": host_dll, "LAZ_CORE": core_dll, "LAZ_ROOT": str(target), "LAZ_LIVE_DIR": str(live / "sessions"),
           "LAZ_LIVE_MAX": "2", "LAZ_LIVE_ALONE_FILE": "C:\\lazpy\\ALONE"}
    config = {"code": str(target), "sha": sha, "env": env, "host_sha8": host8, "core_sha8": core8}
    tmp_env = live / "live.env.json.tmp"
    tmp_env.write_text(json.dumps(config, indent=1), encoding="utf-8")
    shutil.copy2(source / "live_pc.py", live / "live_pc.py")
    (live / "sessions").mkdir(exist_ok=True)
    (live / "live.cmd").write_text(f'@"{python or sys.executable}" -X utf8 -I "%~dp0live_pc.py" %*\r\n@exit /b %ERRORLEVEL%\r\n',
                                   encoding="utf-8")
    os.replace(tmp_env, live / "live.env.json")
    prune(live, target)
    return f"stage: ok sha={sha} host={host8} core={core8}"


def main(argv: Optional[List[str]] = None) -> int:
    """The command line; returns the exit code (2 usage, 13 refusal)."""
    parser = argparse.ArgumentParser(prog="stage_live.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    one = sub.add_parser("stage")
    one.add_argument("--out", required=True, type=Path)
    one.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    one.add_argument("--testapp", type=Path, default=None)
    two = sub.add_parser("install")
    two.add_argument("--from", dest="source", required=True, type=Path)
    two.add_argument("--live", required=True, type=Path)
    for flag in ("host-dll", "host-sha", "core-dll", "core-sha"):
        two.add_argument(f"--{flag}", required=True)
    two.add_argument("--python", default=None)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "stage":
            testapp = args.testapp or args.repo / "build" / "testapp.3dsx"
            sha = stage(args.out, args.repo, testapp)
            print(f"stage: staged sha={sha} into {args.out}")
        else:
            print(install(args.source, args.live, args.host_dll, args.host_sha, args.core_dll, args.core_sha, args.python))
    except (StageError, OSError, subprocess.CalledProcessError, KeyError, ValueError) as exc:
        print(f"stage: error {type(exc).__name__}: {exc}")
        return EXIT_BAD
    return 0


if __name__ == "__main__":
    sys.exit(main())
