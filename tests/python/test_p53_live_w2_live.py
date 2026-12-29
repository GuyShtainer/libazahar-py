"""Phase 53, wave 2: the live verbs of core lazpy.10 over the real core and the test app: HOME held, resume, net,
close-app under ``--stay``, the replay of that session, and a crash that leaves the session alive."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from conftest import need_source_app
from libazahar import live
from libazahar._live_recipe import recipe_reply

pytestmark = pytest.mark.slow


def kinds(reply: Any) -> list:
    return [row["kind"] for row in reply["events"]]


def test_a_stay_session_holds_resumes_closes_replays_and_survives_a_crash(tmp_path: Path,
                                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    elf = need_source_app()
    seed = tmp_path / "seed" / "testapp"
    seed.mkdir(parents=True)
    (seed / "control.txt").write_text("home=2\n")
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    session = live.start("w2", elf.with_suffix(".3dsx"), elf=elf, sd_seed=seed.parent, after_end="stay", home="hold")
    try:
        first = session.call("status")
        if "running_note" in first:
            pytest.skip("this core has no app calls: core lazpy.10 or newer")
        print("core", session.ready["core"], file=sys.stderr)
        assert first["running"]["state"] == "running", first
        session.do("wait 30")
        assert "suspend" in [row["kind"] for row in session.do("home; wait 30").events]
        assert session.call("status")["suspended"] is True
        session.resume_app()
        assert "resume" in [row["kind"] for row in session.do("wait 30").events]
        assert session.set_net("off")["ok"]
        session.do("home; wait 30")
        closed = session.close_app()
        assert (closed["exit_code"], closed["stopped_by"], "end" in kinds(closed)) == (0, "app_ended", True), closed
        assert session.call("status")["running"]["state"] == "ended"
        assert {"suspend", "resume", "end"} <= set(kinds(session.events()))

        recipe = recipe_reply("w2", None, None)
        argv = [sys.executable, *recipe["command"][1:], "--workdir", str(tmp_path / "replay")]
        replay = subprocess.run(argv, capture_output=True, text=True, timeout=240,
                                env={**os.environ, "PYTHONPATH": str(Path(live.__file__).parents[1])})
        assert replay.returncode == 10 and "stop=app_ended" in replay.stdout, (replay.stdout, replay.stderr)
        assert " suspend " in replay.stdout and " resume " in replay.stdout, replay.stdout

        session.reboot()
        control = list((tmp_path / "live" / "w2").rglob("sdmc/testapp/control.txt"))
        assert len(control) == 1, control
        control[0].write_text("undef=60\n")
        session.reboot()
        crashed = session.call("do", {"steps": "wait 120"})
        assert (crashed["exit_code"], crashed["stopped_by"]) == (11, "app_crashed"), crashed
        assert crashed["crash"]["function"] == "crash_undef", crashed["crash"]
        assert session.call("status")["running"]["state"] == "crashed"      # the session lives
    finally:
        session.stop()
