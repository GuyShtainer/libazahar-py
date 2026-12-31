"""Phase 56, row T11, without an emulator: the words of ``times=`` keep their order wherever they are written, an older
core refuses the three new ones by name, and ``measure_compare.py --limit`` ends 0, 1 (over) and 1 (row missing)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from libazahar import StateLibrary, _abi, _worker, live
from libazahar._live_proto import core_flags
from libazahar.library import _recipe
from test_p53_live import box, cli, reply_of  # noqa: F401  (box is a fixture)
from test_p54_lib import _library, _start_args

REPO = Path(__file__).resolve().parents[2]
GIVEN, STORED = "cpu,calls,draw,sd", "sd,draw,calls,cpu"
NEW = ("draw", "calls", "cpu")
KEYS = {"draw": "citra_lazpy_draw_times", "calls": "citra_lazpy_call_times", "cpu": "citra_lazpy_cpu_times"}   # the core's


def test_t11_each_word_is_its_own_boot_option(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LAZ_LAZPY_PROFILE", "none")
    for word in NEW:
        _, boot = _start_args(monkeypatch, tmp_path, times=word)
        assert [key for key, value in boot if key.endswith("_times")] == [KEYS[word]], (word, boot)


def test_t11_the_stored_order(box: Any, capsys: Any, tmp_path: Path) -> None:
    lib = StateLibrary(_library(tmp_path, f"times = {GIVEN}\n"))
    assert lib.times == STORED
    assert f"times={STORED}" in _recipe(lib._states["a"], lib._settings).split("\n")
    assert cli(capsys, "live", "start", "s", str(box.app), "--times", GIVEN)[0] == 0
    try:
        assert json.loads((box.root / "s" / "session.json").read_text())["times"] == STORED
        live.attach("s").do("wait 1")
        argv = reply_of(capsys, "recipe", "s")["command"]
    finally:
        cli(capsys, "live", "stop", "s")
    assert argv[argv.index("--times") + 1] == STORED, argv


@pytest.mark.parametrize("word", NEW)
def test_t11_an_older_core_names_the_first_core_of_the_word(monkeypatch: pytest.MonkeyPatch, word: str) -> None:
    def refuse(*_: object) -> None:                 # what a lazpy.11 core's host says to a key it does not declare
        raise _worker.HostCallError(_abi.AZH_E_ARG, "unknown option key")

    monkeypatch.setattr(_worker._host, "call", refuse)
    key, core = KEYS[word], f"lazpy.{14 if word == 'draw' else 12}"
    with pytest.raises(_worker.HostCallError, match=f"{key} needs core {core} or later") as refused:
        _worker._set_lazpy4_option(None, key, "on")
    assert core_flags(str(refused.value)) == f"--times {word} needs core {core} or newer"


def _results(path: Path, rows: dict) -> Path:
    path.write_text("# made up\n" + "".join(f"{name}\tnew268\t3\t{v}\t{v}\t{v}\tus\n" for name, v in rows.items()))
    return path


@pytest.mark.parametrize("emulated, code, said", [
    ({"a": 109, "b": 95}, 0, "2 rows judged, 0 over 10 %, worst a new268 +9.0 %"),
    ({"a": 100, "b": 120}, 1, "over: b new268 +20.0 %"),
    ({"a": 100}, 1, "missing in emulated: b new268"),
])
def test_t11_the_verdict_of_measure_compare(tmp_path: Path, emulated: dict, code: int, said: str) -> None:
    listed = tmp_path / "rows.txt"
    listed.write_text("a\tnew268\nb\tnew268\nc\told268\n")      # no Old row in the console's file: not judged
    real = _results(tmp_path / "real.txt", {"a": 100, "b": 100, "unlisted": 1})
    emu = _results(tmp_path / "emu.txt", {**emulated, "unlisted": 9})
    done = subprocess.run([sys.executable, "-I", str(REPO / "tools" / "measure_compare.py"), "--limit", "10",
                           "--rows", str(listed), str(real), str(emu)], capture_output=True, text=True)
    assert (done.returncode, said in done.stdout) == (code, True), done.stdout + done.stderr
