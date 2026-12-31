"""The findings of the as-built review of 1.14.0 (docs/reviews/p50-as-built.md), on stand-ins. No emulator."""
from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import shutil
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from libazahar import _compare_cli, _scene, _speed, _speed_cli
from libazahar.errors import ArgumentError
from test_compare import _Build, cells, look, scene

REPO = Path(__file__).resolve().parents[2]


def _tool(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_compare_removes_only_the_work_folder_it_made(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr(_compare_cli, "Build", _Build)
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "letter.txt").write_text("mine")
    _compare_cli._play(_compare_cli._Run([]), [], "old", "new", tmp_path, lambda text: None)
    assert [p.name for p in tmp_path.rglob("*")] == ["work", "letter.txt"]


def test_compare_refuses_a_folder_it_would_write_over(tmp_path: Path) -> None:
    (tmp_path / "report.md").write_text("# My report")
    args = SimpleNamespace(out=str(tmp_path), file=str(tmp_path / "lib.ini"), steps=[], frames=300)
    with pytest.raises(ArgumentError, match="report.md"):
        _compare_cli._out_folder(args)
    assert (tmp_path / "report.md").read_text() == "# My report"


def test_two_steps_files_with_one_name_are_refused(tmp_path: Path) -> None:
    for folder in ("a", "b"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "run.txt").write_text("wait 5")
    args = SimpleNamespace(steps=[str(tmp_path / f / "run.txt") for f in "ab"], frames=300)
    with pytest.raises(ArgumentError, match="one name"):
        _compare_cli._inputs(args)


def test_a_later_play_that_stops_leaves_the_first_scene(tmp_path: Path) -> None:
    (tmp_path / "record.json").write_text('{"frame_total": 90}')
    whole = scene(look(), look())
    stopped = dataclasses.replace(scene(look(digest="b"), ended="guest_exited"))
    plays = iter((whole, whole, stopped))
    build = SimpleNamespace(state=lambda name: tmp_path / "state", play=lambda *a, **k: next(plays))
    found, _, _ = _speed.measure(build, "place")
    assert (found.looks, found.ended) == (whole.looks, "guest_exited")


@pytest.mark.parametrize("moves, says", [
    (432, "all: nothing holds still here, look at the pictures"),
    (240, "all: 0 cells differ at the looks (up to 240 of 432 cells move and were not compared)")])
def test_cells_not_compared_are_said(tmp_path: Path, monkeypatch: Any, moves: int, says: str) -> None:
    def moving(digest: str, base: int) -> _scene.Look:
        frames = tuple(cells(range(moves), by=base + 40 * (i % 2)) for i in range(_scene.WINDOW))
        return _scene.Look(100, (digest,) * _scene.WINDOW, frames)

    monkeypatch.setattr(_compare_cli._SUMS, "sha", lambda path: "0" * 64)
    monkeypatch.setattr(_compare_cli, "_side", lambda folder, *a: folder.mkdir(parents=True))
    piece = _compare_cli._Piece("all", "", 100, None, "all")
    pictures = {96: (b"", b"")}
    piece.old = (scene(moving("a", 0)), {}, {}, pictures)
    piece.new = (scene(moving("b", 90)), {}, {}, pictures)
    run = _compare_cli._Run([piece], shifts={"all": 0})
    _compare_cli._look(run, piece, tmp_path)
    lib = SimpleNamespace(app=Path("app.3dsx"), model="new")
    _compare_cli._report(run, lib, lib, [], tmp_path)
    text = (tmp_path / "report.md").read_text()
    assert says in text and ("0 cells" in text) == (moves < 432)
    assert "places/all/side.png" in text


class _Rows(list):
    dropped = 52


def test_a_full_draw_list_is_not_fine(tmp_path: Path, monkeypatch: Any) -> None:
    rows = _Rows([SimpleNamespace(kind="draw", vertices=3, textures=())] * 2048)
    counted = dataclasses.replace(scene(look()), counts=(_scene._count(rows),))

    class Build:
        def __init__(self, *a: Any) -> None: pass
        def __enter__(self) -> "Build": return self
        def __exit__(self, *a: Any) -> None: pass
        def state(self, name: str) -> Path: return tmp_path / "state"
        def play(self, *a: Any, **k: Any) -> _scene.Scene: return counted

    (tmp_path / "record.json").write_text('{"frame_total": 90}')
    lib = SimpleNamespace(app=tmp_path / "app", model="new", speedup=False)
    monkeypatch.setattr(_speed_cli, "StateLibrary", lambda *a, **k: lib)
    monkeypatch.setattr(_speed_cli, "Build", Build)
    monkeypatch.setattr(_speed_cli, "_SUMS", SimpleNamespace(sha=lambda path: "s"))
    monkeypatch.setattr(_speed_cli._paths, "core_path", lambda: tmp_path)
    monkeypatch.setattr(_speed, "make_states", lambda *a: {})
    said: list = []
    args = SimpleNamespace(file=str(tmp_path / "lib.ini"), app=None, model=None, speedup=False, steps=None, frames=1, limit=5.0,
                           names=["heavy"], save=str(tmp_path / "n.json"), against=None)
    assert _speed_cli._speed_of(args, said.append) == 0
    args.against, args.save = args.save, None
    assert _speed_cli._speed_of(args, said.append) == 1
    text = "\n".join(said)
    assert "draw list full" in text and "cannot tell for heavy" in text


def test_pins_of_a_release_that_is_not_public_yet(tmp_path: Path, monkeypatch: Any) -> None:
    mkpins = _tool("mkpins")
    staged = tmp_path / "v9"
    staged.mkdir()
    (staged / "a.zip").write_bytes(b"abc")
    monkeypatch.setattr(mkpins, "size_of", lambda url: pytest.fail(f"asked the server for {url}"))
    url = f"{mkpins.RELEASES}/download/v9/a.zip"
    monkeypatch.setattr(mkpins, "pins_from_fetch", lambda text: {"systems": {"x": {"core": {
        "url": url, "sha256": hashlib.sha256(b"abc").hexdigest()}}}})
    for name in ("tools/fetch.sh", "host/options-default.txt", "core/options-lazpy.txt", "docs/AGENTS.md"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text("")
    mkpins.write(tmp_path, staged)
    assert '"size": 3' in (tmp_path / mkpins.DATA / "pins.json").read_text()


@pytest.mark.skipif(sys.version_info < (3, 10), reason="release_check.py needs Python 3.10")
def test_a_file_called_attested_is_verified(tmp_path: Path, monkeypatch: Any) -> None:
    check = _tool("release_check")
    commit = "a" * 40
    with zipfile.ZipFile(tmp_path / "host.zip", "w") as archive:
        archive.writestr("SOURCE.md", f"Built at repository commit {commit} of the repo.")
    (tmp_path / "SOURCE.md").write_text(
        "# SOURCE\n\n## `host.zip`\n\nBuilt by the `host-bin` workflow and attested there.\n\n"
        "## `mac.zip`\n\nBuilt on a Mac; it has no attestation.\n")
    asked: list = []
    monkeypatch.setenv("LAZ_GH", "gh-stand-in")
    monkeypatch.setattr(check, "run", lambda cmd: asked.append(cmd) or SimpleNamespace(
        returncode=1, stderr=b"no attestation found\n"))
    assert check.attest_findings(tmp_path) == [("FAIL", "host.zip: gh attestation verify failed: no attestation found")]
    assert len(asked) == 1 and asked[0][0] == "gh-stand-in" and commit in asked[0]
