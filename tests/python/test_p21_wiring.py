"""Rows U5, U6, U7 of phase 21 and the refused run's pictures: rewind in the public calls, without a boot or a worker."""
from __future__ import annotations

import pytest

from libazahar import Emulator, _hooks, _rewind, _split, wireless
from libazahar.errors import ArgumentError, StateError
from test_p20_split import Spy
from test_p21_rewind import make


def test_u5_what_the_public_calls_refuse(tmp_path):
    app, workdir = tmp_path / "app.3dsx", tmp_path / "work"
    app.write_bytes(b"not booted")
    for text, options in ((r"rewind= must be a Rewind\(\), got 600", {"rewind": 600}),
                          ("rewind= does not go with mic=", {"rewind": _rewind.Rewind(), "mic": "voice.wav"})):
        with pytest.raises(ArgumentError, match=text):
            Emulator(app, workdir, **options)
        assert not workdir.exists()                     # refused before any folder is made
    emu, _ = make(tmp_path, _rewind.Rewind())
    with pytest.raises(StateError, match="copy 0 has a hook, freeze, recording or rewind="):
        wireless.Wireless._join(None, [emu])


def test_u6_on_log_skips_a_loads_and_a_points_lines(tmp_path):
    log, lines = tmp_path / "host.log", []
    log.write_bytes(b"")
    hook = _hooks.LogHook(lines.append, 30, log)
    with log.open("ab") as out:                         # the load's own lines and a replay's, the last one half
        out.write(b"[info] state load meta_ms=1.0\nreplayed\nhalf a ")
    hook.changed("load", ())
    with log.open("ab") as out:
        out.write(b"line\nfirst\n[info] state save k=0 bytes=1\nsecond\n")
    hook.run_ended(None, None, 0)
    assert lines == ["first", "second"]


def test_u7_a_refused_load_changes_nothing(tmp_path):
    emu, fake = make(tmp_path)
    spy, stop = Spy(), object()
    _split.attach(emu, spy)
    emu.breakpoints.add(0x100)
    for op, load in (("load_state", lambda: emu.load_state(tmp_path / "state")),
                     ("raw_load", lambda: emu.load_raw_state(b"state"))):
        emu._stop, fake.requests[:] = stop, []
        fake.fail[op] = [StateError("another app's state")]
        with pytest.raises(StateError, match="another app"):
            load()
        assert emu._stop is stop and spy.seen("changed") == []
        assert [name for name, _ in fake.requests] == [op]                  # no breakpoint sent again


def test_a_refused_runs_camera_events_stay_in_the_picture_table(tmp_path):
    emu, fake = make(tmp_path, _rewind.Rewind(every=100))
    emu.run(5)
    first, second, third = (1, 1, b"AAA"), (1, 1, b"BBB"), (1, 1, b"CCC")
    fake.fail["run"] = [StateError("frame 10: a tag is already on")]        # frames 1..9 ran, then frame 10's events
    with pytest.raises(StateError, match="frame 10"):
        emu.run(30, camera=[(3, first), (10, second, "inner"), (12, third)], nfc=[(10, None)])
    rewinder = emu._rewind
    assert rewinder._pictures == {0: (b"AAA", 1, 1), 1: (b"BBB", 1, 1), 2: (b"AAA", 1, 1)}
    assert [point.journal.pokes for point in rewinder.ring.points] == [[]]  # the break comes at the next part
