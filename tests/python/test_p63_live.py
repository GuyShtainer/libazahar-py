"""Phase 63, T5: ``emu.vars``, ``wait_until``, ``live var`` and ``live wait-until`` on the real core with the
source-built app (``rooms=3``: A opens room 2 from the app's frame 401 on). One saved state just before that frame.

Slow: run under the Mac lock."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import testapp_log
from conftest import REPO, need_source_app
from libazahar import Buttons, Emulator
from libazahar.emulator import sd_folder
from test_live_recipe_live import do, first_difference, live_rows, replay
from test_live_session_live import cli  # noqa: F401  (the fixture)

pytestmark = pytest.mark.slow

LOG = "testapp/log.txt"
ROOM_OPEN = 402                     # the app's frame counter from which A opens room 2 (1 + LAZ_ROOM_WAIT, and one)


def room_lines(path: Path):
    return [(row["f"], row["v"]) for row in testapp_log.parse_log(path)[1] if row["kind"] == "room"]


def enter(emu):
    """From the state: wait for the frame A counts from, press it and wait for room 2."""
    ready = emu.wait_until(lambda e: e.vars["g_record.frame"] >= ROOM_OPEN, 60)
    assert ready.met, ready
    return emu.wait_until(lambda e: e.vars["g_room"] == 2, 60, inputs=[(1, Buttons.A)])


def test_t5_variables_and_waits_on_the_real_core(host_paths, cli, tmp_path: Path) -> None:  # noqa: F811
    elf = need_source_app()
    app = REPO / "build" / "testapp.3dsx"
    testapp_log.write_control(tmp_path / "seed", draw="2d", rooms=3)
    state = tmp_path / "state"
    with Emulator(app, tmp_path / "work", sd_seed=tmp_path / "seed", elf=elf) as emu:
        emu.run(300)
        emu.run(390 - emu.vars["g_record.frame"])
        emu.save_state(state)

        emu.load_state(state)
        emu.run(3)
        frame = emu.vars["g_record.frame"]
        assert emu.vars["g_heap_record->frame"] == frame and emu.vars["g_ctl.rooms"] == 3
        emu.run(1)
        rows = {row["f"] for row in testapp_log.parse_log(emu.sd / LOG)[0]}
        assert max(rows) - frame in (0, 1) and frame in rows, (frame, max(rows))

        emu.load_state(state)
        entered = enter(emu)
        assert entered.met and entered.last is True, entered
        at = emu.vars["g_record.frame"]
        emu.run(1)
        assert room_lines(emu.sd / LOG) == [(at, 2)], (at, entered)

        emu.load_state(state)
        emu.vars["g_ctl.rooms"] = 1                             # the write arrives: no door any more
        assert emu.vars["g_ctl.rooms"] == 1
        shut = enter(emu)
        assert (shut.met, shut.frames) == (False, 60), shut
        assert room_lines(emu.sd / LOG) == []

    def ok(*words):
        code, reply, _ = cli("live", *words)
        assert code == 0, reply
        return reply

    assert cli("live", "start", "w1", app, "--elf", elf, "--state", state, "--log", LOG)[0] == 0
    assert ok("var", "w1", "g_ctl.rooms")["value"] == 3
    here = ok("var", "w1", "g_record.frame")
    assert ok("var", "w1", "g_heap_record->frame")["value"] == here["value"] and here["size"] == 4
    ready = ok("wait-until", "w1", "60", "--var", f"g_record.frame>={ROOM_OPEN}")
    assert ready["met"] and ready["frames"] == ROOM_OPEN - here["value"], (here, ready)
    do(cli, "w1", "down A")
    entered = ok("wait-until", "w1", "60", "--var", "g_room==2")
    assert entered["met"] and entered["last"] == "2" and 1 <= entered["frames"] < 60, entered
    assert entered["stopped_by"] == "callback"

    recipe = ok("recipe", "w1")
    lines = Path(recipe["command"][recipe["command"].index("--inputs") + 1]).read_text(encoding="utf-8").splitlines()
    waits = [line for line in lines if "until" in line]
    assert len(waits) == 2 and waits[1].endswith(": wait 60 until g_room==2"), lines
    do(cli, "w1", "wait 2")
    live_log = live_rows(cli, "w1", tmp_path)
    _, body, replayed = replay(cli, "w1", tmp_path)
    assert body["returncode"] == 0, body
    assert first_difference(live_log, replayed, max(live_log)) is None
    rooms = room_lines(tmp_path / "w1-live-log.txt")
    assert len(rooms) == 1 and rooms == room_lines(sd_folder(tmp_path / "replay-w1") / LOG), rooms

    ok("load-state", "w1", state, "--no-show")
    done = do(cli, "w1", "wait 20")
    picture = done["shots"][-1]["top"]
    ok("load-state", "w1", state, "--no-show")
    seen = ok("wait-until", "w1", "60", "--picture", picture, "--box", "0,0,400,240")
    assert seen["met"] and seen["frames"] == 20 and seen["frame_total"] == done["frame_total"], (done, seen)

    for bad in ("g_room==seven", "g_nothing==1", "g_room"):
        code, reply, _ = cli("live", "wait-until", "w1", "60", "--var", bad)
        assert code == 2 and reply["error"]["class"] == "ArgumentError", reply
    written = ok("var", "w1", "g_ctl.rooms", "--set", "1")
    assert written["value"] == 1 and written["frame_total"] == seen["frame_total"], "nothing ran for the refusals"
    code, reply, _ = cli("live", "wait-until", "w1", "5", "--var", "g_room==2")
    assert (code, reply["ok"], reply["met"], reply["frames"], reply["last"]) == (1, False, False, 5, "1"), reply
    last = cli("live", "last", "w1", "--embed", "none")[1]
    assert json.dumps(last).count("wait_until") >= 1, last
    recipe = ok("recipe", "w1")
    assert any("var" in line for line in recipe["caveats"]) or recipe.get("recipe_incomplete"), recipe
