"""Phase 53, wave 2 (laz-5300): what runs, HOME held, ``--stay``, ``--net``, ``--app-memory`` over the live verbs and
the command line, with the stand-in emulator (real spawn and socket, no core)."""
from __future__ import annotations

import json
from typing import Any, Dict, List

import pytest

from libazahar import _cli, live
from libazahar.errors import ArgumentError, HostError
from test_p53_live import box, calls, cli, reply_of     # noqa: F401  (box is a fixture)
from libazahar._live_proto import core_flags


def recipe_argv(capsys: Any) -> List[str]:
    return reply_of(capsys, "recipe", "s")["command"]


def boot_seen(box: Any) -> Dict[str, Any]:
    return json.loads((box.root / "s" / "fake-boot.json").read_text())["apps"]


def test_the_start_flags_reach_the_emulator_and_the_replay(box: Any, capsys: Any) -> None:
    code, out = cli(capsys, "live", "start", "s", str(box.app), "--stay", "--home", "hold", "--net", "off",
                    "--app-memory", "64")
    try:
        assert code == 0, out
        assert boot_seen(box) == {"home": "hold", "after_end": "stay", "net": "off", "app_memory": 64}
        reply_of(capsys, "do", "s", "wait 1")
        argv = " ".join(recipe_argv(capsys))
        assert "--home hold" in argv and "--stay" in argv and "--net off" in argv and "--app-memory 64" in argv
        status = reply_of(capsys, "status", "s")
        assert (status["home"], status["running"]["state"], status["suspended"]) == ("hold", "running", False)
        assert status["net"] == "off"
    finally:
        cli(capsys, "live", "stop", "s")


def test_home_hold_events_resume_and_net(box: Any, capsys: Any) -> None:
    box.start(home="hold")
    assert reply_of(capsys, "resume", "s")["error"]["message"] == "no program is held: press HOME first"
    done = reply_of(capsys, "do", "s", "home; wait 2")
    assert [row["kind"] for row in done["events"]] == ["suspend"]
    assert reply_of(capsys, "status", "s")["suspended"] is True
    assert reply_of(capsys, "resume", "s")["ok"]
    assert [row["kind"] for row in reply_of(capsys, "do", "s", "wait 1")["events"]] == ["resume"]
    assert reply_of(capsys, "net", "s", "loopback")["ok"] and ["set_net", "loopback"] in calls(box)
    assert reply_of(capsys, "status", "s")["net"] == "loopback"
    s = live.attach("s")
    s.do("wait 1")                                      # a change after the last frame is in no replay
    reply = reply_of(capsys, "events", "s")
    assert [row["kind"] for row in reply["events"]] == ["suspend", "resume"] and reply["dropped"] == 0
    assert reply["events"][0]["title_id"] == "000400000ff3ff00"
    sets = [word.partition(":")[2] for word in recipe_argv(capsys) if ":" in word and "=" in word]
    assert sets == ["app=resume", "net=loopback"]
    reply_of(capsys, "reboot", "s")                     # a new boot: its frames count from 0, nothing carries over
    assert reply_of(capsys, "events", "s")["events"] == []
    s.do("wait 1")
    argv = recipe_argv(capsys)
    assert not any(word.endswith(("app=resume", "net=loopback")) for word in argv)


def test_close_app_runs_until_the_end_event(box: Any, capsys: Any) -> None:
    s = box.start(home="hold", after_end="stay")
    assert reply_of(capsys, "close-app", "s")["error"]["message"] == "no program is held: press HOME first"
    s.do("home; wait 2")
    reply = reply_of(capsys, "close-app", "s")
    assert (reply["exit_code"], reply["stopped_by"], [row["kind"] for row in reply["events"]]) == (0, "app_ended", ["end"])
    assert reply_of(capsys, "status", "s")["running"]["state"] == "ended"


def test_close_app_that_never_ends_says_so(box: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_NO_END", "1")
    s = box.start(home="hold")
    before = s.do("home; wait 2").frame_total
    with pytest.raises(HostError, match="StateError: the program did not end within 600 frames after it was asked to"):
        s.close_app()
    assert s.call("status", {})["frame_total"] == before + 600    # the frames ran, the session lives


@pytest.mark.parametrize("stop, code", [("app_ended", 10), ("app_crashed", 11)])
def test_stay_ends_and_crashes_keep_the_session(box: Any, capsys: Any, stop: str, code: int) -> None:
    s = box.start(stop=stop, after_end="stay")
    got, out = cli(capsys, "live", "do", "s", "hold A 10; wait 5")
    reply = json.loads(out)
    assert (got, reply["ok"], reply["stopped_by"]) == (code, False, stop)
    if stop == "app_crashed":
        assert (reply["crash"]["exception"], reply["crash"]["pc_hex"]) == ("data abort", "0x00100004")
        assert s.do("wait 1").crash is None             # said once
    assert s.call("status", {})["running"]["state"] == stop.partition("_")[2]


def test_an_old_core_says_which_core_each_flag_needs(box: Any, capsys: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_NO_APPS", "1")
    code, out = cli(capsys, "live", "start", "s", str(box.app), "--stay", "--home", "hold", "--net", "off",
                    "--app-memory", "64")
    reply = json.loads(out)
    assert code == 2 and "Traceback" not in out, out
    assert "--home hold, --stay, --net, --app-memory needs core lazpy.10 or newer" in reply["error"]["message"]
    box.start("old")
    for verb, what in ((("events",), "events"), (("resume",), "resume"), (("close-app",), "close-app"),
                       (("net", "off"), "net"), (("set", "net=off"), "set net="), (("set", "app=close"), "set app=")):
        reply = reply_of(capsys, verb[0], "old", *verb[1:])
        assert reply["error"] == {"class": "NeedsLazpyCore", "message": f"{what} needs core lazpy.10 or newer"}, verb
    status = reply_of(capsys, "status", "old")          # status still answers
    assert (status["running"], status["suspended"], status["running_note"]) == \
        (None, None, "needs core lazpy.10 or newer")


def test_inject_waits_for_the_first_frame(box: Any, capsys: Any) -> None:
    s = box.start()
    reply = reply_of(capsys, "inject", "s", "break")
    assert reply["error"]["message"] == "inject: no frame has run yet: do 'wait 60' first, then inject"
    s.do("wait 1")
    assert reply_of(capsys, "inject", "s", "break")["ok"]
    reply_of(capsys, "inject", "s", "undo")
    reply_of(capsys, "reboot", "s")                     # at the entry point again
    assert not reply_of(capsys, "inject", "s", "break")["ok"]


def test_run_takes_the_same_flags_and_exit_codes(tmp_path: Any, capsys: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from test_p53_live_standins import Emu

    class Run(Emu):
        def __enter__(self) -> "Run":
            return self

        def __exit__(self, *exc: Any) -> None:
            self.closed = True

    monkeypatch.setattr(_cli, "Emulator", Run)
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"x")
    words = ["run", str(app), "--frames", "5", "--workdir", str(tmp_path / "w"), "--stay", "--home", "hold"]
    (tmp_path / "w").mkdir()
    monkeypatch.setenv("LAZ_FAKE_STOP", "app_crashed")
    code, out = cli(capsys, *words, "--net", "loopback", "--app-memory", "72")
    assert code == 11 and "stop=app_crashed" in out and "crash data abort pc=0x100004" in out, out
    assert "event 5 crash 000400000ff3ff00 fake" in out
    assert json.loads((tmp_path / "w" / "fake-boot.json").read_text())["apps"] == \
        {"home": "hold", "after_end": "stay", "net": "loopback", "app_memory": 72}
    monkeypatch.setenv("LAZ_FAKE_STOP", "app_ended")
    assert cli(capsys, *words)[0] == 10
    monkeypatch.setenv("LAZ_FAKE_NO_APPS", "1")
    assert _cli.main(words) == 2
    err = capsys.readouterr().err
    assert "--home hold, --stay needs core lazpy.10 or newer" in err and "Traceback" not in err


def test_the_brief_help_says_how_to_turn_it_off(capsys: Any) -> None:
    with pytest.raises(SystemExit):
        _cli.main(["live", "status", "--help"])
    assert "LAZ_LIVE_BRIEF=0 gives the full replies again" in " ".join(capsys.readouterr().out.split())


def test_the_python_calls_refuse_bad_values_before_a_spawn(box: Any) -> None:
    for wrong in ({"after_end": "keep"}, {"net": "lan"}, {"app_memory": 65}):
        with pytest.raises(ArgumentError, match=next(iter(wrong))):
            live.start("s", box.app, **wrong)
    assert not (box.root / "s").exists()


def test_no_thread_after_a_boot_says_to_run_a_frame() -> None:
    from libazahar.emulator import Emulator
    emu = Emulator.__new__(Emulator)
    emu._live = lambda: None

    def refused(op: str, args: Any) -> Any:
        raise ArgumentError("azh_regs: no thread with tid 0xffffffff")

    emu._debug_request = refused
    with pytest.raises(ArgumentError, match=r"run a frame first, run\(1\), or give a tid"):
        emu.backtrace()
    with pytest.raises(ArgumentError, match="azh_regs: no thread with tid"):    # a named thread: the core's own words
        emu.regs(5)


@pytest.mark.parametrize("refusal, flag", [
    ("citra_lazpy_home needs core lazpy.4 or later (the core refused it: option citra_lazpy_home: value 'hold' is "
     "not one of: off|on)", "--home hold"),
    ("citra_lazpy_stay needs core lazpy.10 or later (the core refused it: unknown option key)", "--stay"),
])
def test_an_old_cores_option_refusal_names_the_flag(refusal, flag):
    assert core_flags(refusal) == f"{flag} needs core lazpy.10 or newer"


def test_the_list_counts_frames_from_the_newest_file_that_has_them(tmp_path: Any) -> None:
    folder = tmp_path / "s"
    folder.mkdir()
    for name, body in (("ready", {"frame_total": 0}), ("last", {"frame_total": 120}), ("end", {"reason": "crashed"})):
        (folder / f"{name}.json").write_text(json.dumps(body))
    assert live._info(folder, "s").frames == 120


def test_a_reset_and_a_back_forget_the_injected_fault(box: Any, capsys: Any) -> None:
    s = box.start(rewind=True)
    for verb in (("reset",), ("back", "1")):
        s.do("wait 3")
        assert reply_of(capsys, "inject", "s", "hang")["ok"], verb
        assert reply_of(capsys, *(verb[0], "s", *verb[1:]))["ok"], verb
    s.do("wait 1")
    assert reply_of(capsys, "inject", "s", "hang")["ok"]


def test_home_hold_before_the_two_dashes() -> None:
    assert _cli._home_words(["run", "--home", "hold", "--", "hold"]) == ["run", "--home-hold", "--", "hold"]
