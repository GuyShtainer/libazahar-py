"""Phase 63, T5 without a core: ``live var`` and ``live wait-until`` in a working session. The holder runs the real
``Emulator`` on a stand-in client whose guest memory is the hand-built variables of ``test_p63_vars``."""
from __future__ import annotations

import dataclasses
import os
import sys
from pathlib import Path
from types import SimpleNamespace

from libazahar import _abi
from libazahar._code import Code
from libazahar._dwarf import Types
from libazahar.emulator import Emulator
from libazahar.errors import ArgumentError
from libazahar.results import Stats
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_p21_rewind import FakeClient
from test_p63_vars import _Code, _debug_sections, _Memory

TEMP, SPEED = 0x1500, 0x1504                    # g_temp holds the frame number; g_speed cannot be read from frame 30


class _Client(FakeClient):
    def __init__(self, sd: Path, workdir: Path) -> None:
        super().__init__(sd)
        self.guest, self.workdir, self.crash_hint, self.map = _Memory(), workdir, "", None
        self.proc, self.pid = SimpleNamespace(pid=os.getpid(), poll=lambda: None), os.getpid()

    def spawn(self, *args: object) -> None:
        (self.workdir / "host.log").write_text("boot\n")

    def request(self, op: str, args: object, wait: float, frame_before: int = 0) -> tuple:
        if op == "start":
            return "ok", {"is_lazpy_core": True}
        if op == "stats":
            return "ok", {field.name: "fake" if str(field.type) == "str" else 0 for field in dataclasses.fields(Stats)}
        if op == "read":
            if args[0] == SPEED and self.final_frame_total >= 30:
                raise ArgumentError("the stand-in refuses this read")
            return "ok", self.guest.read(*args)
        if op == "write":
            return "ok", self.guest.write(*args)
        if op == "run" and (self.workdir / "break").exists():
            (self.workdir / "break").unlink()
            self.script = [{"frames": 2, "stop": _abi.AZH_STOP_BREAKPOINT, "open": 1}]
        reply = super().request(op, args, wait, frame_before)
        if op == "run":
            self.guest.put(TEMP, self.final_frame_total.to_bytes(2, "little"))
        return reply


class _Standin(Emulator):
    def __init__(self, app: object, workdir: object, **options: object) -> None:
        options.pop("elf", None)                                 # the session names one; no ELF file is read
        super().__init__(app, workdir, **options)

    def _new_client(self) -> _Client:
        return _Client(self._sd, self._workdir)

    def _ask_title(self) -> None:
        self._title_now = None

    def _code_map(self) -> Code:
        Types.of = classmethod(lambda cls, code: cls(code.section, [(0x1000, 0x2000)], "app.elf"))
        self._built = getattr(self, "_built", None) or _Code(_debug_sections())
        return self._built


def serve(session: str) -> int:
    from libazahar._live_holder import main
    return main(session, _Standin)


def test_var_and_wait_until_in_a_session(cli, tmp_path: Path, monkeypatch) -> None:  # noqa: F811
    here = str(Path(__file__).parent)
    package = str(Path(_abi.__file__).parents[1])
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET",
                       f"import sys,site;sys.path.append(site.getusersitepackages());"
                       f"sys.path[:0]=[{package!r},{here!r}];from test_p63_session import serve;"
                       "sys.exit(serve(sys.argv[1]))")
    unused = tmp_path / "unused"                                 # no host and no core is started
    unused.write_bytes(b"x")
    monkeypatch.setenv("LAZ_HOST", str(unused))
    monkeypatch.setenv("LAZ_CORE", str(unused))

    def live(verb: str, *words: object, code: int = 0) -> dict:
        got, reply = cli("live", verb, "s", *words)
        assert got == code, (verb, words, got, reply)
        return reply

    def waits() -> list:
        command = live("recipe")["command"]
        lines = Path(command[command.index("--inputs") + 1]).read_text(encoding="utf-8").splitlines()
        return [line for line in lines if " until " in line]

    started = cli("live", "start", "s", cli.app, "--elf", unused)
    assert started[0] == 0, started
    met = live("wait-until", "60", "--var", "g_temp>=5")
    assert (met["ok"], met["met"], met["frames"], met["last"], met["stopped_by"]) == (True, True, 5, "5", "callback")
    assert len(waits()) == 1 and waits()[0].endswith(": wait 60 until g_temp>=5"), waits()

    no = live("wait-until", "4", "--var", "g_temp==100", code=1)
    assert (no["ok"], no["met"], no["frames"], no["last"]) == (False, False, 4, "9"), no
    for bad in ("g_temp==40000", "g_temp==seven", "g_nothing==1"):
        assert live("wait-until", "60", "--var", bad, code=2)["error"]["class"] == "ArgumentError"
    read = live("var", "g_temp")
    assert (read["value"], read["frame_total"]) == (9, 9), "nothing ran for the refusals"
    assert not live("recipe").get("recipe_incomplete")

    written = live("var", "g_temp", "--set=-2")
    assert written["value"] == -2 and written["recipe_incomplete"], written
    recipe = live("recipe")
    assert any("var g_temp = -2" in line for line in recipe["caveats"]), recipe

    session = next(path for path in (tmp_path / "live").rglob("host.log")).parent
    lines = len(waits())
    broke = live("wait-until", "40", "--var", "g_speed==1", code=2)
    assert broke["error"]["class"] == "ArgumentError" and "refuses this read" in broke["error"]["message"], broke
    assert (broke["met"], broke["frames"], broke["frame_total"]) == (False, 21, 30), broke
    assert len(waits()) == lines + 1, "the frames that ran are in the recipe"

    (session / "break").write_text("")                          # the next run ends at a breakpoint
    stop = live("wait-until", "5", "--var", "g_temp==1", code=1)
    assert (stop["met"], stop["stopped_by"]) == (False, "breakpoint"), stop
    refused = live("wait-until", "5", "--var", "g_temp==1", code=2)
    assert "the session is stopped at" in refused["error"]["message"], refused
    assert live("var", "g_temp")["frame_total"] == stop["frame_total"], "reading a variable stays allowed"
    live("stop")
