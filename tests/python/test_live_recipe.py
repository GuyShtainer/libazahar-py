"""``live recipe`` against the fake-emulator holder (fast, no core): the trimmed script and the replay command."""
from __future__ import annotations

import functools
import json
import operator
import os
import time
from pathlib import Path
from typing import Any

from libazahar.inputs import Buttons
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_p26_live_verbs import flags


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
    changes = {records[i]: (records[i + 7], records[i + 8]) for i in range(0, len(records), 15)}
    held, per_frame = (0, 0), {}
    for frame in range(1, 12):                                   # the stick the replay holds on each frame
        held = changes.get(frame, held)
        per_frame[frame] = held
    assert per_frame[3] == (0, 0) and per_frame[4] == per_frame[7] == (1000, -500) and per_frame[8] == (0, 0)


def test_combo_step_gives_nine_field_records_at_f_and_f_plus_n(cli, tmp_path) -> None:
    folder = session(cli, "r8c", steps="wait 2; combo touch 160 120 cstick 1000 -500 keys A 3; wait 1")
    rows = records(folder / "recipe-1.txt")
    assert [(r[0], len(r)) for r in rows] == [("3", 9), ("6", 9)]
    assert rows[0][1:] == ["1", "160", "120", "1", "0", "0", "1000", "-500"]
    assert rows[1][1:] == ["0", "160", "120", "0", "0", "0", "0", "0"]


def test_a_session_without_a_cstick_keeps_seven_field_records(cli, tmp_path) -> None:
    folder = session(cli, "r9")
    assert {len(r) for r in records(folder / "recipe-1.txt")} == {7}


def test_a_duplicate_frame_line_parses_to_the_later_state(tmp_path) -> None:
    """M2: two records on one frame (the trailing release and the next do's first record) fold to the later one."""
    from libazahar import _cli
    from libazahar.inputs import Held, fold
    script = tmp_path / "dup.txt"
    script.write_text("5 1 0 0 0 0 0\n# do 2 frames 5..9: next\n5 2 0 0 0 0 0\n9 0 0 0 0 0 0\n")
    pairs = _cli.parse_script(script)
    records, _ = fold(pairs, 9, Held())
    on_five = [records[i + 1] for i in range(0, len(records), 15) if records[i] == 5]
    assert on_five == [2], on_five                               # one record on frame 5, the later one (buttons 2)


def test_a_do_boundary_keeps_one_record_per_frame_in_the_recipe(cli, tmp_path) -> None:
    """M2: a trailing ``down`` and the next ``do``'s first record on the same frame leave no duplicate frame line."""
    folder = session(cli, "r10", steps="wait 3; down B")
    code, done = cli("live", "do", "r10", "up B; press A 2; wait 2", "--embed", "none")
    assert code == 0, done
    frames = [int(r[0]) for r in records(folder / "recipe-1.txt")]
    assert frames == sorted(frames) and len(frames) == len(set(frames)), frames


def test_a_zero_frame_do_records_its_inputs_once(cli, tmp_path) -> None:
    folder = session(cli, "r11", steps="wait 3")
    for steps in ("down A", "up A", "down B"):
        code, done = cli("live", "do", "r11", steps, "--embed", "none")
        assert code == 0 and done["frames"] == 0, done
    code, done = cli("live", "do", "r11", "wait 2", "--embed", "none")
    assert code == 0, done
    rows = records(folder / "recipe-1.txt")
    frames = [int(r[0]) for r in rows]
    assert frames == sorted(frames) and len(frames) == len(set(frames)), rows
    assert rows[-1][0] == "4" and rows[-1][1] != "0", rows       # B is held from frame 4 (the state at the do's start)


def test_m11_the_replay_carries_elf_and_warns_when_the_app_changed(cli, tmp_path) -> None:
    elf = tmp_path / "app.elf"
    elf.write_bytes(b"e")
    session(cli, "r12", "--elf", elf)
    code, reply = cli("live", "recipe", "r12")
    argv = reply["command"]
    assert code == 0 and argv[argv.index("--elf") + 1] == str(elf.resolve()), argv
    assert not any("has changed" in c for c in reply["caveats"])
    cli.app.write_bytes(b"another build")
    code, reply = cli("live", "recipe", "r12")
    assert code == 0 and any("has changed since the session" in c for c in reply["caveats"]), reply["caveats"]
    cli.app.unlink()
    code, reply = cli("live", "recipe", "r12")
    assert code == 0 and any("cannot be read now" in c for c in reply["caveats"]), reply["caveats"]


def test_m11_copy_sd_and_last_take_an_ended_name(cli, tmp_path) -> None:
    seed = tmp_path / "seed"
    (seed / "testapp").mkdir(parents=True)
    (seed / "testapp" / "log.txt").write_text("hello\n")
    session(cli, "r13", "--sd-seed", seed)
    assert cli("live", "stop", "r13", "--keep")[0] == 0
    for _ in range(20):                                 # the second start retires the first into _ended/ (Windows: once its files are closed)
        code, ready = cli("live", "start", "r13", cli.app)
        if code == 0:
            break
        time.sleep(0.5)
    assert code == 0, ready
    assert cli("live", "do", "r13", "press A 3; hold B 5", "--embed", "none")[0] == 0
    code, listing = cli("live", "list", "--all")
    ended = [r["name"] for r in listing["sessions"] if r["name"].startswith("_ended/r13-")]
    assert ended
    dest = tmp_path / "out.txt"
    code, got = cli("live", "copy-sd", ended[0], "testapp/log.txt", dest)
    assert code == 0 and dest.read_text() == "hello\n", got
    code, last = cli("live", "last", ended[0])
    assert code == 0 and last.get("op") == "do", last
    cli("live", "stop", "r13")


def test_m2_a_save_state_with_a_drain_keeps_frame_numbers_and_says_not_exact(cli, tmp_path, monkeypatch) -> None:
    """M2: k > 0 (a fake drain of 3 frames): the drain comment holds its frame range, the next do continues after it,
    T covers the drain and the recipe says it is not exact."""
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    monkeypatch.setenv("LAZ_FAKE_DRAIN", "3")
    folder = session(cli, "r14", steps="wait 4; hold A 2")
    code, saved = cli("live", "save-state", "r14", tmp_path / "d.state", "--embed", "none")
    assert code == 0 and saved["k"] == 3, saved
    code, done = cli("live", "do", "r14", "press B 2; wait 2", "--embed", "none")
    assert code == 0 and done["recipe"]["frames"] == [10, 14], done["recipe"]        # 6 frames + 3 drained, then 5
    text = (folder / "recipe-1.txt").read_text()
    assert "drain frames 7..9 not exact" in text, text
    code, reply = cli("live", "recipe", "r14")
    assert code == 0 and reply["frames"] == 14 and any("drain" in c for c in reply["caveats"]), reply
    frames = [int(r[0]) for r in records(folder / "recipe-1.txt")]
    assert frames == sorted(frames) and len(frames) == len(set(frames)) and min(f for f in frames if f > 7) >= 10, frames


def replay(cli: Any, reply: dict, frames: int, *tail: str) -> list:
    """The whole command ``live recipe`` should print for an app-only session."""
    return ["python", "-m", "libazahar", "run", str(cli.app.resolve()), "--frames", str(frames), "--inputs",
            reply["path"], "--exact-inputs", "--stop-on-fault", "--shot", str(frames), *tail]


def test_u6a_set_is_replayed_and_kept_over_a_load(cli, tmp_path) -> None:
    state = tmp_path / "p.state"
    session(cli, "k", steps="wait 3")
    assert cli("live", "save-state", "k", state, "--embed", "none")[0] == 0
    assert cli("live", "set", "k", "battery=2")[0] == 0
    assert cli("live", "set", "k", "lid=closed")[0] == 0
    assert cli("live", "do", "k", "wait 2", "--embed", "none")[0] == 0
    code, first = cli("live", "recipe", "k")
    assert code == 0 and first["command"] == replay(cli, first, 5, "--set", "4:battery=2", "--set", "4:lid=closed")
    assert cli("live", "load-state", "k", state, "--embed", "none")[0] == 0      # runs one frame
    assert cli("live", "do", "k", "wait 4", "--embed", "none")[0] == 0
    code, second = cli("live", "recipe", "k")                  # the battery is kept; the lid comes from the state
    assert code == 0 and second["command"] == replay(cli, second, 5, "--set", "1:battery=2", "--state", str(state))


def test_u6a_a_reset_keeps_the_battery_and_not_the_lid(cli) -> None:
    session(cli, "r", steps="wait 3")
    assert cli("live", "set", "r", "battery=2", "lid=closed")[0] == 0
    assert cli("live", "do", "r", "wait 2", "--embed", "none")[0] == 0
    code, reset = cli("live", "reset", "r")
    assert code == 0, reset
    assert cli("live", "do", "r", "wait 4", "--embed", "none")[0] == 0
    code, printed = cli("live", "recipe", "r")                 # the core opens the lid at a reset
    assert code == 0 and printed["command"] == replay(cli, printed, 4, "--set", "1:battery=2",
                                                      "--sd-seed", reset["sd_snapshot"]), printed["command"]


def test_u6b_the_start_flags_and_their_caveats(cli, tmp_path) -> None:
    folder = session(cli, "p", *flags(tmp_path), steps="wait 3")
    code, reply = cli("live", "recipe", "p")
    copy, mods = folder / "patch.bin", (tmp_path / "mods").resolve()
    assert code == 0 and reply["command"] == replay(cli, reply, 3, "--username", "Ash", "--birthday", "02-29",
                                                     "--patch", str(copy), "--mods", str(mods))
    assert not any("has changed" in caveat for caveat in reply["caveats"])
    copy.write_bytes(b"PATCHother")
    (mods / "romfs" / "a.txt").write_bytes(b"two")
    changed = [caveat.split(" has changed")[0] for caveat in cli("live", "recipe", "p")[1]["caveats"]
               if "has changed" in caveat]
    assert changed == [f"the patch file {copy}", f"the mods folder {mods}"]


def buttons(*keys: Buttons) -> int:
    return int(functools.reduce(operator.or_, keys))


def test_u6c_back_forgets_what_came_after(cli, tmp_path) -> None:
    folder = session(cli, "b", "--rewind", steps="down A; wait 3")
    assert cli("live", "set", "b", "battery=2")[0] == 0
    for steps in ("wait 4; down B; wait 4", "up all; wait 3"):
        assert cli("live", "do", "b", steps, "--embed", "none")[0] == 0
    assert cli("live", "set", "b", "freeze:0x10000000=0102")[0] == 0
    code, reply = cli("live", "back", "b", 5)                   # frame 14 back to 9, inside the first later do
    assert code == 0 and (reply["frame"], reply["segment"], reply["stale"]) == (9, 1, True), reply
    lines = (folder / "recipe-1.txt").read_text().splitlines()
    assert [line.split(":")[0] for line in lines if line.startswith(("# do ", "# set-at"))] == \
        ["# do 1 frames 1..3", "# set-at", "# do 2 frames 4..9"]
    a_b = buttons(Buttons.A, Buttons.B)
    assert [row[:2] for row in records(folder / "recipe-1.txt")] == [["1", str(int(Buttons.A))], ["8", str(a_b)]]
    code, printed = cli("live", "recipe", "b")
    assert printed["command"] == replay(cli, printed, 9, "--set", "4:battery=2")
    written = (folder / "calls.json").read_text().count('"write"')
    assert cli("live", "do", "b", "press X 1", "--embed", "none")[0] == 0
    assert (folder / "calls.json").read_text().count('"write"') == written       # the freeze is gone
    # the holder's held input is the guest's: a press is added to it and taken off again
    assert json.loads((folder / "fake-held.json").read_text())["buttons"] == a_b
    assert [row[:2] for row in records(folder / "recipe-1.txt")][2:] == \
        [["10", str(buttons(Buttons.A, Buttons.B, Buttons.X))], ["11", str(a_b)]]


def test_u6d_back_does_not_cross_a_reset(cli, tmp_path) -> None:
    session(cli, "d", "--rewind", steps="wait 100")
    code, reset = cli("live", "reset", "d")
    assert code == 0, reset
    code, refused = cli("live", "back", "d", 30)
    assert code == 13 and refused["error"]["message"] == "no frame of this segment to go back to", refused
    assert cli("live", "do", "d", "wait 10", "--embed", "none")[0] == 0
    code, printed = cli("live", "recipe", "d")
    assert printed["segment"] == 2
    assert printed["command"] == replay(cli, printed, 10, "--sd-seed", reset["sd_snapshot"])


def test_u6e_a_drain_inside_a_do_moves_what_comes_after(cli, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_REWIND_DRAIN", "2:2")
    folder = session(cli, "e", "--rewind", steps="wait 4; press A 2; wait 2")     # 9 frames, the press at 5
    text = (folder / "recipe-1.txt").read_text()
    assert "# do 1 frames 1..11:" in text and "# rewind point drain frames 3..4 not exact" in text, text
    assert [row[:2] for row in records(folder / "recipe-1.txt")] == [["7", str(int(Buttons.A))], ["9", "0"]]
    code, printed = cli("live", "recipe", "e")
    assert printed["command"] == replay(cli, printed, 11)
    assert any("rewind point drains" in caveat for caveat in printed["caveats"]), printed["caveats"]
