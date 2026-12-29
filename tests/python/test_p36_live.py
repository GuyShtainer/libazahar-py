"""Rows V1 and V2 of phase 36 (docs/plans/roadmap-5.md 4.5): ``live start --fixed-ids --leave-links-out`` against the
fake-emulator holder (no core)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from libazahar import _live_proto, live
from libazahar.emulator import REWIND_LINKS
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import HERE

OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=10;from fakeholder import main;sys.exit(main(sys.argv[1]))") % str(HERE)
PLACE = "app/game.bin"


def owned(tmp_path: Path) -> Path:
    game = tmp_path / "game.bin"
    game.write_bytes(b"g" * 64)
    return game


def left_out_state(tmp_path: Path, game: Path) -> Path:
    """A state whose ``.links`` says it left ``PLACE`` out (the fake emulator reads the state file as its frame)."""
    state = tmp_path / "left.state"
    state.write_text("5")
    row = {"place": PLACE, "source": str(game), "size": game.stat().st_size, "mtime_ns": 1, "sha256": "0" * 64}
    Path(f"{state}.links").write_text(json.dumps({"version": 1, "state_size": 1, "meta": "", "files": [row]}))
    return state


def started(cli, name: str, *flags: Any) -> Path:
    """A session that ran 3 frames; returns its folder."""
    code, ready = cli("live", "start", name, cli.app, *flags)
    assert code == 0, ready
    assert cli("live", "do", name, "wait 3", "--embed", "none")[0] == 0
    return live.live_root() / name


def save(cli, name: str, path: Path) -> dict:
    code, reply = cli("live", "save-state", name, path, "--embed", "none")
    assert code == 0, reply
    return reply


def saves_left_out(folder: Path) -> list:
    """What each save of the fake emulator was asked to leave out."""
    calls = folder / "calls.json"
    return [row[1] for row in json.loads(calls.read_text()) if row[0] == "leave_links_out"] if calls.exists() else []


def booted(folder: Path) -> dict:
    return json.loads((folder / "fake-boot.json").read_text())


def command(cli, name: str, segment: int) -> list:
    code, reply = cli("live", "recipe", name, "--segment", segment)
    assert code == 0, reply
    return reply["command"]


def refused(cli, message: str, *flags: Any) -> None:
    code, reply = cli("live", "start", "no", cli.app, *flags)
    assert code == 2 and reply["error"]["message"] == message, reply
    assert cli("live", "list", "--all")[1]["sessions"] == [] and not (live.live_root() / "no").exists()


def test_v1_refusals_before_anything_starts(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    game = owned(tmp_path)
    state = tmp_path / "whole.state"
    state.write_text("1")
    link = ("--sd-link", f"{game}={PLACE}")
    refused(cli, "--fixed-ids does not go with --state: the state has its own ids", "--fixed-ids", "--state", state)
    refused(cli, "--leave-links-out needs --sd-link: no file is linked", "--leave-links-out")
    refused(cli, "--leave-links-out needs --sd-link: the state left no file out", "--leave-links-out", "--state", state)
    refused(cli, f"--leave-links-out: {PLACE} is named by both --sd-file and --sd-link",
            "--leave-links-out", *link, "--sd-file", f"{game}={PLACE.upper()}")
    code, reply = cli("live", "start", "no", cli.app, "--leave-links-out", *link, *link)
    assert code == 2 and "given twice" in reply["error"]["message"], reply
    monkeypatch.setenv("LAZ_LIVE_SD_MODE", "link")
    if not sys.platform.startswith("linux"):            # Linux copies a linked file, so a rewind holds no more there
        refused(cli, REWIND_LINKS, "--leave-links-out", "--rewind", *link)


def test_v1_without_the_switch_a_state_is_saved_whole(cli, tmp_path: Path) -> None:
    """The emulator holds a linked file (the start's state left it out): 1.11.0 saved it whole."""
    game = owned(tmp_path)
    folder = started(cli, "off", "--sd-link", f"{game}={PLACE}", "--state", left_out_state(tmp_path, game))
    assert booted(folder)["sd_links"] == [PLACE]
    reply = save(cli, "off", tmp_path / "p.state")
    assert "left_out" not in reply and saves_left_out(folder) == []
    argv = command(cli, "off", 1)
    assert argv[argv.index("--sd-link") + 1] == f"{game.resolve()}={PLACE}"
    assert "--fixed-ids" not in argv and "--sd-file" not in argv and "fixed_ids" not in booted(folder)


def test_v1_with_the_switch_every_save_leaves_the_file_out(cli, tmp_path: Path) -> None:
    game, small = owned(tmp_path), tmp_path / "small.bin"
    small.write_bytes(b"s")
    folder = started(cli, "on", "--leave-links-out", "--sd-link", f"{game}={PLACE}", "--sd-file", f"{small}=s.bin")
    assert booted(folder)["sd_links"] == [PLACE]
    assert not (folder / "sd" / PLACE).exists() and not list(folder.rglob("game.bin"))     # the emulator places it
    for name in ("one.state", "two.state"):
        assert save(cli, "on", tmp_path / name)["left_out"] == [PLACE]
    assert saves_left_out(folder) == [[PLACE], [PLACE]]
    argv = command(cli, "on", 1)
    assert "--sd-link" not in argv
    assert [argv[i + 1] for i, word in enumerate(argv) if word == "--sd-file"] == \
        [f"{small.resolve()}=s.bin", f"{game.resolve()}={PLACE}"]
    (tmp_path / "whole.state").write_text("7")
    assert cli("live", "load-state", "on", tmp_path / "whole.state", "--embed", "none")[0] == 0
    assert save(cli, "on", tmp_path / "three.state")["left_out"] == []
    assert len(saves_left_out(folder)) == 2


def test_v1_with_the_switch_and_a_state_that_left_the_file_out(cli, tmp_path: Path) -> None:
    game = owned(tmp_path)
    state = left_out_state(tmp_path, game)
    folder = started(cli, "st", "--leave-links-out", "--sd-link", f"{game}={PLACE}", "--state", state)
    argv = command(cli, "st", 1)
    assert argv[argv.index("--sd-link") + 1] == f"{game.resolve()}={PLACE}" and "--sd-file" not in argv
    assert argv[argv.index("--state") + 1] == str(state.resolve())
    assert save(cli, "st", tmp_path / "p.state")["left_out"] == [PLACE] and saves_left_out(folder) == [[PLACE]]


def test_v1_fixed_ids_in_every_segment_that_boots(cli, tmp_path: Path) -> None:
    folder = started(cli, "ids", "--fixed-ids", "--model", "old")
    assert booted(folder)["fixed_ids"] is True
    assert json.loads((folder / "session.json").read_text())["model"] == "old"
    assert cli("live", "reset", "ids")[0] == 0
    assert cli("live", "do", "ids", "wait 2", "--embed", "none")[0] == 0
    (tmp_path / "p.state").write_text("9")
    assert cli("live", "load-state", "ids", tmp_path / "p.state", "--embed", "none")[0] == 0
    assert cli("live", "do", "ids", "wait 2", "--embed", "none")[0] == 0
    assert "--fixed-ids" in command(cli, "ids", 1) and "--fixed-ids" in command(cli, "ids", 2)
    assert "--fixed-ids" not in command(cli, "ids", 3)


@pytest.mark.parametrize("mode", ("clone", "link"))
def test_v1_link_min_changes_on_the_link_way_only(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                  mode: str) -> None:
    monkeypatch.setenv("LAZ_LIVE_SD_MODE", mode)
    game = owned(tmp_path)
    folder = started(cli, "lm", "--leave-links-out", "--sd-link", f"{game}={PLACE}", "--link-min", "1")
    want = sys.maxsize if mode == "link" else 1 << 20
    assert json.loads((folder / "session.json").read_text())["link_min"] == want
    plain = started(cli, "pl", "--sd-link", f"{game}={PLACE}", "--link-min", "1")
    assert json.loads((plain / "session.json").read_text())["link_min"] == 1 << 20


@pytest.mark.parametrize("flags", (("--fixed-ids",), ("--leave-links-out",)))
def test_v2_an_older_holder_says_restart(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    link = ("--sd-link", f"{owned(tmp_path)}={PLACE}") if flags[0] == "--leave-links-out" else ()
    code, reply = cli("live", "start", "old", cli.app, *flags, *link)
    assert code == 2 and reply["error"]["message"] == \
        f"{flags[0]} needs live protocol 11: restart the session: it runs older code", reply
    assert [row["state"] for row in cli("live", "list")[1]["sessions"]] == ["ended:stopped"]


def test_v2_the_old_verbs_work_on_an_older_holder(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER)
    monkeypatch.setattr(live, "LIVE_PROTOCOL", 10)
    monkeypatch.setattr(_live_proto, "LIVE_PROTOCOL", 10)
    live.start("old", cli.app)
    assert cli("live", "do", "old", "wait 2", "--embed", "none")[0] == 0
    assert save(cli, "old", tmp_path / "p.state")["ok"]
    assert cli("live", "set", "old", "battery=1")[0] == 0


def test_v1_a_refused_save_that_ran_frames_says_not_exact(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_DRAIN", "3")
    monkeypatch.setenv("LAZ_FAKE_SAVE_REFUSE", "1")
    folder = started(cli, "no-save")
    code, reply = cli("live", "save-state", "no-save", tmp_path / "p.state", "--embed", "none")
    assert code != 0 and "planted" in reply["error"]["message"], reply
    assert "was refused, drain frames 4..6 not exact" in (folder / "recipe-1.txt").read_text()
