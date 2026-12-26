"""The state library with real emulators (docs/plans/roadmap-5.md 4.5, row L8): two states of the test app, one a child
of the other, with a 2 MB linked file that the states leave out."""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

import testapp_log
from libazahar import Emulator, StateLibrary
from libazahar.errors import StateError
from test_live_session import PKG

pytestmark = pytest.mark.slow

MAIN = f"import sys;sys.path.insert(0,{str(PKG)!r});from libazahar._cli import main;sys.exit(main(sys.argv[1:]))"
PLACE = "owned/big.bin"
TITLE_WORDS = "lazpy test app".encode("utf-16-le")

INI = """[library]
app = app.3dsx
folder = states
seed = seed
links = big.bin=owned/big.bin

[title]
shows = the test app after it said ready
steps =
    wait 30; until testapp/log.txt ready 600
    wait 10

[menu]
parent = title
shows = one button later
steps =
    press A 10; wait 30
"""


def results(done):
    return [(m.name, m.result) for m in done]


def check_loads(lib: StateLibrary, work: Path) -> None:
    """The menu state loads in an Emulator, which runs on and finds the linked file on its card."""
    with Emulator(lib.app, work, state=lib.path("menu")) as emu:
        log = emu.sd / "testapp" / "log.txt"
        before = len(log.read_bytes())
        assert emu.run(30).stopped_by == "frames"
        assert len(log.read_bytes()) > before
        placed = hashlib.sha256((emu.sd / PLACE).read_bytes()).hexdigest()
        assert placed == hashlib.sha256((lib.app.parent / "big.bin").read_bytes()).hexdigest()


def test_l8_two_states_are_made_kept_and_made_again(host_paths, tmp_path, monkeypatch):
    root = tmp_path / "project"
    testapp_log.write_control(root / "seed", ready_at=120)
    (root / "app.3dsx").write_bytes(host_paths.app.read_bytes())
    (root / "big.bin").write_bytes(os.urandom(2 * 1024 * 1024))
    file = root / "states.ini"
    file.write_text(INI)
    states = root / "states"

    lib = StateLibrary(file)
    done = lib.make()
    assert results(done) == [("title", "made"), ("menu", "made")], done
    assert [s.fresh for s in lib.status()] == [True, True]
    for name in ("title", "menu"):
        assert (states / name / "state.links").is_file()
        assert (states / name / "state.sd" / "testapp" / "log.txt").is_file()
        assert not (states / name / "state.sd" / PLACE).exists()
        assert (states / name / "state.png").is_file()
    assert not (states / ".work").exists()
    check_loads(lib, tmp_path / "load-emulator")

    env = dict(os.environ, LAZ_LIVE_DIR=str(tmp_path / "live"))

    def cli(*args):
        done = subprocess.run([sys.executable, "-I", "-c", MAIN, *map(str, args)], capture_output=True, text=True,
                              env=env, timeout=300)
        assert done.returncode == 0, f"{args}: {done.returncode}\n{done.stdout}\n{done.stderr}"

    try:
        cli("live", "start", "p36menu", lib.app, "--state", lib.path("menu"))
    finally:
        monkeypatch.setenv("LAZ_LIVE_DIR", env["LAZ_LIVE_DIR"])
        subprocess.run([sys.executable, "-I", "-c", MAIN, "live", "stop", "p36menu"], env=env, timeout=120,
                       capture_output=True, check=False)

    # a step that fails: the old state stays and still loads
    old = (states / "menu" / "record.json").read_bytes()
    file.write_text(INI.replace("press A 10; wait 30\n", "press A 10; wait 30\n    until testapp/log.txt NEVERSAID 60\n"))
    lib = StateLibrary(file)
    done = lib.make()
    assert results(done) == [("title", "fresh"), ("menu", "failed")], done
    assert "NEVERSAID did not come" in done[1].why
    assert (states / "menu" / "record.json").read_bytes() == old
    assert (states / ".work" / "menu" / "host.log").is_file()
    assert not (states / ".work" / "menu" / "sdmc").exists()
    with pytest.raises(StateError, match="the recipe changed"):
        lib.path("menu")
    file.write_text(INI)
    lib = StateLibrary(file)
    check_loads(lib, tmp_path / "load-after-failure")

    # "the app was rebuilt": one other letter in its title
    data = lib.app.read_bytes()
    assert TITLE_WORDS in data
    lib.app.write_bytes(data.replace(TITLE_WORDS, "lazpy tesT app".encode("utf-16-le"), 1))
    assert [s.why for s in lib.status()] == ["the app was rebuilt"] * 2
    done = lib.make()
    assert results(done) == [("title", "made"), ("menu", "made")], done
    assert [s.fresh for s in lib.status()] == [True, True]
    assert sorted(p.name for p in states.iterdir()) == [".lock", "menu", "title"]
    check_loads(lib, tmp_path / "load-rebuilt")
