"""``live recipe`` against the fake-emulator holder (fast, no core): the trimmed script and the replay command."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from test_live_cli import cli  # noqa: F401  (the fixture)


def records(path: Path) -> list:
    return [line.split() for line in path.read_text().splitlines() if line and not line.startswith("#")]


def session(cli: Any, name: str, *start_args: Any, steps: str = "press A 3; hold B 5") -> Path:
    """Start ``name``, run ``steps``; returns the session's folder."""
    code, ready = cli("live", "start", name, cli.app, *start_args)
    assert code == 0, ready
    code, done = cli("live", "do", name, steps, "--embed", "none")
    assert code == 0, done
    return Path(os.environ["LAZ_LIVE_DIR"]) / name


def test_do_gives_t9_trimmed_and_the_command(cli, tmp_path) -> None:
    folder = session(cli, "r1")
    code, reply = cli("live", "recipe", "r1")
    assert code == 0 and reply["ok"] and reply["op"] == "recipe" and reply["segment"] == 1 and reply["frames"] == 9
    trimmed = Path(reply["path"])
    assert trimmed == folder / "recipe-1-T9.txt"
    assert max(int(r[0]) for r in records(trimmed)) <= 9
    assert max(int(r[0]) for r in records(folder / "recipe-1.txt")) == 10      # the trailing release
    argv = reply["command"]
    assert argv[:4] == ["python", "-m", "libazahar", "run"] and argv[4] == str(cli.app.resolve())
    assert argv[argv.index("--frames") + 1] == "9" and argv[argv.index("--shot") + 1] == "9"
    assert "--exact-inputs" in argv and "--stop-on-fault" in argv and argv[argv.index("--inputs") + 1] == str(trimmed)
    assert "--state" not in argv and "--sd-seed" not in argv
    assert reply["command_text"].startswith("python -m libazahar run ") and reply["caveats"]


def test_first_segment_carries_the_sd_flags(cli, tmp_path) -> None:
    seed = tmp_path / "seed"
    seed.mkdir()
    (seed / "a.txt").write_text("a")
    big, small = tmp_path / "big.bin", tmp_path / "small.bin"
    big.write_bytes(b"b" * 10)
    small.write_bytes(b"c")
    session(cli, "r2", "--sd-seed", seed, "--sd-link", f"{big}=g/big.bin", "--sd-file", f"{small}=s.bin")
    code, reply = cli("live", "recipe", "r2")
    argv = reply["command"]
    assert code == 0 and argv[argv.index("--sd-seed") + 1] == str(seed.resolve())
    assert argv[argv.index("--sd-link") + 1] == f"{big.resolve()}=g/big.bin"
    assert argv[argv.index("--sd-file") + 1] == f"{small.resolve()}=s.bin"


def test_save_state_adds_the_drain_note(cli, tmp_path) -> None:
    session(cli, "r3")
    code, saved = cli("live", "save-state", "r3", tmp_path / "p.state", "--embed", "none")
    assert code == 0
    code, reply = cli("live", "recipe", "r3")
    assert code == 0 and any("drain" in c for c in reply["caveats"]) and len(reply["caveats"]) >= 2
    assert "drain frames" in Path(reply["path"]).read_text()


def test_after_load_state_the_default_is_segment_2(cli, tmp_path) -> None:
    seed = tmp_path / "seed"
    seed.mkdir()
    state = tmp_path / "p.state"
    session(cli, "r4", "--sd-seed", seed)
    assert cli("live", "save-state", "r4", state, "--embed", "none")[0] == 0
    code, loaded = cli("live", "load-state", "r4", state, "--embed", "none")
    assert code == 0
    assert cli("live", "do", "r4", "press A 4; wait 10", "--embed", "none")[0] == 0
    code, reply = cli("live", "recipe", "r4")
    argv = reply["command"]
    assert code == 0 and reply["segment"] == 2 and argv[argv.index("--state") + 1] == str(state)
    assert "--sd-seed" not in argv and "--sd-link" not in argv and "--sd-file" not in argv
    code, first = cli("live", "recipe", "r4", "--segment", 1)
    assert code == 0 and first["segment"] == 1 and "--sd-seed" in first["command"] and "--state" not in first["command"]


def test_works_after_stop_clean_and_on_the_ended_name(cli, tmp_path) -> None:
    session(cli, "r5")
    code, stopped = cli("live", "stop", "r5")
    assert code == 0
    assert cli("live", "recipe", "r5")[0] == 0
    session(cli, "r5")                                 # a second start of the same name retires the first
    code, listing = cli("live", "list", "--all")
    ended = [r["name"] for r in listing["sessions"] if r["name"].startswith("_ended/r5-")]
    assert ended
    code, reply = cli("live", "recipe", ended[0])
    assert code == 0 and reply["session"] == ended[0] and reply["frames"] == 9
    cli("live", "stop", "r5")
    assert cli("live", "clean")[0] == 0                # keeps only recipe-*.txt and end.json
    code, after = cli("live", "recipe", ended[0])
    assert code == 0 and after["frames"] == 9


def test_errors_and_out(cli, tmp_path) -> None:
    code, gone = cli("live", "recipe", "nobody")
    assert code == 14 and gone["error"]["class"] == "SessionNotFound"
    session(cli, "r6")
    code, bad = cli("live", "recipe", "r6", "--segment", 9)
    assert code == 2 and bad["error"]["class"] == "ArgumentError"
    code, bad = cli("live", "recipe", "_ended/not a name")
    assert code == 2
    target = tmp_path / "elsewhere" / "mine.txt"
    target.parent.mkdir()
    code, reply = cli("live", "recipe", "r6", "--out", target)
    assert code == 0 and Path(reply["path"]) == target.resolve() and target.is_file()
    assert reply["command"][reply["command"].index("--inputs") + 1] == str(target.resolve())


def test_a_segment_with_no_frames_is_exit_2(cli, tmp_path) -> None:
    code, _ = cli("live", "start", "r7", cli.app)
    assert code == 0
    code, bad = cli("live", "recipe", "r7")
    assert code == 2 and "ran no frames" in bad["error"]["message"]


def test_cstick_step_gives_nine_field_records_and_the_same_held_stick_per_frame(cli, tmp_path) -> None:
    from array import array
    from libazahar import _cli
    from libazahar.inputs import Held, fold
    folder = session(cli, "r8", steps="press A 2; cstick 1000 -500 4; wait 3")
    text = (folder / "recipe-1.txt").read_text()
    rows = [line.split() for line in text.splitlines() if line and not line.startswith("#")]
    assert [len(r) for r in rows] == [7, 7, 9, 9]                # the press, its release, the stick on, the stick off
    assert rows[2][-2:] == ["1000", "-500"] and rows[3][-2:] == ["0", "0"]
    pairs = _cli.parse_script(folder / "recipe-1.txt")
    records, _ = fold(pairs, 11, Held())
    changes = {records[i]: (records[i + 7], records[i + 8]) for i in range(0, len(records), 9)}
    held, per_frame = (0, 0), {}
    for frame in range(1, 12):                                   # the stick the replay holds on each frame
        held = changes.get(frame, held)
        per_frame[frame] = held
    assert per_frame[3] == (0, 0) and per_frame[4] == per_frame[7] == (1000, -500) and per_frame[8] == (0, 0)


def test_a_session_without_a_cstick_keeps_seven_field_records(cli, tmp_path) -> None:
    folder = session(cli, "r9")
    assert {len(r) for r in records(folder / "recipe-1.txt")} == {7}
