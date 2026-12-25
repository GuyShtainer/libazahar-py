"""Rows V2 and V3 of docs/plans/phase-20.md: the everyday calls of phase 20 on the real core.

V2 is one boot of the test app (two, as a fresh birthday needs the second) shared by four tests that run one after the
other and do not undo each other: signals, freeze, picture, birthday. V3 is one boot of the tone app."""
from __future__ import annotations

import array
import math
import re
import shutil
import struct
import wave
import zlib

import pytest

import d_helpers as dh
from conftest import REPO, _missing, need_source_app
from dsp_component import write_component
from libazahar import Emulator, Rewind, _cfg, images
from testapp_log import write_control

pytestmark = pytest.mark.slow

FRAME_LINE = re.compile(r"\bf=\d+ v=\d+ s=\d+")     # the app's line of each frame, as it also prints it for debugging
FROZEN = 100
TONE = REPO / "build" / "testapp-tone.3dsx"
TONE_HZ, TONE_START, TONE_FRAMES = 440.0, 60, 75


@pytest.fixture(scope="module")
def live(host_paths):
    folder = REPO / "runs" / "d-pytest" / "p20_live_v2"
    shutil.rmtree(folder, ignore_errors=True)
    write_control(folder / "seed", draw="3d", cheatword=1)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("LAZ_LOG_LEVEL", "debug")          # the app's debug prints reach host.log only at this level
        emu = dh.boot(host_paths, folder / "work", folder / "seed", elf=need_source_app(), birthday=(2, 29))
    try:
        yield emu, folder
    finally:
        emu.close()


def test_v2_log_lines_and_saved_files_are_reported(live):
    emu, _ = live
    lines, saves = [], []
    with emu.on_log(lines.append, every=10), emu.on_save_written(lambda name: saves.append((emu.frame_total, name)), every=10):
        result = emu.run(20)
    assert result.stopped_by == "frames"
    assert any(FRAME_LINE.search(line) for line in lines), lines[-5:]
    assert not [line for line in lines if "batch frames=" in line]
    assert [frame for frame, name in saves if name == dh.LOG] == [10, 20], saves


def test_v2_a_frozen_word_wins_and_trips_no_watchpoint(live):
    emu, _ = live
    calls = []

    def write_seven(frame):
        calls.append(frame)
        emu.memory.write_u32("g_cheat_word", 7)

    start = emu.frame_total
    emu.watchpoints.add("g_cheat_word", 4, "w")
    try:
        with emu.freeze("g_cheat_word", FROZEN), emu.on_frame(write_seven):
            result = emu.run(31)
    finally:
        emu.watchpoints.remove("g_cheat_word")
    assert result.stopped_by == "frames", result.stop
    assert calls == list(range(start + 1, start + 32))
    cheats = [line for line in (emu.sd / dh.LOG).read_text().splitlines() if line.startswith("cheat ")]
    assert cheats and all(line.endswith(f"word={FROZEN:08x}") for line in cheats), cheats


def apng_frames(path):
    """The pictures of our animated PNG as RGBA bytes, one per source frame."""
    data, at, pictures, units = path.read_bytes(), 8, [], 0
    while at < len(data):
        (length,), kind = struct.unpack_from(">I", data, at), data[at + 4:at + 8]
        body = data[at + 8:at + 8 + length]
        at += 12 + length
        if kind == b"IHDR":
            width = struct.unpack_from(">I", body)[0]
        elif kind == b"fcTL":
            units = struct.unpack_from(">H", body, 20)[0] // 100
        elif kind in (b"IDAT", b"fdAT"):
            raw = zlib.decompress(body[4:] if kind == b"fdAT" else body)
            row = 1 + width * 4
            picture = b"".join(raw[y + 1:y + row] for y in range(0, len(raw), row))
            pictures += [picture] * units
    return pictures


def both_screens(shot):
    """The host's two PNGs of one frame laid out as the recording lays them out."""
    _, _, top = images._decode_png(shot.top)
    _, _, bottom = images._decode_png(shot.bottom)
    side = b"\x00\x00\x00\xff" * 40
    return top + b"".join(side + bottom[y:y + 320 * 4] + side for y in range(0, len(bottom), 320 * 4))


def test_v2_a_recorded_picture_is_the_hosts_own_shot(live):
    emu, folder = live
    with emu.record(folder / "clip.png") as clip:
        result = emu.run(8, shots=[4])
    assert clip.frames == 8
    pictures = apng_frames(folder / "clip.png")
    assert len(pictures) == 8
    shot = both_screens(result.shots[4])
    assert [number for number in (3, 4, 5) if pictures[number - 1] == shot] == [4]


def test_v2_the_core_keeps_the_birthday(live):
    emu, _ = live
    emu.close()
    data = _cfg.config_file(emu.workdir).read_bytes()
    start, end = _cfg._birthday_span(data)
    assert data[start:end] == bytes((2, 29))


def test_v3_sound_and_picture_start_together_without_a_break(host_paths, workdir, recwarn):
    if not TONE.is_file():
        _missing(TONE, "the source-built test app: run make testapp-tone (needs devkitARM)", "source_app")
    write_component(workdir / "seed")
    with Emulator(TONE, workdir / "work", sd_seed=workdir / "seed", rewind=Rewind(every=10, keep=3)) as emu:
        with emu.record(workdir / "clip.png") as clip:
            result = emu.run(TONE_FRAMES, audio=True)
        assert emu.rewind_range == (51, TONE_FRAMES)        # a point every 10 frames on the way, the last three kept
    assert not [w for w in recwarn if "could not be saved" in str(w.message)]
    assert clip.frames == TONE_FRAMES
    with wave.open(str(clip.audio_path), "rb") as sound:
        rate, count = sound.getframerate(), sound.getnframes()
        left = array.array("h", sound.readframes(count))[0::2]
    per_frame = rate * 100 / 5983
    first = next((index for index, value in enumerate(left) if value), None)
    assert first is not None
    assert abs(first / per_frame - TONE_START) <= 3, f"first sound at frame {first / per_frame:.2f}"
    assert abs(count / per_frame - TONE_FRAMES) <= 3, f"{count / per_frame:.2f} frames of sound"
    assert len(result.audio) > 0
    tone = left[first:]
    # a sine obeys x[n] = 2cos(w) x[n-1] - x[n-2]; a sample lost or repeated at a cut breaks it by about amplitude * w
    turn = 2 * math.cos(2 * math.pi * TONE_HZ / rate)
    off = [abs(tone[n] - turn * tone[n - 1] + tone[n - 2]) for n in range(2, len(tone))]
    assert max(off) <= 50, f"a jump of {max(off):.0f} at sample {first + 2 + off.index(max(off))} of {count}"
    assert max(tone) > 8000
    crossings = [n for n in range(1, len(tone)) if tone[n - 1] < 0 <= tone[n]]
    pitch = (len(crossings) - 1) * rate / (crossings[-1] - crossings[0])
    assert abs(pitch - TONE_HZ) <= 0.01 * TONE_HZ, pitch
