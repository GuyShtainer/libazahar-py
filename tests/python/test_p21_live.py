"""Rows V1a, V1b, V1d and V2 of docs/plans/phase-21.md: rewind on the real core.

V1 is one boot of the test app: the first pass is noted at some frames, then ``back`` goes there and what it gives is
compared with the note, block by block over every memory domain (step 0: a load and a replay give all of them equal).
V2 is one boot of the camera and NFC app: a picture and a tag go back and are repeated."""
from __future__ import annotations

import sys

import pytest

import d_helpers as dh
import gate_p16_a
import gate_p16_c
import testapp_log as tl
from conftest import REPO, need_source_app
from libazahar import Buttons, Circle, Rewind, Touch, make_test_tag
from p16live import boot

sys.path.insert(0, str(REPO / "tools"))
from save_effect import BLOCK, memory_blocks, sha  # noqa: E402

pytestmark = pytest.mark.slow

LOW_HALF = b"\x11\x22"              # written once over the low half of g_cheat_word
HIGH_HALF = 0x5566                  # frozen over its high half, so that the freeze cannot hide the write
BOTH_HALVES = 0x55662211


def note(emu) -> dict:
    """The frame, both pictures, the app's SD log and every memory block, as they are now."""
    top, bottom = emu.screens()
    blocks, size = memory_blocks(emu)
    assert size > 100_000_000, "not all memory was read"
    return {"frame": emu.frame_total, "top": sha(bytes(top)), "bottom": sha(bytes(bottom)),
            "log": (emu.sd / dh.LOG).read_bytes(), "memory": blocks}


def same(emu, want: dict, row: str) -> None:
    got = note(emu)
    assert got["frame"] == want["frame"], row
    pictures = [name for name in ("top", "bottom") if got[name] != want[name]]
    log_at = None
    if got["log"] != want["log"]:
        pairs = zip(got["log"], want["log"])
        log_at = next((at for at, (a, b) in enumerate(pairs) if a != b), min(len(got["log"]), len(want["log"])))
    differ = sorted(key for key in {*got["memory"], *want["memory"]} if got["memory"].get(key) != want["memory"].get(key))
    first = None
    if differ:
        base, block = differ[0].split("+")[0], differ[0].rsplit(":", 1)[1]
        first = f"0x{int(base, 16) + int(block) * BLOCK:08x} ({len(differ)} blocks differ)"
    assert (pictures, log_at, first) == ([], None, None), (
        f"{row} at frame {want['frame']}: pictures {pictures}, log differs from byte {log_at}, "
        f"first memory block that differs {first}")


def word(emu) -> int:
    return emu.memory.u32("g_cheat_word")


def test_v1_back_gives_the_frame_of_the_first_pass(host_paths, workdir, recwarn):
    tl.write_control(workdir / "seed", draw="3d", cheatword=1)
    with dh.boot(host_paths, workdir / "work", workdir / "seed", core=host_paths.core, elf=need_source_app(),
                 rewind=Rewind(every=60, keep=3)) as emu:
        notes = {}
        emu.run(61)
        notes[61] = note(emu)
        emu.run(60, inputs=[(49, Buttons.A)])                               # A down at 110, across the point at 120
        notes[121] = note(emu)
        emu.run(19, inputs=[(4, Touch(100, 80)), (9, Buttons(0)), (9, Circle(20000, -9000)), (14, Touch.up),
                            (19, Circle(0, 0))])
        emu.memory.write("g_cheat_word", LOW_HALF)
        with emu.freeze("g_cheat_word+2", HIGH_HALF, size=2):
            emu.run(5)
        emu.run(2)
        emu.breakpoints.add("hidScanInput")
        stopped = emu.run(5)
        assert (stopped.stopped_by, stopped.frames, stopped.frame_open, emu.frame_total) == ("breakpoint", 0, 1, 147)
        emu.breakpoints.clear()
        emu.run(160 - emu.frame_total)
        assert word(emu) == BOTH_HALVES, "the write or the freeze is not in memory: the row would prove nothing"
        notes[160] = note(emu)
        emu.run(40)
        assert emu.rewind_range == (61, 200)                                # points at 60, 120, 180; the one at 1 went

        # V1a
        for frame in (160, 121, 61):
            assert emu.back(emu.frame_total - frame) == frame
            same(emu, notes[frame], "V1a")

        # V1b
        emu.run(80, inputs=[(5, Buttons.B), (20, Touch(200, 150)), (35, Buttons(0)), (50, Touch.up),
                            (60, Circle(-15000, 12000)), (75, Buttons.X | Buttons.A)])
        end = note(emu)
        assert end["frame"] == 141
        recorded = emu.recorded_inputs()
        assert recorded
        assert emu.back(80) == 61
        emu.run(80, inputs=recorded)
        same(emu, end, "V1b")
        # a run after a back is one stretch with what came before it (a break would be a change nobody made)
        assert (emu.rewind_range, emu.recorded_inputs()) == ((61, 141), recorded)

        # V1d
        assert emu.back(10) == 131
        assert emu.rewind_range == (61, 131)
        at_131 = note(emu)
        emu.reset()
        emu.run(5)
        assert emu.back(5) == 131
        same(emu, at_131, "V1d")
    assert not [w for w in recwarn if "could not be saved" in str(w.message)]


def test_v2_pictures_and_a_tag_go_back_and_are_repeated(host_paths, camnfc_app, workdir, recwarn):
    first, second = ({"k": "rand", "w": 400, "h": 240, "seed": seed} for seed in (41, 42))
    control = "mode=both\ncam=0\nsize=ctr\nfmt=rgb565\n"

    def v2_note(emu) -> tuple:
        return emu.frame_total, gate_p16_a.log_text(emu), emu.nfc_state()

    def newest_crc(log: str) -> int:
        return gate_p16_c.full_caps(log)[-1]["crc"]

    with boot(host_paths, camnfc_app, workdir, control, camera=gate_p16_c.make_picture(first),
              rewind=Rewind(every=60)) as emu:
        emu.run(125)
        at_125 = v2_note(emu)
        emu.run(50, camera=[(10, gate_p16_c.make_picture(second))], nfc=[(20, make_test_tag(serial=7))])
        at_175 = v2_note(emu)
        assert (at_125[2].tag_on, at_175[2].tag_on) == (False, True)
        assert newest_crc(at_125[1]) == gate_p16_c.r565(first)
        assert newest_crc(at_175[1]) == gate_p16_c.r565(second), "the second picture was never captured"
        emu.run(3)
        assert emu.back(3) == 175
        assert v2_note(emu) == at_175
        assert emu.back(50) == 125
        assert v2_note(emu) == at_125
        before = len(gate_p16_c.full_caps(at_125[1]))
        emu.run(30)
        after = gate_p16_c.full_caps(gate_p16_a.log_text(emu))
        assert len(after) > before, "no capture in the last 30 frames"
        assert after[-1]["crc"] == gate_p16_c.r565(first), "the guest does not see the first picture again"
    assert not [w for w in recwarn if "could not be saved" in str(w.message)]
