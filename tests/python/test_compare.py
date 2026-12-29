"""Phase 42: what ``compare`` finds and lists (``_compare``, ``_compare_cli``), on made-up scenes. No emulator."""
from __future__ import annotations

import dataclasses
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Sequence

from libazahar import _compare, _compare_cli, _scene, _screens


def cells(changed: Sequence[int] = (), by: int = 100, base: int = 60) -> tuple:
    """A picture of one grey, with the ``changed`` cells brighter by ``by``."""
    out = [base * _screens.POINTS] * (_screens.CELLS * 3)
    for index in changed:
        out[index * 3:index * 3 + 3] = [(base + by) * _screens.POINTS] * 3
    return tuple(out)


def look(frame: int = 100, changed: Sequence[int] = (), by: int = 100, digest: str = "a") -> _scene.Look:
    return _scene.Look(frame, (digest,) * _scene.WINDOW, (cells(changed, by),) * _scene.WINDOW)


def scene(*looks: _scene.Look, ended: str = "") -> _scene.Scene:
    return _scene.Scene("app", "s", "c", "macos", "new", 100 * len(looks), 0, tuple(looks), None, None, ended)


def test_equal_by_digest_and_by_cells() -> None:
    assert _compare.look_cells(look(digest="a"), look(digest="a", changed=range(50))) == ()
    assert _compare.look_cells(look(digest="a"), look(digest="b")) == ()


def test_a_change_of_8_cells_is_seen() -> None:
    assert _compare.look_cells(look(), look(digest="b", changed=range(8))) == tuple(range(8))
    assert _compare.look_cells(look(), look(digest="b", changed=range(8), by=8)) == tuple(range(8))
    assert _compare.look_cells(look(), look(digest="b", changed=range(8), by=7)) == ()


def test_cells_that_move_in_one_build_do_not_count() -> None:
    frames = (cells(range(8), by=200),) + (cells(range(8)),) * (_scene.WINDOW - 1)
    moving = _scene.Look(100, ("b",) * _scene.WINDOW, frames)
    assert _compare.look_cells(look(), moving) == ()


def test_the_look_with_most_cells() -> None:
    same, few, many = look(), look(digest="b", changed=range(2)), look(digest="c", changed=range(8))
    assert _compare.most(scene(same, same, same), scene(few, many, same)) == (1, tuple(range(8)))
    assert _compare.most(scene(same, same), scene(same, same)) == (1, ())


def _strip(shade: Callable[[int], int], late: int) -> _scene.Look:
    """START_FRAMES frames of a picture that changes every 4 frames, ``late`` frames behind."""
    values = [shade(max(t - late, 0) // 4) for t in range(_compare.START_FRAMES)]
    return _scene.Look(_compare.START_FRAMES, tuple(str(v) for v in values),
                       tuple(cells(range(432), by=v) for v in values))


def test_start_shift() -> None:
    shade = lambda step: (step * 37) % 190
    for late in (7, -7):
        assert _compare.start_shift(_strip(shade, 0), _strip(shade, late)) == late
    static = look()
    static = dataclasses.replace(static, digests=("a",) * 90, cells=(cells(),) * 90)
    assert _compare.start_shift(static, static) == 0


def test_first_frame() -> None:
    old = dataclasses.replace(look(), digests=("a",) * 100, cells=(cells(),) * 100)
    new = dataclasses.replace(old, digests=("a",) * 40 + ("b",) * 60,
                              cells=(cells(),) * 40 + (cells(range(8)),) * 60)
    assert _compare.first_frame(old, new) == 41 and _compare.first_frame(old, old) is None


def test_a_start_that_does_not_fit() -> None:
    old = dataclasses.replace(look(), digests=("a",) * 90, cells=(cells(),) * 90)
    new = dataclasses.replace(look(), digests=("b",) * 90, cells=(cells(range(60)),) * 90)
    assert _compare.start_shift(old, new) is None


def test_where() -> None:
    assert _compare.where([20 * 5 + 2, 20 * 5 + 7, 240 + 16]) == (
        "top screen, 2 cells, x 40-160, y 100-120; bottom screen, 1 cells, x 0-20, y 20-40")


def _shade(step: int) -> int:
    return (step * 37) % 190


class _Build:
    """A stand-in for ``_scene.Build``: the start of each place as the two builds would show it."""

    LATE = {("new", "late"): 7, ("old", "early"): 7}

    def __init__(self, lib: str, work: Path) -> None:
        self.side = lib

    def __enter__(self) -> "_Build":
        return self

    def __exit__(self, *exc: Any) -> None:
        pass

    def play(self, place: str, **options: Any) -> SimpleNamespace:
        if place == "far":                              # a still picture, other in the newer build
            found = cells(range(60) if self.side == "new" else ())
            start = dataclasses.replace(look(), digests=(self.side,) * 90, cells=(found,) * 90)
        else:
            start = _strip(_shade, self.LATE.get((self.side, place), 0))
        options["on_picture"](90, b"", b"")
        return SimpleNamespace(looks=(start,), ended="")


def test_start_fit_waits_and_no_fit_is_not_played(tmp_path: Path, monkeypatch: Any) -> None:
    waits: list = []

    def measure(build: _Build, piece: Any, wait: int) -> tuple:
        waits.append((build.side, piece.place, wait))
        return scene(look()), {}, {}, {}

    monkeypatch.setattr(_compare_cli, "Build", _Build)
    monkeypatch.setattr(_compare_cli, "_measure", measure)
    monkeypatch.setattr(_compare_cli, "_side", lambda *a: None)
    monkeypatch.setattr(_compare_cli, "_look", lambda *a: None)
    places = ["late", "early", "far"]
    run = _compare_cli._Run([_compare_cli._Piece(p, "", 300, None, p) for p in places])
    _compare_cli._play(run, places, "old", "new", tmp_path, lambda text: None)
    assert waits == [("new", "late", 7), ("new", "early", 0), ("old", "late", 0), ("old", "early", 7)]
    assert len(run.problems) == 1 and run.problems[0].startswith("far: no start fit")


def test_report_lists_the_most_cells_first_and_gives_no_verdict(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr(_compare_cli._SUMS, "sha", lambda path: "0" * 64)
    lib = SimpleNamespace(app=Path("app.3dsx"), model="new")
    pieces = []
    for name, found in (("none", 0), ("small", 3), ("big", 9)):
        piece = _compare_cli._Piece(name, "", 300, None, name, cells=tuple(range(found)), at=96, first=1)
        piece.old = piece.new = (scene(look()), {"draws": 4.0}, {}, {})
        pieces.append(piece)
    run = _compare_cli._Run(pieces, ["far: no start fit"])
    _compare_cli._report(run, lib, lib, ["more"], tmp_path)
    text = (tmp_path / "report.md").read_text()
    assert text.startswith("# Look at these")
    assert text.index("1. big: 9 cells") < text.index("2. small: 3 cells") < text.index("3. none: 0 cells")
    assert "- far: no start fit" in text and "Left out by --max-places: more." in text
    assert "Only these places were looked at" in text
    assert not any(words in text.lower() for words in ("nothing changed", "is wrong", "no difference"))
