"""Phase 63, T3: the pytest part. Each test here writes a small test folder and runs a pytest of its own on it, with a
stand-in emulator for ``laz_open``: pass, differs, missing, what a failure keeps, a user's own ``emu``, ``--laz-update``,
a state library against the mark, and nothing at all without the switch-on. No emulator."""
from __future__ import annotations

import hashlib
import importlib.util
import os
import subprocess
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from typing import Any, Dict, List, Tuple

from libazahar import _pictures, images

PACKAGE_PATH = str(Path(_pictures.__file__).parents[1])
BOX = (10, 20, 30, 40)

STANDIN = '''
from pathlib import Path

from libazahar.errors import HostError

_SCREENS = {}


def picture(frame, screen):
    """The stand-in's screen after ``frame`` frames: every pixel says where it is."""
    width = 400 if screen == "top" else 320
    if (frame, screen) not in _SCREENS:
        _SCREENS[frame, screen] = b"".join(bytes((frame, x & 255, y, 255)) for y in range(240) for x in range(width))
    return _SCREENS[frame, screen]


class Fake:
    def __init__(self, app, workdir, **options):
        self.app, self.workdir, self.options = Path(app), Path(workdir), options
        self.workdir.mkdir(parents=True)
        self.frame, self.closed = 0, False
        (self.workdir / "host.log").write_text("".join(f"line {n}\\n" for n in range(300)))
        self._views = (bytearray(400 * 240 * 4), bytearray(320 * 240 * 4))

    def run(self, frames):
        self.frame += frames

    def screens(self):
        assert not self.closed, "screens() after close()"
        if not self.frame:
            raise HostError("no frame has been delivered yet")
        self._views[0][:] = picture(self.frame, "top")
        self._views[1][:] = picture(self.frame, "bottom")
        return tuple(memoryview(view) for view in self._views)     # views, as the real ones: they change

    def close(self):
        self.closed = True
'''

CONFTEST = '''
import os

import pytest

if os.environ.get("T3_SWITCH"):
    from standin import Fake

    if os.environ["T3_SWITCH"] == "conftest":
        pytest_plugins = ["libazahar.pytest_plugin"]

    @pytest.fixture(scope="session")
    def laz_open():
        return Fake
'''

MAIN_TESTS = f'''
import sys

import pytest

from libazahar import _pictures
from libazahar.errors import ArgumentError, HostError

BOX = {BOX}


def test_pass(emu, screen_is, request):
    assert emu.app == request.config.inipath.parent / "app.3dsx"
    assert emu.options == {{"log_runs": False}}
    emu.run(3)
    screen_is("same")
    screen_is("same", box=BOX)                      # a stored whole screen, cut the same way
    screen_is("cut", box=BOX)                       # a stored cut
    screen_is("under", screen="bottom")
    screen_is("system")                             # system.<platform>.png wins over a wrong system.png
    screen_is("near", max_delta=1)
    screen_is("near", max_pixels=400 * 240)


def test_differs(emu, screen_is):
    emu.run(3)
    screen_is("other", box=BOX)


def test_missing(emu, screen_is):
    emu.run(3)
    screen_is("second room")


def test_assert(emu):
    emu.run(1)
    assert emu.frame == 0, "the app is wrong"


@pytest.mark.parametrize("n", [1, 2], ids=["a/b", "a:b"])
def test_twin(emu, n):
    emu.run(n)
    raise AssertionError("twin")


MADE = []


def test_two(laz_emulator):
    first, second = laz_emulator(), laz_emulator(log_runs=True)
    MADE.extend((first, second))
    assert first.workdir != second.workdir and second.options == {{"log_runs": True}}
    first.run(1)
    second.run(2)
    raise AssertionError("two")


def test_two_were_closed():
    assert [one.closed for one in MADE] == [True, True]


def test_dead(emu):
    def gone():
        raise HostError("the worker is gone")
    emu.run(1)
    emu.screens = gone
    raise AssertionError("its own error")


def test_bad_picture(emu, screen_is):
    emu.run(3)
    with pytest.raises(ArgumentError, match="30x40.*5x5"):
        screen_is("cut", box=(0, 0, 5, 5))
    for wrong in ({{"box": (390, 0, 30, 40)}}, {{"screen": "left"}}, {{"max_delta": 256}}, {{"max_pixels": -1}}):
        with pytest.raises(ArgumentError):
            screen_is("cut", **wrong)


def test_look(emu, request, monkeypatch):
    stored = request.config.inipath.parent / "pictures"
    wanted = _pictures.ScreenIs(stored / "cut.png", box=BOX)
    assert wanted.look(emu) == (False, None)        # no frame yet
    emu.run(3)
    assert wanted.look(emu)[0]
    other = _pictures.ScreenIs(stored / "other.png", box=BOX)
    monkeypatch.setitem(sys.modules, "numpy", None)
    assert wanted.look(emu) == (True, "0 of 1200 pixels differ")
    assert other.look(emu) == (False, "1200 of 1200 pixels differ")
    with pytest.raises(ImportError, match="numpy"):
        _pictures.ScreenIs(stored / "other.png", box=BOX, max_delta=1).look(emu)

    def broken():
        raise HostError("the map does not match")
    emu.screens = broken
    with pytest.raises(HostError, match="does not match"):
        wanted.look(emu)


def test_no_picture_yet(screen_is):
    screen_is("same")


@pytest.mark.laz(app="other.3dsx", state="menu.state", speedup=True)
@pytest.mark.laz(model="old")
def test_marks(emu, request):
    base = request.config.inipath.parent
    assert emu.app == base / "other.3dsx"
    assert emu.options == {{"log_runs": False, "speedup": True, "model": "old", "state": base / "menu.state"}}


@pytest.mark.laz(state="nowhere")
def test_no_such_state(emu):
    pass
'''

OWN_CONFTEST = '''
import pytest

from standin import Fake


@pytest.fixture
def emu(tmp_path):
    mine = Fake("mine", tmp_path / "mine")
    yield mine
    mine.close()
'''

OWN_TESTS = '''
def test_own(emu):
    assert emu.app.name == "mine"
    emu.run(7)
    raise AssertionError("own")
'''

LIBRARY_TESTS = f'''
import pytest

BOX = {BOX}


def test_write(emu, screen_is, request):
    assert emu.app == request.config.inipath.parent / "app.3dsx"
    assert emu.options == {{"log_runs": False, "strict": True, "times": "sd"}}
    emu.run(3)
    screen_is("new one", box=BOX)
    screen_is("new one", box=BOX)


def test_still_differs(emu, screen_is):
    emu.run(3)
    screen_is("other", box=BOX)


@pytest.mark.laz(model="old")
def test_against_model(emu):
    pass


@pytest.mark.laz(app="other.3dsx")
def test_against_app(emu):
    pass


@pytest.mark.laz(times="draw")
def test_against_times(emu):
    pass


@pytest.mark.laz(state="missing")
def test_unknown_state(emu):
    pass
'''

FAILING_TESTS = f'''
BOX = {BOX}


def test_rewrite(emu, screen_is):
    emu.run(3)
    screen_is("other", box=BOX)
    screen_is("whole other", box=BOX)
    screen_is("other", box=BOX)
'''


def _folder(tmp_path: Path) -> Any:
    """The inner test folder with its ini file and stand-in; returns the stand-in's module."""
    root = tmp_path / "inner"
    (root / "own").mkdir(parents=True)
    (root / "pictures").mkdir()
    for name in ("app.3dsx", "other.3dsx", "menu.state"):
        (root / name).write_bytes(b"x")
    (root / "pytest.ini").write_text("[pytest]\nlaz_app = app.3dsx\n")
    (root / "standin.py").write_text(STANDIN)
    (root / "conftest.py").write_text(CONFTEST)
    spec = importlib.util.spec_from_file_location("t3_standin", root / "standin.py")
    standin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(standin)
    return standin


def _pytest(tmp_path: Path, switch: str, *words: str) -> Tuple[str, Dict[str, str]]:
    """Run the inner pytest from another folder: ``(its output, {test name: junit text of what failed, "" if passed})``."""
    root, elsewhere = tmp_path / "inner", tmp_path / "elsewhere"
    elsewhere.mkdir(exist_ok=True)
    report = tmp_path / "junit.xml"
    env = {**os.environ, "PYTHONPATH": PACKAGE_PATH, "T3_SWITCH": switch, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    env.pop("PYTEST_ADDOPTS", None)
    done = subprocess.run([sys.executable, "-m", "pytest", "-c", str(root / "pytest.ini"), "--rootdir", str(root),
                           "-p", "no:cacheprovider", f"--junit-xml={report}", *words], cwd=elsewhere, env=env,
                          capture_output=True, text=True, timeout=300)
    outcomes: Dict[str, str] = {}
    if report.is_file():
        for case in ElementTree.parse(report).iter("testcase"):
            bad = [node for node in case if node.tag in ("failure", "error", "skipped")]
            outcomes[case.get("name")] = "\n".join(f"{node.get('message')}\n{node.text}" for node in bad)
        report.unlink()
    return done.stdout + done.stderr, outcomes


def _kept(tmp_path: Path, test_id: str) -> List[str]:
    """The names of the files kept for ``test_id``."""
    digest = hashlib.sha256(test_id.encode()).hexdigest()[:8]
    folders = list((tmp_path / "inner" / "laz-failures").glob(f"*-{digest}"))
    assert len(folders) == 1, (test_id, folders)
    return sorted(path.name for path in folders[0].iterdir())


def _read(path: Path) -> bytes:
    return images._decode_png(path)[2]


def test_t3_nothing_without_the_switch_on(tmp_path: Path) -> None:
    _folder(tmp_path)
    (tmp_path / "inner" / "test_main.py").write_text(MAIN_TESTS)
    output, _ = _pytest(tmp_path, "", "--fixtures", str(tmp_path / "inner"))
    assert "tmp_path" in output, output
    for name in ("screen_is", "laz_open", "laz_emulator", "\nemu ", "\nemu\n"):
        assert name not in output, name
    assert "--laz-update" not in _pytest(tmp_path, "", "--help")[0]


def test_t3_pass_fail_and_what_is_kept(tmp_path: Path) -> None:
    standin = _folder(tmp_path)
    root = tmp_path / "inner"
    pictures = root / "pictures"
    top, under = standin.picture(3, "top"), standin.picture(3, "bottom")
    _pictures._write(pictures / "same.png", 400, top)
    _pictures._write(pictures / "cut.png", BOX[2], _pictures._cut(top, 400, BOX))
    _pictures._write(pictures / "under.png", 320, under)
    _pictures._write(pictures / "system.png", 400, standin.picture(9, "top"))
    _pictures._write(pictures / f"system.{sys.platform}.png", 400, top)
    _pictures._write(pictures / "near.png", 400, standin.picture(4, "top"))
    _pictures._write(pictures / "other.png", BOX[2], _pictures._cut(standin.picture(9, "top"), 400, BOX))
    before = sorted(path.name for path in pictures.iterdir())
    (root / "test_main.py").write_text(MAIN_TESTS)
    (root / "own" / "conftest.py").write_text(OWN_CONFTEST)
    (root / "own" / "test_own.py").write_text(OWN_TESTS)

    output, outcomes = _pytest(tmp_path, "conftest", str(root))
    failed = {name for name, text in outcomes.items() if text}
    assert failed == {"test_differs", "test_missing", "test_assert", "test_twin[a/b]", "test_twin[a:b]", "test_two",
                      "test_dead", "test_no_picture_yet", "test_no_such_state", "test_own"}, output
    assert {"test_pass", "test_bad_picture", "test_look", "test_marks", "test_two_were_closed"} <= set(outcomes) - failed, output
    assert "1200 pixels differ" in outcomes["test_differs"] if _has_numpy() else "differ" in outcomes["test_differs"]
    assert "--laz-update=missing" in outcomes["test_missing"]
    assert "the app is wrong" in outcomes["test_assert"]
    assert "no frame has run" in outcomes["test_no_picture_yet"]
    assert "is not a file, and no laz_states" in outcomes["test_no_such_state"]
    assert sorted(path.name for path in pictures.iterdir()) == before, "nothing is written without --laz-update"

    assert not list((root / "laz-failures").glob("*test_pass*")), "a passing test keeps nothing"
    assert _kept(tmp_path, "test_main.py::test_assert") == ["bottom.png", "host.log", "top.png"], output
    differs = ["bottom.png", "host.log", "other.found.png", "other.wanted.png", "top.png"]
    if _has_numpy():
        differs.insert(2, "other.diff.png")
    assert _kept(tmp_path, "test_main.py::test_differs") == differs, output
    assert _kept(tmp_path, "test_main.py::test_missing") == ["bottom.png", "host.log", "second_room.found.png",
                                                            "top.png"]
    assert _kept(tmp_path, "test_main.py::test_two") == ["2-bottom.png", "2-host.log", "2-top.png", "bottom.png",
                                                        "host.log", "top.png"]
    assert _kept(tmp_path, "own/test_own.py::test_own") == ["bottom.png", "host.log", "top.png"]
    for twin in ("a/b", "a:b"):
        assert "top.png" in _kept(tmp_path, f"test_main.py::test_twin[{twin}]")
    assert _kept(tmp_path, "test_main.py::test_dead") == ["host.log"]
    assert "could not keep top.png: HostError: the worker is gone" in output
    assert output.index("its own error") < output.index("could not keep top.png")

    folder = next((root / "laz-failures").glob("*test_differs-*"))
    assert str(folder) in output, "the report names the folder"
    assert (folder / "host.log").read_text().split("\n")[:1] == ["line 100"]
    assert _read(folder / "top.png") == top and _read(folder / "bottom.png") == under
    assert _read(folder / "other.found.png") == _pictures._cut(top, 400, BOX)
    assert _read(folder / "other.wanted.png") == _read(pictures / "other.png")
    if _has_numpy():
        assert _read(folder / "other.diff.png") == b"\xff\xff\xff\xff" * (BOX[2] * BOX[3])


def test_t3_update_and_a_library(tmp_path: Path) -> None:
    standin = _folder(tmp_path)
    root = tmp_path / "inner"
    pictures = root / "pictures"
    top, old = standin.picture(3, "top"), standin.picture(9, "top")
    _pictures._write(pictures / "other.png", BOX[2], _pictures._cut(old, 400, BOX))
    (root / "lib.ini").write_text("[library]\napp = app.3dsx\nstrict = yes\ntimes = sd\n"
                                  "[menu]\nshows = a menu\nsteps =\n    wait 1\n")
    (root / "test_library.py").write_text(LIBRARY_TESTS)

    output, outcomes = _pytest(tmp_path, "option", "-p", "libazahar.pytest_plugin", "-o", "laz_states=lib.ini",
                               "--laz-update=missing", str(root / "test_library.py"))
    assert not outcomes["test_write"], output
    assert "differ" in outcomes["test_still_differs"], output
    assert "model is 'old'" in outcomes["test_against_model"] and "'new'" in outcomes["test_against_model"], output
    # the message quotes both paths with repr, which doubles the backslashes of a Windows path
    assert repr(str(root / "other.3dsx")) in outcomes["test_against_app"], output
    assert repr(str(root / "app.3dsx")) in outcomes["test_against_app"], output
    assert "times is 'draw'" in outcomes["test_against_times"], output
    assert "no state 'missing'" in outcomes["test_unknown_state"], output
    assert _read(pictures / "new one.png") == _pictures._cut(top, 400, BOX)
    assert _read(pictures / "other.png") == _pictures._cut(old, 400, BOX), "'missing' leaves a differing one alone"
    listed = output.split("stored pictures written")[1]
    assert listed.count(str(pictures / "new one.png")) == 1 and "other.png" not in listed.split("short test")[0]

    _pictures._write(pictures / "whole other.png", 400, old)
    (root / "test_failing.py").write_text(FAILING_TESTS)
    output, outcomes = _pytest(tmp_path, "conftest", "--laz-update=failing", str(root / "test_failing.py"))
    assert outcomes == {"test_rewrite": ""}, output
    assert _read(pictures / "other.png") == _pictures._cut(top, 400, BOX)
    assert _read(pictures / "whole other.png") == top, "a stored whole screen stays whole"
    assert "whole other.png" in output.split("stored pictures written")[1]


def _has_numpy() -> bool:
    return importlib.util.find_spec("numpy") is not None
