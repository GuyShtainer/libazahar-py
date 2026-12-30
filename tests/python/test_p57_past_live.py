# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, backwards debugging in a live session (A9 of the plan): after a crash, ``live past`` answers changed, fault
and stop with the other verbs' exit codes (key origin=F of the test app)."""
from __future__ import annotations

import json

import pytest

from conftest import need_source_app
from libazahar._live_proto import LIVE_PROTOCOL
from test_live_session_live import REPO, cli  # noqa: F401  (the real-core fixture)

pytestmark = pytest.mark.slow
F = 40


def test_a9_past_in_a_live_session_after_a_crash(cli, seed):
    app, elf = REPO / "build" / "testapp.3dsx", need_source_app(REPO / "build" / "testapp.elf")
    code, ready, _ = cli("live", "start", "p1", app, "--elf", elf, "--sd-seed", seed(origin=F),
                         "--rewind=20,6,1024", "--past")
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    try:
        code, _, _ = cli("live", "break", "p1", "add", "origin_copy")
        code, stopped, _ = cli("live", "do", "p1", "wait 100", "--embed", "none")
        assert code == 0 and stopped["stopped_by"] == "breakpoint", stopped
        code, dead, _ = cli("live", "continue", "p1", "30")
        assert code == 11 and dead["stopped_by"] == "app_crashed", dead

        code, reply, _ = cli("live", "past", "p1", "changed", "origin_ptr")
        assert code == 0 and reply["found"]["by"] == "store" and reply["found"]["sure"], reply
        assert reply["found"]["function"].startswith("origin_copy"), reply
        code, reply, _ = cli("live", "past", "p1", "fault")
        assert code == 0 and reply["fault"]["addr"] == 0x000BAD00 and reply["fault"]["kind"] == "load", reply
        code, reply, _ = cli("live", "past", "p1", "stop")
        assert code == 0 and reply["frame"] == stopped["frame_total"] and reply["stale"], reply
        assert reply["stop"]["pc"] == stopped["stop"]["pc"], reply
        code, again, _ = cli("live", "continue", "p1", "30")            # on from the stop to the same crash
        assert code in (0, 11), again
        code, reply, _ = cli("live", "past", "p1", "stop", "9")
        assert code == 13 and "stops or steps before this place" in reply["error"]["message"], reply
        assert cli("live", "past", "p1", "changed")[0] == 2
        assert cli("live", "past", "p1", "fault", "x")[0] == 2
        if again["stopped_by"] != "app_crashed":
            assert cli("live", "continue", "p1", "30")[0] == 11
        code, reply, _ = cli("live", "past", "p1", "changed", "origin_ptr", "--go")     # stay at the write
        assert code == 0 and reply["stale"] and reply["frame"] == reply["found"]["frame"] - 1, reply
        code, again, _ = cli("live", "continue", "p1", "30")
        assert code == 11 and again["stopped_by"] == "app_crashed", again
        code, recipe, _ = cli("live", "recipe", "p1")                  # it says how a --past session differs
        assert code == 0 and "each rewind point of this session was loaded" in json.dumps(recipe), recipe
    finally:
        assert cli("live", "stop", "p1")[0] == 0
