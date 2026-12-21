"""Phase 11 L7a (laz-1110): the live verbs ``domains``, ``search`` (with ``--narrow``), ``reset`` and the title.

The fake-emulator holder (tests/python/fakeholder.py); no core. The fake's memory is the real ``Memory`` over one mapped
run, 0x10000000..0x10010000, where the byte at address A is ``(A + frame_total) & 0xFF``."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from libazahar import ArgumentError, live
from libazahar._live_proto import LIVE_PROTOCOL
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import env  # noqa: F401  (the private live root and the fake holder)

BASE = 0x10000000
WORD0 = 0x03020100          # the 4 bytes 00 01 02 03: at frame_total 0 every 256th address from BASE holds them
WORD1 = 0x04030201          # the same places one frame later


# ---- domains ----
def test_domains_lists_the_mapped_run(env):
    s = live.start("d1", env)
    try:
        rows = s.domains()
        assert [(d.name, d.base, d.size) for d in rows] == [("shared", BASE, 0x10000)]
    finally:
        s.stop()


def test_cli_domains(cli):
    assert cli("live", "start", "c1", cli.app)[0] == 0
    try:
        code, reply = cli("live", "domains", "c1")
        assert code == 0 and reply["op"] == "domains"
        assert reply["domains"] == [{"name": "shared", "base": BASE, "size": 0x10000}]
    finally:
        cli("live", "stop", "c1")


# ---- search and narrow: the results stay in the holder between calls ----
def test_search_finds_every_match_and_keeps_them(env):
    s = live.start("s1", env)
    try:
        r = s.search(WORD0)
        assert r["count"] == 0x10000 // 256 and r["addresses"][:2] == [BASE, BASE + 256]
        assert r["width"] == 4 and r["truncated"] is False and r["bytes_scanned"] == 0x10000
        s.do("wait 1; shot", no_shot=True)                       # one frame: every byte moved by one
        kept = s.narrow("changed")                               # a second call: the holder still has the results
        assert kept["count"] == r["count"] and kept["values"][0] == WORD1
        assert s.narrow("unchanged")["count"] == r["count"]       # the snapshot is now the narrowed values: nothing moved since
        s.do("wait 1", no_shot=True)
        assert s.narrow("unchanged")["count"] == 0               # every byte moved again
    finally:
        s.stop()


def test_search_results_survive_two_calls_and_a_new_search_replaces_them(env):
    s = live.start("s2", env)
    try:
        s.search(WORD0)
        assert s.narrow("equal", WORD0)["count"] == 0x10000 // 256     # no frame ran: still equal
        assert s.search(WORD0, limit=3)["count"] == 3                  # a new search replaces the old results
        assert s.narrow("unchanged")["count"] == 3
    finally:
        s.stop()


def test_narrow_before_any_search_is_exit_2(env):
    s = live.start("s3", env)
    try:
        with pytest.raises(ArgumentError, match="no search results"):
            s.narrow("changed")
    finally:
        s.stop()


def test_search_lists_at_most_200_and_says_how_many_more(env):
    s = live.start("s4", env)
    try:
        r = s.search(0x00000000, width=1, limit=1000)            # byte 0 appears every 256 bytes: 256 places
        assert r["count"] == 256 and len(r["addresses"]) == 200 and r["more"] == 56
        assert s.search(0x01, width=1, limit=5)["truncated"] is True
    finally:
        s.stop()


def test_search_bad_arguments(env):
    s = live.start("s5", env)
    try:
        with pytest.raises(ArgumentError):
            s.search(5, domain="nosuch")
        with pytest.raises(ArgumentError):
            s.search(5, width=3)
        s.search(WORD0)
        with pytest.raises(ArgumentError, match="needs a value"):
            s.narrow("equal")
    finally:
        s.stop()


def test_cli_search_and_narrow(cli):
    assert cli("live", "start", "c2", cli.app)[0] == 0
    try:
        code, reply = cli("live", "search", "c2", hex(WORD0), "--width", "4", "--domain", "shared")
        assert code == 0 and reply["count"] == 256
        assert cli("live", "do", "c2", "wait 1", "--embed", "none")[0] == 0
        code, reply = cli("live", "search", "c2", "--narrow", "equal", hex(WORD1))
        assert code == 0 and reply["count"] == 256
        code, reply = cli("live", "search", "c2", "--narrow", "unchanged")
        assert code == 0 and reply["count"] == 256 and reply["values"][0] == WORD1
        code, reply = cli("live", "search", "c2")
        assert code == 2 and "needs VALUE" in reply["error"]["message"]
        code, reply = cli("live", "search", "c2", "--narrow", "changed", "--width", "2")
        assert code == 2
    finally:
        cli("live", "stop", "c2")


# ---- protocol 3 (the number is now 4) ----
def test_protocol_three_is_in_session_json(env):
    s = live.start("p1", env)
    try:
        assert json.loads((s.folder / "session.json").read_text())["protocol"] == LIVE_PROTOCOL
        assert s.call("status")["protocol"] == LIVE_PROTOCOL
    finally:
        s.stop()


@pytest.mark.parametrize("call, what", [(lambda s: s.domains(), "domains"), (lambda s: s.search(5), "search"),
                                        (lambda s: s.narrow("changed"), "search"),
                                        (lambda s: s.reset(), "reset")])
def test_protocol_two_session_gets_the_restart_message(env, call, what):
    s = live.start("o1", env)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        config["protocol"] = 2                                   # a session started before these ops
        (s.folder / "session.json").write_text(json.dumps(config))
        with pytest.raises(ArgumentError, match="needs live protocol 3: restart the session: it runs older code") as err:
            call(s)
        assert what in str(err.value)
        assert s.do("wait 2").frames == 2                        # protocol 2 features still work on it
    finally:
        s.stop()


# ---- reset ----
def _recipe(name, *extra):
    from libazahar._live_recipe import recipe_reply
    return recipe_reply(name, *extra)


def _sd(s) -> Path:
    from libazahar.emulator import sd_folder
    return sd_folder(s.folder)


def test_reset_starts_a_segment_that_replays_the_frames_after_it(env):
    s = live.start("r1", env)
    try:
        s.do("press A 2; wait 5")
        r = s.reset()
        assert r["segment"] == 2 and r["frame_total"] == 8 and r["shots"] == []     # the counters keep going
        s.do("wait 3")
        reply = _recipe("r1")
        assert reply["segment"] == 2 and reply["frames"] == 3                       # the replay ends at the frame after the reset
        assert any("starts at a reset" in c for c in reply["caveats"])
        assert "--frames" in reply["command"] and reply["command"][reply["command"].index("--frames") + 1] == "3"
        assert "# do 2 frames 1..3: wait 3" in (s.folder / "recipe-2.txt").read_text()
        first = _recipe("r1", 1)                                                    # the first segment still replays the boot
        assert first["frames"] == 8 and "--sd-seed" not in first["command"]
    finally:
        s.stop()


def test_reset_snapshots_the_sd_and_the_replay_boots_from_it(env):
    s = live.start("r2", env)
    try:
        written = _sd(s) / "out" / "save.bin"
        written.parent.mkdir(parents=True, exist_ok=True)
        written.write_bytes(b"written before the reset")
        s.do("wait 2")
        snapshot = Path(s.reset()["sd_snapshot"])
        written.write_bytes(b"written after the reset")
        assert (snapshot / "out" / "save.bin").read_bytes() == b"written before the reset"
        s.do("wait 2")
        argv = _recipe("r2")["command"]
        assert argv[argv.index("--sd-seed") + 1] == str(snapshot)
        assert "--state" not in argv and snapshot.name == "reset-2-sd"
    finally:
        s.stop()


def test_a_second_reset_snapshots_again_and_replays_from_its_own_snapshot(env):
    s = live.start("r3", env)
    try:
        s.do("wait 1")
        first = Path(s.reset()["sd_snapshot"])
        (_sd(s) / "later.txt").write_text("later")
        s.do("wait 1")
        second = Path(s.reset()["sd_snapshot"])
        s.do("wait 1")
        assert first != second and not (first / "later.txt").exists() and (second / "later.txt").exists()
        argv = _recipe("r3")["command"]
        assert argv[argv.index("--sd-seed") + 1] == str(second)
    finally:
        s.stop()


def test_reset_shot_runs_one_frame_and_shoots_it(env):
    s = live.start("r4", env)
    try:
        s.do("wait 3")
        r = s.reset(shot=True)
        assert r["frames"] == 1 and len(r["shots"]) == 1 and r["shots"][0]["frame_total"] == 4
        assert _recipe("r4")["frames"] == 1                                         # that frame is frame 1 of the new segment
    finally:
        s.stop()


def test_a_shot_after_reset_waits_for_a_frame(env):
    s = live.start("r5", env)
    try:
        s.do("wait 3")
        s.reset()
        with pytest.raises(ArgumentError, match="no frame yet"):
            s.shot()
        s.do("wait 1")
        assert s.shot()["ok"]
    finally:
        s.stop()


def test_reset_keeps_the_held_buttons_in_the_new_segment(env):
    s = live.start("r6", env)
    try:
        s.do("hold B 4")
        s.reset()
        s.do("wait 2")
        lines = [ln for ln in (s.folder / "recipe-2.txt").read_text().splitlines() if ln and not ln.startswith("#")]
        assert lines[0].split()[0] == "1"                                           # a record at frame 1 sets the held state
    finally:
        s.stop()


def test_cli_reset(cli):
    assert cli("live", "start", "c3", cli.app)[0] == 0
    try:
        assert cli("live", "do", "c3", "wait 4", "--embed", "none")[0] == 0
        code, reply = cli("live", "reset", "c3", "--shot", "--embed", "none")
        assert code == 0 and reply["op"] == "reset" and reply["segment"] == 2 and reply["frames"] == 1
        code, reply = cli("live", "recipe", "c3")
        assert code == 0 and reply["segment"] == 2 and "--sd-seed" in reply["command"]
    finally:
        cli("live", "stop", "c3")


# ---- the title in session.json and live list ----
def test_title_is_in_session_json_and_live_list(env, tmp_path):
    from test_title import make_3dsx
    app = tmp_path / "titled.3dsx"
    app.write_bytes(make_3dsx())
    s = live.start("t1", app)
    try:
        title = json.loads((s.folder / "session.json").read_text())["title"]
        assert title["kind"] == "3dsx" and title["short_title"] == "lazpy test app"
        assert title["publisher"] == "libazahar-py" and title["title_id"] is None
        row = next(i for i in live.sessions() if i.name == "t1")
        assert row.title == "lazpy test app"
    finally:
        s.stop()


def test_a_file_with_no_title_block_is_kind_unknown(env):
    s = live.start("t2", env)                                    # the fixture's app is one byte: no 3DSX header
    try:
        title = json.loads((s.folder / "session.json").read_text())["title"]
        assert title["kind"] == "unknown" and title["short_title"] == ""
        assert next(i for i in live.sessions() if i.name == "t2").title == ""
    finally:
        s.stop()


def test_cli_list_has_the_title(cli, tmp_path):
    from test_title import make_3dsx
    app = tmp_path / "t.3dsx"
    app.write_bytes(make_3dsx(short="listed"))
    assert cli("live", "start", "c4", app)[0] == 0
    try:
        code, reply = cli("live", "list")
        assert code == 0 and [r["title"] for r in reply["sessions"] if r["name"] == "c4"] == ["listed"]
    finally:
        cli("live", "stop", "c4")


def test_narrow_value_parses_on_every_python():
    # PC bug (laz-1110 19:16): on Python < 3.12 an optional VALUE positional after NAME was filled empty, so
    # "search NAME --narrow equal VALUE" exited 2 "unrecognized arguments". --narrow now carries VALUE itself.
    from libazahar import _cli
    parser = _cli.build_parser()
    args = lambda *a: live._search_args(parser.parse_args(["live", "search", "n", *a]))  # noqa: E731
    assert args("--narrow", "equal", "0x10") == {"narrow": "equal", "value": 16}
    assert args("--narrow", "changed") == {"narrow": "changed"}
    assert args("0x10")["value"] == 16
    for bad in (("--narrow", "sideways"), ("--narrow", "equal", "1", "2"), ("--narrow", "equal", "zz"),
                ("5", "--narrow", "equal", "6"), ("--narrow", "changed", "--limit", "3")):
        with pytest.raises(ArgumentError):
            args(*bad)
