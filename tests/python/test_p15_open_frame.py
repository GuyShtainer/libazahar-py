"""fix15 (findings 1 and 2): a debug stop in frame 1 (0 frames reported) leaves frame 1 open, so its input records are
already in the guest. ``Emulator._held``, ``Holder.held`` and the recipe must count it. Through the CLI and the fake
emulator in its opt-in open-frame mode (``LAZ_FAKE_OPEN=1``, which keeps the guest's held state in ``fake-held.json``)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, List

import pytest

from libazahar.inputs import Buttons
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_recipe import records

A = int(Buttons.A)


@pytest.fixture(autouse=True)
def open_frame_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_OPEN", "1")
    monkeypatch.setenv("LAZ_FAKE_BREAK_AT", "1")


def folder(name: str) -> Path:
    return Path(os.environ["LAZ_LIVE_DIR"]) / name


def guest(name: str) -> dict:
    return json.loads((folder(name) / "fake-held.json").read_text())


def do(cli: Any, name: str, steps: str) -> dict:
    code, reply = cli("live", "do", name, steps, "--embed", "none", "--no-shot")
    assert code == 0, reply
    return reply


def stop_in_frame_one(cli: Any, name: str, steps: str) -> dict:
    assert cli("live", "break", name, "add", "0x1019dc")[0] == 0
    reply = do(cli, name, steps)
    assert reply["stopped_by"] == "breakpoint" and reply["frames"] == 0, reply
    return reply


def resume(cli: Any, name: str, frames: int = 5) -> None:
    code, reply = cli("live", "continue", name, frames)
    assert code == 0 and reply["frames"] == frames, reply


def recipe_rows(name: str) -> List[List[str]]:
    return records(folder(name) / "recipe-1.txt")


def test_a_a_waiting_release_met_by_a_stop_in_frame_one_is_not_forgotten(cli) -> None:
    assert cli("live", "start", "o1", cli.app)[0] == 0
    do(cli, "o1", "hold A 10")
    stop_in_frame_one(cli, "o1", "wait 30")
    assert guest("o1")["buttons"] == 0, "the release went into the guest with frame 1"
    resume(cli, "o1")
    do(cli, "o1", "touch 10 10 4")
    assert guest("o1")["buttons"] == 0, "A stays up: the touch must not fold from a stale 'A down'"
    last = [c for c in json.loads((folder("o1") / "input-calls.json").read_text()) if c[0] == "run"][-1]
    assert not any("Buttons" in item and "A" in item for item in last[1:]), last


def test_b_a_combo_stopped_in_frame_one_is_held_and_up_all_lets_go(cli) -> None:
    assert cli("live", "start", "o2", cli.app)[0] == 0
    stop_in_frame_one(cli, "o2", "combo touch 160 120 keys A 30")
    assert guest("o2")["buttons"] == A and guest("o2")["touch_down"] == 1
    resume(cli, "o2")
    do(cli, "o2", "up all; wait 3")
    assert guest("o2")["buttons"] == 0, "up all must compile to a release: the holder knows A is down"


def test_c_the_next_do_presses_the_same_key_and_stops_in_frame_one(cli) -> None:
    assert cli("live", "start", "o3", cli.app)[0] == 0
    do(cli, "o3", "hold A 10")
    stop_in_frame_one(cli, "o3", "press A 2")
    assert guest("o3")["buttons"] == A, "the later record on frame 1 (the press) wins over the waiting release"
    resume(cli, "o3")
    assert guest("o3")["buttons"] == A, "the key stays down after continue"
    assert [row[1] for row in recipe_rows("o3")] == [str(A)], recipe_rows("o3")     # one record: A from frame 1, never let go


def test_d_the_recipe_has_the_records_of_the_open_frame(cli) -> None:
    assert cli("live", "start", "o4", cli.app)[0] == 0
    stop_in_frame_one(cli, "o4", "combo touch 160 120 keys A 30")
    resume(cli, "o4")
    do(cli, "o4", "up all; wait 3")
    rows = recipe_rows("o4")
    assert rows[0][:2] == ["1", str(A)] and rows[0][4] == "1", rows                  # touch and A from frame 1
    assert [row[1] for row in rows[1:]] == ["0"] and rows[1][0] == "6", rows        # up all after the 5 continued frames
