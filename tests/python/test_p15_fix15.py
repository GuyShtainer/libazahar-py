"""fix15 (findings 3 to 8 of the phase 15 as-built review): errors outside a call, a recipe that lost entries, a guest
exit answered by the client, an ok reply that cannot be built, a failed last.json write, the final recipe write.
Through the CLI and a fake-emulator holder whose snippet plants each failure (fast, no core)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from libazahar.emulator import Emulator
from libazahar.inputs import Held
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_recipe import records
from test_p15_end import FIRST_ENCODE_FAILS, _folder, _freed, _lock_is_free, _patched

WATCHDOG_WONT_START = ("orig = h.threading.Thread.start\n"
                       "def planted(self):\n"
                       "    if self.name == 'live-watchdog':\n"
                       "        raise RuntimeError(\"can't start new thread\")\n"
                       "    return orig(self)\n"
                       "h.threading.Thread.start = planted\n")
# the authentication thread does not start while a file named ``nothread`` is in the session folder
AUTH_THREAD_WONT_START = ("orig = h.threading.Thread.start\n"
                          "def planted(self):\n"
                          "    if getattr(self._target, '__name__', '') == 'challenge' and os.path.exists(os.path.join(sys.argv[1], 'nothread')):\n"
                          "        raise RuntimeError(\"can't start new thread\")\n"
                          "    return orig(self)\n"
                          "h.threading.Thread.start = planted\n")
# last.json cannot be written, and neither can its marker (out of memory both times)
MARKER_RAISES = ("orig_json, orig_text = h._write_json, h.Path.write_text\n"
                 "def planted_json(path, *args, **kwargs):\n"
                 "    if h.Path(path).name == 'last.json':\n"
                 "        raise MemoryError()\n"
                 "    return orig_json(path, *args, **kwargs)\n"
                 "def planted_text(self, *args, **kwargs):\n"
                 "    if self.name == 'last.json.failed':\n"
                 "        raise MemoryError()\n"
                 "    return orig_text(self, *args, **kwargs)\n"
                 "h._write_json, h.Path.write_text = planted_json, planted_text\n")
# a bug outside the dispatch: the write of last.json raises something it does not catch
LAST_WRITE_RAISES = ("def planted(self, reply):\n"
                     "    raise RuntimeError('planted: outside the dispatch')\n"
                     "h.Holder._write_last = planted\n")


def test_3a_a_watchdog_that_cannot_start_ends_the_holder_with_a_reason(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, WATCHDOG_WONT_START)
    cli("live", "start", "f3a", cli.app, "--boot-timeout", "40")
    assert _lock_is_free("f3a", 20), "holder.lock is still held"
    end = json.loads((_folder("f3a") / "end.json").read_text())
    assert end["reason"] == "crashed" and "can't start new thread" in end["error"], end
    assert "Traceback" in (_folder("f3a") / "holder.log").read_text()


def test_3b_a_connection_whose_thread_cannot_start_is_dropped_the_holder_lives(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, AUTH_THREAD_WONT_START)
    assert cli("live", "start", "f3b", cli.app)[0] == 0
    (_folder("f3b") / "nothread").write_text("x")
    code, dropped = cli("live", "do", "f3b", "wait 1", "--embed", "none")
    assert code == 13 and "still runs" in dropped["error"]["message"], dropped      # not "ended: holder-died" (14)
    (_folder("f3b") / "nothread").unlink()
    code, status = cli("live", "do", "f3b", "wait 1", "--embed", "none")
    assert code == 0 and status["ok"], status
    assert not (_folder("f3b") / "end.json").exists()
    assert "did not start" in (_folder("f3b") / "holder.log").read_text()
    assert cli("live", "stop", "f3b")[0] == 0


def test_3c_anything_out_of_a_call_still_answers_the_caller_and_ends(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, LAST_WRITE_RAISES)
    assert cli("live", "start", "f3c", cli.app)[0] == 0
    code, reply = cli("live", "do", "f3c", "wait 2", "--embed", "none")
    assert code == 13 and reply["end"]["reason"] == "crashed", reply            # the loop's catch answers with the end record
    assert "planted: outside the dispatch" in reply["end"]["error"]
    _freed(cli, "f3c")


def test_4_a_failed_flush_before_a_new_segment_is_named_for_good(cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "f4", cli.app)[0] == 0
    state = tmp_path / "s.state"
    assert cli("live", "save-state", "f4", state, "--embed", "none")[0] == 0
    blocker = _folder("f4") / "recipe-1.txt.tmp"
    blocker.mkdir()
    code, first = cli("live", "do", "f4", "hold A 2", "--embed", "none")
    assert code == 0 and first["recipe_failed"] is True and "recipe_incomplete" not in first, first
    code, loaded = cli("live", "load-state", "f4", state, "--no-show", "--embed", "none")      # the disk is still bad
    blocker.rmdir()
    assert code == 0 and loaded["recipe_incomplete"] == [1], loaded
    code, later = cli("live", "do", "f4", "wait 1", "--embed", "none")
    assert code == 0 and later["recipe_incomplete"] == [1] and "recipe_failed" not in later, later
    code, stopped = cli("live", "stop", "f4")
    assert code == 0 and stopped["end"]["recipe_incomplete"] == [1], stopped


@pytest.mark.parametrize("verb", ["load-state", "reset"])
def test_4_a_disk_that_is_bad_for_the_new_file_too_does_not_end_the_session(cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                                                           verb: str) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "f4c", cli.app)[0] == 0
    state = tmp_path / "s.state"
    assert cli("live", "save-state", "f4c", state, "--embed", "none")[0] == 0
    blockers = [_folder("f4c") / f"recipe-{n}.txt.tmp" for n in (1, 2)]
    for blocker in blockers:
        blocker.mkdir()
    args = (state, "--no-show", "--embed", "none") if verb == "load-state" else ("--embed", "none")
    code, moved = cli("live", verb, "f4c", *args)
    assert code == 0 and moved["recipe_failed"] is True, moved                      # the guest moved on: the session lives
    for blocker in blockers:
        blocker.rmdir()
    code, later = cli("live", "do", "f4c", "hold A 2", "--embed", "none")
    assert code == 0 and "recipe_failed" not in later, later
    assert any(row[1] != "0" for row in records(_folder("f4c") / "recipe-2.txt")), "the next flush wrote the new file"
    assert cli("live", "stop", "f4c")[0] == 0


def test_7_a_marker_that_cannot_be_written_does_not_end_the_session(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, MARKER_RAISES)
    assert cli("live", "start", "f7m", cli.app)[0] == 0
    code, reply = cli("live", "do", "f7m", "wait 1", "--embed", "none")
    assert code == 0 and reply["last_json_failed"] is True, reply
    assert cli("live", "do", "f7m", "wait 1", "--embed", "none")[0] == 0
    assert cli("live", "stop", "f7m")[0] == 0


def test_4_a_recovered_disk_writes_the_old_segment_before_the_new_one(cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "f4b", cli.app)[0] == 0
    state = tmp_path / "s.state"
    assert cli("live", "save-state", "f4b", state, "--embed", "none")[0] == 0
    blocker = _folder("f4b") / "recipe-1.txt.tmp"
    blocker.mkdir()
    assert cli("live", "do", "f4b", "hold A 2", "--embed", "none")[1]["recipe_failed"] is True
    blocker.rmdir()
    code, loaded = cli("live", "load-state", "f4b", state, "--no-show", "--embed", "none")
    assert code == 0 and "recipe_incomplete" not in loaded, loaded
    assert any(row[1] != "0" for row in records(_folder("f4b") / "recipe-1.txt")), "the A press reached the old file"
    assert cli("live", "stop", "f4b")[0] == 0


class _ExitClient:
    """A client whose worker ended with the guest-exited code during the run (``_client.py``): answers ``exited``."""

    closed = False

    def __init__(self) -> None:
        self.requests = []

    def annotate(self, exc: BaseException) -> BaseException:
        return exc

    def request(self, op: str, args: Any, wait: Any, frame_before: int = 0) -> Any:
        self.requests.append((op, args))
        return "exited", {"frames": 3, "frame_total": 3, "vblanks": 3, "message": "bye"}

    def close(self, graceful: float) -> None:
        self.closed = True

    def host_map(self) -> Any:
        return None

    final_frame_total = 3


@pytest.mark.parametrize("audio", [False, True])
def test_5_a_guest_exit_answered_by_the_client_is_a_result_not_a_name_error(tmp_path: Path, audio: bool) -> None:
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout = 30.0, 300.0
    emu._workdir, emu._shots_dir = tmp_path, tmp_path / "shots"
    emu._held, emu._client, emu._finalizer = Held(), _ExitClient(), None
    result = emu.run(5, audio=audio)
    assert result.stopped_by == "guest_exited" and result.frames == 3 and result.message == "bye"
    assert (result.audio is None) == (not audio)
    assert emu._client.closed


def test_6_an_ok_reply_that_cannot_be_built_says_the_call_ran(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, FIRST_ENCODE_FAILS)
    assert cli("live", "start", "f6", cli.app)[0] == 0
    code, reply = cli("live", "do", "f6", "wait 3")
    assert code == 13 and "DID run" in reply["error"]["message"] and "do not send it again" in reply["error"]["message"], reply
    assert cli("live", "stop", "f6")[0] == 0


def test_7_last_is_refused_after_a_failed_last_json_write_until_one_works(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "f7", cli.app)[0] == 0
    assert cli("live", "do", "f7", "wait 1", "--embed", "none")[0] == 0
    blocker = _folder("f7") / "last.json.tmp"
    blocker.mkdir()
    code, second = cli("live", "do", "f7", "wait 1", "--embed", "none")
    blocker.rmdir()
    assert code == 0 and second["last_json_failed"] is True, second
    code, refused = cli("live", "last", "f7", "--embed", "none")
    assert code == 2 and "could not be written" in json.dumps(refused), refused
    assert cli("live", "do", "f7", "wait 1", "--embed", "none")[0] == 0
    code, last = cli("live", "last", "f7", "--embed", "none")
    assert code == 0 and last["frame_total"] == 3, last
    assert cli("live", "stop", "f7")[0] == 0


def test_8_the_end_record_says_the_final_recipe_write_failed(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    _patched(monkeypatch, "")
    assert cli("live", "start", "f8", cli.app)[0] == 0
    assert cli("live", "do", "f8", "wait 1", "--embed", "none")[0] == 0
    (_folder("f8") / "recipe-1.txt.tmp").mkdir()
    code, stopped = cli("live", "stop", "f8")
    assert code == 0 and stopped["end"]["recipe_failed"] is True, stopped
    assert _lock_is_free("f8", 20), "the holder is still ending"
    assert json.loads((_folder("f8") / "end.json").read_text())["recipe_failed"] is True
    (_folder("f8") / "recipe-1.txt.tmp").rmdir()


class _StopClient:
    """A client answering a batch that ended on a breakpoint in frame 1: ``frames_run`` 0 (the frame is open)."""

    closed = False
    final_frame_total = 0

    def annotate(self, exc: BaseException) -> BaseException:
        return exc

    def host_map(self) -> Any:
        return None

    def request(self, op: str, args: Any, wait: Any, frame_before: int = 0) -> Any:
        from libazahar import _abi
        raw = _abi.Result()
        raw.stop_reason = next(code for code, name in _abi.STOP_NAMES.items() if name == "breakpoint")
        raw.frames_run = 0
        raw.frame_open = 1              # host ABI 11 says it; the Emulator no longer guesses
        return "ok", bytes(raw)


def test_1_emulator_held_counts_the_open_frame_of_a_stop_with_no_frames(tmp_path: Path) -> None:
    from libazahar.inputs import Buttons
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout = 30.0, 300.0
    emu._workdir, emu._shots_dir, emu._stereo, emu._home = tmp_path, tmp_path / "shots", False, False
    emu._held, emu._client = Held(buttons=int(Buttons.A)), _StopClient()
    result = emu.run(30, inputs=[(1, Buttons(0))])                 # the waiting release, on frame 1
    assert result.stopped_by == "breakpoint" and result.frames == 0 and result.stop is not None
    assert emu._held.buttons == 0, "frame 1 is open: its release is already in the guest"


def test_7_the_holders_own_last_op_refuses_after_a_failed_write(tmp_path: Path) -> None:
    from libazahar import ArgumentError, _live_holder
    holder = object.__new__(_live_holder.Holder)
    holder.dir = tmp_path
    (tmp_path / "last.json").write_text('{"ok": true, "frame_total": 1}')      # a stale file that survived
    holder.last_json_failed = False
    assert holder._last({})["frame_total"] == 1
    holder.last_json_failed = True
    with pytest.raises(ArgumentError, match="last is refused"):
        holder._last({})
