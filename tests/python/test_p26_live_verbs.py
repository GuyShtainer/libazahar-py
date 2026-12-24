"""Rows U7 and U8 of phase 26 for the start flags of live protocol 9, against the fake-emulator holder (no core)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from libazahar import _live_proto, live
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import HERE

# a holder whose FakeEmu writes the four boot arguments beside its other files
DUMPS = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r)\n"
         "import json,pathlib,fakeemu,libazahar._live_holder as h\n"
         "class Emu(fakeemu.FakeEmu):\n"
         "    def __init__(self, app, workdir, **kw):\n"
         "        got = {k: str(kw[k]) for k in ('username', 'birthday', 'patch', 'mods') if k in kw}\n"
         "        (pathlib.Path(workdir) / 'got.json').write_text(json.dumps(got))\n"
         "        super().__init__(app, workdir, **kw)\n"
         "sys.exit(h.main(sys.argv[1], Emu))\n") % str(HERE)
OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=8;from fakeholder import main;sys.exit(main(sys.argv[1]))") % str(HERE)


def flags(tmp_path: Path) -> list:
    (tmp_path / "fix.ips").write_bytes(b"PATCHEOF")
    (tmp_path / "mods" / "romfs").mkdir(parents=True)
    (tmp_path / "mods" / "romfs" / "a.txt").write_bytes(b"one")
    return ["--username", "Ash", "--birthday", "02-29", "--patch", tmp_path / "fix.ips", "--mods", tmp_path / "mods"]


def test_u7_the_start_flags_reach_the_emulator(cli, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", DUMPS)
    code, ready = cli("live", "start", "c1", cli.app, *flags(tmp_path))
    assert code == 0 and ready["protocol"] == 9, ready
    session = live.live_root() / "c1"
    copy = session / "patch.bin"
    assert json.loads((session / "got.json").read_text()) == {
        "username": "Ash", "birthday": "(2, 29)", "patch": str(copy), "mods": str((tmp_path / "mods").resolve())}
    assert copy.read_bytes() == b"PATCHEOF"
    config = json.loads((session / "session.json").read_text())
    before = config["mods_sha256"]
    assert before == _live_proto.folder_digest(tmp_path / "mods")
    (tmp_path / "mods" / ".DS_Store").write_bytes(b"x")           # not a replaced file
    assert _live_proto.folder_digest(tmp_path / "mods") == before
    (tmp_path / "mods" / "romfs" / "a.txt").write_bytes(b"two")   # same name and size
    assert _live_proto.folder_digest(tmp_path / "mods") != before


@pytest.mark.parametrize("which", range(4))
def test_u8_an_older_session_says_restart(cli, tmp_path: Path, monkeypatch, which: int) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    flag, value = flags(tmp_path)[2 * which:2 * which + 2]
    code, reply = cli("live", "start", "old", cli.app, flag, value)
    assert code == 2 and reply["error"]["message"] == \
        f"{flag} needs live protocol 9: restart the session: it runs older code", reply
    assert [row["state"] for row in cli("live", "list")[1]["sessions"]] == ["ended:stopped"]


def test_u8_an_older_client_on_a_new_session(cli, monkeypatch) -> None:
    code, ready = cli("live", "start", "new", cli.app)
    assert code == 0 and ready["protocol"] == 9, ready
    monkeypatch.setattr(live, "LIVE_PROTOCOL", 8)
    monkeypatch.setattr(_live_proto, "LIVE_PROTOCOL", 8)
    assert live.attach("new").do("wait 2", no_shot=True).frames == 2
