# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 64, the public half: ``align_stop``, ``call_stops`` and ``cover.lcov`` on a real core. Rows W1 (a live session:
the option and the stops, after a load, and going back) and W2 (a core before lazpy.16 says so), and W3 (the stops are
still set after going back over frames without one). Our own test app only; no window, no sound, one copy at a time.

W1 needs LAZ_CORE (a lazpy.16 core) and build/testapp.3dsx with its ELF; LAZ_P64_STATES keeps the state made 5 frames
before the scene (as in test_p64_core_live). W2 needs LAZ_P64_OLD, a lazpy.15 core."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from typing import Any, Dict

import pytest

from libazahar import Emulator, NeedsLazpyCore, Rewind, live

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import testapp_log  # noqa: E402
from test_p53_live import reply_of  # noqa: E402
from test_p60_core_live import BUILD, CORE, _boot, pytestmark, runs  # noqa: E402,F401
from test_p64_core_live import _at_scene, _hash  # noqa: E402

SCENE = 60
KEYS: Dict[str, object] = {"align": f"{SCENE}:atomic"}
WAIT_SVC = "0x24"                       # the app makes it once each frame
SOURCE = Path(__file__).resolve().parents[2] / "testapp" / "source" / "align.c"


def _kept_state(runs: Path) -> Path:
    """The kept state 5 frames before the scene; made once, from boot, when it is not there yet."""
    folder = Path(os.environ.get("LAZ_P64_STATES") or runs / "states")
    told = " ".join(f"{key}={value}" for key, value in sorted(KEYS.items()))
    state = folder / (f"{hashlib.sha256(told.encode()).hexdigest()[:8]}-{_hash(Path(CORE))}-"
                      f"{_hash(BUILD / 'testapp.3dsx')}.state")
    if not state.is_file():
        with _boot("testapp", runs / "state", KEYS) as emu:
            _at_scene(emu, KEYS, runs / "state")
    assert state.is_file(), state
    return state


def test_w1_a_live_session_with_the_option_and_call_stops(runs: Path, capsys: Any,
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    state, app, elf = _kept_state(runs), BUILD / "testapp.3dsx", BUILD / "testapp.elf"
    testapp_log.write_control(runs / "seed", **KEYS)
    monkeypatch.setenv("LAZ_LIVE_DIR", str(runs / "live"))
    session = live.start("w1", app, elf=elf, sd_seed=runs / "seed", state=state, align_stop=True, rewind=True,
                         past=True, after_end="stay")
    try:
        assert session.do("wait 3").frames == 3
        added = reply_of(capsys, "break", "w1", "add", "--call", WAIT_SVC)
        assert added["ok"] and added["call_stops"] == ["svc 0x24 WaitSynchronization1"], added
        assert reply_of(capsys, "break", "w1", "list")["call_stops"] == added["call_stops"]
        for _ in range(3):                                          # one stop in each of three frames
            stopped = reply_of(capsys, "continue", "w1", "10")
            assert (stopped["stopped_by"], stopped["stop"]["addr"]) == ("call", 0x24), stopped
        gone = reply_of(capsys, "back", "w1", "1")
        assert not gone["ok"] and "cannot go back further: a call stop" in gone["error"]["message"], gone
        loaded = reply_of(capsys, "load-state", "w1", str(state), "--no-show")
        assert loaded["ok"], loaded
        again = reply_of(capsys, "continue", "w1", "10")            # the list is in the core again
        assert (again["stopped_by"], again["stop"]["addr"]) == ("call", 0x24), again
        cleared = reply_of(capsys, "break", "w1", "del", "--call", WAIT_SVC)
        assert cleared["ok"] and "call_stops" not in cleared, cleared
        ended = reply_of(capsys, "continue", "w1", "10")
        assert ended["stopped_by"] == "app_crashed", ended
        details = [row["detail"] for row in ended["events"] if row["kind"] == "crash"]
        assert len(details) == 1 and details[0].startswith("data abort: 64-bit load at 0x"), ended
        assert details[0].endswith(": alignment fault (FSR 1)"), ended
        assert ended["crash"]["exception"] == details[0], ended["crash"]        # not cut in the middle of the address
        status = reply_of(capsys, "status", "w1")
        assert status["atomics"].startswith("64-bit atomics not divisible by 8: loads 1, stores 0; first a load at 0x")
        assert "align_stop" not in status["atomics"], status        # it is on: no advice to switch it on
        assert "--align-stop" in reply_of(capsys, "recipe", "w1")["command"]
    finally:
        session.stop()
    _lines_ran(runs, state, elf)


def _lines_ran(runs: Path, state: Path, elf: Path) -> None:
    """The same scene with the option off: the count, and the lcov row of the line that holds the atomic load."""
    text = SOURCE.read_text(encoding="utf-8").split("\n")
    line = next(number for number, words in enumerate(text, 1) if "return __atomic_load_n(at" in words)
    with _boot("testapp", runs / "lcov", KEYS) as emu:
        emu.load_state(state)
        emu.cover.start()
        assert emu.run(10).stopped_by == "frames"
        assert (emu.atomics().loads, emu.atomics().stores) == (1, 0)
        emu.cover.lcov(runs / "ran.info")
    records = (runs / "ran.info").read_text(encoding="utf-8").split("end_of_record\n")
    ours = [record for record in records if record and record.split("\n")[1].endswith("/align.c")]
    assert len(ours) == 1 and f"DA:{line},1" in ours[0].split("\n"), ours


def test_w3_call_stops_are_still_set_after_going_back(runs: Path) -> None:
    wait = int(WAIT_SVC, 0)
    with _boot("testapp", runs / "w3", exact_watch=True, rewind=Rewind(every=200, debug=True)) as emu:
        emu.run(20)                             # no point is made after this one: a new point would send the list again
        emu.call_stops.add(wait)
        assert emu.back(3) == 17
        first = emu.run(10)
        assert (first.stopped_by, first.stop and first.stop.addr) == ("call", wait), first
    with _boot("testapp", runs / "w3b", exact_watch=True, rewind=Rewind(every=200, debug=True)) as emu:
        emu.run(20)
        emu.call_stops.add(wait)
        emu.past.last(emu.regs().r[13], "w")    # a question leaves the guest where it was
        second = emu.run(10)
        assert (second.stopped_by, second.stop and second.stop.addr) == ("call", wait), second


def test_w2_a_core_before_lazpy16_says_so_before_a_frame_runs(runs: Path) -> None:
    old = os.environ.get("LAZ_P64_OLD", "")
    if not old:
        pytest.skip("needs LAZ_P64_OLD, a lazpy.15 core")
    with pytest.raises(NeedsLazpyCore, match="citra_lazpy_align_stop needs core lazpy.16"):
        with _boot("testapp", runs / "w2-option", core=old, align_stop=True):
            pass
    with _boot("testapp", runs / "w2", core=old) as emu:
        with pytest.raises(NeedsLazpyCore, match="lazpy.16"):
            emu.call_stops.add(0x0A)
        emu.cover.start()                               # the function cover of lazpy.9 works as before
        with pytest.raises(NeedsLazpyCore, match="lazpy.16"):
            emu.cover.lcov(runs / "w2.info")
        assert not len(emu.call_stops) and not emu.frame_total
    assert not (runs / "w2.info").exists()
