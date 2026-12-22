"""Phase 16, live: the guest's cameras show the picture the Python calls give them, and a batch says when it ended inside a
frame. The guest is ``testapp-camnfc`` (captures, their CRC-32 and corner words in ``g_camnfc`` and the log) and, for the
open frame, ``testapp`` with its breakpoint hook."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

import gate_p16_a
import gate_p16_c
import testapp_log as tl
from conftest import need_source_app
from libazahar import Buttons, Circle, Emulator, StateError
from p16live import boot, capture, need_p16_core, restore
from test_picture_in import png

pytestmark = pytest.mark.slow
REPO = Path(__file__).resolve().parents[2]
CAMERA = "mode=camera\ncam=0\nsize=ctr\nfmt=rgb565\n"
QUAD = {"k": "quad", "w": 800, "h": 200, "rgb": [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 0]]}


def noise(seed: int) -> Dict[str, Any]:
    """The recipe of a 400x240 picture of noise."""
    return {"k": "rand", "w": 400, "h": 240, "seed": seed}


def write_png(path: Path, recipe: Dict[str, Any]) -> Path:
    """The recipe's picture as an RGB PNG file."""
    width, height, rgb = gate_p16_c.make_picture(recipe)
    path.write_bytes(png(width, height, [rgb[y * width * 3:(y + 1) * width * 3] for y in range(height)]))
    return path


# ---------------------------------------------------------------- what the guest captures

def test_t1_every_pixel_of_a_png_file_arrives(host_paths, camnfc_app, workdir) -> None:
    recipe = noise(11)
    with boot(host_paths, camnfc_app, workdir, CAMERA, camera=write_png(workdir / "picture.png", recipe)) as emu:
        words = capture(emu, 3)
        caps = gate_p16_c.full_caps(gate_p16_a.log_text(emu))
    want = gate_p16_c.r565(recipe)
    assert words["bytes"] == 400 * 240 * 2
    assert words["crc"] == want
    assert caps and {row["crc"] for row in caps} == {want}, "the first capture shows the boot picture already"


def test_t2_a_wide_picture_is_fitted_and_converted_to_yuv(host_paths, camnfc_app, workdir) -> None:
    control = "mode=camera\ncam=0\nsize=ds\nfmt=yuv\n"
    with boot(host_paths, camnfc_app, workdir, control, camera=gate_p16_c.make_picture(QUAD)) as emu:
        words = capture(emu, 3)
    assert words["bytes"] == 256 * 192 * 2
    # worked out by hand in gate_p16_c.row_t2
    assert [words[f"c{i}"] for i in range(4)] == [0x554D, 0x1595, 0xFF1D, 0x95E2]


LENSES = {"outer_right": noise(30), "inner": noise(31), "outer_left": noise(32)}


@pytest.mark.parametrize("cam, which, flip, at_boot", [
    (0, "outer_right", "", True), (1, "inner", "", True), (2, "outer_left", "", False), (1, "inner", "flip=none\n", False),
], ids=["outer_right", "inner_mirrored", "outer_left", "inner_flip_none"])
def test_t3_each_lens_has_its_own_picture(host_paths, camnfc_app, workdir, cam, which, flip, at_boot) -> None:
    pictures = {name: gate_p16_c.make_picture(recipe) for name, recipe in LENSES.items()}
    control = f"mode=camera\ncam={cam}\nsize=ctr\nfmt=rgb565\n{flip}"
    with boot(host_paths, camnfc_app, workdir, control, camera=pictures if at_boot else None) as emu:
        if not at_boot:
            for name, picture in pictures.items():
                emu.set_camera(picture, which=name)
        words = capture(emu, 3)
    mirrored = which == "inner" and not flip
    assert words["crc"] == gate_p16_c.r565(LENSES[which], mirrored)


def test_t4_a_picture_change_inside_a_batch_is_repeatable(host_paths, camnfc_app, workdir) -> None:
    before, after = noise(41), noise(42)
    first, second = gate_p16_c.make_picture(before), gate_p16_c.make_picture(after)
    logs = {}
    for name in ("event", "event_again", "split"):
        with boot(host_paths, camnfc_app, workdir / name, CAMERA, camera=first) as emu:
            if name == "split":
                emu.run(119)
                emu.set_camera(second)
                emu.run(181)
            else:
                assert emu.run(300, camera=[(120, second)]).frames == 300
            logs[name] = gate_p16_a.log_text(emu)
    assert logs["event"] == logs["event_again"], "two equal runs differ"
    assert logs["event"] == logs["split"], "an item at frame 120 is not the same as a call after 119 frames"
    seen = [row["crc"] for row in gate_p16_c.full_caps(logs["event"])]
    assert set(seen) == {gate_p16_c.r565(before), gate_p16_c.r565(after)}


def test_t4_an_item_takes_effect_at_the_start_of_exactly_its_frame(host_paths, camnfc_app, workdir) -> None:
    """Captures are some frames apart, so one frame number alone may not tell N from N + 1. Eight in a row span a whole
    capture, and the frame where the outcome changes gives an item that is one frame off away."""
    first, second = gate_p16_c.make_picture(noise(41)), gate_p16_c.make_picture(noise(42))
    state, frames = workdir / "waiting.state", 30
    by_item, by_call = [], []
    with boot(host_paths, camnfc_app, workdir, CAMERA, camera=first) as emu:
        capture(emu, 2)
        emu.save_state(state)
        for frame in range(1, 9):
            emu.load_state(state)
            emu.set_camera(first)
            emu.run(frames, camera=[(frame, second)])
            by_item.append(gate_p16_a.log_text(emu))
            emu.load_state(state)
            emu.set_camera(first)
            if frame > 1:
                emu.run(frame - 1)
            emu.set_camera(second)
            emu.run(frames - frame + 1)
            by_call.append(gate_p16_a.log_text(emu))
    assert len(set(by_call)) > 1, "the eight frames do not cross a capture: this test would prove nothing"
    assert by_item == by_call


def test_t5_a_state_saved_in_a_capture_wait_goes_on_the_same(host_paths, camnfc_app, workdir) -> None:
    recipe = noise(11)
    picture = gate_p16_c.make_picture(recipe)
    state = workdir / "capture.state"
    with boot(host_paths, camnfc_app, workdir, CAMERA + "ctx=b\n", camera=picture) as emu:
        assert capture(emu, 2)["waiting"] == 1
        emu.save_state(state)
        unbroken, unbroken_log = gate_p16_a.sequence(emu), gate_p16_a.log_text(emu)
        emu.load_state(state)
        same, same_log = gate_p16_a.sequence(emu), gate_p16_a.log_text(emu)
    with restore(host_paths, camnfc_app, workdir / "run", state, camera=picture) as emu:
        new, new_log = gate_p16_a.sequence(emu), gate_p16_a.log_text(emu)
    assert unbroken[-1][0] > unbroken[0][0], "no capture finished after the save"
    assert {crc for _, crc, _ in unbroken} == {gate_p16_c.r565(recipe)}
    assert (same, same_log) == (unbroken, unbroken_log), "a load in the same process differs"
    assert (new, new_log) == (unbroken, unbroken_log), "a load in a new process differs"


# ---------------------------------------------------------------- T16: a batch that ends inside a frame

def boot_testapp(host_paths: Any, workdir: Path, name: str) -> Emulator:
    """The plain test app with its breakpoint hook (``bp_target`` runs once, about two seconds in)."""
    need_p16_core(host_paths.core)
    elf = need_source_app(REPO / "build" / "testapp.elf")
    seed = workdir / f"{name}-seed"
    tl.write_control(seed, bp=1)
    return Emulator(host_paths.app, workdir / name, sd_seed=seed, core=host_paths.core, elf=elf)


def rows(emu: Emulator) -> List[Tuple[int, int]]:
    """(keys held, circle x) of every frame line the test app has logged."""
    frames, _ = tl.parse_log(emu.sd / "testapp" / "log.txt")
    return [(row["k"], row["cx"]) for row in frames]


def test_t16_frame_open_counts_only_the_frame_the_stop_left_open(host_paths, workdir) -> None:
    with boot_testapp(host_paths, workdir, "probe") as emu:         # where the hook is, on this core and app
        emu.breakpoints.add("bp_target")
        found = emu.run(400)
        assert (found.stopped_by, found.frame_open) == ("breakpoint", 1)
    assert found.frames > 3
    with boot_testapp(host_paths, workdir, "stop") as emu:
        whole = emu.run(found.frames - 3)
        assert (whole.stopped_by, whole.frame_open) == ("frames", 0)
        emu.breakpoints.add("bp_target")
        stopped = emu.run(50)
        assert (stopped.stopped_by, stopped.frames, stopped.frame_open) == ("breakpoint", 3, 1)
        with pytest.raises(StateError, match="a frame is open: run on first"):
            emu.set_camera(None)
        emu.breakpoints.clear()
        finished = emu.run(2)
        assert (finished.stopped_by, finished.frames, finished.frame_open) == ("frames", 2, 0)
        emu.set_camera(None)                                        # between frames again: accepted


def test_t16_a_button_pressed_on_the_open_frame_is_released_once(host_paths, workdir) -> None:
    with boot_testapp(host_paths, workdir, "button") as emu:
        emu.run(60)
        emu.breakpoints.add("hidScanInput")                         # the app calls it in every frame
        stopped = emu.run(5, inputs=[(1, Buttons.A)])
        assert (stopped.stopped_by, stopped.frames, stopped.frame_open) == ("breakpoint", 0, 1)
        emu.breakpoints.clear()
        emu.run(10, inputs=[(4, Circle(20000, 0))])                  # says nothing about A, so A stays down
        emu.run(10, inputs=[(1, Buttons(0))])
        logged = rows(emu)
    held = [bool(keys & Buttons.A) for keys, _ in logged]
    edges = re.findall("10|01", "".join("1" if down else "0" for down in held))
    assert edges == ["01", "10"], f"A must go down once and up once: {held[-30:]}"
    assert any(down and circle > 0 for down, (_, circle) in zip(held, logged)), "A was let go by the circle pad item"
