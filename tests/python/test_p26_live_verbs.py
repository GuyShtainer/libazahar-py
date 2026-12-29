"""Rows U7 and U8 of phase 26 for the start flags and verbs of live protocol 9, against the fake-emulator holder (no
core)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from libazahar import _live_proto, live
from libazahar._live_proto import LIVE_PROTOCOL
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import HERE

# a holder whose FakeEmu writes the four boot arguments beside its other files
DUMPS = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r)\n"
         "import json,pathlib,fakeemu,libazahar._live_holder as h\n"
         "class Emu(fakeemu.FakeEmu):\n"
         "    def __init__(self, app, workdir, **kw):\n"
         "        got = {k: str(kw[k]) for k in ('username', 'birthday', 'patch', 'mods') if k in kw}\n"
         "        (pathlib.Path(workdir) / 'got.json').write_text(json.dumps(got))\n"
         "        super().__init__(app, workdir, **kw)\n"
         "sys.exit(h.main(sys.argv[1], Emu))\n") % str(HERE)
OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=8;from fakeholder import main;sys.exit(main(sys.argv[1]))") % str(HERE)


def flags(tmp_path: Path) -> list:
    (tmp_path / "fix.ips").write_bytes(b"PATCHEOF")
    (tmp_path / "mods" / "romfs").mkdir(parents=True)
    (tmp_path / "mods" / "romfs" / "a.txt").write_bytes(b"one")
    return ["--username", "Ash", "--birthday", "02-29", "--patch", tmp_path / "fix.ips", "--mods", tmp_path / "mods"]


def test_u7_the_start_flags_reach_the_emulator(cli, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", DUMPS)
    code, ready = cli("live", "start", "c1", cli.app, *flags(tmp_path))
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    session = live.live_root() / "c1"
    copy = session / "patch.bin"
    assert json.loads((session / "got.json").read_text()) == {
        "username": "Ash", "birthday": "(2, 29)", "patch": str(copy), "mods": str((tmp_path / "mods").resolve())}
    assert copy.read_bytes() == b"PATCHEOF"
    config = json.loads((session / "session.json").read_text())
    before = config["mods_sha256"]
    assert before == _live_proto.folder_digest(tmp_path / "mods")
    (tmp_path / "mods" / ".DS_Store").write_bytes(b"x")           # not a replaced file
    assert _live_proto.folder_digest(tmp_path / "mods") == before
    (tmp_path / "mods" / "romfs" / "a.txt").write_bytes(b"two")   # same name and size
    assert _live_proto.folder_digest(tmp_path / "mods") != before


@pytest.mark.parametrize("which", range(4))
def test_u8_an_older_session_says_restart(cli, tmp_path: Path, monkeypatch, which: int) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    flag, value = flags(tmp_path)[2 * which:2 * which + 2]
    code, reply = cli("live", "start", "old", cli.app, flag, value)
    assert code == 2 and reply["error"]["message"] == \
        f"{flag} needs live protocol 9: restart the session: it runs older code", reply
    assert [row["state"] for row in cli("live", "list")[1]["sessions"]] == ["ended:stopped"]


def test_u8_an_older_client_on_a_new_session(cli, monkeypatch) -> None:
    code, ready = cli("live", "start", "new", cli.app)
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    monkeypatch.setattr(live, "LIVE_PROTOCOL", 8)
    monkeypatch.setattr(_live_proto, "LIVE_PROTOCOL", 8)
    assert live.attach("new").do("wait 2", no_shot=True).frames == 2


def started(cli, name: str) -> Path:
    """A session that ran 3 frames; returns its folder."""
    assert cli("live", "start", name, cli.app)[0] == 0
    assert cli("live", "do", name, "wait 3", "--embed", "none")[0] == 0
    return live.live_root() / name


def calls(folder: Path) -> list:
    return json.loads((folder / "calls.json").read_text())


def test_n1_a_name_that_starts_with_a_dash_stays_one_word(cli) -> None:
    assert cli("live", "start", "q", cli.app, "--username=-Ash")[0] == 0
    assert cli("live", "do", "q", "wait 2", "--embed", "none")[0] == 0
    recipe = cli("live", "recipe", "q")[1]
    assert "--username=-Ash" in recipe["command"], recipe


def test_n2_a_line_separator_in_a_name_does_not_cut_the_recipe(cli) -> None:
    assert cli("live", "start", "l", cli.app, "--username", "a\u2028b")[0] == 0
    assert cli("live", "do", "l", "wait 2", "--embed", "none")[0] == 0
    code, recipe = cli("live", "recipe", "l")
    assert code == 0 and "a\u2028b" in recipe["command"], recipe


def test_u7_set(cli) -> None:
    folder = started(cli, "s")
    reply = live.attach("s").set({"cheat:two": False, "freeze:0x10000000": b"\x01\x02", "mute": (0, 3), "textures": True})
    assert reply["applied"] == ["cheat:two=off", "freeze:0x10000000=0102", "mute=0,3", "textures=on"] and reply["frame"] == 4
    assert calls(folder) == [["cheat_set", 1, 0], ["write", 0x10000000, "0102"], ["voice_mask", 9],
                             ["tex_watch", 1]]
    notes = [line for line in (folder / "recipe-1.txt").read_text().splitlines() if line.startswith("# set-at:")]
    assert notes == ["# set-at: 4 cheat:two=off", "# set-at: 4 freeze:0x10000000=0102", "# set-at: 4 mute=0,3"]
    code, reply = cli("live", "set", "s", "battery=1", "cheat:three=on")      # checked before the first is applied
    assert code == 2 and "cheat:three=on" in reply["error"]["message"] and len(calls(folder)) == 4, reply


def test_b1_a_freeze_on_an_unmapped_address_applies_nothing(cli) -> None:
    folder = started(cli, "u")
    code, reply = cli("live", "set", "u", "battery=1", "freeze:0x00000000=00")
    assert code == 2 and reply["error"]["class"] == "GuestMemoryError", reply
    assert "freeze:0x00000000=00" in reply["error"]["message"] and not (folder / "calls.json").exists(), reply
    assert cli("live", "status", "u")[0] == 0


def test_s1_a_freeze_carried_over_a_reset_is_a_caveat(cli) -> None:
    started(cli, "c")
    live.attach("c").set({"freeze:0x10000000": b"\x01"})
    assert cli("live", "reset", "c")[0] == 0 and cli("live", "do", "c", "wait 2", "--embed", "none")[0] == 0
    recipe = cli("live", "recipe", "c")[1]
    assert "1:freeze:0x10000000=01" in recipe["command"], recipe
    assert any("mapped at frame 1" in caveat for caveat in recipe["caveats"]), recipe


def test_u7_record(cli, tmp_path: Path) -> None:
    folder = started(cli, "f")
    film = str((tmp_path / "a.png").resolve())
    code, reply = cli("live", "record", "f", film, "--screens", "top", "--every", "2", "--no-audio")
    assert code == 0 and reply["recording"] is True and reply["path"] == film, reply
    assert calls(folder) == [["record", film, {"screens": "top", "every": 2, "audio": False}]]
    code, reply = cli("live", "record", "f", "--stop")
    assert code == 0 and (reply["recording"], reply["path"], reply["frames_recorded"]) == (False, film, 0), reply
    assert cli("live", "record", "f", film)[0] == 0 and cli("live", "stop", "f")[0] == 0     # the end stops the film
    assert [row[0] for row in calls(folder)] == ["record", "record_stop"] * 2


def test_s2_a_film_that_fails_in_a_do_is_dropped_and_the_session_lives(cli, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "film_error")
    monkeypatch.setenv("LAZ_FAKE_AT", "2")
    assert cli("live", "start", "x", cli.app)[0] == 0
    assert cli("live", "record", "x", tmp_path / "a.png")[0] == 0
    code, reply = cli("live", "do", "x", "press A 3", "--embed", "none")
    assert code == 13 and reply["frames"] == 2 and "recording failed" in reply["error"]["message"], reply
    code, reply = cli("live", "record", "x", "--stop")
    assert code == 2 and "no film" in reply["error"]["message"], reply
    recipe = cli("live", "recipe", "x")[1]
    assert recipe["frames"] == 2, recipe


@pytest.mark.parametrize("verb", ["load-state", "reset"])
def test_s2_a_film_that_fails_in_the_shown_frame_of_a_load_or_reset(cli, tmp_path: Path, monkeypatch, verb: str) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "film_error")
    started(cli, "y")
    assert cli("live", "save-state", "y", tmp_path / "a.state")[0] == 0
    assert cli("live", "record", "y", tmp_path / "a.png")[0] == 0
    code, reply = cli("live", verb, "y", *([tmp_path / "a.state"] if verb == "load-state" else ["--shot"]))
    assert code == 13 and "recording failed" in reply["error"]["message"] and reply["shots"] == [], reply
    assert cli("live", "do", "y", "wait 1", "--embed", "none")[0] == 0        # the film is gone, the session lives


@pytest.mark.parametrize("steps, ran, last, records", [
    ("hold A 5", 5, 12, ["4 ", "13 "]),                                       # every frame ran, then 4 drain frames
    ("hold A 3; hold B 3; until log.txt HIT 10", 2, 9, ["4 "])])              # the text at frame 2: B was never pressed
def test_s2_drain_frames_before_the_film_fails_are_no_run_frames(cli, tmp_path: Path, monkeypatch, steps: str, ran: int,
                                                                 last: int, records: list) -> None:
    for name, value in (("STOP", "film_end"), ("AT", "2"), ("TAIL", "4")):
        monkeypatch.setenv(f"LAZ_FAKE_{name}", value)
    assert cli("live", "start", "e", cli.app, "--rewind")[0] == 0
    assert cli("live", "do", "e", "wait 3", "--embed", "none")[0] == 0
    assert cli("live", "record", "e", tmp_path / "a.png")[0] == 0
    code, reply = cli("live", "do", "e", steps, "--embed", "none")
    assert code == 13 and reply["frames"] == ran and reply["frame_total"] == last, reply
    lines = (live.live_root() / "e" / "recipe-1.txt").read_text().splitlines()
    assert any(line.startswith(f"# do 2 frames 4..{last}:") for line in lines), lines
    assert f"# rewind point drain frames {last - 3}..{last} not exact" in lines, lines
    found = [line for line in lines if line[:1].isdigit()]
    assert len(found) == len(records) and all(map(str.startswith, found, records)), found


def test_s2_an_error_that_is_not_the_films_ends_the_session(cli, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "host_error")
    assert cli("live", "start", "h", cli.app)[0] == 0
    assert cli("live", "record", "h", tmp_path / "a.png")[0] == 0
    code, reply = cli("live", "do", "h", "wait 5", "--embed", "none")
    assert code == 13 and "cannot read the SD file" in reply["error"]["message"], reply
    assert reply["end"]["reason"] == "crashed", reply
    assert cli("live", "do", "h", "wait 1", "--embed", "none")[0] == 14


def test_u7_backtrace(cli) -> None:
    folder = started(cli, "b")
    code, reply = cli("live", "backtrace", "b", "--tid", "1", "--limit", "2")
    assert code == 0 and reply["tid"] == 1 and reply["backtrace"][0]["function"] == "main", reply
    assert live.attach("b").backtrace(1, limit=2)[0].line == 3
    assert calls(folder) == [["backtrace", 1, 2]] * 2


def test_u7_textures(cli) -> None:
    started(cli, "t")
    code, reply = cli("live", "textures", "t")
    assert code == 2 and reply["error"]["message"] == \
        "switch it on first: live set t textures=on, then run a frame", reply
    live.attach("t").set({"textures": True})
    reply = live.attach("t").textures()
    assert Path(reply["path"]).read_bytes().startswith(b"\x89PNG") and reply["dropped"] == 1 and reply["skipped"] == []
    assert reply["drawn"] == [{"number": 0, "size": [8, 8], "format": "RGBA8", "address": 0x1800_0000, "uses": 2,
                               "box": reply["drawn"][0]["box"]}] and reply["drawn"][0]["box"][2:] == [8, 8]


def test_u7_depth(cli, tmp_path: Path) -> None:
    started(cli, "d")
    live.attach("d").set({"textures": True})
    code, reply = cli("live", "depth", "d", tmp_path / "z.png")
    assert code == 0 and Path(reply["path"]).read_bytes().startswith(b"\x89PNG"), reply
    assert {key: reply[key] for key in ("path", "size", "bits", "smallest", "largest")} == {
        "path": str((tmp_path / "z.png").resolve()), "size": [8, 8], "bits": 16, "smallest": 0x0100, "largest": 0x7F7E}


def test_u7_stems(cli, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_DRAIN", "2")
    folder = started(cli, "m")
    out = (tmp_path / "out").resolve()
    code, reply = cli("live", "stems", "m", out, "--frames", "30")
    assert code == 0, reply
    told = ("files", "mix", "rate", "frames", "rest", "clipped", "frame_total", "stale")
    assert {key: reply[key] for key in told} == {
        "files": {"1": str(out / "voice-01.wav")}, "mix": str(out / "mix.wav"), "rate": 32728, "frames": 30, "rest": 1,
        "clipped": 0, "frame_total": 5, "stale": True}
    assert calls(folder) == [["stems", str(out), 30]]
    assert "# stems drain frames 4..5 not exact" in (folder / "recipe-1.txt").read_text().splitlines()
    recipe = cli("live", "recipe", "m")[1]
    assert recipe["frames"] == 5 and any("drain" in caveat for caveat in recipe["caveats"]), recipe
    assert cli("live", "start", "w", cli.app, "--rewind")[0] == 0
    code, reply = cli("live", "stems", "w", tmp_path / "no")
    assert code == 13 and "rewind points" in reply["error"]["message"] and not (tmp_path / "no").exists(), reply


def test_s3_stems_without_drain_frames_is_in_the_recipe(cli, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_DRAIN", "0")
    folder = started(cli, "z")
    assert cli("live", "stems", "z", tmp_path / "out", "--frames", "30")[0] == 0
    assert "# stems ran at frame 3, no drain frames" in (folder / "recipe-1.txt").read_text().splitlines()
    recipe = cli("live", "recipe", "z")[1]
    assert recipe["frames"] == 3 and any("SD card stays" in caveat for caveat in recipe["caveats"]), recipe


def test_u7_status_values(cli, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_NO_CYCLES", "1")
    folder = started(cli, "v")
    live.attach("v").set({"lid": "closed", "battery": 1, "slider": 0.5, "steps": "100/7", "mute": "3"})
    got = live.attach("v").call("status")
    assert {key: got[key] for key in ("lid", "battery", "slider", "steps", "mute", "cheats", "cycles", "save_dir")} == {
        "lid": "closed", "battery": {"level": 1, "charging": False, "adapter": False}, "slider": 0.5, "steps": "100/7",
        "mute": [3], "cheats": [{"name": "one", "enabled": False}, {"name": "two", "enabled": True}], "cycles": None,
        "save_dir": str(folder / "save")}
    assert cli("live", "status", "v")[1]["battery"] == got["battery"]


def test_u7_rewind_and_back(cli, tmp_path: Path) -> None:
    assert cli("live", "start", "r", cli.app, "--rewind=60,3,64")[0] == 0
    folder = live.live_root() / "r"
    assert json.loads((folder / "fake-boot.json").read_text())["rewind"] == [60, 3, 64]
    assert cli("live", "do", "r", "wait 5", "--embed", "none")[0] == 0
    assert cli("live", "record", "r", tmp_path / "f.png")[0] == 0
    code, reply = cli("live", "back", "r", "2")
    assert code == 2 and "stop the recording first" in reply["error"]["message"], reply
    assert cli("live", "record", "r", "--stop")[0] == 0
    reply = live.attach("r").back(2)
    assert {key: reply[key] for key in ("op", "frame", "segment", "stale", "frame_total")} == \
        {"op": "back", "frame": 3, "segment": 1, "stale": True, "frame_total": 3}
    assert calls(folder)[-1] == ["back", 2]


@pytest.mark.parametrize("words", [("back", "old", "1"), ("set", "old", "lid=closed"), ("backtrace", "old"),
                                   ("record", "old", "film.mkv"),
                                   ("textures", "old"), ("depth", "old"), ("stems", "old", "out")])
def test_u8_a_new_verb_on_an_older_session(cli, words) -> None:
    assert cli("live", "start", "old", cli.app)[0] == 0
    config = live.live_root() / "old" / "session.json"
    config.write_text(json.dumps({**json.loads(config.read_text()), "protocol": 8}))
    code, reply = cli("live", *words)
    assert code == 2 and reply["error"]["message"] == \
        f"{words[0]} needs live protocol 9: restart the session: it runs older code", reply
