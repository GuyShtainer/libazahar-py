"""Phase 30's row V1 (docs/plans/roadmap-3.md 4.5): the live verbs ``set calls=on``, ``calls`` and ``draws`` on the real
core, ``run --calls``, and protocol 10 across versions: a protocol 9 holder or client is simulated as in test_p26_live_verbs.py.

The real-core rows need our core lazpy.7 (LAZ_CORE) and the source-built test app in build/; the other two use the
fake-emulator holder."""
from __future__ import annotations

from pathlib import Path

import pytest

import testapp_log
from conftest import _exports, _missing, need_source_app
from libazahar import _live_proto, live
from libazahar._live_proto import LIVE_PROTOCOL
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import HERE

REPO = Path(__file__).resolve().parents[2]
OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=9;from fakeholder import main;sys.exit(main(sys.argv[1]))") % str(HERE)


@pytest.mark.slow
def test_v1_the_verbs_on_the_real_core(cli, lazpy_core: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    if not _exports(lazpy_core, "lazpy_draw_watch"):
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.7 core", "lazpy_core")
    need_source_app()           # the source-built app, which the other rows of the phase use
    monkeypatch.delenv("LAZ_LIVE_HOLDER_SNIPPET")           # the real holder
    monkeypatch.setenv("LAZ_CORE", str(lazpy_core))
    testapp_log.write_control(tmp_path / "seed", draw="3d", view=1)         # it draws quads with the GPU
    boot = ("live", "start", "v1", REPO / "build" / "testapp.3dsx", "--sd-seed", tmp_path / "seed")
    code, ready = cli(*boot)
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    code, reply = cli("live", "calls", "v1")
    assert code == 2 and reply["error"]["message"] == "switch it on first: live set v1 calls=on, then run a frame", reply
    code, reply = cli("live", "draws", "v1")
    assert code == 2 and reply["error"]["message"] == "switch it on first: live set v1 draws=on, then run a frame", reply
    code, reply = cli("live", "set", "v1", "calls=on", "draws=on")
    assert code == 0 and reply["applied"] == ["calls=on", "draws=on"], reply
    assert cli("live", "do", "v1", "wait 90", "--embed", "none")[0] == 0
    code, reply = cli("live", "calls", "v1", "--last", "5")
    assert code == 0 and len(reply["calls"]) == 5 == len(reply["text"][:5]), reply
    assert {row["kind"] for row in reply["calls"]} <= {"service", "svc", "mark"}, reply
    assert len(live.attach("v1").calls(3)["calls"]) == 3
    code, plain = cli("live", "calls", "v1", "--last", "2", "--plain")
    assert code == 0 and "frame " in plain and '"kind"' not in plain, plain
    code, reply = cli("live", "draws", "v1")
    assert code == 0 and reply["draws"] and reply["dropped"] == 0 and len(reply["text"]) == len(reply["draws"]), reply
    recipe = cli("live", "recipe", "v1")[1]
    assert "calls=" not in recipe["command"] and "draws=" not in recipe["command"], recipe
    folder = live.live_root() / "v1"
    assert (folder / "calls.ring").is_file()
    assert cli("live", "stop", "v1")[0] == 0
    assert cli(*boot)[0] == 0                                                   # the ended folder moves to _ended/
    (ended,) = (live.live_root() / "_ended").glob("v1-*")
    assert not (ended / "calls.ring").exists() and (ended / "end.json").is_file(), sorted(ended.iterdir())
    assert cli("live", "stop", "v1")[0] == 0


@pytest.mark.slow
def test_run_calls_writes_calls_txt(cli, lazpy_core: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """``run --calls`` on the real core, with ``services``: ``calls.txt`` has service requests and no system call."""
    if not _exports(lazpy_core, "lazpy_calls_watch"):
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.7 core", "lazpy_core")
    need_source_app()
    monkeypatch.setenv("LAZ_CORE", str(lazpy_core))
    code, reply = cli("run", REPO / "build" / "testapp.3dsx", "--frames", "30", "--calls", "services",
                      "--workdir", tmp_path / "w", "--json")
    assert code == 0 and reply["calls_path"] == str((tmp_path / "w" / "calls.txt").resolve()), reply
    text = Path(reply["calls_path"]).read_text(encoding="utf-8")
    assert text.startswith("Unhidden log:") and "frame " in text and "  svc 0x" not in text.split("Waiting threads:")[0], text


def test_v1_an_old_holder_says_restart(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    """A session a protocol 9 version started: its ``session.json`` and its holder both say 9."""
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    monkeypatch.setattr(live, "LIVE_PROTOCOL", 9)
    monkeypatch.setattr(_live_proto, "LIVE_PROTOCOL", 9)
    live.start("old", cli.app)
    assert cli("live", "do", "old", "wait 2", "--embed", "none")[0] == 0
    for argv, what in ((("set", "old", "calls=on"), "set calls"), (("set", "old", "draws=on"), "set draws"),
                       (("calls", "old"), "calls"), (("draws", "old"), "draws")):
        code, reply = cli("live", *argv)
        assert code == 2 and reply["error"]["message"] == \
            f"{what} needs live protocol 10: restart the session: it runs older code", reply
    assert not (live.live_root() / "old" / "calls.json").exists()     # nothing reached the emulator
    assert cli("live", "set", "old", "battery=1")[0] == 0


def test_v1_an_old_client_on_a_new_session(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    code, ready = cli("live", "start", "new", cli.app)
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    monkeypatch.setattr(live, "LIVE_PROTOCOL", 9)
    monkeypatch.setattr(_live_proto, "LIVE_PROTOCOL", 9)
    session = live.attach("new")
    assert session.do("wait 2", no_shot=True).frames == 2
    assert session.set({"battery": 1})["applied"] == ["battery=1"]
    assert session.backtrace()
