"""Phase 60, the Python side that needs no emulator: the ``set`` pairs of the keyboard and the card, what a recipe
keeps of them, the live verbs' pairs and ``hot --against`` (row H3 of the phase plan)."""
from __future__ import annotations

import argparse
from typing import Any, Dict

import pytest

from libazahar import _abi, _hot, _hot_cli, _keyboard, _pace, _settings, live
from libazahar._live_recipe import kept_values
from libazahar.errors import ArgumentError


@pytest.mark.parametrize("text", ["RED", "", "a=b:c", "two\nlines", '"quoted"', " spaced "])
def test_an_answer_of_any_text_comes_back_from_its_pair(text: str) -> None:
    setting = _settings.parse(f"answer:{_settings.answer_name(text)}=middle")
    assert (setting.key, setting.name, setting.value) == ("answer", text, "middle")
    assert "\n" not in setting.pair


def test_the_card_pairs_and_the_live_verb_that_writes_them() -> None:
    def pair(kind: str, after: Any = None, code: Any = None) -> str:
        return live._sd_fault_pair(argparse.Namespace(kind=kind, after=after, code=code))

    assert _settings.parse(pair("write", after=5)).value == ("write", 5, None)
    assert _settings.parse(pair("full", code=0xC86044D2)).value == ("full", 0, 0xC86044D2)
    assert _settings.parse(pair("off")).value == (None, 0, None)
    assert _settings.parse("sd-fault=write:0:failed").value == ("write", 0, None, True)
    assert _settings.parse("sd-fault=write:4:0xC8804465:failed").value == ("write", 4, 0xC8804465, True)
    with pytest.raises(ArgumentError):
        _settings.parse("sd-fault=full:0:failed")
    for bad in ("sd-fault=half", "sd-fault=off:1", "keyboard=off", "answer:x=yes"):
        with pytest.raises(ArgumentError):
            _settings.parse(bad)
    with pytest.raises(ArgumentError):
        pair("off", after=1)


def test_a_recipe_leaves_the_line_and_the_card_to_the_emulator() -> None:
    comments = [f"# set-at: {line}" for line in ("3 answer:RED=ok", "4 keyboard=clear", "5 sd-fault=full:9", "6 slider=1")]
    assert kept_values(comments, 100) == ["slider=1"]


def _saved(frames: int, ticks: Dict[str, float], **other: Any) -> Dict[str, Any]:
    """A saved file whose ``ticks`` are parts of one frame."""
    rows = [{"function": name, "core": 0, "thread": 1, "ticks": round(part * _pace.TICKS_PER_FRAME * frames)}
            for name, part in ticks.items()]
    return {"format": 1, "times": [], "model": "new", "clock": 268, "frames": frames, "rows": rows, **other}


def test_h3_against_lists_what_changed_in_ticks_a_frame_and_refuses_a_mix() -> None:
    old = _saved(100, {"mix": 0.10, "gone": 0.05, "tiny": 0.001, "same": 0.20})
    new = _saved(200, {"mix": 0.20, "fresh": 0.03, "tiny": 0.003, "same": 0.20})
    text, worse = _hot_cli.compare(old, new)
    lines = {line.split()[0]: line for line in text.split("\n")[1:-1]}
    assert worse and list(lines)[:3] == ["mix", "fresh", "gone"], text
    assert lines["fresh"].endswith("new") and lines["gone"].endswith("gone") and "tiny" not in lines, text
    assert "smaller changes (1): +8,962" in text and "same" not in lines, text
    # half the ticks in all, so a smaller share of everything, and nothing slower
    text, worse = _hot_cli.compare(_saved(1, {"mix": 0.4, "rest": 0.4}), _saved(1, {"mix": 0.2, "rest": 0.1}))
    assert not worse, text
    for key, value in (("times", ["sd"]), ("model", "old"), ("clock", 804), ("format", 2)):
        with pytest.raises(ArgumentError):
            _hot_cli._refuse_a_mix(_saved(1, {}, **{key: value}), _saved(1, {}), "old.json")


def test_a_password_is_not_in_asked() -> None:
    row = _abi.KeyboardRow(password_mode=1, initial=b"ab", text=b"hunter2")
    asked = _keyboard.asked_from(bytes(row))
    assert (asked.text, asked.initial) == ("*******", "**")
    assert _keyboard.asked_from(bytes(_abi.KeyboardRow(text=b"RED"))).text == "RED"


def test_hot_puts_what_no_row_holds_in_a_last_line() -> None:
    found = _hot.spots([(8, 1, 0, 60)], 1, lambda address: "work", 100)
    assert [(s.function, s.core, s.thread, s.ticks) for s in found] == [("work", 0, 1, 60), ("(not booked)", -1, -1, 40)]
    assert [s.function for s in _hot.spots([(8, 1, 0, 60)], 1, lambda address: "work", 60)] == ["work"]
    assert _hot.table_text(found).split("\n")[2].split()[-2:] == ["-", "-"]
