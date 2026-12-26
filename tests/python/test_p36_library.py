"""The state library without an emulator (docs/plans/roadmap-5.md 4.5, rows L1 to L7).

A stand-in takes the place of the Emulator. It writes what a save writes and leaves linked files out with the real
``_links.Store.finish_save``, so the ``.links`` files are real.
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from libazahar import StateLibrary, _links, _live_win, library
from libazahar.errors import ArgumentError, GuestError, HostError, StateError

REPO = Path(__file__).resolve().parents[2]


class Fake:
    """The part of Emulator that the library uses. ``made`` lists the states in the order of their boots; a test sets
    ``on_step``, ``on_save`` or ``on_proof`` to step in, and ``pictures`` to choose the bytes of a state's picture."""

    made: list = []
    on_step = staticmethod(lambda emu, line: None)
    on_save = staticmethod(lambda emu, path: None)
    on_proof = staticmethod(lambda emu: None)
    pictures: dict = {}
    fixed: dict = {}

    def __init__(self, app, workdir, *, core, sd_links=(), sd_seed=None, fixed_ids=True, state=None):
        self.name = Path(workdir).name
        self.sd = Path(workdir) / "sys" / "Azahar" / "sdmc"
        self.sd.parent.mkdir(parents=True, exist_ok=True)
        if state is None:
            Fake.fixed[self.name] = fixed_ids
        (Path(workdir) / "host.log").write_text("the log of the stand-in\n")
        if state is not None:
            shutil.copytree(f"{state}.sd", self.sd)
        elif sd_seed is not None:
            shutil.copytree(sd_seed, self.sd)
        else:
            self.sd.mkdir()
        self.store = _links.Store(Path(workdir))
        self.links = [self.store.place(Path(source), self.sd / place, place) for source, place in sd_links]
        Fake.made.append(self.name)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def do(self, line, stop_on_fault=True):
        stopped = Fake.on_step(self, line)
        if stopped:
            return SimpleNamespace(stopped_by=stopped)
        words = line.split()
        if "until" in words:
            at = words.index("until")
            seen = self.sd / words[at + 1]
            seen.parent.mkdir(parents=True, exist_ok=True)
            seen.write_text(f"{words[at + 2]}\n")
            return SimpleNamespace(stopped_by="sd_text")
        return SimpleNamespace(stopped_by="frames")

    def save_state(self, path, thumbnail=True, leave_links_out=False):
        path = Path(path)
        path.write_bytes(b"state of " + self.name.encode())
        shutil.copytree(self.sd, f"{path}.sd")
        Path(f"{path}.meta").write_text("meta")
        Path(f"{path}.png").write_bytes(Fake.pictures.get(self.name, b"picture"))
        self.store.finish_save(path, self.links, leave_links_out)
        Fake.on_save(self, path)
        return SimpleNamespace(frame_total=7)

    def load_state(self, path):
        assert Path(path).is_file()

    def run(self, frames, stop_on_fault=True):
        return SimpleNamespace(stopped_by=Fake.on_proof(self) or "frames")

    def stats(self):
        return SimpleNamespace(core_version="fake-1")

    def shot(self, prefix):
        Path(f"{prefix}_top.png").write_bytes(b"last picture")


@pytest.fixture(autouse=True)
def stand_in(monkeypatch, tmp_path):
    core = tmp_path / "core.bin"
    core.write_bytes(b"core one")
    monkeypatch.setenv("LAZ_CORE", str(core))
    monkeypatch.setattr(StateLibrary, "_factory", Fake)
    Fake.made = []
    Fake.on_step = staticmethod(lambda emu, line: None)
    Fake.on_save = staticmethod(lambda emu, path: None)
    Fake.on_proof = staticmethod(lambda emu: None)
    Fake.pictures = {}
    Fake.fixed = {}
    return core


THREE = """[library]
app = app.3dsx
folder = states
seed = seed

[a]
shows = first
steps =
    wait 10; until app/log.txt READY 100

[b]
parent = a
shows = second
steps = wait 5

[c]
shows = third
steps = wait 5
"""


def project(tmp_path: Path, text: str = THREE) -> Path:
    """A library file with its app and seed beside it."""
    root = tmp_path / "project"
    (root / "seed" / "app").mkdir(parents=True)
    (root / "seed" / "app" / "keep.txt").write_text("keep")
    (root / "app.3dsx").write_bytes(b"app one")
    (root / "states.ini").write_text(text)
    return root / "states.ini"


def results(done):
    return [(m.name, m.result) for m in done]


def why(lib):
    return {s.name: s.why for s in lib.status()}


def folder_bytes(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


# ---- L1 ----
def test_l1_the_example_file_is_read_as_written():
    lib = StateLibrary(REPO / "examples" / "states.ini")
    examples = (REPO / "examples").resolve()
    settings = lib._settings
    assert settings.app == (REPO / "build" / "app.3dsx").resolve()
    assert settings.folder == examples / "states"
    assert settings.links == (((examples / "owned" / "game.bin"), "app/game.bin"),)
    assert settings.fixed_ids is True and settings.stop_on_fault is True
    title, menu = lib._states["title"], lib._states["menu"]
    assert list(lib._states) == ["title", "menu"]
    assert title.shows == "title screen, no menu" and title.parent is None and title.seed == examples / "seeds" / "plain"
    assert title.steps == ("wait 300; until app/log.txt READY 1800", "press START 10; wait 120")
    assert menu.parent == "title" and menu.seed is None and menu.steps == ("press START 10; wait 150",)


HEAD = "[library]\napp = app.3dsx\n"
STATE = "[s]\nshows = x\nsteps = wait 1\n"

# (the file, what the message names: the section or None, and a part of the reason)
BAD = [
    ("app = app.3dsx\n", None, "before the first section"),
    (HEAD + STATE + STATE, "s", "there twice"),
    (HEAD + STATE + "shows = y\n", "s", "there twice"),
    (HEAD + "[s]\nshows = x\nsteps = wait 1\nnonsense\n", "s", "not a 'key = value' line"),
    (HEAD + "speed = 2\n" + STATE, "library", "unknown key 'speed'"),
    (HEAD + STATE + "show = x\n", "s", "unknown key 'show'"),
    (HEAD + "fixed_ids = true\n" + STATE, "library", "must be yes or no"),
    (HEAD + "stop_on_fault = 1\n" + STATE, "library", "must be yes or no"),
    ("[library]\n" + STATE, "library", "no app"),
    (HEAD + "folder = app.3dsx\n" + STATE, "library", "is a file"),
    (HEAD + "links = app.3dsx\n" + STATE, "library", "SOURCE=SD/PLACE"),
    (HEAD + "links = game.bin=../x\n" + STATE, "library", "links:"),
    (HEAD + "links =\n    one=a/g\n    two=A/G\n" + STATE, "library", "twice"),
    (HEAD + "[a b]\nshows = x\nsteps = wait 1\n", "a b", "letters, digits"),
    (HEAD + "[Con]\nshows = x\nsteps = wait 1\n", "Con", "Windows keeps"),
    (HEAD + STATE + "[S]\nshows = x\nsteps = wait 1\n", "S", "upper and lower case"),
    (HEAD + "[s]\nsteps = wait 1\n", "s", "shows is missing"),
    (HEAD + "[s]\nshows = x\n", "s", "steps is missing"),
    (HEAD + STATE + "parent = gone\n", "s", "unknown parent"),
    (HEAD + STATE + "[t]\nparent = s\nseed = seed\nshows = x\nsteps = wait 1\n", "t", "seed does not go with parent"),
    (HEAD + "[s]\nshows = x\nsteps =\n    wait 1\n    jump 3\n", "s", "steps line 2"),
    (HEAD + "[s]\nshows = x\nsteps = wait 1; until ../x R 5\n", "s", "steps line 1"),
    (HEAD + "[s]\nshows = x\nsteps = home\n", "s", "not possible in a library"),
    (HEAD + "[s]\nshows = x\nsteps = motion 0 0 0 0 0 0 2\n", "s", "not possible in a library"),
    (HEAD + "[s]\nshows = x\nsteps = wait 2; shot\n", "s", "not possible in a library"),
    (HEAD + STATE + "parent = t\n[t]\nparent = s\nshows = x\nsteps = wait 1\n", "s", "circle"),
    (HEAD + "folder = seed\n" + STATE + "seed = seed\n", "library", "is or lies in the seed"),
    (HEAD + "folder = seed/in\nseed = seed\n" + STATE, "library", "is or lies in the seed"),
    (HEAD + "folder = .\n" + STATE, "library", "lies in the library folder"),
    (HEAD + "folder = states\nseed = states/seed\n" + STATE, "library", "lies in the library folder"),
    (HEAD + "folder = states\nlinks = states/g=a/g\n" + STATE, "library", "lies in the library folder"),
]


@pytest.mark.parametrize("text, section, reason", BAD, ids=[f"{n}-{row[2]}" for n, row in enumerate(BAD)])
def test_l1_a_bad_file_is_refused_with_file_and_section(tmp_path, text, section, reason):
    file = project(tmp_path, text)
    (file.parent / "states" / "seed").mkdir(parents=True)       # things that would lie in the library folder
    (file.parent / "states" / "g").write_text("x")
    with pytest.raises(ArgumentError) as caught:
        StateLibrary(file)
    message = str(caught.value)
    assert message.startswith(f"{file}: [{section}] " if section else f"{file}: ")
    assert reason in message
    assert Fake.made == []


def test_l1_a_file_that_is_not_there(tmp_path):
    with pytest.raises(ArgumentError, match="cannot be read"):
        StateLibrary(tmp_path / "none.ini")


def test_l1_an_input_that_is_not_there(tmp_path):
    file = project(tmp_path)
    (file.parent / "app.3dsx").unlink()
    lib = StateLibrary(file)
    assert why(lib)["a"].startswith("the app is not there")
    with pytest.raises(ArgumentError, match=r"\[a\] the app is not there"):
        lib.make()
    assert Fake.made == [] and not (file.parent / "states").exists()


# ---- L2 ----
def test_l2_every_reason_an_old_state_has(tmp_path, stand_in, monkeypatch):
    file = project(tmp_path)
    root, states = file.parent, file.parent / "states"
    lib = StateLibrary(file)
    assert why(lib) == {"a": "missing", "b": "missing", "c": "missing"}
    assert results(lib.make()) == [("a", "made"), ("b", "made"), ("c", "made")]
    assert why(lib) == {"a": "", "b": "", "c": ""}
    assert results(lib.make()) == [("a", "fresh"), ("b", "fresh"), ("c", "fresh")]
    good = tmp_path / "good"
    shutil.copytree(states, good)

    def restore():
        shutil.rmtree(states)
        shutil.copytree(good, states)

    def reason(name="a"):
        found = why(StateLibrary(file))[name]
        restore()
        return found

    (states / "a" / "state").write_bytes(b"short")
    assert reason() == "damaged: state is 5 bytes, not 10"
    (states / "a" / "state.meta").unlink()
    assert reason() == "damaged: state.meta is not there"
    (states / "a" / "record.json").unlink()
    assert reason() == "damaged: record.json is not there"
    with monkeypatch.context() as patch:
        real = library._system()
        patch.setattr(library, "_system", lambda: "another")
        assert why(lib)["a"] == f"made on {real}"

    (root / "app.3dsx").write_bytes(b"app two")
    assert why(lib) == {"a": "the app was rebuilt", "b": "the app was rebuilt", "c": "the app was rebuilt"}
    (root / "app.3dsx").write_bytes(b"app one")
    stand_in.write_bytes(b"core two")
    assert why(lib)["a"] == "the core changed (it was fake-1)"
    stand_in.write_bytes(b"core one")

    for old, new in (("first", "first, renamed"), ("shows = third", "shows =   third")):
        file.write_text(THREE.replace(old, new))
        assert why(StateLibrary(file)) == {"a": "", "b": "", "c": ""}, "what a state shows never ages it"
    for changed in (THREE.replace("READY 100", "READY 101"),
                    THREE.replace("seed = seed\n", "seed = seed\nfixed_ids = no\n"),
                    THREE.replace("seed = seed\n", "seed = seed\nstop_on_fault = no\n")):
        file.write_text(changed)
        assert why(StateLibrary(file))["a"] == "the recipe changed"
    file.write_text(THREE.replace("READY 100", "READY 101"))
    assert why(StateLibrary(file)) == {"a": "the recipe changed", "b": "its parent a is old", "c": ""}
    file.write_text(THREE.replace("wait 10; until", "wait  10;   until"))
    assert why(StateLibrary(file))["a"] == ""
    file.write_text(THREE)

    lib.make(["a"], force=True)
    assert why(lib) == {"a": "", "b": "its parent a was made again", "c": ""}
    restore()

    seed = root / "seed"
    (seed / ".DS_Store").write_bytes(b"the Finder")
    assert why(lib)["a"] == ""
    (seed / ".hidden").write_bytes(b"one")
    assert why(lib) == {"a": "the seed changed", "b": "its parent a is old",
                        "c": "the seed changed"}
    (seed / ".hidden").unlink()


def test_l2_a_seed_follows_its_symlinks(tmp_path):
    file = project(tmp_path)
    seed, behind = file.parent / "seed", tmp_path / "behind"
    behind.mkdir()
    (behind / "file").write_text("one")
    try:
        (seed / "linked").symlink_to(behind, target_is_directory=True)
    except OSError:                     # Windows without the right to make links
        pytest.skip("this system cannot make symlinks")
    lib = StateLibrary(file)
    lib.make()
    assert why(lib)["a"] == ""
    (behind / "file").write_text("two!")
    assert why(lib)["a"] == "the seed changed"
    (behind / "again").symlink_to(seed, target_is_directory=True)
    assert "leads back into itself" in why(lib)["a"]


def test_l2_a_linked_file_changed_or_moved(tmp_path):
    text = THREE.replace("seed = seed\n", "seed = seed\nlinks = owned/game.bin=app/game.bin\n")
    file = project(tmp_path, text)
    root = file.parent
    (root / "owned").mkdir()
    (root / "owned" / "game.bin").write_bytes(b"game one")
    lib = StateLibrary(file)
    lib.make()
    saved = root / "states" / "a"
    assert (saved / "state.links").is_file() and not (saved / "state.meta").exists()
    assert not (saved / "state.sd" / "app" / "game.bin").exists()
    assert why(lib) == {"a": "", "b": "", "c": ""}
    (root / "owned" / "game.bin").write_bytes(b"game two")
    assert why(lib)["a"] == "app/game.bin changed"
    (root / "owned" / "game.bin").write_bytes(b"game one")
    file.write_text(text.replace("=app/game.bin", "=app/other.bin"))
    assert why(StateLibrary(file))["a"] == "the linked files changed"

    moved = tmp_path / "moved"
    file.write_text(text)
    shutil.copytree(root, moved)
    shutil.rmtree(root)                 # the INI, the states and the linked file are all at a new path now
    lib = StateLibrary(moved / "states.ini")
    assert why(lib)["a"] == "app/game.bin moved"
    assert why(lib)["c"] == "app/game.bin moved"
    lib.make()
    assert why(lib) == {"a": "", "b": "", "c": ""}
    links = _links.read_links(moved / "states" / "a" / "state")
    assert [link.source for link in links.files] == [str((moved / "owned" / "game.bin").resolve())]


# ---- L3 ----
def test_l3_a_failed_parent_skips_its_child_and_a_new_picture_is_said(tmp_path):
    file = project(tmp_path)
    lib = StateLibrary(file)

    def broken(emu, line):
        if emu.name == "a":
            raise HostError("the stand-in breaks")

    Fake.on_step = staticmethod(broken)
    seen = []
    done = lib.make(report=seen.append)
    assert results(done) == [("a", "failed"), ("b", "skipped"), ("c", "made")]
    assert tuple(seen) == done
    assert done[0].why == "steps line 1: the stand-in breaks" and done[1].why == "its parent a failed"
    assert Fake.made == ["a", "c"]
    evidence = file.parent / "states" / ".work" / "a"
    assert sorted(p.name for p in evidence.iterdir()) == ["host.log", "last_top.png"]
    from libazahar._cli import main
    assert main(["states", "make", str(file)]) == 1

    Fake.on_step = staticmethod(lambda emu, line: None)
    Fake.pictures = {"a": b"picture one"}
    assert results(lib.make()) == [("a", "made"), ("b", "made"), ("c", "fresh")]
    assert not (file.parent / "states" / ".work").exists()
    Fake.pictures = {"a": b"picture two"}
    done = lib.make(["a"], force=True)
    assert [(m.name, m.picture_changed) for m in done] == [("a", True)]


def test_l3_parents_come_first_whatever_the_file_order(tmp_path):
    text = "[library]\napp = app.3dsx\n[kid]\nparent = mum\nshows = x\nsteps = wait 1\n" \
           "[other]\nshows = x\nsteps = wait 1\n[mum]\nshows = x\nsteps = wait 1\n"
    lib = StateLibrary(project(tmp_path, text))
    assert results(lib.make(["kid"])) == [("mum", "made"), ("kid", "made")]
    assert results(lib.make("kid")) == [("kid", "fresh")]          # one name, not its letters
    with pytest.raises(ArgumentError, match="no state 'nobody'"):
        lib.make(["nobody"])


# ---- L4 ----
def test_l4_a_making_that_fails_leaves_the_old_state_byte_for_byte(tmp_path):
    file = project(tmp_path)
    root, states = file.parent, file.parent / "states"
    lib = StateLibrary(file)
    lib.make(["a"])
    old = folder_bytes(states / "a")

    def refused(*_):
        raise StateError("cannot save: the stand-in says no")

    def rebuild(emu, line):
        (root / "app.3dsx").write_bytes(b"app two")

    def word_there(emu, line):
        raise AssertionError("no step may run")

    def check(expected, **hooks):
        for name, hook in hooks.items():
            setattr(Fake, name, staticmethod(hook))
        done = lib.make(["a"], force=True)
        assert results(done) == [("a", "failed")]
        assert expected in done[0].why
        assert folder_bytes(states / "a") == old
        assert [p.name for p in states.glob(".new-*")] == [] and [p.name for p in states.glob(".old-*")] == []
        for name in hooks:
            setattr(Fake, name, staticmethod(lambda *a: None))

    check("the stand-in says no", on_save=refused)
    check("the stand-in says no", on_proof=refused)
    check("the app changed while the state was made", on_step=rebuild)
    assert why(lib)["a"] == "the app was rebuilt"
    (root / "app.3dsx").write_bytes(b"app one")
    (root / "seed" / "app" / "log.txt").write_text("READY\n")
    check("READY is already in app/log.txt: name a word that comes later", on_step=word_there)


# ---- L5 ----
def test_l5_a_swap_that_a_kill_cut_off_is_repaired_first(tmp_path):
    file = project(tmp_path)
    states = file.parent / "states"
    lib = StateLibrary(file)
    lib.make()
    a = folder_bytes(states / "a")

    (states / "a").rename(states / ".old-a")              # killed between the two renames
    (states / ".new-a").mkdir()
    (states / ".work" / "a").mkdir(parents=True)
    Fake.made = []
    Fake.on_step = staticmethod(lambda emu, line: None)
    assert results(lib.make(["c"])) == [("c", "fresh")]
    assert folder_bytes(states / "a") == a and Fake.made == []
    assert [p.name for p in states.iterdir() if p.name.startswith(".")] == [".lock"]

    shutil.copytree(states / "a", states / ".old-a")      # killed after the renames, before the delete
    (states / ".old-a" / "state").write_bytes(b"the older one")
    assert results(lib.make(["a"], force=True)) == [("a", "made")]
    assert not (states / ".old-a").exists()

    shutil.copytree(states / "a", states / ".old-a")
    lib.make(["c"])
    assert not (states / ".old-a").exists() and (states / "a" / "record.json").is_file()


def test_l5_a_folder_that_is_not_a_states_folder_is_left_alone(tmp_path):
    file = project(tmp_path)
    states = file.parent / "states"
    (states / "a").mkdir(parents=True)
    (states / "a" / "mine.txt").write_text("not a state")
    lib = StateLibrary(file)
    done = lib.make(["a"])
    assert results(done) == [("a", "failed")] and "holds other files" in done[0].why
    assert (states / "a" / "mine.txt").read_text() == "not a state" and Fake.made == []


def test_l5_a_state_whose_section_is_gone_stays(tmp_path, capsys):
    file = project(tmp_path)
    lib = StateLibrary(file)
    lib.make()
    file.write_text(THREE.split("[c]")[0])
    assert StateLibrary(file)._not_in_file() == ["c"]
    from libazahar._cli import main
    assert main(["states", "list", str(file)]) == 0
    assert capsys.readouterr().out == "a  fresh  first\nb  fresh  second\nc  not in the file\n"
    assert (file.parent / "states" / "c" / "state").is_file()


# ---- L6 ----
def test_l6_two_makers_make_each_state_once(tmp_path):
    file = project(tmp_path)
    first, second = StateLibrary(file), StateLibrary(file)
    waiting, inside = threading.Event(), threading.Event()
    second._on_wait = lambda text: waiting.set()

    def hold(emu, line):
        inside.set()
        assert waiting.wait(20), "the second maker never asked for the lock"

    Fake.on_step = staticmethod(hold)
    got, errors = {}, []

    def ask(key, lib):
        try:
            got[key] = lib.path("b", make=True)
        except BaseException as exc:     # a thread's failure is the test's failure
            errors.append(exc)

    one = threading.Thread(target=ask, args=(1, first))
    two = threading.Thread(target=ask, args=(2, second))
    one.start()
    assert inside.wait(20)
    two.start()
    one.join(30)
    two.join(30)
    assert errors == []
    assert sorted(Fake.made) == ["a", "b"]
    assert got[1] == got[2] == (file.parent / "states" / "b" / "state").resolve()


def test_l6_a_wait_that_runs_out_writes_nothing(tmp_path, monkeypatch, capsys):
    from libazahar import _slots
    from libazahar._cli import main
    file = project(tmp_path)
    states = file.parent / "states"
    states.mkdir()
    monkeypatch.setenv("LAZ_SLOT_TIMEOUT", "0.3")
    with _slots.try_lock(states / ".lock"):
        with pytest.raises(HostError) as caught:
            StateLibrary(file).make()
        assert str(caught.value) == f"waited 0.3 s for another process that makes states in {states.resolve()}"
        assert main(["states", "make", str(file)]) == 13
    assert "waiting for another process" in capsys.readouterr().err
    assert [p.name for p in states.iterdir()] == [".lock"] and Fake.made == []


def test_l6_path_of_an_old_state(tmp_path, capsys):
    from libazahar._cli import main
    from libazahar.library import _quoted
    file = project(tmp_path)
    lib = StateLibrary(file)
    with pytest.raises(StateError) as caught:
        lib.path("a")
    assert str(caught.value) == (f"state a is old: missing. Make it: python -m libazahar states make {_quoted(file)} a")
    assert main(["states", "path", str(file), "a"]) == 1
    assert Fake.made == []
    lib.make()
    capsys.readouterr()
    assert main(["states", "path", str(file), "a"]) == 0
    assert capsys.readouterr().out.strip() == str((file.parent / "states" / "a" / "state").resolve())


# ---- L7 ----
def test_l7_no_room_on_windows_ends_the_making_and_keeps_the_state(tmp_path, monkeypatch):
    file = project(tmp_path)
    states = file.parent / "states"
    lib = StateLibrary(file)
    lib.make(["a"])
    old = folder_bytes(states / "a")
    Fake.made = []

    def refuse(held_live):
        raise HostError("free RAM 1.0 GB, need 2.9 GB")

    monkeypatch.setattr(library, "_ON_WINDOWS", True)
    monkeypatch.setattr(_live_win, "check_ram", refuse)
    with pytest.raises(HostError, match="free RAM 1.0 GB, need 2.9 GB"):
        lib.make(["a"], force=True)
    from libazahar._cli import main
    assert main(["states", "make", str(file), "a", "--force"]) == 13
    assert Fake.made == [] and folder_bytes(states / "a") == old


# ---- the safety code ----
def test_l4_a_work_folder_that_cannot_be_cleared_fails_the_state(tmp_path, monkeypatch):
    file = project(tmp_path)
    work = file.parent.resolve() / "states" / ".work" / "c"
    (work / "sys").mkdir(parents=True)
    real = shutil.rmtree
    monkeypatch.setattr(shutil, "rmtree", lambda path, *a, **k: None if Path(path) == work else real(path, *a, **k))
    done = StateLibrary(file).make(["c"])
    assert results(done) == [("c", "failed")] and "is in use and cannot be cleared" in done[0].why
    assert Fake.made == [] and not (file.parent / "states" / "c").exists()


def test_l4_a_stop_an_error_and_a_written_link_fail_the_state(tmp_path):
    file = project(tmp_path)
    states = file.parent / "states"
    lib = StateLibrary(file)
    lib.make(["c"])
    old = folder_bytes(states / "c")

    def raising(exc):
        def hook(*_):
            raise exc
        return hook

    for name, hook, expected in (
            ("on_step", lambda emu, line: "fault", "steps line 1: the app stopped (fault)"),
            ("on_step", lambda emu, line: "guest_exited", "steps line 1: the app stopped (guest_exited)"),
            ("on_step", raising(GuestError("planted")), "steps line 1: the app stopped (guest_error)"),
            ("on_proof", lambda emu: "fault", "the new state was loaded and the app stopped (fault)"),
            ("on_proof", raising(GuestError("planted")), "planted"),
            ("on_save", raising(StateError("cannot leave g out: the app wrote to it")),
             "the app wrote to it; keep what the app writes in another file")):
        setattr(Fake, name, staticmethod(hook))
        done = lib.make(["c"], force=True)
        assert results(done) == [("c", "failed")] and expected in done[0].why, done
        assert folder_bytes(states / "c") == old
        setattr(Fake, name, staticmethod(lambda *a: None))


def test_l5_a_swap_that_cannot_finish_keeps_the_old_state(tmp_path, monkeypatch):
    file = project(tmp_path)
    states = file.parent / "states"
    lib = StateLibrary(file)
    lib.make(["c"])
    old = folder_bytes(states / "c")
    monkeypatch.setattr(library, "RENAME_TRIES_S", 0.0)
    real = os.rename

    def no_new(source, dest):               # the new folder cannot take the place: the old one is put back
        if Path(source).name == ".new-c":
            raise OSError("planted")
        real(source, dest)

    def nothing_in(source, dest):           # and the put-back fails too: .old-c stays
        if Path(dest).name == "c":
            raise OSError("planted")
        real(source, dest)

    def interrupted(source, dest):          # Ctrl-C right after the new folder took its place
        real(source, dest)
        if Path(source).name == ".new-c":
            raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(os, "rename", no_new)
        done = lib.make(["c"], force=True)
        assert results(done) == [("c", "failed")] and "is in use" in done[0].why
        assert folder_bytes(states / "c") == old
        patch.setattr(os, "rename", nothing_in)
        assert results(lib.make(["c"], force=True)) == [("c", "failed")]
        assert not (states / "c").exists() and folder_bytes(states / ".old-c") == old
        with pytest.raises(HostError, match="cannot repair the library folder"):
            lib.make(["c"])
        assert folder_bytes(states / ".old-c") == old
    assert results(lib.make(["c"])) == [("c", "fresh")] and folder_bytes(states / "c") == old
    with monkeypatch.context() as patch:
        patch.setattr(os, "rename", interrupted)
        with pytest.raises(KeyboardInterrupt):
            lib.make(["c"], force=True)
    assert results(lib.make(["c"])) == [("c", "fresh")] and not (states / ".old-c").exists()


def test_l5_repair_beside_a_half_or_a_foreign_folder(tmp_path):
    file = project(tmp_path)
    states = file.parent / "states"
    lib = StateLibrary(file)
    lib.make(["c"])
    old = folder_bytes(states / "c")
    (states / "c").rename(states / ".old-c")
    (states / "c").mkdir()                                  # half a state: no record.json
    (states / "c" / "state").write_bytes(b"half")
    assert results(lib.make(["c"])) == [("c", "fresh")] and folder_bytes(states / "c") == old
    (states / "c").rename(states / ".old-c")
    (states / "c").mkdir()
    (states / "c" / "mine.txt").write_bytes(b"somebody's")
    assert results(lib.make(["c"])) == [("c", "failed")]
    assert folder_bytes(states / ".old-c") == old and folder_bytes(states / "c") == {"mine.txt": b"somebody's"}


def test_l1_the_switches_reach_the_emulator(tmp_path):
    lib = StateLibrary(project(tmp_path))
    lib.make(["c"])
    assert Fake.fixed == {"c": True}
    text = THREE.replace("seed = seed\n", "seed = seed\nfixed_ids = no\n")
    (tmp_path / "project" / "states.ini").write_text(text)
    StateLibrary(tmp_path / "project" / "states.ini").make(["c"])
    assert Fake.fixed == {"c": False}


def test_l1_app_folder_and_json_on_the_command_line(tmp_path, capsys):
    from libazahar._cli import main
    file = project(tmp_path)
    app, folder = tmp_path / "another app.3dsx", tmp_path / "elsewhere"
    app.write_bytes(b"app two")
    given = [str(file), "--app", str(app), "--folder", str(folder)]
    assert main(["states", "make", *given, "c", "--json"]) == 0
    reply = json.loads(capsys.readouterr().out)
    assert reply["ok"] is True and [(s["name"], s["result"]) for s in reply["states"]] == [("c", "made")]
    assert (folder / "c" / "state").is_file() and not (file.parent / "states").exists()
    with pytest.raises(SystemExit) as stop:
        main(["states", "make", str(file), "--bogus", "c"])
    assert stop.value.code == 2 and "--bogus" in capsys.readouterr().err
    assert main(["states", "list", *given, "--json"]) == 0
    reply = json.loads(capsys.readouterr().out)
    assert [s["fresh"] for s in reply["states"]] == [False, False, True] and reply["not_in_the_file"] == []
    with pytest.raises(StateError) as caught:
        StateLibrary(file, app=app, folder=folder).path("a")
    quoted = subprocess.list2cmdline([str(app)]) if sys.platform == "win32" else shlex.quote(str(app))
    assert f" --app {quoted} " in str(caught.value) and quoted != str(app)
