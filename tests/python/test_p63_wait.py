"""Phase 63, T4 and T6: ``Emulator.wait_until``. T4 drives the real ``Emulator`` on the stand-in client (no emulator);
it also holds the refusal of ``live var`` and ``live wait-until`` by an older session. T6 is on the real core with the
released test app: a picture wait right after a load."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import testapp_log
from libazahar import (Emulator, GuestMemoryError, HostError, ScreenIs, StateError, ArgumentError, Waited, _pictures,
                       live)
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_p21_rewind import make

COUNTER = (184, 118, 32, 5)         # the released app's frame number: 8 digits of 3x5 on the top screen


def watch(emu, met_at=None, value=True):
    """A check that notes the frames it looked at, counted from now, and is true from offset ``met_at`` on."""
    start, seen = emu.frame_total, []

    def check(e):
        seen.append(e.frame_total - start)
        return value if met_at is not None and seen[-1] >= met_at else False

    return check, seen


def runs(client):
    return [op for op, _ in client.requests].count("run")


def test_t4_the_looks_and_the_frames(tmp_path: Path) -> None:
    emu, client = make(tmp_path)
    emu.run(2)                                                  # the looks count from the wait's start, not the boot

    check, seen = watch(emu, 0, value="there")
    waited = emu.wait_until(check, 10)
    assert waited == Waited(True, 0, None, "there") and waited and seen == [0] and runs(client) == 1

    check, seen = watch(emu, 7, value=5)
    waited = emu.wait_until(check, 60, every=3)
    assert (waited.met, waited.frames, waited.last, seen) == (True, 9, 5, [0, 3, 6, 9])
    assert waited.result.stopped_by == "callback" and emu.frame_total == 2 + 9

    check, seen = watch(emu)
    waited = emu.wait_until(check, 10, every=3)
    assert (waited.met, waited.frames, waited.last, seen) == (False, 10, False, [0, 3, 6, 9, 10]) and not waited
    assert waited.result.frames == 10 and waited.result.stopped_by == "frames"


def test_t4_guest_memory_means_not_yet_and_nothing_else_does(tmp_path: Path) -> None:
    emu, client = make(tmp_path)

    def pointer(e):
        if e.frame_total < 2:
            raise GuestMemoryError("no memory mapped at 0x00000000")
        return e.frame_total

    waited = emu.wait_until(pointer, 10)
    assert (waited.met, waited.frames, waited.last) == (True, 2, 2)

    def never(e):
        raise GuestMemoryError("no memory mapped at 0x00000004")

    waited = emu.wait_until(never, 3)
    assert (waited.met, waited.frames, waited.last) == (False, 3, "no memory mapped at 0x00000004")

    looks = []

    def broken(e):
        looks.append(e.frame_total)
        return len(looks) > 1 and 1 // 0

    with pytest.raises(ZeroDivisionError):
        emu.wait_until(broken, 10)
    emu.run(3)
    assert len(looks) == 2, "the wait's look is gone with it"


def test_t4_refusals_before_the_first_look(tmp_path: Path) -> None:
    emu, client = make(tmp_path)
    looks = []

    def check(e):
        looks.append(1)
        return True

    for call, error in ((lambda: emu.wait_until(check, 0), ArgumentError),
                        (lambda: emu.wait_until(check, 10, every=0), ArgumentError),
                        (lambda: emu.wait_until("g_room", 10), ArgumentError),
                        (lambda: emu.wait_until(check, 10, input=[]), TypeError)):
        with pytest.raises(error):
            call()
    emu._in_group = True                                        # a Wireless link
    with pytest.raises(StateError):
        emu.wait_until(check, 10)
    emu._in_group = False
    assert looks == [] and runs(client) == 0

    with pytest.raises(StateError):
        emu.wait_until(lambda e: e.run(1), 10)                  # no run from inside a check, also at the first look
    assert runs(client) == 0


def test_t4_no_picture_before_the_first_frame(tmp_path: Path) -> None:
    _pictures._write(tmp_path / "four.png", 4, bytes([4, 0, 0, 255]) * 8)
    picture = ScreenIs(tmp_path / "four.png", box=(0, 0, 4, 2))

    def booted(folder):
        """A stand-in with screens whose red is the frame number, and the frames it was asked for them."""
        folder.mkdir()
        emu, _ = make(folder)
        looked = []

        def screens():
            looked.append(emu.frame_total)
            if emu.frame_total == 0:
                raise HostError("AZH_E_STATE: no frame has been delivered")
            top = bytes([emu.frame_total % 251, 0, 0, 255]) * (400 * 240)
            return top, top[:320 * 240 * 4]

        emu.screens = screens
        return emu, looked

    emu, looked = booted(tmp_path / "one")
    waited = emu.wait_until(picture, 30)
    assert (waited.met, waited.frames, looked) == (True, 4, [0, 1, 2, 3, 4])

    emu, looked = booted(tmp_path / "five")                     # one frame later while there is none, then as asked
    waited = emu.wait_until(picture, 12, every=5)
    assert (waited.met, waited.frames, looked) == (False, 12, [0, 1, 5, 10, 12])
    assert waited.last is not None


@pytest.mark.parametrize("words", [("var", "old", "g_x"), ("wait-until", "old", "5", "--var", "g_x==1")],
                         ids=["var", "wait-until"])
def test_a_session_of_protocol_19_refuses_the_new_verbs(cli, words) -> None:  # noqa: F811
    assert cli("live", "start", "old", cli.app)[0] == 0
    config = live.live_root() / "old" / "session.json"
    config.write_text(json.dumps({**json.loads(config.read_text()), "protocol": 19}))
    code, reply = cli("live", *words)
    assert code == 2 and reply["error"]["message"] == \
        f"{words[0]} needs live protocol 20: restart the session: it runs older code", reply


@pytest.mark.slow
def test_t6_a_picture_wait_right_after_a_load(host_paths, tmp_path: Path) -> None:
    testapp_log.write_control(tmp_path / "seed", draw="2d")
    with Emulator(host_paths.app, tmp_path / "work", sd_seed=tmp_path / "seed") as emu:
        emu.run(90)
        emu.save_state(tmp_path / "state")
        emu.run(40)
        picture = emu.shot(tmp_path / "counter")[0]
        wanted_frame = emu.frame_total
        emu.load_state(tmp_path / "state")
        waited = emu.wait_until(ScreenIs(picture, box=COUNTER), 60)     # the host has no picture yet: no error
        assert (waited.met, waited.frames, emu.frame_total) == (True, 40, wanted_frame), waited
