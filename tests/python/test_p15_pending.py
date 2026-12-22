"""laz-1500: a release that ends a ``do`` lands on frame 1 of the next frame run (exact mode), through the CLI and the
fake-emulator holder; the fake writes every input call to ``input-calls.json``. Fast, no core."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, List

import pytest

from libazahar.inputs import Buttons
from test_live_cli import cli  # noqa: F401  (the fixture)


def calls(name: str) -> List[List[str]]:
    path = Path(os.environ["LAZ_LIVE_DIR"]) / name / "input-calls.json"
    return json.loads(path.read_text()) if path.exists() else []


def do(cli: Any, name: str, steps: str) -> dict:
    code, reply = cli("live", "do", name, steps, "--embed", "none")
    assert code == 0, reply
    return reply


def runs(name: str) -> List[List[str]]:
    return [c for c in calls(name) if c[0] == "run"]


def test_a_a_hold_that_ends_a_do_is_released_by_the_next_run(cli) -> None:
    assert cli("live", "start", "q1", cli.app)[0] == 0
    do(cli, "q1", "hold A 10")
    assert [c[0] for c in calls("q1")] == ["run"], "no set_input: the release waits"
    do(cli, "q1", "wait 3")
    second = runs("q1")[1]
    assert second == ["run", f"1:{Buttons(0)!r}"], second
    assert [c[0] for c in calls("q1")] == ["run", "run"]


def test_b_two_circles_centre_then_the_new_value_on_frame_one(cli) -> None:
    assert cli("live", "start", "q2", cli.app)[0] == 0
    do(cli, "q2", "circle 100 -50 10")
    do(cli, "q2", "circle 200 80 10")
    second = runs("q2")[1]
    assert second[0] == "run" and len(second) >= 3, second
    assert second[1].startswith("1:") and "0" in second[1] and "100" not in second[1]       # the centre first
    assert second[2].startswith("1:") and "200" in second[2] and "80" in second[2]          # the later one wins


def test_c_down_alone_has_no_frames_and_goes_in_at_frame_one(cli) -> None:
    assert cli("live", "start", "q3", cli.app)[0] == 0
    do(cli, "q3", "down B")
    assert calls("q3") == []
    do(cli, "q3", "wait 3")
    assert len(runs("q3")) == 1 and runs("q3")[0][1].startswith("1:") and "B" in runs("q3")[0][1]


@pytest.mark.parametrize("op", ["save-state", "load-state", "reset"])
def test_d_state_and_reset_flush_the_pending_release_first(cli, tmp_path: Path, op: str) -> None:
    assert cli("live", "start", "q4", cli.app)[0] == 0
    state = tmp_path / "s.state"
    if op == "load-state":
        assert cli("live", "save-state", "q4", state, "--embed", "none")[0] == 0
    do(cli, "q4", "hold A 10")
    before = len(calls("q4"))
    args = ["live", op, "q4", *([state] if op != "reset" else []), "--embed", "none"]
    if op == "load-state":
        args.append("--no-show")
    assert cli(*args)[0] == 0
    names = [c[0] for c in calls("q4")][before:]
    assert names[:2] == ["set_input", op.replace("-", "_")], names
    do(cli, "q4", "wait 2")
    assert runs("q4")[-1][1:] == [] or not runs("q4")[-1][1].startswith("1:"), "nothing is pending any more"


def test_e_exact_off_sets_input_at_once_as_before(cli) -> None:
    assert cli("live", "start", "q5", cli.app, "--no-exact")[0] == 0
    do(cli, "q5", "hold A 10")
    assert [c[0] for c in calls("q5")] == ["run", "set_input"]
    do(cli, "q5", "wait 3")
    assert runs("q5")[1][1:] == []


def test_f_a_run_the_emulator_refuses_keeps_the_pending_items(cli) -> None:
    assert cli("live", "start", "q6", cli.app)[0] == 0
    do(cli, "q6", "hold A 10")
    (Path(os.environ["LAZ_LIVE_DIR"]) / "q6" / "argerr").write_text("x")
    code, _ = cli("live", "do", "q6", "wait 3", "--embed", "none")
    assert code != 0
    do(cli, "q6", "wait 3")
    assert runs("q6")[-1][1].startswith("1:"), "the release is still sent"
