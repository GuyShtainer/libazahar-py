"""Phase 13 lane LV (laz-1108, 1111, 1112): live protocol 6: the regs, step, break, watch and continue ops, the ``home``
step, the ``home`` and ``exact_watch`` session keys, the stopped state (exit line 10b). The fake-emulator holder
(tests/python/fakeholder.py, fakeemu.py); no core. The real session is in test_p13_live_live.py."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict

import pytest

from libazahar import ArgumentError, live
from libazahar._live_proto import LIVE_PROTOCOL, restart_message
from libazahar._live_steps import compile_steps
from libazahar.inputs import Buttons
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import env  # noqa: F401  (the private live root and the fake holder)


def calls(session: Any) -> Any:
    return json.loads((session.folder / "calls.json").read_text())


def test_protocol_is_seven():
    assert LIVE_PROTOCOL >= 7


OPS: Dict[str, Callable[[Any], Any]] = {
    "regs": lambda s: s.regs(),
    "step": lambda s: s.step(),
    "break": lambda s: s.breakpoint("clear"),
    "watch": lambda s: s.watchpoint("clear"),
    "continue": lambda s: s.continue_(),
    "step home": lambda s: s.do("home 2", wait=5),
}


@pytest.mark.parametrize("what", sorted(OPS))
def test_a_protocol_five_session_gets_the_restart_message(env, what):
    s = live.start("p5", env, home=True)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        config["protocol"] = 5
        (s.folder / "session.json").write_text(json.dumps(config))
        with pytest.raises(ArgumentError) as caught:
            OPS[what](s)
        assert str(caught.value) == restart_message(what, 6)
    finally:
        s.stop()


@pytest.mark.parametrize("what, call", [("last", lambda s: s.past_last(0x100000)), ("cont", lambda s: s.past_cont()),
                                        ("step", lambda s: s.past_step())])
def test_a_protocol_fifteen_session_gets_the_restart_message_for_the_newer_past(env, what, call):
    s = live.start("p15", env)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        config["protocol"] = 15                              # 1.18.0's: it has changed, fault and stop only
        (s.folder / "session.json").write_text(json.dumps(config))
        with pytest.raises(ArgumentError) as caught:
            call(s)
        assert str(caught.value) == restart_message(f"past {what}", 17)
    finally:
        s.stop()


@pytest.mark.parametrize("steps", ["combo touch 160 120 cstick 0 32767 keys A+ZR 3", "home 2; combo keys A 3"])
def test_a_protocol_six_session_gets_the_restart_message_for_combo(env, steps):
    s = live.start("p6", env, home=True)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        config["protocol"] = 6
        (s.folder / "session.json").write_text(json.dumps(config))
        with pytest.raises(ArgumentError) as caught:
            s.do(steps, wait=5)
        assert str(caught.value) == restart_message("step combo", 7)
    finally:
        s.stop()


def test_each_op_calls_the_matching_emulator_method(env):
    s = live.start("ops", env, elf=None)
    try:
        assert s.breakpoint("add", "0x1019dc")["breakpoints"] == [0x1019DC]
        assert s.breakpoint("add", "0x2000")["breakpoints"] == [0x2000, 0x1019DC]
        assert s.breakpoint("del", "0x2000")["breakpoints"] == [0x1019DC]
        assert s.watchpoint("add", "0x10000010", 8, "rw")["watchpoints"] == [[0x10000010, 8, "rw"]]
        assert s.watchpoint("del", "0x10000010")["watchpoints"] == []
        assert s.watchpoint("clear")["watchpoints"] == []
        assert s.breakpoint("clear")["breakpoints"] == []
        assert s.step(3)["stop"]["pc"] == 0x1019DC + 12
        regs = s.regs(tid=7)
        assert regs["tid"] == 7 and regs["pc"] == 0x1019DC + 12 and len(regs["r"]) == 16 and len(regs["vfp"]) == 64
        assert [row[:2] for row in calls(s)] == [
            ["breakpoints", "add"], ["breakpoints", "add"], ["breakpoints", "remove"], ["watchpoints", "add"],
            ["watchpoints", "remove"], ["watchpoints", "clear"], ["breakpoints", "clear"], ["step", 3], ["regs", 7]]
        assert calls(s)[3] == ["watchpoints", "add", 0x10000010, 8, "rw"]
        with pytest.raises(ArgumentError, match="step: n must be an integer 1..10000"):
            s.step(0)
        with pytest.raises(ArgumentError, match="needs the session's --elf"):
            s.breakpoint("add", "bp_target")
    finally:
        s.stop()


def test_a_stopping_do_leaves_the_session_stopped_until_continue(env, monkeypatch):
    monkeypatch.setenv("LAZ_FAKE_BREAK_AT", "5")
    s = live.start("stp", env)
    try:
        assert s.call("status")["stopped"] is None
        s.breakpoint("add", "0x1019dc")
        result = s.do("wait 20", no_shot=True)
        assert result.stopped_by == "breakpoint" and result.frames == 5 and s.call("last")["stop"]["reason"] == "breakpoint"
        stopped = s.call("status")["stopped"]
        assert stopped["pc"] == 0x1019DC and stopped["reason"] == "breakpoint"
        with pytest.raises(ArgumentError, match="the session is stopped at breakpoint pc=0x001019dc: continue or step first"):
            s.do("wait 2")
        assert s.call("status")["frame_total"] == 5                  # nothing ran
        assert s.regs()["pc"] == 0x1019DC
        assert s.step(1)["stop"]["pc"] == 0x1019E0 and s.call("status")["stopped"]["reason"] == "frames"
        with pytest.raises(ArgumentError, match="stopped at frames"):
            s.do("wait 2")
        reply = s.continue_(60)
        assert reply["op"] == "continue" and reply["frames"] == 60 and "stop" not in reply
        assert s.call("status")["stopped"] is None
        assert s.do("wait 2", no_shot=True).frames == 2
    finally:
        s.stop()


def test_load_state_and_reset_clear_the_stop(env, monkeypatch, tmp_path):
    monkeypatch.setenv("LAZ_FAKE_BREAK_AT", "2")
    s = live.start("clr", env)
    try:
        path = tmp_path / "a.state"
        s.save_state(path)
        for clear in (lambda: s.load_state(path), s.reset):
            s.breakpoint("add", "0x1019dc")
            s.do("wait 5", no_shot=True)
            assert s.call("status")["stopped"] is not None
            clear()
            assert s.call("status")["stopped"] is None
            assert s.do("wait 1", no_shot=True).frames == 1
    finally:
        s.stop()


def test_home_step_is_a_home_press():
    comp = compile_steps("home 6")
    assert comp.frames == 7 and [int(item) for _, item in comp.items] == [int(Buttons.HOME), 0]
    assert compile_steps("home").frames == 7                                # default press length
    assert compile_steps("press A 2; home 3").items[2][1] & Buttons.HOME
    with pytest.raises(ArgumentError, match="home takes"):
        compile_steps("home 1 2")


def test_home_step_is_refused_without_the_home_key(env):
    s = live.start("h0", env)
    try:
        with pytest.raises(ArgumentError, match="start the session with --home"):
            s.do("home 2")
        assert s.call("status")["frame_total"] == 0 and s.call("status")["home"] is False
    finally:
        s.stop()
    s = live.start("h1", env, home=True)
    try:
        assert s.do("home 2", no_shot=True).frames == 3
        assert s.call("status")["home"] is True
    finally:
        s.stop()


def test_session_keys_reach_the_factory(env):
    s = live.start("k1", env, home=True, exact_watch=True)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        assert config["home"] is True and config["exact_watch"] is True and config["protocol"] == LIVE_PROTOCOL
        boot = json.loads((s.folder / "fake-boot.json").read_text())
        assert boot["home"] is True and boot["exact_watch"] is True
    finally:
        s.stop()
    s = live.start("k2", env)
    try:
        boot = json.loads((s.folder / "fake-boot.json").read_text())
        assert boot["home"] is False and boot["exact_watch"] is False      # a plain session passes neither
    finally:
        s.stop()


def test_start_with_an_old_holder_says_restart(env, monkeypatch):
    monkeypatch.setattr("libazahar.live._wait_ready", lambda *a, **k: {"protocol": 5})
    monkeypatch.setattr("libazahar.live.spawn_holder", lambda folder: 1)
    with pytest.raises(ArgumentError, match="--home and --exact-watch needs live protocol 6"):
        live.start("old", env, home=True)


def test_cli_verbs(cli, monkeypatch):
    monkeypatch.setenv("LAZ_FAKE_BREAK_AT", "3")
    assert cli("live", "start", "v1", cli.app, "--home", "--exact-watch")[0] == 0
    code, reply = cli("live", "break", "v1", "add", "0x1019dc")
    assert code == 0 and reply["breakpoints"] == [0x1019DC]
    code, reply = cli("live", "watch", "v1", "add", "0x10000010:16:rw")
    assert code == 0 and reply["watchpoints"] == [[0x10000010, 16, "rw"]]
    code, reply = cli("live", "watch", "v1", "add", "0x10000020")
    assert code == 0 and [0x10000020, 4, "w"] in reply["watchpoints"]
    code, reply = cli("live", "watch", "v1", "add", "0x10000030:8")
    assert code == 0 and [0x10000030, 8, "w"] in reply["watchpoints"]
    assert cli("live", "watch", "v1", "clear")[1]["watchpoints"] == []
    code, reply = cli("live", "do", "v1", "wait 10", "--no-shot")
    assert code == 0 and reply["stop"]["pc"] == 0x1019DC and reply["stopped_by"] == "breakpoint"
    code, reply = cli("live", "do", "v1", "wait 1")
    assert code == 2 and "continue or step first" in json.dumps(reply)
    code, text = cli("live", "regs", "v1", "--plain")
    assert code == 0 and f"pc={0x1019DC}" in text and "exit_code=0" in text
    code, reply = cli("live", "regs", "v1", "--tid", "9")
    assert code == 0 and reply["tid"] == 9
    code, text = cli("live", "step", "v1", "2", "--plain")
    assert code == 0 and "stop frames pc=0x1019e4" in text
    code, reply = cli("live", "continue", "v1", "7")
    assert code == 0 and reply["frames"] == 7 and reply["op"] == "continue"
    assert cli("live", "continue", "v1")[1]["frames"] == 60
    assert cli("live", "break", "v1", "add")[0] == 2                # add needs a target
    assert cli("live", "break", "v1", "clear", "0x1")[0] == 2        # clear takes none
    assert cli("live", "step", "v1", "0")[0] == 2
    assert cli("live", "watch", "v1", "add", "0x10:abc")[0] == 2
    assert cli("live", "stop", "v1")[0] == 0
