"""Phase 43 P1: an installed package finds its files, ``fetch`` downloads them whole or not at all. No network, no
emulator: the "release" is a folder of small files served by file:// URLs."""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tarfile
import threading
import zipfile
from pathlib import Path

import pytest

from libazahar import BootError, Emulator, _abi, _cli, _fetch, _paths
from libazahar.errors import HostError

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("mkpins", REPO / "tools" / "mkpins.py")
mkpins = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mkpins)

SYSTEMS = ("macos-arm64", "windows-x64")


@pytest.fixture(autouse=True)
def no_laz_env(monkeypatch):
    for name in [n for n in os.environ if n.startswith("LAZ_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def user(tmp_path, monkeypatch) -> Path:
    """A per-user folder of this test's own; returns the folder ``fetch`` fills."""
    monkeypatch.setattr(_paths, "cache_dir", lambda name: tmp_path / "user" / name)
    return _paths.fetched_dir()


@pytest.fixture
def outside(tmp_path, monkeypatch) -> None:
    """The package is not in a checkout: the folder taken for the repo root has no core/PIN."""
    monkeypatch.setattr(_paths, "repo_root", lambda: tmp_path / "site-packages")


def body(system: str, name: str) -> bytes:
    return f"{system} {name}\n".encode()


class Release:
    """Small archives named like the real ones, and a pins.json with their sizes and sums."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        folder.mkdir()
        self.pins = {"release": "v0", "release_url": "https://example.invalid/tag/v0", "systems": {}}
        for system in SYSTEMS:
            entries = {kind: self._zip(system, kind, names[system])
                       for kind, names in (("core", mkpins.CORE_NAMES), ("host", mkpins.HOST_NAMES))}
            entries["testapp"] = self._entry(self._write(f"{system}/testapp.3dsx", body(system, "testapp.3dsx")), [])
            if system == "macos-arm64":
                tar = folder / system / "MoltenVK-macos.tar"
                with tarfile.open(tar, "w") as archive:
                    for name in [*mkpins.MVK_NAMES, "MoltenVK/other.txt"]:
                        info = tarfile.TarInfo(name)
                        info.size = len(body(system, name))
                        archive.addfile(info, io.BytesIO(body(system, name)))
                entries["moltenvk"] = self._entry(tar, mkpins.MVK_NAMES)
            self.pins["systems"][system] = entries

    def _write(self, name: str, data: bytes) -> Path:
        path = self.folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        return path

    def _zip(self, system: str, kind: str, names: list, extra: str = "") -> dict:
        path = self.folder / system / f"{kind}.zip"
        path.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(path, "w") as archive:
            for name in [*names, *([extra] if extra else [])]:
                archive.writestr(name, body(system, name))
        return self._entry(path, names)

    @staticmethod
    def _entry(path: Path, names: list) -> dict:
        data = path.read_bytes()
        return {"url": path.as_uri(), "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "names": list(names)}

    def save(self) -> Path:
        path = self.folder / "pins.json"
        path.write_text(json.dumps(self.pins))
        return path


@pytest.fixture
def release(tmp_path, monkeypatch) -> Release:
    made = Release(tmp_path / "release")
    monkeypatch.setattr(_fetch, "PINS", made.save())
    return made


def tree(folder: Path) -> set:
    """The files below ``folder`` without the stamps of fetch."""
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and not p.name.startswith(".fetched-")}


def expected(system: str) -> set:
    suffix = "dylib" if system == "macos-arm64" else "dll"
    docs = {f"licences/core/{n}" for n in mkpins.CORE_DOCS}
    files = docs | {f"azahar_lazpy_libretro.{suffix}", f"libazhost.{suffix}", "licences/host/LICENSE",
                    "licences/host/SOURCE.md"}
    if system == "macos-arm64":
        return files | {"azhost", "libMoltenVK.dylib", "licences/moltenvk/LICENSE"}
    return files | {"azhost.exe", "licences/host/NOTICES.md"}


@pytest.mark.parametrize("system", SYSTEMS)
def test_good_files_land_with_their_licences(system, release, user):
    lines = []
    assert _fetch.fetch(system, say=lines.append) == user
    assert tree(user) == expected(system)
    suffix = "dylib" if system == "macos-arm64" else "dll"
    assert (user / f"libazhost.{suffix}").read_bytes() == body(system, f"libazhost.{suffix}")
    mac = system == "macos-arm64"               # MoltenVK is fetched for macOS only
    assert "GPL-3.0-or-later" in lines[-2] and "licences" in lines[-2] and ("Apache-2.0" in lines[-2]) is mac
    assert release.pins["release_url"] in lines[-1] and ("KhronosGroup/MoltenVK" in lines[-1]) is mac
    if system == "macos-arm64" and sys.platform != "win32":
        assert os.access(user / "azhost", os.X_OK)
    shutil.rmtree(user)
    errors = []

    def call() -> None:
        try:
            _fetch.fetch(system, testapp=True, say=lambda line: None)
        except Exception as exc:        # a thread's error would be lost: hand it to the test
            errors.append(exc)

    threads = [threading.Thread(target=call) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors and tree(user) == expected(system) | {"testapp.3dsx"}      # and no .tmp- or .part left


def test_wrong_sum_and_cut_download_leave_nothing(release, user):
    core = release.pins["systems"]["macos-arm64"]["core"]
    good = dict(core)
    for change, words in (({"sha256": "0" * 64}, "wrong sha256"), ({"size": core["size"] + 1}, "stopped at")):
        core.update(good, **change)
        release.save()
        with pytest.raises(HostError, match=words) as caught:
            _fetch.fetch("macos-arm64", say=lambda line: None)
        assert core["url"] in str(caught.value) and "\n" not in str(caught.value)
        assert not user.exists()


@pytest.mark.parametrize("extra,words", [("stranger.sh", "stranger.sh"), ("../up.txt", "unsafe path")])
def test_zip_with_a_name_it_does_not_expect_is_refused(extra, words, release, user):
    release.pins["systems"]["macos-arm64"]["core"] = release._zip("macos-arm64", "core", mkpins.CORE_NAMES["macos-arm64"], extra)
    release.save()
    with pytest.raises(HostError, match=words):
        _fetch.fetch("macos-arm64", say=lambda line: None)
    assert not user.exists() and not (user.parent / "up.txt").exists()


def test_second_call_downloads_nothing_unless_asked_or_damaged(release, user, monkeypatch):
    _fetch.fetch("macos-arm64", say=lambda line: None)
    real, asked = _fetch._download, []

    def spy(url, *args):
        asked.append(url.rsplit("/", 1)[-1])
        real(url, *args)

    monkeypatch.setattr(_fetch, "_download", spy)
    _fetch.fetch("macos-arm64", say=lambda line: None)
    assert asked == []
    (user / "libazhost.dylib").write_bytes(b"damaged")
    _fetch.fetch("macos-arm64", say=lambda line: None)
    assert asked == ["host.zip"] and (user / "libazhost.dylib").read_bytes() == body("macos-arm64", "libazhost.dylib")
    asked.clear()
    _fetch.fetch("macos-arm64", force=True, say=lambda line: None)
    assert asked == ["core.zip", "host.zip", "MoltenVK-macos.tar"]


def test_the_command_refuses_a_release_without_linux_files_and_a_checkout(release, user, monkeypatch, capsys, tmp_path):
    assert _cli.main(["fetch"]) == 1                # this tree is a checkout
    assert "tools/fetch.sh" in capsys.readouterr().err
    monkeypatch.setattr(_paths, "repo_root", lambda: tmp_path / "site-packages")
    for platform_name, machine, system in (("darwin", "arm64", "macos-arm64"), ("win32", "AMD64", "windows-x64"),
                                           ("darwin", "x86_64", "other"), ("linux", "aarch64", "other"),
                                           ("linux", "x86_64", "linux-x64")):
        monkeypatch.setattr(sys, "platform", platform_name)
        monkeypatch.setattr(_fetch.platform, "machine", lambda machine=machine: machine)
        assert _fetch.system_name() == system
    assert _cli.main(["fetch"]) == 1                # the last one: linux
    err = capsys.readouterr().err
    assert "no Linux files in this release: build from source" in err and "USING.md section 1" in err
    assert not user.exists()


def test_linux_files_land_and_a_wrong_sum_leaves_nothing(release, user):
    entries = {kind: release._zip("linux-x64", kind, names["linux-x64"])
               for kind, names in (("core", mkpins.CORE_NAMES), ("host", mkpins.HOST_NAMES))}
    release.pins["systems"]["linux-x64"] = entries
    release.save()
    _fetch.fetch("linux-x64", say=lambda line: None)
    docs = {f"licences/core/{n}" for n in mkpins.CORE_DOCS}
    assert tree(user) == docs | {"azahar_lazpy_libretro.so", "libazhost.so", "azhost", "licences/host/LICENSE",
                                 "licences/host/SOURCE.md"}
    if sys.platform != "win32":
        assert os.access(user / "azhost", os.X_OK)
    shutil.rmtree(user)
    entries["core"]["sha256"] = "0" * 64
    release.save()
    with pytest.raises(HostError, match="wrong sha256"):
        _fetch.fetch("linux-x64", say=lambda line: None)
    assert not user.exists()


def test_mkpins_lists_linux_only_with_both_sums():
    text = (REPO / "tools/fetch.sh").read_text(encoding="utf-8")

    def filled(*names: str) -> str:
        out = text
        for name in ("LAZPY_CORE_SHA_LINUX", "LAZPY_HOST_SHA_LINUX"):
            out = re.sub(rf"(?m)^{name}=.*$", f"{name}={'a' * 64 if name in names else 'TBD'}", out)
        return out

    assert "linux-x64" not in mkpins.pins_from_fetch(filled())["systems"]
    both = mkpins.pins_from_fetch(filled("LAZPY_CORE_SHA_LINUX", "LAZPY_HOST_SHA_LINUX"))["systems"]["linux-x64"]
    assert both["core"]["url"].endswith("-linux-x64.zip") and both["host"]["url"].endswith("-linux-x64.zip")
    assert both["core"]["names"][0] == "azahar_lazpy_libretro.so" and set(both) == {"core", "host", "testapp"}
    with pytest.raises(ValueError, match="only one"):
        mkpins.pins_from_fetch(filled("LAZPY_HOST_SHA_LINUX"))


def test_paths_in_and_out_of_a_checkout(user, monkeypatch, tmp_path):
    root = tmp_path / "root"
    monkeypatch.setattr(_paths, "repo_root", lambda: root)
    suffix = _paths.SUFFIX
    assert not _paths.in_checkout()
    assert _paths.core_path() == (user / f"azahar_lazpy_libretro{suffix}").resolve()
    if sys.platform == "darwin":
        assert _paths.mvk_path() == (user / "libMoltenVK.dylib").resolve()
    assert _paths.profile_path() == _paths.DATA / "options-default.txt"
    assert _paths.lazpy_profile() == _paths.DATA / "options-lazpy.txt"
    lines, ok, skipped = _cli._check_boot()
    assert ok and skipped and str(user / "testapp.3dsx") in lines[0]
    user.mkdir(parents=True)
    (user / f"libazhost{suffix}").write_bytes(b"x")
    assert _paths.host_path() == (user / f"libazhost{suffix}").resolve()
    (root / "core").mkdir(parents=True)
    (root / "core" / "PIN").write_text("x")
    for _ in ("core/PIN", "LAZ_ROOT"):
        assert _paths.in_checkout()
        assert _paths.core_path() == (root / "dl" / "lazpy-core" / f"azahar_lazpy_libretro{suffix}").resolve()
        assert _paths.profile_path() == (root / "host" / "options-default.txt").resolve()
        assert _paths.lazpy_profile() is None           # this root has no core/options-lazpy.txt, as before
        (root / "core" / "PIN").unlink(missing_ok=True)
        monkeypatch.setenv("LAZ_ROOT", str(root))
    monkeypatch.setenv("LAZ_CORE", str(tmp_path / "mine"))
    monkeypatch.setenv("LAZ_PROFILE", str(tmp_path / "options"))
    assert _paths.core_path() == (tmp_path / "mine").resolve()
    assert _paths.profile_path() == (tmp_path / "options").resolve()


def test_errors_name_fetch_outside_a_checkout(user, monkeypatch, tmp_path):
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"3DSX")

    def texts() -> list:
        with pytest.raises(HostError) as host:
            _paths.host_path()
        with monkeypatch.context() as patch, pytest.raises(BootError) as core:
            patch.setenv("LAZ_HOST", str(app))      # Emulator looks for the host first: any file will do
            Emulator(app, tmp_path / "work", core=tmp_path / "no-such-core")
        return [str(host.value), str(core.value), _abi._stale()]

    monkeypatch.setattr(_paths, "repo_root", lambda: tmp_path / "root")
    for text in texts():
        assert "python -m libazahar fetch" in text and "fetch.sh" not in text and "make" not in text
    monkeypatch.setenv("LAZ_ROOT", str(tmp_path / "root"))
    host, core, stale = texts()
    assert "build it with make" in host and "fetch.sh --lazpy-core" in core and "fetch.sh --host" in stale


def test_mkpins_check_holds_and_sees_a_difference(tmp_path):
    assert mkpins.check(REPO) == []
    for name in ("tools/fetch.sh", "host/options-default.txt", "core/options-lazpy.txt", "docs/AGENTS.md",
                 *(f"{mkpins.DATA}/{n}" for n in ("pins.json", "options-default.txt", "options-lazpy.txt",
                                                "AGENTS.md"))):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / name, tmp_path / name)
    script = tmp_path / "tools/fetch.sh"
    script.write_text(script.read_text().replace("REL_TAG=v", "REL_TAG=v9", 1))
    (tmp_path / "core/options-lazpy.txt").write_text("changed\n")
    problems = mkpins.check(tmp_path)
    assert len(problems) == 2 and "pins.json differs" in problems[0] and "options-lazpy.txt" in problems[1]


def test_a_file_another_program_holds_open(tmp_path, monkeypatch):
    """Windows refuses the rename then: tried again, and a file with the right sum already there is good."""
    real, refused = os.replace, []

    def held_once(source, dest):
        if not refused:
            refused.append(dest)
            raise PermissionError(13, "held")
        real(source, dest)

    def held(source, dest):
        raise PermissionError(13, "held")

    monkeypatch.setattr(_fetch.time, "sleep", lambda seconds: None)
    source, dest = tmp_path / "new", tmp_path / "there"
    source.write_bytes(b"new")
    dest.write_bytes(b"old")
    good = hashlib.sha256(b"new").hexdigest()
    monkeypatch.setattr(_fetch.os, "replace", held)
    with pytest.raises(PermissionError):
        _fetch._move_in(source, dest, good)
    monkeypatch.setattr(_fetch.os, "replace", held_once)
    _fetch._move_in(source, dest, good)
    assert refused and dest.read_bytes() == b"new"
    source.write_bytes(b"new")
    monkeypatch.setattr(_fetch.os, "replace", held)
    _fetch._move_in(source, dest, good)
