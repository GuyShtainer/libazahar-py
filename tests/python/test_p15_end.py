"""Phase 15 (laz-1510): a live session that ends on an error still writes why. Tests 8-12 and 15 of docs/plans/phase-15.md,
through the CLI and a fake-emulator holder whose snippet plants the failure (fast, no core)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Tuple

import pytest

from libazahar import _slots
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_recipe import records
from test_live_session import HERE

_HEAD = (f"import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,{str(HERE)!r})\n"
         "import os\nimport libazahar._live_holder as h\n")
_TAIL = "\nfrom fakeholder import main\nsys.exit(main(sys.argv[1]))\n"

# end.json fails on its first write only (the "write fails once" of test 8)
FIRST_END_FAILS = ("orig = h._write_json\nseen = []\n"
                   "def planted(path, data):\n"
                   "    if path.name == 'end.json' and not seen:\n"
                   "        seen.append(1)\n"
                   "        raise OSError(22, 'planted: end.json')\n"
                   "    return orig(path, data)\n"
                   "h._write_json = planted\n")
# the first reply that is encoded cannot be built (test 11)
FIRST_ENCODE_FAILS = ("orig = h._encode\nseen = []\n"
                      "def planted(reply):\n"
                      "    if not seen:\n"
                      "        seen.append(1)\n"
                      "        raise MemoryError('planted')\n"
                      "    return orig(reply)\n"
                      "h._encode = planted\n")
# a folder where the end record goes: a real OSError on both systems (tests 9 and 15)
END_JSON_BLOCKED = "os.mkdir(os.path.join(sys.argv[1], 'end.json.tmp'))\n"


def _folder(name: str) -> Path:
    return Path(os.environ["LAZ_LIVE_DIR"]) / name


def _patched(monkeypatch: pytest.MonkeyPatch, plant: str) -> None:
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", _HEAD + plant + _TAIL)
    monkeypatch.setenv("LAZ_LIVE_MAX", "1")             # one slot: a later start proves the slot was given back


def _lock_is_free(name: str, wait_s: float) -> bool:
    """True once ``holder.lock`` can be taken (it is let go again at once)."""
    deadline = time.monotonic() + wait_s
    while True:
        lock = _slots.try_lock(_folder(name) / "holder.lock")
        if lock is not None:
            lock.release()
            return True
        if time.monotonic() > deadline:
            return False
        time.sleep(0.1)


def _freed(cli: Callable[..., Tuple[int, Any]], name: str, stop_next: bool = True) -> None:
    """The session's holder lock and the only live slot are free again."""
    assert _lock_is_free(name, 20), "holder.lock is still held"
    code, reply = cli("live", "start", name + "-next", cli.app)
    assert code == 0, reply                              # LAZ_LIVE_MAX=1: it fits only if the slot is free
    if stop_next:                                        # test 11's next holder also plants a failure: the teardown reaps it
        assert cli("live", "stop", name + "-next")[0] == 0


def test_8_end_json_fails_once_and_is_written_after_the_emulator_closes(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, FIRST_END_FAILS)
    monkeypatch.setenv("LAZ_FAKE_STOP", "raise:boom")
    assert cli("live", "start", "p1", cli.app)[0] == 0
    code, reply = cli("live", "do", "p1", "wait 3")
    assert code == 13 and reply["end"]["reason"] == "crashed", reply
    assert "RuntimeError: boom" in reply["end"]["holder_log_tail"]
    assert _lock_is_free("p1", 20), "the holder is still ending"        # the lock goes last; end.json's second try comes before it
    on_disk = json.loads((_folder("p1") / "end.json").read_text())      # the second try wrote it
    assert on_disk["reason"] == "crashed" and "RuntimeError: boom" in on_disk["holder_log_tail"]
    assert "end step end.json failed" in (_folder("p1") / "holder.log").read_text()
    _freed(cli, "p1")


def test_9_end_json_never_works_the_end_still_finishes(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "p2", cli.app)[0] == 0
    (_folder("p2") / "end.json.tmp").mkdir()
    code, reply = cli("live", "stop", "p2")
    assert code == 0 and reply["end"]["reason"] == "stopped", reply
    assert _lock_is_free("p2", 20), "the holder is still ending"        # the reply comes before the sys folder is slimmed
    assert not (_folder("p2") / "end.json").exists() and not (_folder("p2") / "sys").exists()
    (_folder("p2") / "end.json.tmp").rmdir()
    _freed(cli, "p2")
    code, gone = cli("live", "do", "p2", "wait 1")
    assert code == 14 and "holder-died" in json.dumps(gone), gone


def test_10_last_json_fails_the_stale_reply_is_never_shown(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "p3", cli.app)[0] == 0
    first = cli("live", "do", "p3", "wait 1", "--embed", "none")[1]
    assert first["frame_total"] == 1 and not first.get("last_json_failed")
    blocker = _folder("p3") / "last.json.tmp"
    blocker.mkdir()
    code, second = cli("live", "do", "p3", "wait 1", "--embed", "none")
    blocker.rmdir()
    assert code == 0 and second["ok"] and second["last_json_failed"] is True, second
    code, none_yet = cli("live", "last", "p3", "--embed", "none")
    assert code == 2 and "last is refused" in json.dumps(none_yet), none_yet       # fix15 step 7: refused, not "no reply yet"
    assert cli("live", "do", "p3", "wait 1", "--embed", "none")[0] == 0
    code, last = cli("live", "last", "p3", "--embed", "none")
    assert code == 0 and last["frame_total"] == 3
    assert cli("live", "stop", "p3")[0] == 0


def test_11_a_reply_that_cannot_be_built_is_answered_short(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, FIRST_ENCODE_FAILS)
    monkeypatch.setenv("LAZ_FAKE_STOP", "guest_error")
    assert cli("live", "start", "p4", cli.app)[0] == 0
    code, reply = cli("live", "do", "p4", "wait 3")
    assert code == 11 and reply["exit_code"] == 11 and reply["error"], reply
    assert reply["end"]["reason"] == "guest-error"
    assert _lock_is_free("p4", 20), "the holder is still ending"
    assert json.loads((_folder("p4") / "end.json").read_text())["reason"] == "guest-error"
    _freed(cli, "p4", stop_next=False)


def test_12a_a_guest_error_keeps_its_code_when_the_recipe_cannot_be_written(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, "")
    monkeypatch.setenv("LAZ_FAKE_STOP", "guest_error")
    assert cli("live", "start", "p5", cli.app)[0] == 0
    (_folder("p5") / "recipe-1.txt.tmp").mkdir()
    code, reply = cli("live", "do", "p5", "wait 3")
    assert code == 11 and reply["end"]["reason"] == "guest-error", reply
    (_folder("p5") / "recipe-1.txt.tmp").rmdir()
    _freed(cli, "p5")


def test_12b_the_next_flush_repairs_the_recipe(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "p6", cli.app)[0] == 0
    blocker = _folder("p6") / "recipe-1.txt.tmp"
    blocker.mkdir()
    code, first = cli("live", "do", "p6", "hold A 2", "--embed", "none")
    blocker.rmdir()
    assert code == 0 and first["ok"] and first["recipe_failed"] is True, first
    code, second = cli("live", "do", "p6", "wait 1", "--embed", "none")
    assert code == 0 and "recipe_failed" not in second, second
    path = _folder("p6") / "recipe-1.txt"
    text = path.read_text()
    assert "# do 1 frames 1..2: hold A 2" in text and "# do 2 frames 3..3: wait 1" in text
    assert any(row[1] != "0" for row in records(path)), "the A records are in the file"      # buttons field
    assert cli("live", "stop", "p6")[0] == 0


def test_15_a_boot_failure_is_told_without_end_json(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, END_JSON_BLOCKED)
    monkeypatch.setenv("LAZ_FAKE_BOOT_FAIL", "1")
    monkeypatch.setenv("LAZ_FAKE_BOOT_S", "1")
    began = time.monotonic()
    code, reply = cli("live", "start", "p7", cli.app, "--boot-timeout", "40")
    assert code == 13 and reply["error"]["class"] == "HostError", reply
    assert "BootError" in reply["error"]["message"]
    assert time.monotonic() - began < 30, "it raised at the death of the holder, not at the limit"
    assert not (_folder("p7") / "end.json").exists()
