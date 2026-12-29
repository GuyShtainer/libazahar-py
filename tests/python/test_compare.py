"""Phase 42: the verdict rules (``_compare``) and the pure parts of the scene player, on made-up scenes. No emulator."""
from __future__ import annotations

import dataclasses
from typing import Callable, Sequence

from libazahar import _compare, _scene, _screens


def cells(changed: Sequence[int] = (), by: int = 100, base: int = 60) -> tuple:
    """A picture of one grey, with the ``changed`` cells brighter by ``by``."""
    out = [base * _screens.POINTS] * (_screens.CELLS * 3)
    for index in changed:
        out[index * 3:index * 3 + 3] = [(base + by) * _screens.POINTS] * 3
    return tuple(out)


def look(frame: int = 100, changed: Sequence[int] = (), by: int = 100, digest: str = "a") -> _scene.Look:
    return _scene.Look(frame, (digest,) * _scene.WINDOW, (cells(changed, by),) * _scene.WINDOW)


def scene(*looks: _scene.Look, ended: str = "") -> _scene.Scene:
    return _scene.Scene("app", "s", "c", "macos", "new", 100 * len(looks), 0, 0, tuple(looks), None, None, ended)


def test_equal_by_digest_and_by_cells() -> None:
    assert _compare.look_cells(look(digest="a"), look(digest="a", changed=range(50))) == ()
    assert _compare.look_cells(look(digest="a"), look(digest="b")) == ()
    assert _compare.look_cells(look(digest="a"), look(digest="b", changed=range(3))) == ()


def test_a_change_of_8_cells_is_seen() -> None:
    assert _compare.look_cells(look(), look(digest="b", changed=range(8))) == tuple(range(8))
    assert _compare.look_cells(look(), look(digest="b", changed=range(8), by=8)) == tuple(range(8))
    assert _compare.look_cells(look(), look(digest="b", changed=range(8), by=7)) == ()


def test_cells_that_move_in_one_build_do_not_count() -> None:
    frames = (cells(range(8), by=200),) + (cells(range(8)),) * (_scene.WINDOW - 1)
    moving = _scene.Look(100, ("b",) * _scene.WINDOW, frames)
    assert _compare.look_cells(look(), moving) == ()


def test_piece_needs_two_looks_in_a_row_or_the_last() -> None:
    same, other = look(), look(digest="b", changed=range(8))
    assert _compare.piece_cells(scene(same, same, same), scene(other, same, same)) is None
    assert _compare.piece_cells(scene(same, same, same), scene(other, other, same)) == (0, tuple(range(8)))
    assert _compare.piece_cells(scene(same, same, same), scene(same, same, other)) == (2, tuple(range(8)))
    assert _compare.piece_cells(scene(same), scene(same, ended="guest_exited")) == (1, ())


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


def test_gentle_moves() -> None:
    events = _scene.gentle(3, 300)
    assert events == _scene.gentle(3, 300) != _scene.gentle(4, 300)
    frames = [frame for frame, _ in events]
    assert frames == sorted(frames) and frames[-1] < 300
    assert all(up - down in (12, 20, 50) for down, up in zip(frames[::2], frames[1::2]))


def test_where() -> None:
    assert _compare.where([20 * 5 + 2, 20 * 5 + 7, 240 + 16]) == (
        "top screen, 2 cells, x 40-160, y 100-120; bottom screen, 1 cells, x 0-20, y 20-40")
