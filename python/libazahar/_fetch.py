"""``python -m libazahar fetch``: download the pinned files of the release into the per-user folder. Standard library only.

``data/pins.json`` (written by ``tools/mkpins.py``) names each file's URL, size and sha256. A file is checked before it is
opened, unpacked into a temporary folder beside the target and renamed into place, so a failed call leaves nothing
half-made and two calls at once end with one good folder. Nothing is downloaded by ``import`` or ``Emulator()``.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import http.client
import json
import os
import platform
import shutil
import ssl
import sys
import tarfile
import tempfile
import time
import urllib.request
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Dict, Optional

from . import _paths
from .errors import HostError

__all__ = ["add_parser", "command_fetch", "fetch", "system_name"]

PINS = _paths.DATA / "pins.json"
GUIDE = "docs/USING.md section 1: https://github.com/GuyShtainer/libazahar-py/blob/main/docs/USING.md#1-install"
_ORDER = ("core", "host", "moltenvk", "testapp")
_CHUNK = 1 << 20
_TIMEOUT_S = 60


def system_name() -> str:
    """``macos-arm64``, ``windows-x64`` or ``linux-x64`` (the systems that can have released files), else ``other``."""
    machine = platform.machine().lower()
    if sys.platform == "darwin" and machine == "arm64":
        return "macos-arm64"
    if sys.platform == "win32" and machine == "amd64":
        return "windows-x64"
    if sys.platform.startswith("linux") and machine in ("x86_64", "amd64"):
        return "linux-x64"
    return "other"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def _download(url: str, size: int, sha256: str, part: Path) -> None:
    """Save ``url`` to ``part`` and check it; ValueError on a wrong size or sum (the caller removes the folder)."""
    request = urllib.request.Request(url, headers={"User-Agent": "libazahar-fetch"})
    got = 0
    with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as reply, part.open("wb") as out:
        for block in iter(lambda: reply.read(_CHUNK), b""):
            got += len(block)
            if got > size:
                raise ValueError(f"the file is longer than the pinned {size} bytes")
            out.write(block)
    if got != size:
        raise ValueError(f"the download stopped at {got} of {size} bytes")
    found = _sha256(part)
    if found != sha256:
        raise ValueError(f"wrong sha256: expected {sha256}, got {found}")


def _place(kind: str, name: str) -> str:
    """Where a file goes under the target folder: binaries at the top, everything else with its licence."""
    base = PurePosixPath(name).name
    binary = base == "azhost" or base.endswith((".dylib", ".dll", ".so", ".exe", ".3dsx"))
    return base if binary else f"licences/{kind}/{base}"


def _unpack(kind: str, entry: Dict[str, Any], part: Path, stage: Path) -> Dict[str, Path]:
    """Unpack a checked download below ``stage``; returns ``{place: staged file}``."""
    url_name = entry["url"].rsplit("/", 1)[-1]
    staged: Dict[str, Path] = {}

    def keep(name: str, data: bytes) -> None:
        place = _place(kind, name)
        path = stage / place
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        staged[place] = path

    if url_name.endswith(".zip"):
        with zipfile.ZipFile(part) as archive:
            names = archive.namelist()
            for name in names:
                inside = PurePosixPath(name.replace("\\", "/"))
                if inside.is_absolute() or ".." in inside.parts or ":" in name:
                    raise ValueError(f"the zip holds an unsafe path: {name!r}")
            if sorted(names) != sorted(entry["names"]):
                odd = sorted(set(names) ^ set(entry["names"])) or ["a name twice"]
                raise ValueError(f"the zip does not hold the expected names (differs in: {', '.join(odd)})")
            for name in names:
                keep(name, archive.read(name))
    elif url_name.endswith(".tar"):
        with tarfile.open(part) as archive:
            for name in entry["names"]:     # only these members are read; nothing is extracted by its own path
                try:
                    member = archive.getmember(name)
                except KeyError:
                    raise ValueError(f"the tar has no {name}") from None
                if not member.isfile():
                    raise ValueError(f"the tar's {name} is not a plain file")
                with archive.extractfile(member) as stream:
                    keep(name, stream.read())
    else:
        path = stage / url_name
        os.replace(part, path)
        staged[url_name] = path
    return staged


def _move_in(source: Path, dest: Path, sha256: str) -> None:
    """Rename ``source`` to ``dest``. Windows refuses that while another program has ``dest`` open (a second fetch, or an
    emulator that loaded it): then a ``dest`` with the right sum is as good, else it is tried again for about 1.5 s."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    for pause in (0.05, 0.1, 0.2, 0.4, 0.8, None):
        try:
            os.replace(source, dest)
            return
        except PermissionError:
            with contextlib.suppress(OSError):
                if _sha256(dest) == sha256:
                    return
            if pause is None:
                raise
            time.sleep(pause)


def _is_good(stamp: Path, target: Path, sha256: str) -> bool:
    """True when ``stamp`` says this pin was unpacked and every file it lists still has its sum."""
    try:
        said = json.loads(stamp.read_text(encoding="utf-8"))
        files = said["files"]
        return said["sha256"] == sha256 and bool(files) and all(_sha256(target / p) == s for p, s in files.items())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def _fetch_one(kind: str, entry: Dict[str, Any], target: Path, force: bool, say: Callable[[str], None]) -> None:
    url = entry["url"]
    stamp = target / f".fetched-{kind}.json"
    if not force and _is_good(stamp, target, entry["sha256"]):
        say(f"have   {kind}")
        return
    say(f"fetch  {url}")
    try:
        target.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".tmp-", dir=target))
        try:
            part = stage / f"{uuid.uuid4().hex}.part"
            _download(url, entry["size"], entry["sha256"], part)
            files = {}
            for place, path in _unpack(kind, entry, part, stage).items():
                if PurePosixPath(place).name == "azhost":
                    path.chmod(0o755)
                files[place] = _sha256(path)
                _move_in(path, target / place, files[place])
            note = stage / stamp.name
            note.write_text(json.dumps({"sha256": entry["sha256"], "files": files}), encoding="utf-8")
            _move_in(note, stamp, _sha256(note))
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    except (OSError, ValueError, http.client.HTTPException, zipfile.BadZipFile, tarfile.TarError) as exc:
        with contextlib.suppress(OSError):
            target.rmdir()      # only when nothing was put there
        reason = " ".join(f"{type(exc).__name__}: {exc}".split())
        if isinstance(getattr(exc, "reason", None), ssl.SSLCertVerificationError):
            reason += ' (python.org\'s Python on macOS needs its "Install Certificates" step, run once)'
        raise HostError(f"{url}: {reason}") from exc


def fetch(system: Optional[str] = None, *, testapp: bool = False, force: bool = False,
          say: Callable[[str], None] = print) -> Path:
    """Download what ``system`` (default: this one) needs into :func:`_paths.fetched_dir` and return that folder.
    ``testapp`` adds the test app, ``force`` downloads again. HostError names the URL and the reason."""
    system = system or system_name()
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    if system not in pins["systems"]:
        if system == "linux-x64":
            raise HostError(f"no Linux files in this release: build from source ({GUIDE})")
        raise HostError("no files are released for this system (macOS arm64, Windows x64 and Linux x86-64 only)")
    entries = pins["systems"][system]
    target = _paths.fetched_dir()
    for kind in _ORDER:
        if kind in entries and (testapp or kind != "testapp"):
            _fetch_one(kind, entries[kind], target, force, say)
    say(f"done: {target}")
    vk = "moltenvk" in entries
    say("licences: the host, the core and the test app are GPL-3.0-or-later with third-party parts"
        f"{', MoltenVK (macOS) is Apache-2.0' if vk else ''}; the texts are in {target / 'licences'}")
    say(f"source: {pins['release_url']}{'; MoltenVK: https://github.com/KhronosGroup/MoltenVK' if vk else ''}")
    return target


def add_parser(sub: Any) -> None:
    """Add the ``fetch`` command to the command line's subparsers."""
    parser = sub.add_parser("fetch", help="download the host, the core and MoltenVK (an installed package only)",
                            description="Download the files of this version's release, checked by size and sha256, into "
                                        "the per-user cache folder. A good file is not downloaded again. Exit 0, or 1.")
    parser.add_argument("--force", action="store_true", help="download again what is already there")
    parser.add_argument("--testapp", action="store_true", help="also the test app (doctor boots it)")


def command_fetch(args: argparse.Namespace) -> int:
    """``fetch``: returns 0, or 1 with one line on stderr."""
    if _paths.in_checkout():
        print(f"fetch: this is a checkout of the repository ({_paths.repo_root()}): run `sh tools/fetch.sh` instead "
              "(docs/USING.md section 1)", file=sys.stderr)
        return 1
    try:
        fetch(testapp=args.testapp, force=args.force)
    except (HostError, OSError) as exc:
        print(f"fetch: {exc}", file=sys.stderr)
        return 1
    return 0
