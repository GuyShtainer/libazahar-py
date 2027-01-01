"""Phase 60 through the public methods, on the real core: the keyboard (K1, K2, K4, K5, K6), the card and the time by
function when going back (S4, the hold of ``hot``) and a live recipe (C8). One copy at a time, no window, no sound.

Needs LAZ_CORE (a lazpy.15 core). A core built with faults turns K1 red with LAZPY_FAULT=kbd_repeat or kbd_button."""
from __future__ import annotations

import os
import shutil
import struct
from pathlib import Path
from typing import Any, List

import pytest

import testapp_log
from core_kind import is_lazpy_core
from libazahar import Emulator, KeyboardError
from libazahar._rewind import Rewind
from libazahar.errors import StateError
from test_live_recipe_live import replay
from test_live_session_live import cli  # noqa: F401  (a fixture)
from test_p60_core_live import BUILD, CORE, _boot, _lines, _scenes, runs  # noqa: F401  (runs is a fixture)

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not is_lazpy_core(CORE),
                                                   reason="needs LAZ_CORE (a lazpy core)")]


def test_k1_asked_says_what_the_app_asked_and_got(runs: Path) -> None:
    with _boot("testapp", runs / "p1", {"kbds": 1}) as emu:
        emu.keyboard.answer("ASH")
        emu.keyboard.answer("1234", button="cancel")
        for text in ("one", "two", "x" * 100):
            emu.keyboard.answer(text)
        emu.run(600)
        asked, scenes = emu.keyboard.asked, _scenes(emu)
        assert emu.keyboard.missed == 0
    assert [(s["n"], s["text"]) for s in scenes] == [("1", "ASH"), ("2", ""), ("3", "two"), ("4", "x" * 63)]
    assert [(a.text, a.button, len(a.buttons)) for a in asked] == [
        ("ASH", "ok", 1), ("", "cancel", 3), ("one", "ok", 2), ("two", "ok", 2), ("x" * 100, "ok", 1)]
    assert [a.max_length for a in asked] == [8, 8, 16, 16, 3000] and asked[0].hint == "name"
    assert asked[1].password != "no" and asked[0].password == "no" and asked[2].app_said == "again please"
    assert all(a.scripted and not a.refused for a in asked)
    # the app's own frame count of each opening stands still while a keyboard is open, a few frames for each one
    offsets = [asked[i].frame - int(scene["f"]) for i, scene in enumerate(scenes[:3])]
    assert all(0 <= offset <= 3 * (i + 1) for i, offset in enumerate(offsets)), (offsets, asked)
    assert [a.frame for a in asked] == sorted({a.frame for a in asked}), asked


def test_k2_k6_a_refused_answer_raises_and_back_goes_before_it(runs: Path) -> None:
    with _boot("testapp", runs / "p2", {"kbds": 1}, rewind=Rewind(every=10)) as emu:
        emu.keyboard.answer("123456789")
        with pytest.raises(KeyboardError) as said:
            emu.run(600)
        result = said.value.result
        assert str(said.value) == 'keyboard answer 1 "123456789": the app allows 8 characters'
        assert result.stopped_by == "keyboard" and result.last_frame == emu.keyboard.asked[-1].frame
        assert emu.keyboard.asked[-1].refused and _scenes(emu) == []
        frame = emu.frame_total
        emu.back(1)
        went = (emu.frame_total, emu.cycles, [bytes(screen) for screen in emu.screens()], _lines(emu, ""))
        emu.keyboard.clear()                        # back() put the refused answer back in the line
        emu.keyboard.answer("RED")
        emu.run(10)
        assert [s["text"] for s in _scenes(emu)] == ["RED"]
    with _boot("testapp", runs / "p2-straight", {"kbds": 1}) as emu:
        emu.keyboard.answer("123456789")
        emu.run(frame - 1)
        straight = (emu.frame_total, emu.cycles, [bytes(screen) for screen in emu.screens()], _lines(emu, ""))
    assert went == straight


def test_k4_going_back_uses_the_same_answers_again(runs: Path) -> None:
    with _boot("testapp", runs / "p4", {"kbds": 1}, rewind=Rewind(every=10, keep=100)) as emu:
        for number in range(8):
            emu.keyboard.answer(f"{number + 1}{number + 1}")
        emu.run(20)
        first: List[Any] = []
        for turn in range(2):
            if turn:
                emu.back(emu.frame_total - 20)
            emu.run(200)
            first.append((_lines(emu, "kbds "), emu.keyboard.asked))
    assert first[0] == first[1] and len(first[0][0]) >= 2, first


def test_k5_an_app_that_refuses_everything(runs: Path) -> None:
    with _boot("testapp", runs / "p5", {"kbds": 2}) as emu:
        emu.keyboard.answer("abc")
        with pytest.raises(KeyboardError):
            emu.run(600)
        frame = emu.frame_total
        with pytest.raises(KeyboardError):                  # run on without another answer: the same, a frame later
            emu.run(600)
        assert emu.frame_total == frame + 1
        with pytest.raises(StateError, match="keyboard is waiting"):
            emu.save_state(runs / "p5" / "no.state")
        emu.keyboard.clear()
        assert emu.run(30).stopped_by == "frames"


def test_s4_going_back_puts_the_card_back(runs: Path) -> None:
    seed = runs / "p6-seed" / "sd530"
    seed.mkdir(parents=True, exist_ok=True)
    (seed / "held.bin").write_bytes(bytes(range(65, 91)) * 8)
    with _boot("testapp-sdopen", runs / "p6", sd_seed=seed.parent, rewind=Rewind(every=10)) as emu:
        emu.run(60)
        addr = emu.symbols["g_sd530"].addr

        def read_held() -> int:
            """Y reads from the file the app holds open: the bytes it got."""
            emu.press("Y")
            emu.run(8)
            emu.release()
            emu.run(8)
            count = struct.unpack("<I", emu.memory.read(addr + 4, 4))[0]
            return struct.unpack("<IIIII", emu.memory.read(addr + 16 + (count - 1) % 64 * 52, 20))[4]

        assert read_held() == 16
        inside = emu.frame_total
        emu.sd_fault("out")
        assert read_held() == 0
        emu.back(emu.frame_total - inside)                  # the card was in then
        assert read_held() == 16
        emu.sd_fault("out")
        assert read_held() == 0
        out = emu.frame_total
        emu.sd_fault(None)
        read_held()
        emu.back(emu.frame_total - out)                     # and out then
        assert read_held() == 0
        emu.sd_fault(None)
        assert read_held() == 0, "a file held while the card was out reads again when it is put in"


def test_hot_does_not_count_what_back_runs_again(runs: Path) -> None:
    with _boot("testapp", runs / "p7", rewind=Rewind(every=10)) as emu:
        emu.run(30)
        emu.hot.start()
        emu.run(100)
        before = (emu.hot.frames, emu.hot.saved()["rows"])
        emu.back(45)
        assert (emu.hot.frames, emu.hot.saved()["rows"]) == before
        emu.run(20)
        assert emu.hot.frames == before[0] + 20
        ticks = [sum(row["ticks"] for row in rows) for rows in (before[1], emu.hot.saved()["rows"])]
        assert ticks[1] > ticks[0] > 0, ticks


def test_c8_a_recipe_gives_the_keyboard_and_the_card_again(cli, runs: Path, tmp_path: Path) -> None:
    app = BUILD / "testapp.3dsx"
    seed = tmp_path / "seed"
    testapp_log.write_control(seed, kbds=1)
    code, ready, _ = cli("live", "start", "c8", app, "--sd-seed", seed, "--log", "testapp/log.txt")
    assert code == 0, ready

    def live_(*args: Any) -> Any:
        code, reply, _ = cli("live", *args)
        assert code == 0, reply
        return reply

    for number in range(8):
        live_("keyboard", "c8", "answer", f"{number + 1}{number + 1}")
    live_("do", "c8", "wait 130", "--embed", "none")   # the first keyboard
    live_("reset", "c8")                                    # the answers still waiting go into the new segment
    live_("do", "c8", "wait 160", "--embed", "none")   # the first keyboard of the new boot
    live_("sd-fault", "c8", "full")
    live_("do", "c8", "wait 300", "--embed", "none")
    asked = live_("keyboard", "c8", "asked")["asked"]
    live_("copy-sd", "c8", "testapp/log.txt", tmp_path / "live.txt")
    _, body, _ = replay(cli, "c8", tmp_path, segment=2)
    assert body["returncode"] == 0, body
    said = [line for line in (tmp_path / "live.txt").read_text("ascii", "replace").split("\n") if "kbds " in line]
    log = tmp_path / "replay-c8" / "sys" / "Azahar" / "sdmc" / "testapp" / "log.txt"
    again = [line for line in log.read_text("ascii", "replace").split("\n") if "kbds " in line]
    assert len(said) >= 2 and again == said, (asked, said, again)
    shutil.rmtree(tmp_path / "replay-c8", ignore_errors=True)
    cli("live", "stop", "c8")


def test_a_recipe_keeps_a_write_that_has_failed(cli, runs: Path, tmp_path: Path) -> None:
    seed = tmp_path / "seed"
    testapp_log.write_control(seed, kbds=1)
    code, ready, _ = cli("live", "start", "cw", BUILD / "testapp.3dsx", "--sd-seed", seed, "--log", "testapp/log.txt")
    assert code == 0, ready

    def live_(*args: Any) -> Any:
        code, reply, _ = cli("live", *args)
        assert code == 0, reply
        return reply

    live_("keyboard", "cw", "answer", "11")
    live_("sd-fault", "cw", "write")
    live_("do", "cw", "wait 130", "--embed", "none")    # the app writes its log: that write fails
    live_("reset", "cw")                                    # the card goes into the new segment as it is
    live_("do", "cw", "wait 1", "--embed", "none")     # the app stops with an error soon after: it cannot write at boot
    reply, body, _ = replay(cli, "cw", tmp_path, segment=2)
    cli("live", "stop", "cw")
    assert "sd-fault=write:0:failed" in str(reply), reply
    assert body["returncode"] == 0, body
