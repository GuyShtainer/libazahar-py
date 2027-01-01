"""Phase 67: the one sentence beside every count and speed that ``speed``, ``compare`` and ``hot`` print. No emulator."""
from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from libazahar import _compare_cli, _hot, _hot_cli, _speed, _speed_cli

SENTENCE = "Counted in the emulator, not speed on a real 3DS."       # written out: the constant must not move
OLD_SPEED_NOTE = "Work in the emulator, not speed on a real 3DS."    # what files saved before carry
OLD_HOT_NOTE = "this is emulated time, not console time"
NUMBERS = {"draws": 1.0, "vertices": 3.0, "busy0": 10.0, "busy1": 0.0}


def _parser(module: object) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="libazahar")
    module.add_parser(parser.add_subparsers())
    return parser


@pytest.mark.parametrize("module, verb", ((_speed_cli, "speed"), (_hot_cli, "hot")), ids=("speed", "hot"))
def test_the_help_of_a_verb_says_it(module: object, verb: str, capsys: pytest.CaptureFixture) -> None:
    with pytest.raises(SystemExit):
        _parser(module).parse_args([verb, "--help"])
    assert SENTENCE in " ".join(capsys.readouterr().out.split())


def test_speed_prints_it_saves_it_and_reads_a_file_saved_before(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    lib = SimpleNamespace(model="new", speedup=False, app=tmp_path / "app.3dsx",
                          status=lambda: [SimpleNamespace(name="place")])
    scene = SimpleNamespace(ended="")
    monkeypatch.setattr(_speed_cli, "StateLibrary", lambda *args, **kwargs: lib)
    monkeypatch.setattr(_speed_cli, "Build", lambda *args: contextlib.nullcontext())
    monkeypatch.setattr(_speed_cli._SUMS, "sha", lambda path: "0" * 64)
    monkeypatch.setattr(_speed_cli._paths, "core_path", lambda: tmp_path / "core")
    monkeypatch.setattr(_speed, "make_states", lambda *args: {})
    monkeypatch.setattr(_speed, "measure", lambda *args, **kwargs: (scene, dict(NUMBERS), {}))
    ini, new, old = str(tmp_path / "lib.ini"), tmp_path / "new.json", tmp_path / "old.json"
    assert _speed_cli.command_speed(_parser(_speed_cli).parse_args(["speed", ini, "--save", str(new)])) == 0
    assert SENTENCE in capsys.readouterr().out.splitlines()
    saved = json.loads(new.read_text())
    assert saved["note"] == SENTENCE
    old.write_text(json.dumps(dict(saved, note=OLD_SPEED_NOTE)))
    assert _speed_cli.command_speed(_parser(_speed_cli).parse_args(["speed", ini, "--against", str(old)])) == 0


def test_the_report_of_compare_says_it(tmp_path: Path) -> None:
    library = SimpleNamespace(app=tmp_path / "app.3dsx", model="new")
    library.app.write_bytes(b"app")
    _compare_cli._report(SimpleNamespace(pieces=[], problems=[]), library, library, [], tmp_path)
    assert f"Work numbers: {SENTENCE}" in (tmp_path / "report.md").read_text().splitlines()


def test_hot_says_it_under_its_table_and_its_changes_and_in_its_file(tmp_path: Path) -> None:
    assert _hot.table_text([]).splitlines()[-1] == SENTENCE
    emu = SimpleNamespace(_times=(), model="new", _speedup=False, _hot_frames=1)
    hot = _hot.Hot(emu)
    hot.spots = lambda: [_hot.Spot("f", 0, 1, 10, 10.0, 0.0)]
    hot.save(tmp_path / "new.json")
    saved = json.loads((tmp_path / "new.json").read_text())
    assert saved["note"] == SENTENCE
    (tmp_path / "old.json").write_text(json.dumps(dict(saved, note=OLD_HOT_NOTE)))
    old = _hot_cli._read(tmp_path / "old.json")
    _hot_cli._refuse_a_mix(old, saved, "old.json")
    text, worse = _hot_cli.compare(old, saved)
    assert text.splitlines()[-1] == SENTENCE and not worse
