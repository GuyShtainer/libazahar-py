"""``live peek`` and ``live start --watch`` against the fake-emulator holder (fast, no core).

The fake memory (tests/python/fakeemu.py FakeMemory) makes the byte at address A be ``(A + frame_total) & 0xFF`` in the
mapped range 0x10000000..0x10010000, so a peek or a watch row changes when frames run."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from test_elf import info, make_elf
from test_live_cli import cli  # noqa: F401  (the fixture)

BASE = 0x10000000


@pytest.fixture
def elf_file(tmp_path: Path) -> Path:
    """An ELF with ``pos`` at BASE+0x10 (an OBJECT) and ``blk`` at BASE+0x100."""
    path = tmp_path / "app.elf"
    path.write_bytes(make_elf([("pos", BASE + 0x10, 8, info(1, 1), 0, 1), ("blk", BASE + 0x100, 64, info(1, 1), 0, 1)]))
    return path


def hexes(start: int, length: int, frames: int) -> str:
    return bytes((start + i + frames) & 0xFF for i in range(length)).hex()


def test_peek_by_address_and_by_symbol(cli, elf_file: Path) -> None:
    code, ready = cli("live", "start", "p1", cli.app, "--elf", elf_file)
    assert code == 0, ready
    cli("live", "do", "p1", "wait 3", "--embed", "none")
    code, by_addr = cli("live", "peek", "p1", f"{BASE + 0x10:#x}", 8)
    assert code == 0 and by_addr == {"ok": True, "exit_code": 0, "op": "peek", "session": "p1",
                                     "target": f"{BASE + 0x10:#x}", "addr": BASE + 0x10, "len": 8,
                                     "hex": hexes(BASE + 0x10, 8, 3)}, by_addr
    code, by_sym = cli("live", "peek", "p1", "pos", 8)
    assert code == 0 and by_sym["addr"] == BASE + 0x10 and by_sym["hex"] == by_addr["hex"] and by_sym["target"] == "pos"
    code, offset = cli("live", "peek", "p1", "blk+4", 2)
    assert code == 0 and offset["addr"] == BASE + 0x104 and offset["hex"] == hexes(BASE + 0x104, 2, 3)
    cli("live", "do", "p1", "wait 2", "--embed", "none")
    code, later = cli("live", "peek", "p1", "pos", 8)
    assert later["hex"] == hexes(BASE + 0x10, 8, 5) != by_sym["hex"]           # it reads the live frame
    code, plain = cli("live", "peek", "p1", "pos", 2, "--plain")
    assert code == 0 and f"hex={hexes(BASE + 0x10, 2, 5)}" in plain and plain.rstrip().endswith("exit_code=0")
    cli("live", "stop", "p1")


def test_peek_errors_are_exit_2_and_the_session_lives(cli, elf_file: Path) -> None:
    cli("live", "start", "p2", cli.app, "--elf", elf_file)
    for args, text in ((("nosuch", 4), "unknown or ambiguous symbol nosuch"),
                       ((f"{BASE:#x}", 0), "is not 1 or more"),
                       ((f"{BASE:#x}", 4097), "is over 4096"),
                       (("0x20000000", 4), "unmapped"),
                       (("0xFFFFFFFE", 4), "passes the end")):
        code, bad = cli("live", "peek", "p2", *args)
        assert code == 2 and bad["ok"] is False and text in json.dumps(bad), (args, bad)
    code, ok = cli("live", "peek", "p2", "pos", 4)
    assert code == 0                                                       # the session lived through all of them
    cli("live", "stop", "p2")


def test_a_symbol_needs_the_sessions_elf(cli) -> None:
    cli("live", "start", "p3", cli.app)
    code, bad = cli("live", "peek", "p3", "pos", 4)
    assert code == 2 and "needs the session's --elf" in bad["error"]["message"]
    code, ok = cli("live", "peek", "p3", f"{BASE:#x}", 4)
    assert code == 0 and ok["hex"] == hexes(BASE, 4, 0)
    cli("live", "stop", "p3")


def test_peek_on_a_missing_session_is_exit_14(cli) -> None:
    code, gone = cli("live", "peek", "nobody", "0x10000000", 4)
    assert code == 14


def test_start_resolves_watch_before_boot_and_stores_it(cli, elf_file: Path) -> None:
    code, ready = cli("live", "start", "w1", cli.app, "--elf", elf_file, "--watch", "pos:8", "--watch", f"{BASE + 0x100:#x}:4")
    assert code == 0, ready
    config = json.loads((Path(os.environ["LAZ_LIVE_DIR"]) / "w1" / "session.json").read_text())
    assert config["watch"] == [{"target": "pos", "addr": BASE + 0x10, "len": 8},
                               {"target": f"{BASE + 0x100:#x}", "addr": BASE + 0x100, "len": 4}]
    cli("live", "stop", "w1")


@pytest.mark.parametrize("flags,text", [
    (("--watch", "pos:8"), "needs --elf"),                                  # a symbol without --elf
    (("--elf", "ELF", "--watch", "nosuch:8"), "unknown or ambiguous symbol nosuch"),
    (("--elf", "ELF", "--watch", "pos:0"), "BYTES must be a decimal number 1..4096"),
    (("--elf", "ELF", "--watch", "pos:4097"), "BYTES must be a decimal number 1..4096"),
    (("--elf", "ELF", "--watch", "pos"), "expected TARGET:BYTES"),
    (("--elf", "ELF", "--watch", "0xFFFFFFFF:8"), "passes the end"),
])
def test_start_refuses_a_bad_watch_before_anything_is_made(cli, elf_file: Path, flags, text) -> None:
    flags = tuple(str(elf_file) if f == "ELF" else f for f in flags)
    code, bad = cli("live", "start", "w2", cli.app, *flags)
    assert code == 2 and text in bad["error"]["message"], bad
    assert not (Path(os.environ["LAZ_LIVE_DIR"]) / "w2").exists()          # refused before the session folder


def test_start_refuses_more_than_32_watch_entries(cli, elf_file: Path) -> None:
    flags = [f for _ in range(33) for f in ("--watch", f"{BASE:#x}:4")]
    code, bad = cli("live", "start", "w3", cli.app, "--elf", elf_file, *flags)
    assert code == 2 and "33 entries, at most 32" in bad["error"]["message"]
    flags = [f for _ in range(32) for f in ("--watch", f"{BASE:#x}:4")]
    code, ready = cli("live", "start", "w3", cli.app, *flags)
    assert code == 0, ready
    cli("live", "stop", "w3")


def test_every_do_reply_carries_the_watch_rows(cli, elf_file: Path) -> None:
    cli("live", "start", "w4", cli.app, "--elf", elf_file, "--watch", "pos:4", "--watch", "blk+2:2")
    code, first = cli("live", "do", "w4", "wait 3", "--embed", "none")
    assert code == 0 and first["watch"] == [
        {"target": "pos", "addr": BASE + 0x10, "len": 4, "hex": hexes(BASE + 0x10, 4, 3)},
        {"target": "blk+2", "addr": BASE + 0x102, "len": 2, "hex": hexes(BASE + 0x102, 2, 3)}], first
    code, second = cli("live", "do", "w4", "wait 4", "--embed", "none")
    assert second["watch"][0]["hex"] == hexes(BASE + 0x10, 4, 7) != first["watch"][0]["hex"]
    code, plain = cli("live", "do", "w4", "wait 1", "--plain")
    assert code == 0 and "watch=" in plain
    code, last = cli("live", "last", "w4", "--embed", "none")
    assert last["watch"][0]["hex"] == hexes(BASE + 0x10, 4, 8)
    cli("live", "stop", "w4")


def test_a_session_without_watch_has_no_watch_key(cli) -> None:
    cli("live", "start", "w5", cli.app)
    code, done = cli("live", "do", "w5", "wait 2", "--embed", "none")
    assert code == 0 and "watch" not in done and "watch_note" not in done
    cli("live", "stop", "w5")


def test_a_fault_stop_still_reads_the_watch(cli, elf_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "fault")
    monkeypatch.setenv("LAZ_FAKE_AT", "2")
    cli("live", "start", "w6", cli.app, "--elf", elf_file, "--watch", "pos:4")
    code, done = cli("live", "do", "w6", "wait 5", "--embed", "none")
    assert code == 11 and done["stopped_by"] == "fault"
    assert done["watch"][0]["hex"] == hexes(BASE + 0x10, 4, 2)


def test_a_guest_exit_leaves_the_watch_out_with_a_note(cli, elf_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "guest_exited")
    monkeypatch.setenv("LAZ_FAKE_AT", "2")
    cli("live", "start", "w7", cli.app, "--elf", elf_file, "--watch", "pos:4")
    code, done = cli("live", "do", "w7", "wait 5", "--embed", "none")
    assert code == 10 and "watch" not in done and "watch not read" in done["watch_note"], done


def test_an_unmapped_watch_range_is_an_error_row_not_a_failed_do(cli) -> None:
    cli("live", "start", "w8", cli.app, "--watch", "0x30000000:4")
    code, done = cli("live", "do", "w8", "wait 1", "--embed", "none")
    assert code == 0 and "unmapped" in done["watch"][0]["error"] and "hex" not in done["watch"][0]
    cli("live", "stop", "w8")


def test_the_recipe_replays_whole_word_watches_and_says_what_does_not_map(cli, elf_file: Path) -> None:
    cli("live", "start", "w9", cli.app, "--elf", elf_file, "--watch", "pos:8", "--watch", "blk:6")
    cli("live", "do", "w9", "wait 2", "--embed", "none")
    code, rec = cli("live", "recipe", "w9")
    assert code == 0, rec
    argv = rec["command"]
    assert argv[argv.index("--elf") + 1] == str(elf_file)
    assert [argv[i + 1] for i, a in enumerate(argv) if a == "--watch"] == ["pos:2"]
    assert any("--watch blk:6 is not replayed" in c for c in rec["caveats"]), rec["caveats"]
    cli("live", "stop", "w9")
