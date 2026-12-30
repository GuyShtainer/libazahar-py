"""Phase 54, rows L1 to L4: the settings ``strict`` and ``times`` reach the core from every way in, wrong words are
refused, an older core names lazpy.11, recipes and library keys change only with a setting on, and a live session
replays to the same words. L1 to L3 use stand-ins and boot nothing; L4 takes two boots of a lazpy.11 core."""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

import pytest

from conftest import need_source_app
from libazahar import Emulator, StateLibrary, _abi, _cli, _paths, _worker, live
from libazahar._client import WorkerClient
from libazahar._live_proto import core_flags
from libazahar.errors import ArgumentError
from libazahar.library import _recipe
from test_p53_live import box, cli, reply_of  # noqa: F401  (box is a fixture)
from test_p54_words import _WORDS, DONE, TICKS_PER_MS

STRICT = ("citra_lazpy_strict", "on")
SD = ("citra_lazpy_sd_times", "on")
DRAW = ("citra_lazpy_draw_times", "on")
SPEEDUP = ("citra_lazpy_speedup", "on")


class _Asked(Exception):
    """The stand-in worker was asked to start: the arguments are what the test reads."""


def _start_args(monkeypatch: pytest.MonkeyPatch, work: Path, **settings: Any) -> tuple:
    """Construct an Emulator up to the worker's ``start``: ``(its core option pairs, its boot-only options)``."""
    seen: list = []

    def request(self: Any, op: str, args: tuple = (), *rest: Any, **kwargs: Any) -> Any:
        seen.append(args)
        raise _Asked(op)

    monkeypatch.setattr(WorkerClient, "spawn", lambda self, timeout: setattr(self, "_proc", None))
    monkeypatch.setattr(WorkerClient, "request", request)
    monkeypatch.setattr("libazahar.emulator.reap_process", lambda proc: None)
    monkeypatch.setattr(_paths, "host_path", lambda: work / "host")
    app, core = work / "app.3dsx", work / "core"
    app.write_bytes(b"x")
    core.write_bytes(b"x")
    with pytest.raises(_Asked):
        Emulator(app, work / "run", core=core, **settings)
    return seen[0][4] + seen[0][7], seen[0][9]


def test_l1_the_settings_reach_the_worker(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    profile = tmp_path / "options.txt"
    profile.write_text("citra_lazpy_strict=on\n")
    monkeypatch.setenv("LAZ_LAZPY_PROFILE", "none")
    pairs, boot = _start_args(monkeypatch, tmp_path)
    assert not {STRICT, SD, DRAW} & {*pairs, *boot}, "nothing is on by default"
    pairs, boot = _start_args(monkeypatch, tmp_path, strict=True, times="sd", speedup=True)
    assert {STRICT, SD, SPEEDUP} <= set(boot) and DRAW not in boot
    for times in ("draw", "sd,draw"):
        pairs, boot = _start_args(monkeypatch, tmp_path, times=times)
        assert (DRAW in boot, SD in boot) == (True, "sd" in times), times
    monkeypatch.setenv("LAZ_LAZPY_PROFILE", str(profile))
    pairs, boot = _start_args(monkeypatch, tmp_path)
    assert STRICT in pairs, "a profile's line reaches the core"


@pytest.mark.parametrize("wrong", [{"strict": "yes"}, {"strict": 1}, {"times": "gpu"}, {"times": ""},
                                   {"times": "sd,sd"}, {"times": ["sd"]}])
def test_l1_wrong_words_are_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, wrong: Dict[str, Any]) -> None:
    with pytest.raises(ArgumentError, match=next(iter(wrong))):
        _start_args(monkeypatch, tmp_path, **wrong)


def test_l1_run_takes_the_flags(tmp_path: Path, capsys: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from test_p53_live_standins import Emu
    seen: Dict[str, Any] = {}

    class Run(Emu):
        def __init__(self, app: Any, workdir: Any, **kwargs: Any) -> None:
            seen.update(kwargs)
            super().__init__(app, workdir, **kwargs)

        def __enter__(self) -> "Run":
            return self

        def __exit__(self, *exc: Any) -> None:
            self.closed = True

    monkeypatch.setattr(_cli, "Emulator", Run)
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"x")
    (tmp_path / "w").mkdir()
    words = ["run", str(app), "--frames", "1", "--workdir", str(tmp_path / "w")]
    assert cli(capsys, *words, "--strict", "--times", "sd")[0] == 0
    assert (seen["strict"], seen["times"]) == (True, "sd")
    seen.clear()
    assert cli(capsys, *words)[0] == 0
    assert "strict" not in seen and "times" not in seen


def test_l1_l3_live_start_keeps_the_settings_and_the_recipe_names_them(box: Any, capsys: Any) -> None:
    flags = ("--speedup", "--strict", "--times")
    assert cli(capsys, "live", "start", "s", str(box.app), *flags, "sd")[0] == 0
    try:
        config = json.loads((box.root / "s" / "session.json").read_text())
        assert (config["speedup"], config["strict"], config["times"], config["protocol"]) == (True, True, "sd", 14)
        live.attach("s").do("wait 1")
        argv = reply_of(capsys, "recipe", "s")["command"]
    finally:
        cli(capsys, "live", "stop", "s")
    assert set(flags) <= set(argv) and argv[argv.index("--times") + 1] == "sd", argv
    box.start("p").do("wait 1")
    argv = reply_of(capsys, "recipe", "p")["command"]
    assert not set(flags) & set(argv), argv


def test_l1_live_start_refuses_wrong_words(box: Any) -> None:
    for wrong in ({"times": "gpu"}, {"strict": "on"}, {"speedup": True, "model": "old"}):
        with pytest.raises(ArgumentError):
            live.start("s", box.app, **wrong)
    assert not (box.root / "s").exists()


@pytest.mark.parametrize("key, flag", [(STRICT[0], "--strict"), (SD[0], "--times sd"),
                                       (DRAW[0], "--times draw")])
def test_l2_an_older_core_names_lazpy_11(monkeypatch: pytest.MonkeyPatch, key: str, flag: str) -> None:
    def refuse(*_: object) -> None:                 # what a lazpy.10 core's host says to a key it does not declare
        raise _worker.HostCallError(_abi.AZH_E_ARG, "unknown option key")

    monkeypatch.setattr(_worker._host, "call", refuse)
    with pytest.raises(_worker.HostCallError, match=f"{key} needs core lazpy.11 or later") as refused:
        _worker._set_lazpy4_option(None, key, "on")
    assert core_flags(str(refused.value)) == f"{flag} needs core lazpy.11 or newer"


def _library(folder: Path, extra: str = "") -> Path:
    (folder / "app.3dsx").write_bytes(b"x")
    file = folder / "lib.ini"
    file.write_text(f"[library]\napp = app.3dsx\n{extra}[a]\nshows = a place\nsteps =\n    wait 1\n")
    return file


def test_l3_library_keys_and_the_key_of_a_state(tmp_path: Path) -> None:
    plain = StateLibrary(_library(tmp_path))
    before = _recipe(plain._states["a"], plain._settings)
    assert (plain.strict, plain.times) == (False, None)
    assert before == "parent=\nfixed_ids=1\nstop_on_fault=1\nwait 1", "an old library keeps its text"
    lib = StateLibrary(_library(tmp_path, "strict = yes\ntimes = sd\n"))
    assert (lib.strict, lib.times) == (True, "sd")
    assert {"strict=1", "times=sd"} <= set(_recipe(lib._states["a"], lib._settings).split("\n"))
    given = StateLibrary(_library(tmp_path), strict=True, times="sd")
    assert (given.strict, given.times) == (True, "sd")
    for wrong in ("strict = maybe\n", "times = gpu\n"):
        with pytest.raises(ArgumentError, match=r"\[library\]"):
            StateLibrary(_library(tmp_path, wrong))


@pytest.mark.slow
def test_l4_a_live_session_with_the_settings_replays_to_the_same_words(host_paths, tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    elf = need_source_app()
    seed = tmp_path / "seed" / "testapp"
    seed.mkdir(parents=True)
    (seed / "control.txt").write_text("limits=1\nsdtime=1\n")
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    env = {**os.environ, "PYTHONPATH": str(Path(live.__file__).parents[1])}      # for the command line children
    session = live.start("p54", elf.with_suffix(".3dsx"), elf=elf, sd_seed=seed.parent, strict=True, times="sd",
                         speedup=True)
    try:
        session.do("wait 600")
        folder = tmp_path / "live" / "p54"
        log = next(folder.rglob("sdmc/testapp/log.txt")).read_text(errors="replace")
        print(next(line for line in (folder / "host.log").read_text(errors="replace").splitlines()
                   if "Azahar" in line and "version" in line))
        places = {name: (f"0x{addr}", 4 * int(count)) for name, addr, count in _WORDS.findall(log)}
        read = {name: bytes.fromhex(session.call("peek", {"target": addr, "len": size})["hex"])
                for name, (addr, size) in places.items()}
        reply = json.loads(subprocess.run([sys.executable, "-m", "libazahar", "live", "recipe", "p54"], check=True,
                                          capture_output=True, text=True, env=env).stdout)
    finally:
        session.stop()
    limits, sdtime = (struct.unpack(f"<{len(read[name]) // 4}I", read[name]) for name in ("limits", "sdtime"))
    assert limits[0] == sdtime[0] == DONE
    assert limits[11:16] == (29, 31, 32, 8, 8)
    assert sdtime[2] / TICKS_PER_MS == pytest.approx(96, rel=0.05)
    work = tmp_path / "replay"
    work.mkdir()
    watch = [word for name in ("limits", "sdtime") for word in ("--watch", "{}:{}".format(*places[name]))]
    done = json.loads(subprocess.run([sys.executable, *reply["command"][1:], "--workdir", str(work), "--json", *watch],
                                     check=True, capture_output=True, text=True,
                                     env=env).stdout)
    print(reply["command"])
    for name, data in zip(("limits", "sdtime"), done["watch"][-1]["data"]):
        replayed = struct.unpack(f"<{len(data) // 8}I", bytes.fromhex(data))
        differ = {i: (a, b) for i, (a, b) in enumerate(zip(struct.unpack(f"<{len(read[name]) // 4}I", read[name]), replayed)) if a != b}
        assert not differ, (name, "live, replay", differ)
