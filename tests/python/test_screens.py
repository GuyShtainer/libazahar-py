"""The screen rule (``libazahar._screens``) on made-up pictures: no emulator.

``LAZ_TEST_PLANT_RED=1`` counts moving cells as still ones; the tests must then fail.
"""
from __future__ import annotations

import os
import random

import pytest

from libazahar import _screens
from libazahar.errors import ArgumentError

WIDTHS = (400, 320)


@pytest.fixture(autouse=True)
def _planted_fault(monkeypatch):
    if os.environ.get("LAZ_TEST_PLANT_RED") == "1":
        monkeypatch.setattr(_screens, "still", lambda look: [True] * _screens.CELLS)


def blank():
    return [bytearray(bytes((60, 60, 60, 255)) * (400 * 240)), bytearray(bytes((90, 90, 90, 255)) * (320 * 240))]


def box(screens, which, col, row, wide, high, value):
    """Fill cells (col, row) .. of screen ``which`` with the grey ``value``."""
    width = WIDTHS[which]
    line = bytes((value, value, value, 255)) * (wide * 20)
    for y in range(row * 20, (row + high) * 20):
        at = (y * width + col * 20) * 4
        screens[which][at:at + len(line)] = line


def noise(screens, which, cols, rows, seed):
    """A grey of its own, new for every seed, in each of the first ``cols`` x ``rows`` cells."""
    rnd = random.Random(seed)
    for row in range(rows):
        for col in range(cols):
            box(screens, which, col, row, 1, 1, rnd.randrange(256))


def look_of(draw, start=0):
    return _screens.Look(tuple(_screens.cells(*draw(start + i)) for i in range(3)))


def counter(t):
    """A counter and a blinking cursor."""
    s = blank()
    box(s, 0, 1, 1, 2, 1, t * 97 % 256)
    box(s, 1, 5, 5, 1, 1, 255 if t % 2 else 0)
    return s


def corner(t):
    """A moving picture on 80 cells (19 %) of the top screen."""
    s = blank()
    noise(s, 0, 10, 8, t)
    return s


def menu(t):
    """64 cells (15 %) of another picture over the counter's background."""
    s = counter(t)
    box(s, 1, 4, 2, 8, 8, 220)
    return s


def all_noise(t):
    s = blank()
    noise(s, 0, 20, 12, 1000 + t)
    noise(s, 1, 16, 12, 5000 + t)
    return s


def test_cells_are_the_mean_of_the_sample_points():
    s = blank()
    box(s, 0, 19, 11, 1, 1, 200)          # the last cell of the top screen
    box(s, 1, 0, 0, 1, 1, 10)             # the first of the bottom one
    got = _screens.cells(bytes(s[0]), s[1])
    assert len(got) == _screens.CELLS * 3
    assert got[239 * 3:239 * 3 + 3] == (200 * 16,) * 3
    assert got[240 * 3:240 * 3 + 3] == (10 * 16,) * 3
    assert got[:3] == (60 * 16,) * 3


def test_cells_takes_a_numpy_screen():
    numpy = pytest.importorskip("numpy")
    s = counter(3)
    arrays = [numpy.frombuffer(bytes(b), dtype=numpy.uint8).reshape(240, w, 4) for b, w in zip(s, WIDTHS)]
    assert _screens.cells(*arrays) == _screens.cells(*s)


def test_cells_refuses_a_wrong_size():
    top, bottom = blank()
    with pytest.raises(ArgumentError):
        _screens.cells(bottom, bottom)


def test_colour_apart_is_more_than_32():
    a = _screens.cells(*blank())
    s = blank()
    box(s, 0, 0, 0, 1, 1, 92)             # 32 from 60: not yet
    box(s, 0, 1, 0, 1, 1, 93)
    assert _screens.differ(a, _screens.cells(*s))[:3] == [False, True, False]


def test_counter_and_moving_corner_are_the_same_screen():
    first = look_of(counter)
    assert _screens.same(first, look_of(counter, 100))
    assert not _screens.unknown(look_of(counter, 100), [first])
    assert _screens.same(look_of(corner), look_of(corner, 100))
    assert not _screens.busy(look_of(corner))


def test_another_menu_is_new():
    first = look_of(counter)
    other = look_of(menu)
    assert not _screens.same(first, other)
    assert _screens.confirmed(other, look_of(menu, 60), [first])
    assert not _screens.confirmed(other, look_of(counter, 60), [])     # a fade: the second look is something else
    assert not _screens.confirmed(other, look_of(menu, 60), [other])


def test_noise_is_busy_and_never_new():
    loud = look_of(all_noise)
    assert _screens.busy(loud)
    assert not _screens.unknown(loud, [])
