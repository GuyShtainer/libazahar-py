"""Row U5 of phase 26: the ``set`` pairs and ``run --set``, on the real part loop with a stand-in worker (no boot)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List

import pytest

from libazahar import _cli, _settings
from libazahar.errors import ArgumentError
from test_p20_split import fake  # noqa: F401  (a real Emulator on the fake worker)

CHEAT = "a=b: c"
QUERIES = ("cheat_count", "cheat_get")


def record(emu: Any) -> List[tuple]:
    """Answer the ops the stand-in worker lacks; returns the ``(frame_total, op, args)`` of every change sent."""
    sent: List[tuple] = []
    send = emu._client.request

    def request(op: str, args: tuple = (), *rest: Any, **more: Any) -> Any:
        if op == "run":
            return send(op, args, *rest, **more)
        if op == "cheat_count":
            return "ok", 1
        if op == "cheat_get":
            return "ok", (CHEAT.encode(), 0)
        sent.append((emu.frame_total, op, args))
        return "ok", None

    emu._client.request = request
    emu._symbols, emu._memory = {}, None    # what the fixture leaves out
    return sent


def test_u5_each_key_does_its_call_at_its_frame(fake) -> None:
    fake.run(3)                                     # FRAME counts in the run, not from boot
    sent = record(fake)
    texts = ["5:lid=closed", "5:battery=2", "5:charging=on", "5:adapter=off", "5:power=press", "5:slider=0.5",
             "5:steps=100/7", "5:mute=0,3", f"5:cheat:{CHEAT}=on", "5:freeze:0x100000=0102", "5:textures=on",
             "1:battery=3"]
    events = _cli._set_events(texts, 8)
    assert [_settings.text(setting) for _, setting in events] == [t.split(":", 1)[1] for t in [texts[-1], *texts[:-1]]]
    _cli._run_with_settings(fake, events, 8)
    changes = [row for row in sent if row[1] not in QUERIES]
    assert [row for row in changes if row[1] != "write"] == [
        (3, "battery_set", (3, -1, -1)),            # frame 1: before the first part
        (7, "lid_set", (0,)), (7, "battery_set", (2, -1, -1)), (7, "battery_set", (-1, 1, -1)),
        (7, "battery_set", (-1, -1, 0)), (7, "power_press", ()), (7, "slider", (50,)), (7, "steps", (100, 7)),
        (7, "voice_mask", (0,)), (7, "voice_mask", (0b1001,)), (7, "cheat_set", (0, 1)), (7, "tex_watch", (1,))]
    assert [row for row in changes if row[1] == "write"] == \
        [(frame, "write", (0x100000, b"\x01\x02")) for frame in (7, 8, 9, 10)]     # frozen from the next part on
    assert fake._slider == 0.5 and fake.frame_total == 11


@pytest.mark.parametrize("pair", [
    "lid=ajar", "battery=6", "charging=1", "adapter=yes", "power=hold", "slider=1.5", "slider=nan", "steps=10/65536",
    "mute=24", "cheat:x=maybe", "freeze:0x100000=123", "freeze:0x100000=" + "00" * 65, "textures=", "volume=1",
    "cheat=on", "lid:x=open", "lid", "cheat:a\nb=on"])
def test_u5_a_bad_value_is_refused_by_name(pair: str) -> None:
    with pytest.raises(ArgumentError) as caught:
        _settings.parse(pair)
    assert repr(pair) in str(caught.value)


@pytest.mark.parametrize("second", ["1:cheat:nope=on", "5:cheat:#1=on", "5:freeze:0x100000=off", "5:freeze:nope=00"])
def test_u5_a_bad_second_pair_applies_nothing(fake, second: str) -> None:
    sent = record(fake)
    with pytest.raises(ArgumentError) as caught:
        _cli._run_with_settings(fake, _cli._set_events(["1:lid=closed", second], 8), 8)
    assert repr(second.split(":", 1)[1]) in str(caught.value)
    assert [row for row in sent if row[1] not in QUERIES] == [] and fake.frame_total == 0


def test_u5_run_refuses_a_bad_pair_before_the_boot(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    workdir = tmp_path / "work"
    argv = ["run", str(tmp_path / "app.3dsx"), "--frames", "5", "--workdir", str(workdir), "--set", "1:lid=open",
            "--set", "6:lid=open"]
    assert _cli.main(argv) == 2 and not workdir.exists()
    assert "outside the batch frames 1..5" in capsys.readouterr().err
