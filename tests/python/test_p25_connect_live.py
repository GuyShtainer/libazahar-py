"""laz-2510: what a program sees when it repeats a non-blocking TCP connect, on a real app (testapp-connect).

Two rows, one boot each: a listener of this test, and a port that refuses (bound and closed again before the boot: a
socket that stays bound without listening is not refused on a Mac, the attempt stays under way). With the core's patch
0041 the first answers are the usual (POSIX) ones: EINPROGRESS, EALREADY, then EISCONN or the reason it failed. The app
calls twice more after a refusal: a Mac host says ECONNABORTED (that socket cannot connect again), a Windows host starts a
new attempt (EINPROGRESS, then EALREADY for the about 2 s until it is refused), a Linux host is the core's own answer.

Environment as test_p25_live.py: LAZ_P25_APPS (testapp-connect, .3dsx and .elf; make testapp-connect), LAZ_P25_RUN."""
from __future__ import annotations

import re
import socket
import sys
import time
from pathlib import Path
from typing import List

import pytest

from test_p25_live import _app, _boot, _work, core6   # noqa: F401 - core6 is a fixture

pytestmark = pytest.mark.slow

MAX_FRAMES = 600
# the app sleeps 100 ms of guest time between calls, and an idle app runs far faster than the console: paced, so that the
# 20 calls span more wall time than the 2 s a Windows host takes to give up on a refused port
FRAME_PAUSE = 0.03
THROUGH = r"EINPROGRESS( EALREADY)* (EISCONN|OK)|OK"
AFTER_REFUSED = {"darwin": "ECONNABORTED ECONNABORTED", "win32": "EINPROGRESS EALREADY"}
REFUSED = r"EINPROGRESS( EALREADY)* ECONNREFUSED " + AFTER_REFUSED.get(sys.platform, "EINPROGRESS (EALREADY|ECONNREFUSED)")


def _words(core: Path, row: str, port: int) -> List[str]:
    """Boot the app once against ``port`` and give the word of each connect call."""
    work = _work(f"connect-{row}")
    control = work / "seed" / "connect" / "control.txt"
    control.parent.mkdir(parents=True)
    control.write_text(f"port={port}\nmode={row}\n")
    with _boot(_app("testapp-connect"), work / "w", core, sd_seed=work / "seed") as emu:
        log = emu.sd / "connect" / "log.txt"
        for _ in range(MAX_FRAMES):
            if emu.run(1).stopped_by == "guest_exited":
                break
            time.sleep(FRAME_PAUSE)
    lines = log.read_text().splitlines()
    print(f"connect {row}: {lines}")
    assert lines[:1] == [f"mode {row}"] and lines[-1:] == ["done"], lines
    return [line.split()[1] for line in lines[1:-1]]


@pytest.mark.parametrize("row, expected", [("listener", THROUGH), ("closed", REFUSED)])
def test_repeated_connect(core6: Path, row: str, expected: str) -> None:  # noqa: F811
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        port = other.getsockname()[1]
        if row == "listener":
            other.listen(1)
        else:
            other.close()
        words = _words(core6, row, port)
    assert not {"EINVAL", "EAGAIN"} & set(words), words
    assert re.fullmatch(expected, " ".join(words)), words
