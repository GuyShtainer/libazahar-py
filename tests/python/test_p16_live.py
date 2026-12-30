"""Phase 16 lane QL: the camera and the NFC reader in live sessions (live protocol 8), against the fake-emulator holder
(fast, no core): every verb, the recipe lines and their FRAME, the trim rule, the caveats, the refusals, ``status`` and an
older holder. The emulator runs are in test_p16_live_live.py."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any, List

import pytest

from libazahar import ArgumentError, _cli, live
from libazahar._live_proto import LIVE_PROTOCOL
from libazahar.nfc import TAG_SIZE, make_test_tag
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import HERE, env  # noqa: F401  (the private live root and the fake holder)
from test_picture_in import png as png_bytes

OLD = "needs live protocol 8: restart the session: it runs older code"


def picture(path: Path, red: int) -> Path:
    path.write_bytes(png_bytes(2, 1, [bytes((red, 2, 3, 4, 5, 6))]))
    return path


@pytest.fixture
def pic(tmp_path: Path) -> Path:
    return picture(tmp_path / "a=b.png", 1)


@pytest.fixture
def tag(tmp_path: Path) -> Path:
    path = tmp_path / "tag file.bin"
    make_test_tag(path, serial=7)
    return path


def folder(name: str) -> Path:
    return live.live_root() / name


def copy_of(name: str, kind: str, source: Path) -> str:
    """``PATH sha256=HEX`` of the session's copy of ``source``, as the recipe writes it."""
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    return f"{folder(name) / kind / (digest[:12] + source.suffix)} sha256={digest}"


def notes(name: str, segment: int = 1) -> List[str]:
    """The camera and tag lines of a recipe file, in order."""
    lines = (folder(name) / f"recipe-{segment}.txt").read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line.startswith(("# camera", "# nfc"))]


def ok(cli: Any, *args: Any) -> dict:
    code, reply = cli("live", *args)
    assert code == 0, reply
    return reply


def replay_args(reply: dict) -> Any:
    """The recipe's command as ``run`` parses it, its camera and tag events checked against its frames."""
    args = _cli.build_parser().parse_args(reply["command"][3:])
    devices = _cli._Devices.parse(args)
    _cli._check_batch(args.frames, args.shot, [], [("--camera-at", [e[0] for e in devices.camera]), ("--nfc-at", [e[0] for e in devices.nfc])])
    devices.run_kwargs()                                    # every copy is there and loads
    return devices


def test_live_protocol_number() -> None:
    assert LIVE_PROTOCOL == 15


# ---- start --camera ----
def test_start_camera_copies_the_pictures_and_the_recipe_names_each_lens(cli, tmp_path, pic) -> None:
    other = picture(tmp_path / "b.png", 9)
    want = copy_of("c1", "camera", pic), copy_of("c1", "camera", other)
    assert ok(cli, "start", "c1", cli.app, "--camera", f"outer={pic}", "--camera", f"inner={other}")["protocol"] == LIVE_PROTOCOL
    first, second = (text.rpartition(" sha256=")[0] for text in want)
    pic.unlink()                                            # the session's copy no longer depends on the original
    assert json.loads((folder("c1") / "session.json").read_text())["camera"] == [["outer", first], ["inner", second]]
    assert json.loads((folder("c1") / "fake-boot.json").read_text())["camera"] == {"outer": first, "inner": second}
    assert ok(cli, "do", "c1", "wait 3", "--embed", "none")["frames"] == 3
    assert notes("c1") == [f"# camera: outer_right={want[0]}", f"# camera: inner={want[1]}", f"# camera: outer_left={want[0]}"]
    assert live.attach("c1").call("status")["camera"] == ["outer_right", "inner", "outer_left"]
    assert replay_args(ok(cli, "recipe", "c1")).boot == {"outer_right": Path(first), "inner": Path(second), "outer_left": Path(first)}


def test_a_session_without_a_camera_has_no_lines_and_no_flags(cli) -> None:
    ok(cli, "start", "c2", cli.app)
    ok(cli, "do", "c2", "wait 3", "--embed", "none")
    assert notes("c2") == [] and "--camera" not in " ".join(ok(cli, "recipe", "c2")["command"])
    status = live.attach("c2").call("status")
    assert status["camera"] == [] and status["nfc"] == {"state": "searching", "tag_on": False}


@pytest.mark.parametrize("option, words", [("missing.png", "cannot be read"), ("inner=missing.png", "cannot be read")])
def test_start_refuses_a_missing_picture_before_the_session_exists(cli, option, words) -> None:
    code, reply = cli("live", "start", "c3", cli.app, "--camera", option)
    assert code == 2 and words in reply["error"]["message"] and not folder("c3").exists()


# ---- the verbs and their recipe lines ----
def test_camera_verb_notes_the_next_frame(cli, pic) -> None:
    ok(cli, "start", "v1", cli.app)
    assert ok(cli, "camera", "v1", pic)["frame"] == 1       # before the first frame
    ok(cli, "do", "v1", "wait 5", "--embed", "none")
    assert ok(cli, "camera", "v1", pic, "--which", "inner")["frame"] == 6
    assert ok(cli, "camera", "v1", "none", "--which", "outer")["picture"] is None
    assert live.attach("v1").call("status")["camera"] == ["inner"]
    ok(cli, "do", "v1", "wait 1", "--embed", "none")
    text = copy_of("v1", "camera", pic)
    assert notes("v1") == [f"# camera-at: 1 all {text}", f"# camera-at: 6 inner {text}", "# camera-at: 6 outer none"]
    copy = Path(text.rpartition(" sha256=")[0])
    calls = json.loads((folder("v1") / "calls.json").read_text())
    assert [row for row in calls if row[0] == "set_camera"] == [
        ["set_camera", str(copy), "all", 0], ["set_camera", str(copy), "inner", 5], ["set_camera", None, "outer", 5]]
    assert replay_args(ok(cli, "recipe", "v1")).camera == [(1, copy, "all"), (6, copy, "inner"), (6, None, "outer")]


def test_nfc_verbs_place_read_state_remove(cli, tmp_path, tag) -> None:
    ok(cli, "start", "n1", cli.app)
    ok(cli, "do", "n1", "wait 4", "--embed", "none")
    assert ok(cli, "nfc", "n1", "place", tag)["frame"] == 5
    ok(cli, "do", "n1", "wait 2", "--embed", "none")
    state = ok(cli, "nfc", "n1", "state")
    assert (state["state"], state["tag_on"]) == ("found", True)
    read = ok(cli, "nfc", "n1", "read", "--out", tmp_path / "read.bin")
    assert (tmp_path / "read.bin").read_bytes() == tag.read_bytes() == base64.b64decode(read["data"])
    assert read["sha256"] == hashlib.sha256(tag.read_bytes()).hexdigest()
    removed = ok(cli, "nfc", "n1", "remove", "--out", tmp_path / "out.bin")
    assert removed["frame"] == 7 and removed["out"] == str((tmp_path / "out.bin").resolve())
    assert len((tmp_path / "out.bin").read_bytes()) == TAG_SIZE
    text = copy_of("n1", "nfc", tag)
    assert notes("n1") == [f"# nfc-at: 5 {text}", "# nfc-at: 7 none"]       # a read and a state write no line
    ok(cli, "do", "n1", "wait 1", "--embed", "none")
    copy = Path(text.rpartition(" sha256=")[0])
    assert replay_args(ok(cli, "recipe", "n1")).nfc == [(5, copy), (7, None)]


def test_the_python_methods(env, pic, tag) -> None:
    s = live.start("m1", env, camera=pic)
    try:
        s.set_camera(pic, which="outer_left")
        s.set_camera(None)
        assert s.call("status")["camera"] == []
        s.nfc_place(tag)
        assert s.nfc_state().tag_on is True and s.nfc_read() == tag.read_bytes()
        assert s.nfc_remove() == tag.read_bytes() and s.nfc_state().tag_on is False
        with pytest.raises(ArgumentError, match="unknown camera 'front'"):
            s.set_camera(pic, which="front")
    finally:
        s.stop()


@pytest.mark.parametrize("args, words", [
    (["place"], "takes a tag FILE for place"), (["state", "x.bin"], "takes a tag FILE for place"),
    (["read"], "nfc read needs --out"), (["state", "--out", "x.bin"], "takes no --out"),
    (["remove", "--out", "no/such/folder/x.bin"], "its folder does not exist")])
def test_nfc_usage_errors_change_nothing(cli, tag, args, words) -> None:
    ok(cli, "start", "u1", cli.app)
    ok(cli, "nfc", "u1", "place", tag)
    code, reply = cli("live", "nfc", "u1", *args)
    assert code == 2 and words in reply["error"]["message"], reply
    assert live.attach("u1").nfc_state().tag_on is True


# ---- what the emulator refuses ----
def test_a_refused_change_leaves_no_line_and_no_copy(cli, tmp_path, pic, tag) -> None:
    bad_pic, bad_tag, second = tmp_path / "bad.png", tmp_path / "bad.bin", tmp_path / "second.bin"
    bad_pic.write_bytes(b"not a picture")
    bad_tag.write_bytes(bytes(TAG_SIZE))
    make_test_tag(second, serial=8)
    ok(cli, "start", "r1", cli.app)
    code, reply = cli("live", "camera", "r1", bad_pic)
    assert code == 2 and reply["error"]["message"].startswith("bad.png is not a PNG"), reply      # it names the caller's file, not the copy
    code, reply = cli("live", "nfc", "r1", "place", bad_tag)
    assert code == 2 and "not a plain (unencrypted) tag file" in reply["error"]["message"] and str(bad_tag) in reply["error"]["message"]
    assert cli("live", "camera", "r1", tmp_path / "missing.png")[0] == 2
    assert cli("live", "nfc", "r1", "remove")[0] == 13      # no tag on the reader
    assert notes("r1") == [] and not list(folder("r1").glob("camera/*")) and not list(folder("r1").glob("nfc/*"))
    ok(cli, "nfc", "r1", "place", tag)
    for again in (second, tag):                             # a tag is on: the new copy goes, the one in use stays
        code, reply = cli("live", "nfc", "r1", "place", again)
        assert code == 13 and "a tag is on the reader" in reply["error"]["message"]
    assert notes("r1") == [f"# nfc-at: 1 {copy_of('r1', 'nfc', tag)}"] and len(list(folder("r1").glob("nfc/*"))) == 1
    ok(cli, "do", "r1", "wait 1", "--embed", "none")        # the session lives on


def test_both_are_refused_while_stopped_and_status_says_null(cli, monkeypatch, pic, tag) -> None:
    monkeypatch.setenv("LAZ_FAKE_BREAK_AT", "3")
    monkeypatch.setenv("LAZ_FAKE_OPEN", "1")
    ok(cli, "start", "s1", cli.app)
    ok(cli, "break", "s1", "add", "0x100000")
    assert ok(cli, "do", "s1", "wait 9", "--embed", "none")["stopped_by"] == "breakpoint"
    for words in (["camera", "s1", pic], ["nfc", "s1", "place", tag], ["nfc", "s1", "state"], ["nfc", "s1", "remove"]):
        code, reply = cli("live", *words)
        assert code == 2 and "continue or step first" in reply["error"]["message"], reply
    assert notes("s1") == [] and not (folder("s1") / "camera").exists()
    status = live.attach("s1").call("status")
    assert status["nfc"] is None and status["camera"] == [] and status["stopped"]["reason"] == "breakpoint"
    ok(cli, "continue", "s1", "2")
    assert live.attach("s1").call("status")["nfc"] is not None


def test_a_core_without_the_calls_is_exit_13_and_the_session_lives(cli, monkeypatch, pic, tag) -> None:
    monkeypatch.setenv("LAZ_FAKE_NO_DEVICES", "1")
    ok(cli, "start", "o1", cli.app)
    for words in (["camera", "o1", pic], ["nfc", "o1", "place", tag], ["nfc", "o1", "state"]):
        code, reply = cli("live", *words)
        assert code == 13 and "camera / nfc needs core lazpy.5" in reply["error"]["message"], reply
    status = live.attach("o1").call("status")
    assert status["nfc"] is None and status["camera"] == [] and notes("o1") == []
    assert ok(cli, "do", "o1", "wait 1", "--embed", "none")["frames"] == 1


# ---- the recipe: trim, caveats, new segments ----
def test_a_change_after_the_last_frame_is_trimmed(cli, pic, tag) -> None:
    ok(cli, "start", "t1", cli.app)
    ok(cli, "camera", "t1", pic)
    ok(cli, "do", "t1", "wait 5", "--embed", "none")
    ok(cli, "camera", "t1", "none")
    ok(cli, "nfc", "t1", "place", tag)
    reply = ok(cli, "recipe", "t1")
    assert reply["frames"] == 5 and [n.split()[1:3] for n in notes("t1")] == [["camera-at:", "1"], ["camera-at:", "6"], ["nfc-at:", "6"]]
    kept = [line for line in Path(reply["path"]).read_text().splitlines() if "-at: " in line]
    assert [line.split()[2] for line in kept] == ["1"]
    devices = replay_args(reply)
    assert [event[0] for event in devices.camera] == [1] and devices.nfc == []
    (folder("t1") / "nfc").joinpath(Path(copy_of("t1", "nfc", tag).rpartition(" sha256=")[0]).name).unlink()
    assert not [c for c in ok(cli, "recipe", "t1")["caveats"] if "tag file" in c]       # a file the replay does not read


def test_a_changed_or_missing_copy_gives_a_caveat_on_every_line(cli, tmp_path, pic, tag) -> None:
    other = picture(tmp_path / "b.png", 9)
    ok(cli, "start", "h1", cli.app, "--camera", pic)
    ok(cli, "camera", "h1", pic, "--which", "inner")
    ok(cli, "camera", "h1", other)
    ok(cli, "nfc", "h1", "place", tag)
    ok(cli, "do", "h1", "wait 2", "--embed", "none")

    def found() -> List[str]:
        return [c for c in ok(cli, "recipe", "h1")["caveats"] if "camera picture" in c or "tag file" in c]
    assert found() == []
    copies = {kind: [Path(copy_of("h1", kind, src).rpartition(" sha256=")[0]) for src in srcs]
              for kind, srcs in (("camera", (pic, other)), ("nfc", (tag,)))}
    copies["camera"][1].write_bytes(b"x")                   # the second -at line, not the first
    assert len(found()) == 1 and str(copies["camera"][1]) in found()[0] and "has changed" in found()[0]
    copies["camera"][0].unlink()                            # three header lines and one -at line, one caveat
    copies["nfc"][0].write_bytes(b"y")
    text = found()
    assert len(text) == 3 and sum("cannot be read" in c for c in text) == 1 and any("different tag" in c for c in text), text


def test_a_load_and_a_reset_open_with_the_pictures_shown_now(cli, tmp_path, pic, tag) -> None:
    other = picture(tmp_path / "b.png", 9)
    ok(cli, "start", "g1", cli.app, "--camera", pic)
    ok(cli, "do", "g1", "wait 3", "--embed", "none")
    ok(cli, "save-state", "g1", tmp_path / "s.state", "--embed", "none")
    ok(cli, "camera", "g1", other, "--which", "outer")
    ok(cli, "nfc", "g1", "place", tag)
    ok(cli, "load-state", "g1", tmp_path / "s.state", "--embed", "none")
    first, second = copy_of("g1", "camera", pic), copy_of("g1", "camera", other)
    now = [f"# camera: outer_right={second}", f"# camera: inner={first}", f"# camera: outer_left={second}"]
    assert notes("g1", 2) == now                            # the tag needs no line: it is the state's
    ok(cli, "camera", "g1", "none", "--which", "inner")
    ok(cli, "reset", "g1", "--embed", "none")
    assert notes("g1", 3) == [now[0], now[2]]
    ok(cli, "do", "g1", "wait 2", "--embed", "none")
    argv = ok(cli, "recipe", "g1")["command"]
    assert argv.count("--camera") == 2 and "--camera-at" not in argv and "--nfc-at" not in argv


def test_a_clean_keeps_the_copies_the_recipe_names(env, pic, tag) -> None:
    from test_p12_live import _gone
    import liveproc
    s = live.start("k1", env, camera=pic)
    pid = s.ready["pid"]
    try:
        s.nfc_place(tag)
        s.do("wait 2")
    finally:
        s.stop()
    if not _gone(pid):                                      # Windows: a holder still running keeps holder.log open
        liveproc.reap([pid])
    live._clean_one(s.folder.parent, s.folder, False, [])
    from libazahar._live_recipe import recipe_reply
    assert not (s.folder / "session.json").exists()
    assert not [c for c in recipe_reply("k1")["caveats"] if "cannot be read" in c and ("picture" in c or "tag" in c)]


# ---- T15, the fast half: a session of older code ----
OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=7;h.Holder._camera=h.Holder._nfc=lambda self,args:(_ for _ in ()).throw(h.ArgumentError('unknown op'));"
              "from fakeholder import main;sys.exit(main(sys.argv[1]))") % str(HERE)


@pytest.mark.parametrize("how", ["session.json says 7", "the holder does not know the op"])
def test_t15_an_older_session_says_restart(cli, monkeypatch, pic, how) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    ok(cli, "start", "p7", cli.app)
    if how.startswith("session.json"):
        config = json.loads((folder("p7") / "session.json").read_text())
        (folder("p7") / "session.json").write_text(json.dumps({**config, "protocol": 7}))
    for words in (["camera", "p7", pic], ["nfc", "p7", "state"]):
        code, reply = cli("live", *words)
        assert code == 2 and reply["error"]["message"] == f"{words[0]} {OLD}", reply
    assert ok(cli, "do", "p7", "wait 2", "--embed", "none")["frames"] == 2


def test_t15_start_camera_with_an_older_holder_says_restart(cli, monkeypatch, pic) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    code, reply = cli("live", "start", "p8", cli.app, "--camera", pic)
    assert code == 2 and reply["error"]["message"] == f"--camera {OLD}", reply
    ok(cli, "start", "p9", cli.app, "--camera", pic, "--no-wait")
    ok(cli, "wait", "p9")
    session = live.attach("p9")
    for call in (lambda: session.do("wait 1"), session.shot):
        with pytest.raises(ArgumentError, match=f"^--camera {OLD}$"):
            call()
