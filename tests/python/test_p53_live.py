"""Phase 53, live protocol 13 (A8): the new verbs, their texts, ``--keep``, ``--brief``, with stand-ins for the calls of
``Emulator`` that came with it (real spawn and socket, no core)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Iterator, List, Tuple

import pytest

import liveproc
from libazahar import SessionEnded, _cli, live
from libazahar.errors import ArgumentError
from test_elf import info, make_elf

HERE = Path(__file__).resolve().parent
SNIPPET = (f"import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,{str(HERE)!r});"
           "from libazahar._live_holder import main;from test_p53_live_standins import Emu;sys.exit(main(sys.argv[1],Emu))")


SYMBOLS = [("main", 0x100000, 64, info(1, 2), 0, 1), ("thumb_fn", 0x100101, 8, info(1, 2), 0, 1),
           ("g_frame_pub", 0x10000010, 4, info(1, 1), 0, 2), ("g_frames", 0x10000020, 4, info(1, 1), 0, 2),
           ("g_c3d_up", 0x10000030, 4, info(0, 1), 0, 2), ("g_c3d_up", 0x10000040, 4, info(0, 1), 0, 2),
           *[(f"table_{n:02d}", 0x10001000 + 4 * n, 4, info(1, 1), 0, 2) for n in range(53)]]


@pytest.fixture
def box(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """A private live root, the stand-in holder, an app and its ELF; ``box.start`` starts a session."""
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", SNIPPET)
    for name in ("LAZ_LIVE_MAX", "LAZ_LIVE_ALONE_FILE", "LAZ_LIVE_BRIEF", "LAZ_FAKE_STOP"):
        monkeypatch.delenv(name, raising=False)
    app, elf = tmp_path / "app.3dsx", tmp_path / "app.elf"
    app.write_bytes(b"x")
    elf.write_bytes(make_elf(SYMBOLS))
    pids: List[int] = []

    def start(name: str = "s", stop: str = "", **kwargs: Any) -> Any:
        monkeypatch.setenv("LAZ_FAKE_STOP", stop)
        session = live.start(name, app, elf=elf, **kwargs)
        pids.append(session.ready["pid"])
        return session

    yield SimpleNamespace(start=start, tmp=tmp_path, app=app, root=tmp_path / "live")
    liveproc.reap(pids)


def cli(capsys: Any, *words: str) -> Tuple[int, str]:
    code = _cli.main(list(words))
    return code, capsys.readouterr().out.strip()


def reply_of(capsys: Any, *words: str) -> Dict[str, Any]:
    return json.loads(cli(capsys, "live", *words)[1])


def calls(box: Any, name: str = "s") -> List[Any]:
    return json.loads((box.root / name / "calls.json").read_text())


def test_names_that_fail_say_which_way(box: Any) -> None:
    s = box.start()
    assert s.call("peek", {"target": "g_frame", "len": 4})["error"]["message"] == \
        "no symbol 'g_frame'; near: g_frame_pub, g_frames"
    assert s.call("peek", {"target": "g_c3d_up", "len": 4})["error"]["message"] == \
        "symbol 'g_c3d_up' exists 2 times: 0x10000030, 0x10000040; give the address"


def test_symbols_and_where(box: Any, capsys: Any) -> None:
    box.start()
    reply = reply_of(capsys, "symbols", "s", "table_")
    assert (len(reply["symbols"]), reply["count"], reply["more"]) == (50, 53, 3)
    assert reply["symbols"][0] == {"name": "table_00", "addr": "0x10001000", "size": 4, "kind": "object"}
    assert [r["addr"] for r in reply_of(capsys, "symbols", "s", "g_c3d*")["symbols"]] == ["0x10000030", "0x10000040"]
    rows = reply_of(capsys, "where", "s")["threads"]
    assert [(r["tid"], r["main"], r["function"]) for r in rows] == [(4, True, "main"), (6, False, "thumb_fn"),
                                                                    (1, False, None)]
    assert rows[0]["backtrace"] and "main" in rows[0]["backtrace"][0] and rows[0]["status_name"] == "running"


def test_names_beside_addresses_and_the_main_thread(box: Any, capsys: Any) -> None:
    s = box.start(stop="fault")
    row = reply_of(capsys, "threads", "s")["threads"][2]
    assert (row["pc_hex"], row["lr_hex"], row["function"], row["lr_function"]) == \
        ("0x00100004", "0x00100105", "main", "thumb_fn")
    assert s.threads()[2].pc == 0x100004                 # the API's tuple takes no extra keys
    regs = reply_of(capsys, "regs", "s")
    assert (regs["pc_hex"], regs["function"], regs["lr_function"]) == ("0x00100004", "main", "thumb_fn")
    back = reply_of(capsys, "backtrace", "s")
    assert (back["tid"], back["thread"]) == (4, "main thread")
    fault = reply_of(capsys, "do", "s", "wait 100")["fault"]
    assert fault["pc_hex"] == f"0x{fault['pc']:08x}" and "function" in fault


def test_poke_writes_once_and_marks_the_recipe(box: Any, capsys: Any) -> None:
    box.start()
    reply = reply_of(capsys, "poke", "s", "g_frames", "--u32", "0x11223344")
    assert reply["ok"] and reply["hex"] == "44332211" and reply["recipe_incomplete"] == [1]
    assert calls(box) == [["write", 0x10000020, "44332211"]]
    assert "# caveat: poke 0x10000020 44332211 at frame 1 is not replayed" in (box.root / "s" / "recipe-1.txt").read_text()
    assert reply_of(capsys, "poke", "s", "0x10000000", "zz")["error"]["message"].startswith("poke HEX must be")
    assert reply_of(capsys, "poke", "s", "0x10000000")["error"]["message"] == "poke takes HEX or --u32 VALUE"


def test_inject_and_undo(box: Any, capsys: Any) -> None:
    box.start()
    assert reply_of(capsys, "do", "s", "wait 1")["ok"]          # inject is refused before the first frame
    first = reply_of(capsys, "inject", "s", "hang")
    assert (first["kind"], first["tid"], first["recipe_incomplete"]) == ("hang", 4, [1])
    assert reply_of(capsys, "inject", "s", "abort")["error"]["message"] == \
        "a fault is injected already: live inject NAME undo first"
    assert reply_of(capsys, "inject", "s", "undo")["ok"]
    assert reply_of(capsys, "inject", "s", "undo")["error"]["message"] == "nothing is injected"
    assert calls(box) == [["inject", "hang", None], ["undo"]]


def test_a_kept_session_goes_on_after_a_crash(box: Any, capsys: Any) -> None:
    s = box.start(stop="guest_error", keep=True)
    crashed = reply_of(capsys, "do", "s", "wait 100")
    assert crashed["kept"] is True and crashed["end"]["reason"] == "guest-error" and crashed["exit_code"] == 11
    refused = reply_of(capsys, "peek", "s", "main", "4")
    assert refused["error"]["message"] == "the program has ended (guest-error): use reboot, load-state or stop"
    assert reply_of(capsys, "status", "s")["ended"] == "guest-error"
    again = reply_of(capsys, "reboot", "s", "--shot")
    assert again["ok"] and again["segment"] == 2 and again["shots"]
    assert reply_of(capsys, "do", "s", "wait 3")["ok"]
    assert "# state: none (a boot after a reboot)" in (box.root / "s" / "recipe-2.txt").read_text()
    assert s.stop()["reason"] == "stopped"


def test_load_state_of_an_exited_program_reboots_first(box: Any, capsys: Any) -> None:
    box.start(stop="guest_exited", keep=True)
    state = box.tmp / "st"
    state.write_text("5")
    assert reply_of(capsys, "do", "s", "wait 100")["kept"] is True
    loaded = reply_of(capsys, "load-state", "s", str(state), "--no-show")
    assert loaded["ok"] and loaded["frame_total"] == 5 and ["reboot"] in calls(box)


def test_without_keep_a_crash_still_ends_the_session(box: Any, capsys: Any) -> None:
    s = box.start(stop="guest_error")
    crashed = reply_of(capsys, "do", "s", "wait 100")
    assert "kept" not in crashed and crashed["end"]["reason"] == "guest-error"
    with pytest.raises(SessionEnded):
        s.threads()


def test_an_older_session_is_refused(box: Any) -> None:
    s = box.start()
    path = box.root / "s" / "session.json"
    config = json.loads(path.read_text())
    path.write_text(json.dumps({**config, "protocol": 12}))
    with pytest.raises(ArgumentError) as refused:
        s.where()
    assert str(refused.value) == "where needs live protocol 13: restart the session: it runs older code"


def test_brief_replies_are_small(box: Any, capsys: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    box.start()
    full = cli(capsys, "live", "do", "s", "wait 3")[1]
    assert "top_b64" in full                             # the old answer stays the default
    short = cli(capsys, "live", "do", "s", "wait 3", "--brief")[1]
    assert len(short) < 1024 and "_b64" not in short and json.loads(short)["log"] == []
    monkeypatch.setenv("LAZ_LIVE_BRIEF", "1")
    stopped = cli(capsys, "live", "stop", "s")[1]
    end = json.loads(stopped)["end"]
    assert len(stopped) < 1024 and not {"host_log_tail", "worker_err_tail", "holder_log_tail"} & set(end)


def test_installed_reaches_the_boot_and_the_recipe(box: Any, capsys: Any) -> None:
    title = box.tmp / "other.cia"
    title.write_bytes(b"cia")
    s = box.start(home=True, installed=[title])
    assert json.loads((box.root / "s" / "installed.json").read_text()) == [str(title.resolve())]
    s.do("wait 3")
    command = reply_of(capsys, "recipe", "s")["command"]
    at = command.index("--installed")
    assert command[at + 1] == str(title.resolve()) and "--home" in command
    assert _cli.build_parser().parse_args(command[3:]).installed == [title.resolve()]


def test_clean_one_session(box: Any, capsys: Any) -> None:
    one, two = box.start("one"), box.start("two")
    assert reply_of(capsys, "clean", "one")["error"]["message"] == "session one is running: live stop one first"
    one.stop(keep=True)
    two.stop(keep=True)
    assert reply_of(capsys, "clean", "one", "--all")["removed"] == ["one"]
    assert not (box.root / "one").exists() and (box.root / "two").exists()


def test_clean_waits_for_a_file_in_use_and_reports_only_what_is_gone(box: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    real, left = live.shutil.rmtree, [2]

    def held(path: Any, *args: Any, **kwargs: Any) -> None:
        if left[0]:
            left[0] -= 1                     # as rmtree(ignore_errors=True) does with a file in use: nothing, silently
            return
        real(path, *args, **kwargs)

    for name in ("one", "two"):
        box.start(name).stop(keep=True)
    monkeypatch.setattr(live.shutil, "rmtree", held)
    monkeypatch.setattr(live, "REMOVE_WAIT_S", 5.0)
    assert live.clean(all=True, name="one") == ["one"] and not (box.root / "one").exists()
    left[0] = 10**6
    monkeypatch.setattr(live, "REMOVE_WAIT_S", 0.1)
    assert live.clean(all=True, name="two") == [] and (box.root / "two").exists()
    left[0] = 0


def test_help_and_guide(box: Any, capsys: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    assert "live,states,reached,hunt,compare,speed,hot,stick,guide}" in _cli.build_parser().format_usage().replace("\n", "").replace(" ", "")
    monkeypatch.setattr(_cli, "GUIDE", box.tmp / "AGENTS.md")
    assert _cli.main(["guide"]) == 2
    assert "the agent guide is not in this install" in capsys.readouterr().err
    (box.tmp / "AGENTS.md").write_text("# Guide\n")
    assert cli(capsys, "guide") == (0, "# Guide")
