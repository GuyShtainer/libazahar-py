"""Phase 11 L7a (laz-1110): the live verbs ``domains``, ``search`` (with ``--narrow``), ``reset`` and the title.

The fake-emulator holder (tests/python/fakeholder.py); no core. The fake's memory is the real ``Memory`` over one mapped
run, 0x10000000..0x10010000, where the byte at address A is ``(A + frame_total) & 0xFF``."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from libazahar import ArgumentError, live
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


# ---- protocol 3 ----
def test_protocol_three_is_in_session_json(env):
    s = live.start("p1", env)
    try:
        assert json.loads((s.folder / "session.json").read_text())["protocol"] == 3
        assert s.call("status")["protocol"] == 3
    finally:
        s.stop()


@pytest.mark.parametrize("call, what", [(lambda s: s.domains(), "domains"), (lambda s: s.search(5), "search"),
                                        (lambda s: s.narrow("changed"), "search")])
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
