"""The Old 3DS model without a core (phase 49): which console an emulator is, the refusal of the other console's state,
and the switch in the library, the hunt and a live session. Stand-ins only: a real core would end on such a state."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List

import pytest

from libazahar import (MODELS, ArgumentError, Emulator, StateError, StateLibrary, _model, hunt, live, state_model)
from libazahar._cli import main
from libazahar.emulator import sd_folder
from libazahar.errors import HostCrashed
from libazahar.library import _recipe
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import HERE
from test_p13_debug import FakeClient, make  # noqa: F401  (the fixture)
from test_p36_library import THREE, Fake, project
from test_p39_hunt import Stand

KEY = _model.OPTION
OLD_SIZE, NEW_SIZE = 279_445_503, 279_445_504        # one byte below what a New 3DS state holds at least


def head(size: int, descriptor: int = 0x80) -> bytes:
    """The first bytes of a made-up state: the core's 256-byte header and the start of a zstd frame."""
    frame = b"\x28\xb5\x2f\xfd" + bytes((descriptor, 0x48)) + size.to_bytes(4, "little")
    return (b"CST\x1b" + bytes(252) + frame).ljust(300, b"\0")


def state(folder: Path, name: str, size: int) -> Path:
    path = folder / name
    path.write_bytes(head(size))
    return path


def test_the_console_of_a_state_is_read_from_its_headers(tmp_path: Path) -> None:
    new, old = state(tmp_path, "new", NEW_SIZE), state(tmp_path, "old", OLD_SIZE)
    assert (state_model(new), state_model(str(old)), MODELS) == ("new", "old", ("old", "new"))
    raw = bytes(104) + head(OLD_SIZE)
    assert [_model.raw_model(kind(raw)) for kind in (bytes, bytearray, memoryview)] == ["old"] * 3
    assert _model.raw_model(bytes(104) + head(NEW_SIZE)) == "new"
    for name, data in (("nosize", head(NEW_SIZE, 0x00)), ("cut", head(NEW_SIZE)[:264]),
                       ("magic", b"XXXX" + head(NEW_SIZE)[4:])):
        (tmp_path / name).write_bytes(data)
        assert state_model(tmp_path / name) is None, name
    assert state_model(tmp_path / "not there") is None and state_model(tmp_path) is None
    assert _model.raw_model(b"junk") is None
    assert _model.of_pairs([]) == "new" and _model.of_pairs([(KEY, "New 3DS"), (KEY, "Old 3DS")]) == "old"
    assert _model.of_pairs([(KEY, "old")]) is None


def booted_pairs(emu: Emulator) -> List[str]:
    """The values of the console option that the boot request held."""
    return [value for key, value in emu._client.ops("start")[0][4] if key == KEY]


def test_who_decides_the_console(tmp_path: Path, make) -> None:
    new, old = state(tmp_path, "new", NEW_SIZE), state(tmp_path, "old", OLD_SIZE)
    for given, model, pairs in (({}, "new", []), ({"model": "old"}, "old", ["Old 3DS"]),
                                ({"options": {KEY: "Old 3DS"}}, "old", ["Old 3DS"]),
                                ({"options": iter([(KEY, "Old 3DS")])}, "old", ["Old 3DS"]),
                                ({"state": old}, "old", ["Old 3DS"]), ({"state": new}, "new", [])):
        with make(**given) as emu:
            assert (emu.model, booted_pairs(emu)) == (model, pairs), given
            assert emu._client.crash_hint == (_model.CRASH_HINT if model == "old" else "")
    (tmp_path / "profile.txt").write_text(f"{KEY}=Old 3DS\n")
    with make() as emu:
        assert (emu.model, booted_pairs(emu)) == ("old", ["Old 3DS"])
    with make(model="new") as emu:                                   # model= wins over the profile
        assert (emu.model, booted_pairs(emu)) == ("new", ["Old 3DS", "New 3DS"])
    with make(state=new) as emu:                                     # so does the state
        assert (emu.model, booted_pairs(emu)[-1]) == ("new", "New 3DS")
    with pytest.raises(ArgumentError, match="model must be 'old', 'new' or None, not 'Old'"):
        make(model="Old")
    with pytest.raises(ArgumentError, match="model= sets citra_is_new_3ds: remove it from options="):
        make(model="old", options={KEY: "Old 3DS"})


def test_the_other_console_is_refused_before_the_core_sees_it(tmp_path: Path, make, monkeypatch) -> None:
    new, old = state(tmp_path, "new", NEW_SIZE), state(tmp_path, "old", OLD_SIZE)
    kept = sd_folder(tmp_path / "w") / "kept.txt"
    kept.parent.mkdir(parents=True)
    kept.write_text("keep")
    clients: list = []
    monkeypatch.setattr(Emulator, "_new_client", lambda self: clients.append(FakeClient()) or clients[-1])
    for given in ({"state": new, "model": "old"}, {"state": new, "options": {KEY: "Old 3DS"}},
                  {"state": old, "model": "new"}):
        with pytest.raises(StateError, match="this state is from an? (Old|New) 3DS, this emulator is"):
            make(fresh_sd=True, **given)
    assert clients == [] and kept.read_text() == "keep"
    with make(model="old") as emu:
        sent = list(emu._client.requests)
        with pytest.raises(StateError) as caught:
            emu.load_state(new)
        assert str(caught.value) == ("this state is from a New 3DS, this emulator is an Old 3DS: open it in a new "
                                     "Emulator(state=...) without model= and without citra_is_new_3ds in options=")
        with pytest.raises(StateError):
            emu.load_raw_state(bytes(104) + head(NEW_SIZE))
        assert emu._client.requests == sent                          # the stand-in heard nothing of either
        emu.load_state(old)
        emu.load_raw_state(bytes(104) + head(OLD_SIZE))
        assert [op for op, _ in emu._client.requests[len(sent):] if op.endswith("load_state") or op == "raw_load"] == \
            ["load_state", "raw_load"]


def test_a_crash_on_the_old_model_says_what_it_can_be() -> None:
    error = HostCrashed(-11, 11, log_tail="line", hint=_model.CRASH_HINT)
    again = pickle.loads(pickle.dumps(error))
    assert str(error) == str(again) == f"the worker died (signal 11)\n{_model.CRASH_HINT}\n--- host.log tail ---\nline"
    assert again.hint == _model.CRASH_HINT and str(HostCrashed(1, None)) == "the worker died (exit code 1)"


# ---- the library ----
class ModelFake(Fake):
    """The library's stand-in with a console; ``given`` holds the model of each emulator (None: not told)."""

    given: list = []

    def __init__(self, app: Any, workdir: Any, *, model: Any = None, **kwargs: Any) -> None:
        self.model = model
        ModelFake.given.append(model)
        super().__init__(app, workdir, **kwargs)


@pytest.fixture
def stand_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    core = tmp_path / "core.bin"
    core.write_bytes(b"core")
    monkeypatch.setenv("LAZ_CORE", str(core))
    monkeypatch.setattr(StateLibrary, "_factory", ModelFake)
    for name, value in (("on_step", lambda emu, line: None), ("on_save", lambda emu, path: None),
                        ("on_proof", lambda emu: None)):
        monkeypatch.setattr(Fake, name, staticmethod(value))
    for name, value in (("made", []), ("pictures", {}), ("fixed", {})):
        monkeypatch.setattr(Fake, name, value)
    ModelFake.given = []


def test_the_library_keeps_old_states_apart(tmp_path: Path, stand_in, capsys) -> None:
    file = project(tmp_path)
    states = file.parent / "states"
    new = StateLibrary(file)
    new.make(["c"])
    plain = _recipe(new._states["c"], new._settings)
    record = new._ingredients(new._states["c"])
    assert plain == "parent=\nfixed_ids=1\nstop_on_fault=1\nwait 5" and "model" not in record
    assert (new.model, new.path("c"), ModelFake.given) == ("new", states / "c" / "state", [None])
    old = StateLibrary(file, model="old")
    assert old.model == "old" and _recipe(old._states["c"], old._settings) == \
        "parent=\nfixed_ids=1\nstop_on_fault=1\nmodel=old\nwait 5"
    assert old._ingredients(old._states["c"])["model"] == "old"
    with pytest.raises(StateError, match="--model old"):
        old.path("c")
    assert old.path("c", make=True) == states / "old.model" / "c" / "state" and ModelFake.given == [None, "old"]
    assert [row.why for row in StateLibrary(file).status() if row.name == "c"] == \
        [row.why for row in old.status() if row.name == "c"] and new.path("c") == states / "c" / "state"
    assert main(["states", "path", str(file), "c", "--model", "old"]) == 0
    assert str(states / "old.model" / "c" / "state") in capsys.readouterr().out
    file.write_text(THREE.replace("seed = seed\n", "seed = seed\nmodel = old\n"))
    assert (StateLibrary(file).model, StateLibrary(file, model="new").model) == ("old", "new")
    file.write_text(THREE.replace("seed = seed\n", "seed = seed\nmodel = Old\n"))
    with pytest.raises(ArgumentError, match=r"\[library\] model must be old or new, not 'Old'"):
        StateLibrary(file)
    with pytest.raises(ArgumentError, match="model must be 'old', 'new' or None"):
        StateLibrary(file, model="both")


# ---- the hunt ----
PLAYED: list = []


class Clean(Stand):
    """A picture that always changes: no finding. It records what it was told to run."""

    def __init__(self, *args: Any, model: Any = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.model, self.frame = model, 0

    def run(self, count, *, inputs=(), **kwargs):
        PLAYED.append((self.model, count, repr(list(inputs))))
        return super().run(count, inputs=inputs, **kwargs)

    def screens(self):
        self.frame += 1
        return str(self.frame).encode(), b""


class CrashesOnOld(Clean):
    def run(self, count, *, inputs=(), **kwargs):
        if self.model == "old":
            raise HostCrashed(-11, 11)
        return super().run(count, inputs=inputs, **kwargs)


def hunted(capsys, *argv: Any):
    code = main(["hunt", *[str(a) for a in argv]])
    out = capsys.readouterr()
    return code, out.out + out.err


def test_the_hunt_on_both_consoles(tmp_path: Path, stand_in, monkeypatch, capsys) -> None:
    file = project(tmp_path)
    small = ("--sessions", 1, "--frames", 600, "--copies", 1)
    del PLAYED[:]
    monkeypatch.setattr(hunt, "Emulator", Clean)
    code, said = hunted(capsys, file, "c", "--model", "both", *small)
    assert code == 0 and said.index("New 3DS: 0 finding(s)") < said.index("Old 3DS: 0 finding(s)"), said
    played = {model: [row[1:] for row in PLAYED if row[0] == model] for model in MODELS}
    assert played["old"] == played["new"] != [] and [row[0] for row in PLAYED][0] == "new"
    reports = [(file.parent / name / "report.md").read_text() for name in ("states-hunt", "states-hunt-old")]
    assert "Model: New 3DS" in reports[0] and hunt.OLD_SPEED not in reports[0]
    assert f"Model: Old 3DS\n{hunt.OLD_SPEED}\n" in reports[1]
    assert all("ZL" not in text and "ZR" not in text for text in reports)

    monkeypatch.setattr(hunt, "Emulator", CrashesOnOld)
    code, said = hunted(capsys, file, "c", "--model", "both", "--out", tmp_path / "o", *small)
    assert code == 1 and "New 3DS: 0 finding(s)" in said and "Old 3DS: 1 finding(s)" in said and hunt.OLD_SPEED in said
    found = tmp_path / "o-old" / "finding-01-HostCrashed"
    assert (tmp_path / "o" / "report.md").is_file() and "# model: old\n" in (found / "steps.txt").read_text()
    code, said = hunted(capsys, file, "--replay", found)
    assert code == 1, said                                  # it failed again, so the replay's emulator was an Old one
    code, said = hunted(capsys, file, "--replay", found, "--model", "new")
    assert code == 2 and "--replay takes its console from the finding: give no --model" in said

    monkeypatch.setattr(Fake, "on_step", staticmethod(lambda emu, line: "fault" if emu.model == "old" else None))
    other = project(tmp_path / "again")
    monkeypatch.setattr(hunt, "Emulator", Clean)
    code, said = hunted(capsys, other, "c", "--model", "both", *small)
    assert code == 1 and "New 3DS: 0 finding(s)" in said and "Old 3DS: not hunted: " in said, said


# ---- a live session ----
def holder(model_of_the_fake: str) -> str:
    """The holder with a fake emulator that has a console: ``model=`` when given, else ``model_of_the_fake``."""
    return (f"import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,{str(HERE)!r});"
            "from fakeemu import FakeEmu\nfrom libazahar._live_holder import main\n"
            "class Console(FakeEmu):\n"
            "    def __init__(self, *a, model=None, **k):\n"
            f"        self.model = model or {model_of_the_fake!r}\n"
            "        super().__init__(*a, **k)\n"
            "sys.exit(main(sys.argv[1], Console))")


@pytest.mark.parametrize("flags, console", ((("--model", "old"), "new"), ((), "old")))
def test_a_live_session_keeps_the_console_in_its_recipe(cli, monkeypatch, flags: tuple, console: str) -> None:
    """With the flag the holder is told; without it the console comes from the emulator (an Old state does that)."""
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", holder(console))
    code, ready = cli("live", "start", "m", cli.app, *flags)
    assert code == 0, ready
    assert cli("live", "do", "m", "wait 3", "--embed", "none")[0] == 0
    assert cli("live", "reset", "m")[0] == 0
    assert cli("live", "do", "m", "wait 2", "--embed", "none")[0] == 0
    code, reply = cli("live", "status", "m")
    assert code == 0 and reply["model"] == "old", reply
    saved = json.loads((live.live_root() / "m" / "session.json").read_text())["model"]
    assert saved == ("old" if flags else None)
    for segment in (1, 2):
        code, reply = cli("live", "recipe", "m", "--segment", segment)
        assert code == 0, reply
        argv = reply["command"]
        assert argv[argv.index("--model") + 1] == "old", argv
