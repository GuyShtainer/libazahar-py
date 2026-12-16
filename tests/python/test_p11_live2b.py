"""Phase 11 L7b (laz-1110): the live ``motion`` step, ``live start --motion --cheats --keyboard-text``, the recipe's header
keys and 15-field records. The fake-emulator holder (tests/python/fakeholder.py); no core.

The Python input-script reader keeps the last motion across a 7- or 9-field line; the C script reader resets it to
neutral. The recipe therefore writes 15 fields on every line from the first off-neutral motion on."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from libazahar import ArgumentError, Motion, _cli, live
from libazahar._live_recipe import recipe_reply
from libazahar._live_steps import compile_steps
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import env  # noqa: F401  (the private live root and the fake holder)

TILT = "motion 500 -250 -750 20000 -30000 40000 8"
CHEATS = "[Word]\n*citra_enabled\n0XXXXXXX 0000CAFE\n"


def fields(path: Path) -> list:
    return [line.split() for line in path.read_text().splitlines() if line and not line.startswith("#")]


# ---- the step ----
def test_motion_step_holds_for_n_frames_then_returns_to_neutral():
    c = compile_steps(TILT)
    assert c.frames == 8
    assert c.items == ((1, Motion(500, -250, -750, 20000, -30000, 40000)),)
    assert c.trailing == (Motion(),)                              # the release is at frame 9, one past the batch
    assert compile_steps(TILT + "; wait 1").items[-1] == (9, Motion())


def test_motion_step_changes_only_motion_in_the_held_state():
    held = compile_steps("down A; motion 0 0 -1000 0 0 100 3").held_after
    assert held.buttons and (held.accel_z, held.gyro_z) == (-1000, 0)


@pytest.mark.parametrize("text, message", [
    ("motion 1 2 3", "motion takes AX AY AZ GX GY GZ N"),
    ("motion 1 2 3 4 5 6", "motion takes AX AY AZ GX GY GZ N"),
    ("motion 1 2 3 4 5 6 0", "frame count 0 must be 1"),
    ("motion 16001 0 0 0 0 0 5", "accel_x 16001 must be within"),
    ("motion 0 0 0 0 1000001 0 5", "gyro_y 1000001 must be within"),
    ("motion a 0 0 0 0 0 5", "accel x 'a' is not a whole number"),
])
def test_motion_step_errors(text, message):
    with pytest.raises(ArgumentError, match=message):
        compile_steps(text)


# ---- start flags ----
def test_start_refuses_bad_flags(env, tmp_path):
    for kwargs, message in [({"cheats": tmp_path / "nope.txt"}, "cheats file"), ({"keyboard_text": ""}, "keyboard_text"),
                            ({"keyboard_text": "A" * 11}, "at most"), ({"keyboard_text": "A\nB"}, "one line"),
                            ({"keyboard_text": "AB", "state": env}, "cannot be combined with a state")]:
        with pytest.raises(ArgumentError, match=message):
            live.start("b1", env, **kwargs)
    assert not list(live.live_root().glob("b1*"))               # nothing was left behind


def test_cheats_file_is_copied_into_the_session_before_boot(env, tmp_path):
    src = tmp_path / "mine.txt"
    src.write_text(CHEATS)
    s = live.start("c1", env, cheats=src, keyboard_text="LAZPY", motion=True)
    try:
        boot = json.loads((s.folder / "fake-boot.json").read_text())
        assert boot["cheats"] == str(s.folder / "cheats.txt")
        assert boot["cheats_text"] == CHEATS                    # the emulator found the file when it booted
        assert (boot["keyboard_text"], boot["motion"]) == ("LAZPY", True)
        src.unlink()                                            # the session's copy no longer depends on the original
        assert (s.folder / "cheats.txt").read_text() == CHEATS
    finally:
        s.stop()


def test_a_plain_start_passes_no_new_options(env):
    s = live.start("c2", env)
    try:
        assert json.loads((s.folder / "fake-boot.json").read_text()) == {"cheats": None, "keyboard_text": None, "motion": False,
                                                                                 "stereo": False, "mic": None,
                                                                                 "home": False, "exact_watch": False}
    finally:
        s.stop()


def test_cli_start_flags(cli, tmp_path):
    src = tmp_path / "c.txt"
    src.write_text(CHEATS)
    code, ready = cli("live", "start", "c3", cli.app, "--motion", "--cheats", src, "--keyboard-text", "HI")
    assert code == 0, ready
    code, reply = cli("live", "start", "c4", cli.app, "--cheats", tmp_path / "missing.txt")
    assert code == 2 and "cheats file" in json.dumps(reply)


# ---- the motion step in a session ----
def test_motion_step_needs_a_session_started_with_motion(env):
    s = live.start("m0", env)
    try:
        with pytest.raises(ArgumentError, match="needs a session started with --motion"):
            s.do(TILT)
    finally:
        s.stop()


def test_protocol_three_session_gets_the_restart_message_for_motion(env):
    s = live.start("m1", env, motion=True)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        config["protocol"] = 3
        (s.folder / "session.json").write_text(json.dumps(config))
        with pytest.raises(ArgumentError, match="step motion needs live protocol 4: restart the session: it runs older code"):
            s.do(TILT)
        assert s.do("wait 2").frames == 2
    finally:
        s.stop()


# ---- the recipe ----
def test_a_motion_row_is_fifteen_fields_and_every_later_row_too(env):
    s = live.start("r1", env, motion=True)
    try:
        s.do("press A 2; " + TILT + "; press B 2; wait 3")
        reply = recipe_reply("r1")
        rows = fields(Path(reply["path"]))
        first = next(i for i, row in enumerate(rows) if len(row) == 15)
        assert rows[first][9:] == ["500", "-250", "-750", "20000", "-30000", "40000"]
        assert all(len(row) == 15 for row in rows[first:])              # the C reader would reset motion on a short row
        assert len(rows[0]) == 7                                        # before any motion: the short rows stay
        back = [row for row in rows if row[0] == "12"][0]               # the release: neutral accel_z, zero gyro
        assert back[9:] == ["0", "0", "-1000", "0", "0", "0"]
    finally:
        s.stop()


def test_python_and_c_readers_agree_on_the_recipe(env):
    """A short row after a long one would keep motion in Python and reset it in C: the recipe has none, so each row's
    motion, read as a 15-field row, equals what the Python reader holds."""
    s = live.start("r2", env, motion=True)
    try:
        s.do(TILT + "; press A 2; wait 2")
        pairs = _cli.parse_script(Path(recipe_reply("r2")["path"]))
        held = Motion()
        by_frame = {}
        for frame, item in pairs:
            if isinstance(item, Motion):
                held = item
            by_frame[frame] = held
        rows = {int(r[0]): r for r in fields(Path(recipe_reply("r2")["path"]))}
        for frame, row in rows.items():
            assert len(row) == 15 and Motion(*map(int, row[9:])) == by_frame[frame]
    finally:
        s.stop()


def test_no_motion_no_fifteen_field_rows(env):
    s = live.start("r3", env, motion=True)
    try:
        s.do("press A 2; wait 3")
        assert all(len(row) == 7 for row in fields(Path(recipe_reply("r3")["path"])))
    finally:
        s.stop()


def test_a_segment_after_a_reset_starts_neutral_and_short_again(env):
    """A motion step always ends neutral, so a reset never carries motion: the new segment is a fresh boot whose rows
    are short until its own first off-neutral motion."""
    s = live.start("r4", env, motion=True)
    try:
        s.do(TILT)
        s.reset()
        s.do("press A 2")
        assert all(len(row) == 7 for row in fields(Path(recipe_reply("r4", 2)["path"])))
        s.do(TILT)
        assert any(len(row) == 15 for row in fields(Path(recipe_reply("r4", 2)["path"])))
    finally:
        s.stop()


def test_header_keys_and_replay_argv(env, tmp_path):
    src = tmp_path / "mine.txt"
    src.write_text(CHEATS)
    s = live.start("r5", env, motion=True, cheats=src, keyboard_text="LAZ PY")
    try:
        s.do(TILT)
        reply = recipe_reply("r5")
        text = (s.folder / "recipe-1.txt").read_text()
        assert f"# cheats: {s.folder / 'cheats.txt'}" in text and "# keyboard-text: LAZ PY" in text and "# motion: on" in text
        argv = reply["command"]
        assert argv[argv.index("--cheats") + 1] == str(s.folder / "cheats.txt")
        assert argv[argv.index("--keyboard-text") + 1] == "LAZ PY" and "--motion" in argv
        assert any("gyro" in c and "sign" in c for c in reply["caveats"])
    finally:
        s.stop(keep=True)
    argv = recipe_reply("r5")["command"]                                 # after stop: the copy is still there
    assert Path(argv[argv.index("--cheats") + 1]).read_text() == CHEATS


def test_a_plain_session_replay_has_no_new_flags(env):
    s = live.start("r6", env)
    try:
        s.do("press A 2")
        argv = recipe_reply("r6")["command"]
        assert not {"--cheats", "--keyboard-text", "--motion"} & set(argv)
    finally:
        s.stop()


def test_a_second_segment_keeps_the_flags(env, tmp_path):
    src = tmp_path / "mine.txt"
    src.write_text(CHEATS)
    s = live.start("r7", env, motion=True, cheats=src, keyboard_text="AB")
    try:
        s.do("wait 3")
        s.reset()
        s.do("wait 3")
        argv = recipe_reply("r7", 2)["command"]
        assert "--cheats" in argv and "--keyboard-text" in argv and "--motion" in argv
    finally:
        s.stop()
