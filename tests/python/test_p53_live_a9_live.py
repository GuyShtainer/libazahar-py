"""Phase 53 row A9: a kept live session goes on after a guest crash, and ``where`` finds a spinning main thread.
Real core, two boots of the test app."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from conftest import need_source_app
from libazahar import live

pytestmark = pytest.mark.slow


def test_a_kept_session_reboots_after_a_crash_and_where_finds_the_spin(tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    elf = need_source_app()
    seed = tmp_path / "seed" / "testapp"
    seed.mkdir(parents=True)
    (seed / "control.txt").write_text("spin=300\nundef=60\n")
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    session = live.start("a9", elf.with_suffix(".3dsx"), elf=elf, sd_seed=seed.parent, keep=True)
    try:
        crashed = session.call("do", {"steps": "wait 100"})
        assert crashed["kept"] is True and crashed["end"]["reason"] == "guest-error", crashed
        refused = session.call("peek", {"target": "0x100000", "size": 4})
        assert refused["error"]["message"] == "the program has ended (guest-error): use reboot, load-state or stop"
        status = session.call("status")
        control = list((tmp_path / "live").rglob("sdmc/testapp/control.txt"))
        assert len(control) == 1, (control, status)
        control[0].write_text("spin=300\n")
        assert session.reboot()["ok"]
        ran = session.call("do", {"steps": "wait 400"})
        assert ran["ok"], ran
        first = session.where()["threads"][0]
        print(first["function"], first["backtrace"], file=sys.stderr)
        assert first["main"] and first["function"] == "spin_forever", first
        assert session.inject("hang")["ok"]
        assert session.inject("undo")["ok"]
        with pytest.raises(Exception, match="nothing is injected"):
            session.inject("undo")
        log = (tmp_path / "live" / "a9" / "host.log").read_text(errors="replace")
        print(next(line for line in log.splitlines() if " core " in line and "version" in line), file=sys.stderr)
    finally:
        session.stop()
