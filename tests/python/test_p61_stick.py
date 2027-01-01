"""Phase 61, the step ``path``, without an emulator: what it compiles to and who reads its file (T1), and how a state
library ages with a path file (T2)."""
from __future__ import annotations

import json
import re
import time
from array import array

import pytest

from libazahar import ArgumentError, Circle, CStick, StateLibrary, Thumb, _cli, _scene, _speed, library, live, stick_path
from libazahar._live_steps import compile_steps
from libazahar._stick import expand_paths
from test_cli import FakeEmu, run_cli
from test_live_session import HERE, env  # noqa: F401  (the private live root and the fake holder)
from test_p34_steps import StepsEmu, make_emulator
from test_p36_library import project, stand_in, why  # noqa: F401  (the fixture makes states without a boot)
from test_p61_thumb import recording


def test_path_steps_compile_to_exact_pairs():
    both = compile_steps("path circle 0 0 30 -10 cstick 100 0 100 0 4")
    assert both.frames == 4 and both.trailing == (Circle(0, 0), CStick(0, 0))
    assert list(both.items) == [(1, Circle(0, 0)), (1, CStick(100, 0)), (2, Circle(10, -3)), (3, Circle(20, -7)),
                                (4, Circle(30, -10))]
    assert compile_steps("path circle 5 5 9 -9 1").items == ((1, Circle(9, -9)),)
    # two paths show the meeting point twice; a later step's value wins on the frame the first path centres
    joined = compile_steps("path circle 0 0 10 0 2; path circle 10 0 0 0 2; circle 7 7 1; wait 1")
    assert list(joined.items) == [(1, Circle(0, 0)), (2, Circle(10, 0)), (3, Circle(0, 0)), (3, Circle(10, 0)),
                                  (4, Circle(0, 0)), (5, Circle(0, 0)), (5, Circle(7, 7)), (6, Circle(0, 0))]
    rows = compile_steps("PATH rows w.txt 1111,2222 1111,2222 3333,4444; wait 1")
    assert list(rows.items) == [(1, Circle(1111, 2222)), (3, Circle(3333, 4444)), (4, Circle(0, 0))]
    assert re.fullmatch(r"path w\.txt \(3 frames, [0-9a-f]{8}\)", rows.steps[0]) and rows.steps[1] == "wait 1"
    other = compile_steps("path rows w.txt 1111,2222 1111,2222 3333,4445").steps[0]
    assert other != rows.steps[0]
    for text, message in (("path @w.txt", "path @FILE is not possible here"),
                          ("path circle 0 0 1 1", "path takes"), ("path circle 0 0 1 1 circle 0 0 1 1 3", "path takes"),
                          ("path rows w 1,2 1,2,3,4", "same number"), ("path circle 0 0 0 32768 3", "must be"),
                          ("path circle 0 0 1 1 36001", "must be"), ("jump 1", "shot, path")):
        with pytest.raises(ArgumentError, match=message):
            compile_steps(text)
    with pytest.raises(ArgumentError, match="path @FILE is not possible"):
        _scene.events_of("path @w.txt", 100)                # hunt and scene give the compiler the text as it is


def test_path_file_format_names_and_stick_path(tmp_path):
    walk = tmp_path / "walk.txt"
    walk.write_bytes("\ufeff# cx cy sx sy\n\n0, 0, 5, 5\r\n0 0 5 5   # again\n-9,8 0 0\n".encode("utf-8"))
    assert stick_path(walk, start=3) == [(3, Circle(0, 0)), (3, CStick(5, 5)), (5, Circle(-9, 8)), (5, CStick(0, 0)),
                                         (6, Circle(0, 0))]
    assert stick_path([(1, 2), (0, 0)]) == [(1, Circle(1, 2)), (2, Circle(0, 0))]
    text = "down A;  Path @walk.txt ; wait 1 # path @no.txt\nshot"
    out = expand_paths(text, tmp_path)
    assert out == "down A;  path rows walk.txt 0,0,5,5 0,0,5,5 -9,8,0,0 ; wait 1 # path @no.txt\nshot"
    assert expand_paths(out, tmp_path) is out
    plain = "wait 1; path circle 0 0 1 1 2 # path @no.txt"
    assert expand_paths(plain, tmp_path) is plain
    bad = tmp_path / "bad.txt"
    for content, message in (("1 2\n3 x\n", "line 2: 'x' is not"), ("1 2 3\n", "line 1: a line has 2 or 4"),
                             ("1 2\n1 2 3 4\n", "line 2: 4 values"), ("0 -32768\n", "line 1: -32768 is outside"),
                             ("# nothing\n", "no line with values"), ("0 0\n" * 36001, "line 36001: more than")):
        bad.write_text(content)
        with pytest.raises(ArgumentError, match=message) as found:
            expand_paths("path @bad.txt", tmp_path)
        assert "bad.txt" in str(found.value)
    bad.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ArgumentError, match="cannot read the path file"):
        expand_paths("path @bad.txt", tmp_path)
    rule = re.escape("a path file's name cannot hold a space, ';' or '#' in a step; use run(inputs=stick_path(file))")
    for step in ("path @my walk.txt", "path @wal;k.txt", "path @walk#1.txt"):
        with pytest.raises(ArgumentError, match=rule + "$"):
            expand_paths(step, tmp_path)


def test_each_door_reads_the_file_from_its_folder(tmp_path, monkeypatch, capsys):
    here, there = tmp_path / "here", tmp_path / "there"
    here.mkdir(), there.mkdir()
    (here / "w.txt").write_text("100 0\n200 0\n")
    (there / "w.txt").write_text("0 300\n0 400\n0 500\n")
    monkeypatch.chdir(here)

    emu = make_emulator(tmp_path)                           # emu.do: typed text counts from the current folder
    assert emu.do("path @w.txt; wait 1").frames == 3
    values = array("i", emu._client.requests[0][1][0])
    assert [(values[at], values[at + 5], values[at + 6]) for at in range(0, len(values), 15)] \
        == [(1, 100, 0), (2, 200, 0), (3, 0, 0)]

    FakeEmu.outcome = None                                  # run --steps: @FILE counts from that file's folder
    monkeypatch.setattr(_cli, "Emulator", StepsEmu)
    (there / "steps.txt").write_text("path @w.txt\n")
    for given, first in ((f"@{there / 'steps.txt'}", "path rows w.txt 0,300 0,400 0,500\n"),
                         ("path @w.txt", "path rows w.txt 100,0 200,0")):
        code, _, err = run_cli(capsys, "run", "app.3dsx", "--steps", given, "--workdir", str(tmp_path / "work"))
        assert code == 0 and FakeEmu.last.did[0] == first, err

    steps, frames, _ = _speed.read_steps(there / "steps.txt", 1)
    assert steps == "path rows w.txt 0,300 0,400 0,500" and frames == 3


OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=17;from fakeholder import main;sys.exit(main(sys.argv[1]))") % str(HERE)


def test_a_protocol_17_session_refuses_path_and_thumb(env, monkeypatch):  # noqa: F811
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    session = live.start("old17", env, wait=False)
    try:
        for _ in range(100):
            if (session.folder / "ready.json").exists():
                break
            time.sleep(0.1)
        assert json.loads((session.folder / "ready.json").read_text())["protocol"] == 17
        config = json.loads((session.folder / "session.json").read_text())      # as the older client wrote it
        (session.folder / "session.json").write_text(json.dumps(dict(config, protocol=17)))
        with pytest.raises(ArgumentError, match="step path needs live protocol 18: restart the session"):
            session.do("wait 1; path circle 0 0 1 1 2")
        with pytest.raises(ArgumentError, match="thumb needs live protocol 19: restart the session"):
            session.thumb(Thumb())
    finally:
        session.stop()


def test_the_command_line_takes_a_pad_file_and_turns_a_recording(env, tmp_path, monkeypatch, capsys):  # noqa: F811
    pads, rec, out = tmp_path / "pads.ini", tmp_path / "rec.bin", tmp_path / "walk.path"
    pads.write_text("[made-up]\nrest = 5 -3\n")
    rec.write_bytes(recording([(77, 0)]))
    assert _cli.main(["stick", str(rec), "--out", str(out)]) == 0 and out.is_file()
    given = []
    monkeypatch.setattr(live.LiveSession, "_thumb_reply",
                        lambda self, thumb, name: given.append((thumb, name)) or {"ok": True, "exit_code": 0})
    session = live.start("pads", env)
    try:
        assert _cli.main(["live", "thumb", "pads", "--file", str(pads), "--name", "made-up"]) == 0
        assert given == [(Thumb(rest=(5, -3)), "made-up")]
        assert _cli.main(["live", "thumb", "pads", "--file", str(pads)]) == 2 and len(given) == 1
        assert "--file and --name go together" in capsys.readouterr().out
    finally:
        session.stop()


# ---- T2 ----
TWO = """[library]
app = app.3dsx
folder = states
seed = seed

[walk]
shows = after the walk
steps =
    down A; path @paths/w.txt
    up A; wait 2

[other]
shows = another
steps = wait 5
"""


def test_a_library_ages_a_state_with_its_path_file(tmp_path):
    file = project(tmp_path, TWO)
    walk = file.parent / "paths" / "w.txt"
    walk.parent.mkdir()
    walk.write_text("0 100\n0 200\n")
    lib = StateLibrary(file)
    assert [made.result for made in lib.make()] == ["made", "made"]
    assert why(StateLibrary(file)) == {"walk": "", "other": ""}

    walk.write_text("0 100\n0 201\n")
    assert why(StateLibrary(file)) == {"walk": "the recipe changed", "other": ""}

    walk.write_text("0 100\n0 200\n")                       # a file for a new library keeps the name, moved
    ini, _ = library._ini_text(lib, ["walk"], tmp_path / "map", [])
    assert "down A; path @../project/paths/w.txt\n" in ini
    ini, _ = library._ini_text(lib, ["walk"], tmp_path / "a map" / "x", [])
    assert "path @../../project/paths/w.txt" in ini
    spaced = file.parent / "paths" / "my maps"             # a name no step can hold: the values are written
    spaced.mkdir()
    ini, _ = library._ini_text(lib, ["walk"], spaced, [])
    assert "path @../w.txt" in ini
    ini, _ = library._ini_text(lib, ["walk"], tmp_path, [])
    assert "path @project/paths/w.txt" in ini
    far = tmp_path / "far away"
    far.mkdir()
    lib._base = far
    ini, _ = library._ini_text(lib, ["walk"], tmp_path, [])
    assert "down A; path rows w.txt 0,100 0,200\n" in ini

    walk.unlink()
    broken = StateLibrary(file)
    reasons = why(broken)
    assert reasons["walk"].startswith("steps line 1: cannot read the path file") and reasons["other"] == ""
    with pytest.raises(ArgumentError, match=r"\[walk\] steps line 1: cannot read the path file"):
        broken.make(["walk"])
    file.write_text(TWO.replace("up A", "jump A"))          # any other mistake still refuses the whole file
    with pytest.raises(ArgumentError, match=r"\[walk\] steps line 2: step 1: unknown step"):
        StateLibrary(file)
