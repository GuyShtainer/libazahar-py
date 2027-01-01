"""Phase 46 part 1: the rule of ``speed`` (``_speed``) on made-up numbers. No emulator."""
from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from libazahar import _draws, _scene, _speed, _speed_cli
from libazahar.errors import ArgumentError

OLD = {"draws": 100.0, "vertices": 1000.0, "drawn": 60.0, "to_place": 500, "to_text": 100, "seconds": 1.0,
       "busy0": 1000.0, "busy1": 0.0}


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


def test_busy_ticks_of_each_core() -> None:
    assert keys({"busy0": 1100.0}) == ["busy0"]
    assert keys({"busy0": 1100.0}, {"busy0": 200.0}) == []
    assert keys({"busy1": 500.0}) == ["busy1"]                          # a core that starts to work
    scene = SimpleNamespace(text_frame=None, counts=None, busy=(600, 0, 0, 0), frames=60)
    found = _speed.numbers(scene)
    assert (found["busy0"], found["busy1"]) == (10.0, 0.0)
    printed = _speed.line(found)
    assert "busy ticks per frame on core 0 10" in printed and "core 1" not in printed
    assert "spins or is full" in _speed.line(dict(found, busy0=_speed.FRAME_TICKS))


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


def _draw_row(*textures: tuple, kind: str = "draw") -> SimpleNamespace:
    """A row with ``textures`` as (unit, address) or (unit, address, format)."""
    return SimpleNamespace(kind=kind, textures=tuple(
        _draws.DrawTexture(unit, address, 8, 8, rest[0] if rest else "RGBA8") for unit, address, *rest in textures))


def test_texture_changes_of_a_frame() -> None:
    rows = (_draw_row((0, 0x100)),                              # 1: the first texture of the frame
            _draw_row((0, 0x100)),                              # 0: the same again
            _draw_row((0, 0x200)),                              # 1: another
            _draw_row((0, 0x100)),                              # 1: back to the first
            _draw_row(),                                        # 0: the unit off
            _draw_row((0, 0x100)),                              # 0: on again with what it had
            _draw_row((0, 0x300), (1, 0x400)),                  # 2: two units at once
            _draw_row(kind="fill"),                             # 0
            _draw_row((0, 0x500), kind="copy"),                 # 0: only draws count
            _draw_row((0, 0x300, "A8"), (1, 0x400)))            # 1: only the format differs
    assert _draws.texture_changes(rows) == 6


def _counted(*changes: object, dropped: int = 0) -> SimpleNamespace:
    """A scene of one frame for each number of texture changes."""
    counts = tuple(_scene.Count(3, 12, 0, 0, 3, dropped, value) for value in changes)
    return SimpleNamespace(text_frame=None, counts=counts, busy=None, ended="", drawn_frames=len(counts),
                           total=lambda name: sum(getattr(count, name) for count in counts))


def test_texture_changes_in_the_line_and_the_verdict() -> None:
    now = _speed.numbers(_counted(14, 15))
    assert now["texture_changes"] == 14.5
    assert "texture changes per frame 14.50" in _speed.line(now)
    before = dict(now, texture_changes=10.0)
    assert _speed.more(before, now, {}, {}) == ["texture_changes"]
    old_file = {key: value for key, value in now.items() if key != "texture_changes"}
    assert "texture changes per frame - -> 14.50" in _speed.line(now, old_file)
    assert _speed.more(old_file, now, {}, {}) == []
    assert _speed.numbers(_counted(14, None))["texture_changes"] is None      # not known is not 0


def test_a_full_list_in_the_third_play_marks_the_scene(tmp_path: Path) -> None:
    (tmp_path / "record.json").write_text('{"frame_total": 90}')
    build = SimpleNamespace(state=lambda name: tmp_path / "state",
                            play=lambda name, steps, frames, wait, until: _counted(14, dropped=int(wait == 13)))
    _, found, _ = _speed.measure(build, "place")
    assert found["cut"] == 1
    assert "copies and texture changes are too low" in _speed.line(found)


def _loaded(words: object = 100, pixels: object = 5200, not_followed: object = 0) -> SimpleNamespace:
    """A scene of one frame with these figures of its load."""
    count = _scene.Count(3, 12, 0, 0, 3, 0, 0, words, pixels, not_followed)
    return SimpleNamespace(text_frame=None, counts=(count,), busy=None, ended="", drawn_frames=1,
                           total=lambda name: getattr(count, name))


def test_the_words_and_pixels_of_a_scene() -> None:
    exact = _speed.numbers(_loaded(), pixels=True)
    assert (exact["words"], exact["pixels"]) == (100.0, 5200.0) and not exact.get("marks")
    low = _speed.numbers(_loaded(not_followed=1), pixels=True)
    assert low["marks"] == {"pixels": "at least"}
    assert "pixels filled per frame at least 5200" in _speed.line(low)
    old_core = _speed.numbers(_loaded(None, None, None), pixels=True)
    assert old_core["words"] is None and old_core["pixels"] is None
    assert "command words: needs core lazpy.14" in _speed.line(old_core)
    assert "pixels filled: needs core lazpy.14" in _speed.line(old_core)
    assert "pixels" not in _speed.line(_speed.numbers(_loaded()))      # without --pixels nothing about them
    more = _speed.numbers(_loaded(pixels=9000), pixels=True)
    assert _speed.more(exact, more, {}, {}) == ["pixels"]
    assert _speed.more(exact, dict(more, marks={"pixels": "at least"}), {}, {}) == []      # a marked figure never fails
    assert _speed.more(low, more, {}, {}) == []


def test_a_mark_of_the_third_play_marks_the_scene(tmp_path: Path) -> None:
    (tmp_path / "record.json").write_text('{"frame_total": 90}')
    build = SimpleNamespace(state=lambda name: tmp_path / "state",
                            play=lambda name, steps, frames, wait, until, pixels: _loaded(not_followed=int(wait == 13)))
    _, found, _ = _speed.measure(build, "place", pixels=True)
    assert found["marks"] == {"pixels": "at least"}


@pytest.mark.parametrize("old_pixels, new_pixels, marked", ((100000, None, False), (100000, 900000, True)),
                         ids=("saved-with-pixels-run-without", "now-only-at-least"))
def test_against_names_a_figure_it_did_not_judge(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                                capsys: pytest.CaptureFixture, old_pixels: int,
                                                new_pixels: object, marked: bool) -> None:
    """Exit 0 as before, and one line says which figure was left out."""
    now = dict(_speed.numbers(_loaded()), pixels=new_pixels, **(dict(marks={"pixels": "at least"}) if marked else {}))
    saved = dict(_speed.numbers(_loaded()), pixels=old_pixels, noise={})
    lib = SimpleNamespace(model="new", speedup=False, app=tmp_path / "app.3dsx",
                          status=lambda: [SimpleNamespace(name="place")])
    scene = SimpleNamespace(ended="")
    monkeypatch.setattr(_speed_cli, "StateLibrary", lambda *args, **kwargs: lib)
    monkeypatch.setattr(_speed_cli, "Build", lambda *args: contextlib.nullcontext())
    monkeypatch.setattr(_speed_cli, "_read", lambda path, found: {"scenes": {"place": saved}})
    monkeypatch.setattr(_speed_cli._SUMS, "sha", lambda path: "0" * 64)
    monkeypatch.setattr(_speed_cli._paths, "core_path", lambda: tmp_path / "core")
    monkeypatch.setattr(_speed, "make_states", lambda *args: {})
    monkeypatch.setattr(_speed, "measure", lambda *args, **kwargs: (scene, dict(now), {}))
    parser = argparse.ArgumentParser()
    _speed_cli.add_parser(parser.add_subparsers())
    args = parser.parse_args(["speed", str(tmp_path / "lib.ini"), "--against", str(tmp_path / "old.json")])
    assert _speed_cli.command_speed(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.strip() for line in lines if "not judged" in line] == ["not judged: pixels filled per frame in place"]


def test_speed_says_when_an_elf_gave_no_memory_figure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                                    capsys: pytest.CaptureFixture) -> None:
    lib = SimpleNamespace(model="new", speedup=False, app=tmp_path / "app.3dsx",
                          status=lambda: [SimpleNamespace(name="place")])
    monkeypatch.setattr(_speed_cli, "StateLibrary", lambda *args, **kwargs: lib)
    monkeypatch.setattr(_speed_cli, "Build", lambda *args, **kwargs: contextlib.nullcontext())
    monkeypatch.setattr(_speed_cli._SUMS, "sha", lambda path: "0" * 64)
    monkeypatch.setattr(_speed_cli._paths, "core_path", lambda: tmp_path / "core")
    monkeypatch.setattr(_speed, "make_states", lambda *args: {})
    monkeypatch.setattr(_speed, "measure",
                        lambda *args, **kwargs: (SimpleNamespace(ended="", memory=None), _speed.numbers(_loaded()), {}))
    parser = argparse.ArgumentParser()
    _speed_cli.add_parser(parser.add_subparsers())
    said = []
    for elf in (["--elf", str(tmp_path / "old.elf")], []):
        assert _speed_cli.command_speed(parser.parse_args(["speed", str(tmp_path / "lib.ini"), *elf])) == 0
        said.append([line for line in capsys.readouterr().out.splitlines() if "no memory figures" in line])
    assert len(said[0]) == 1 and "in place" in said[0][0] and "does not belong to this build" in said[0][0]
    assert said[1] == []


def test_every_figure_on_both_sides_is_judged() -> None:
    exact = _speed.numbers(_loaded(), pixels=True)
    assert _speed.not_judged(exact, exact) == []
    assert _speed.not_judged(dict(exact, to_text=9), dict(exact, to_text=None)) == []      # judged: more
