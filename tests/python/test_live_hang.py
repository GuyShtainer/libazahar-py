"""laz-1902: a live call with no time limit ends when its session's process is gone and no end of file comes.

The fake holder here is this test itself: it holds ``holder.lock``, listens at the session's address and then "dies" by
letting the lock go while the connection stays open, which is what a client saw on macOS.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from multiprocessing.connection import Listener, answer_challenge, deliver_challenge
from pathlib import Path
from typing import Any, List

import pytest

from libazahar import _slots, live
from libazahar._live_holder import socket_address
from libazahar.errors import HostError

KEY = b"k" * 32
LIMIT_S = 10.0


class SilentHolder:
    """A session folder, its ``holder.lock`` and a listener; ``serve`` answers as far as the test says."""

    def __init__(self, folder: Path) -> None:
        folder.mkdir()
        self.folder = folder
        address = socket_address(folder)
        family = "AF_PIPE" if sys.platform == "win32" else "AF_UNIX"
        self.listener = Listener(address, family=family, backlog=1)
        (folder / "authkey").write_bytes(KEY)
        (folder / "holder.json").write_text(json.dumps({"pid": 0, "address": address}), encoding="ascii")
        self.lock = _slots.try_lock(folder / "holder.lock")
        self.conns: List[Any] = []

    def die(self) -> None:
        self.lock.release()

    def serve(self, answer_after: float, reply: bool) -> None:
        conn = self.listener.accept()
        self.conns.append(conn)
        deliver_challenge(conn, KEY)
        answer_challenge(conn, KEY)
        conn.recv_bytes()
        time.sleep(answer_after)
        if reply:
            conn.send_bytes(b'{"ok": true, "exit_code": 0}')
        else:
            self.die()

    def close(self) -> None:
        for conn in self.conns:
            conn.close()                        # a call still blocked on us ends here, so no thread outlives the test
        self.listener.close()
        self.lock.release()


@pytest.fixture
def holder(tmp_path: Path):
    made = SilentHolder(tmp_path / "s")
    yield made
    made.close()


def call(folder: Path) -> List[Any]:
    """``status`` with no time limit in a thread; its reply or error, or [] when it still waits after ``LIMIT_S``."""
    got: List[Any] = []

    def run() -> None:
        try:
            got.append(live.LiveSession("s", folder).call("status"))
        except BaseException as exc:
            got.append(exc)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(LIMIT_S)
    return got


@pytest.mark.parametrize("accepted", [True, False], ids=["reply", "handshake"])
def test_a_dead_holder_without_end_of_file_is_exit_13(holder: SilentHolder, accepted: bool) -> None:
    if accepted:
        threading.Thread(target=holder.serve, args=(0.3, False), daemon=True).start()
    else:
        threading.Timer(0.3, holder.die).start()        # never accepted: the client waits for the challenge
    got = call(holder.folder)
    assert got, f"the call still waits {LIMIT_S:g} s after the holder died"
    assert isinstance(got[0], HostError) and live.exit_code_of(got[0]) == 13, got


def test_a_live_busy_holder_is_waited_for(holder: SilentHolder) -> None:
    threading.Thread(target=holder.serve, args=(3 * live.WATCH_STEP_S + 0.5, True), daemon=True).start()
    assert call(holder.folder) == [{"ok": True, "exit_code": 0}]
