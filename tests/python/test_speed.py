"""Phase 46 part 1: the rule of ``speed`` (``_speed``) on made-up numbers. No emulator."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from libazahar import _speed, _speed_cli
from libazahar.errors import ArgumentError

OLD = {"draws": 100.0, "vertices": 1000.0, "drawn": 60.0, "to_place": 500, "to_text": 100, "seconds": 1.0}


def keys(new: dict, noise: dict = {}, old_noise: dict = {}) -> list:
    return _speed.more(OLD, dict(OLD, **new), old_noise, noise)


def test_over_the_limit_and_over_the_noise() -> None:
    assert keys({"draws": 110.0}) == ["draws"]
    assert keys({"draws": 110.0}, {"draws": 20.0}) == []
    assert keys({"draws": 110.0}, old_noise={"draws": 20.0}) == []
    assert keys({"draws": 104.0}) == []                                 # inside the limit
    assert keys({"draws": 80.0, "vertices": 500.0, "seconds": 9.0}) == []


def test_loading_time_and_frames_drawn() -> None:
    assert keys({"to_text": 130}) == ["to_text"]
    assert keys({"to_text": None}) == ["to_text"]
    assert keys({"to_place": 600}) == ["to_place"]
    assert keys({"drawn": 30.0}) == ["drawn"]                           # fewer is worse


def test_no_draws() -> None:
    flat = {"draws": 0.0, "vertices": 0.0}
    assert "no draws to compare" in _speed.line(flat, flat)
    assert "no draw list" in _speed.line({"draws": None, "to_place": 3})
    assert _speed.more(flat, flat, {}, {}) == []


def test_numbers_of_another_core_or_console_are_refused(tmp_path: Path) -> None:
    now = {"core_sha256": "a", "system": "macos", "model": "new", "frames": 600, "steps": "s", "scenes": {}}
    file = tmp_path / "old.json"
    file.write_text(json.dumps(now))
    assert _speed_cli._read(file, now)["scenes"] == {}
    for key, what in (("core_sha256", "another core"), ("model", "another console")):
        with pytest.raises(ArgumentError, match=what):
            _speed_cli._read(file, dict(now, **{key: "other"}))


def test_noise_is_the_spread_of_the_plays() -> None:
    found = _speed.spread([{"draws": 4.0}, {"draws": 6.0}, {"draws": 5.0}])
    assert found["draws"] == 2.0 and found["to_text"] == 0


def test_the_wait_before_a_play_is_not_noise_of_a_text(tmp_path: Path) -> None:
    (tmp_path / "record.json").write_text('{"frame_total": 90}')
    build = SimpleNamespace(state=lambda name: tmp_path / "state",
                            play=lambda name, steps, frames, wait, until: SimpleNamespace(
                                text_frame=100 - wait, counts=None, ended=""))
    _, found, noise = _speed.measure(build, "place", wait=2)
    assert (found["to_text"], noise["to_text"], found["to_place"]) == (98, 0, 90)
