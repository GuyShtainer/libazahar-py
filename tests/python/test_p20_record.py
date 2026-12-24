"""Rows U7 to U9 of phase 20: recording, driven by a stand-in for the batch splitter (no core, no emulator).

The emulator is a real ``Emulator`` object around a fake worker client; :func:`run` calls the cutter methods in the order
the splitter does.
"""
import builtins
import errno
import io
import os
import random
import shutil
import subprocess
import sys
import time
import wave
from array import array
from types import SimpleNamespace

import pytest

from libazahar import _abi, _record, _split
from libazahar._record import find_ffmpeg, record
from libazahar.emulator import Emulator
from libazahar.errors import ArgumentError, HostError

from proc_helpers import pid_alive

RATE = 32728
PER_FRAME = 547                     # stereo samples a sounding frame gives here
SHADE = bytes((0, 0, 0, 255))

FAKE_FFMPEG = r'''
import os, sys, time
mode, pid_file, argv = sys.argv[1], sys.argv[2], sys.argv[3:]
open(pid_file, "w").write(str(os.getpid()))
with open(argv[-1], "wb") as out:
    if "-map" in argv:                                   # the pass that joins the sound
        if mode == "joins":
            out.write(b"the joined film")
            sys.exit(0)
        if mode == "join_hangs":
            out.write(b"half a film")
            out.flush()
            time.sleep(600)
        out.write(b"half a file")
        sys.exit("join refused")
    if mode == "stuck":
        time.sleep(600)
    if mode == "dies":
        time.sleep(1.5)                                  # long enough for the queue to fill
        sys.stderr.write("fake ffmpeg: out of luck\n")
        sys.exit(3)
    width, height = map(int, argv[argv.index("-video_size") + 1].split("x"))
    while True:
        picture = sys.stdin.buffer.read(width * height * 4)
        if not picture:
            break
        if mode == "slow":
            time.sleep(0.02)
        out.write(picture[:4])
        out.flush()
if mode == "lingers":
    time.sleep(600)
'''


class FakeMap:
    def __init__(self):
        self.total = 0
        self.picture = lambda frame: frame.to_bytes(4, "little") * (400 * 240)

    def frame_total(self):
        return self.total

    px_frame = frame_total

    def pixels(self, screen):
        top = self.picture(self.total)
        return top if screen == _abi.AZH_SCREEN_TOP else top[:320 * 240 * 4]


class FakeClient:
    closed = False

    def __init__(self):
        self.map = FakeMap()
        self.samples = 0                    # of the current run so far

    def host_map(self):
        return self.map

    def annotate(self, exc):
        return exc

    def request(self, op, args, wait, frame_before=0):
        assert op == "shot" and args[1] == _abi.AZH_FMT_RAW
        return "ok", None


@pytest.fixture
def emu(tmp_path, monkeypatch):
    emulator = object.__new__(Emulator)
    emulator.timeout = 30.0
    emulator._workdir = tmp_path / "work"
    emulator._workdir.mkdir()
    emulator._client = FakeClient()
    monkeypatch.setattr(_split, "audio_count", lambda e: (e._client.samples, RATE))
    return emulator


@pytest.fixture
def out(tmp_path):
    folder = tmp_path / "out"
    folder.mkdir()
    return folder


@pytest.fixture
def fake(tmp_path):
    script = tmp_path / "fake_ffmpeg.py"
    script.write_text(FAKE_FFMPEG)
    return lambda mode: [sys.executable, str(script), mode, str(tmp_path / "ffmpeg.pid")]


def run(emu, frames, sounding=(), lost=False):
    """One run of ``frames`` frames; the frames numbered in ``sounding`` (1..frames) give samples."""
    client, cutters = emu._client, emu._cutters
    client.samples, samples = 0, array("h")
    for cutter in cutters:
        cutter.run_started(client.map.total + 1, frames)
    due = None                              # as the splitter: before_part only where a part starts, at_cut where it ends
    for number in range(1, frames + 1):
        if due is None:
            for cutter in cutters:
                cutter.before_part(client.map.total, False)
            due = min((cutter.next_cut(client.map.total) for cutter in cutters), default=_split.NEVER)
        client.map.total += 1
        if number in sounding:
            samples.extend([1000 + client.map.total] * (2 * PER_FRAME))
            client.samples += PER_FRAME
        if client.map.total == due:
            due = None
            for cutter in cutters:
                cutter.at_cut(client.map.total, False)
    result = SimpleNamespace(frame_total=client.map.total)
    for cutter in cutters:
        cutter.run_ended(result, None if lost else samples, RATE)


# ---- U7: a bad encoder never hangs or loses frames ----
def test_u7_a_slow_encoder_loses_no_frame(emu, out, fake):
    with record(emu, out / "clip.mp4", audio=False, _command=fake("slow")) as recording:
        run(emu, 40)
    assert recording.frames == 40
    assert (out / "clip.mp4").read_bytes() == b"".join(n.to_bytes(4, "little") for n in range(1, 41))
    assert [p.name for p in out.iterdir()] == ["clip.mp4"] and not list(emu.workdir.iterdir())


@pytest.mark.parametrize("mode, timeout, text", [
    ("dies", 20.0, "exit code 3.*out of luck"),
    ("stuck", 1.0, "took no picture for 1 s"),
    ("lingers", 1.0, "wrote nothing for 1 s"),
])
def test_u7_a_bad_encoder_is_an_error_within_the_limit(emu, out, fake, tmp_path, mode, timeout, text):
    recording = record(emu, out / "clip.mp4", audio=False, timeout=timeout, _command=fake(mode))
    started = time.monotonic()
    with pytest.raises(HostError, match=f"(?s){text}"):
        run(emu, 40 if mode != "lingers" else 3)
        recording.stop()
    assert time.monotonic() - started < 10
    assert not pid_alive(int((tmp_path / "ffmpeg.pid").read_text()))
    assert not list(out.iterdir()) and not list(emu.workdir.iterdir()) and emu._cutters == ()
    if mode != "lingers":                   # the failure ended a run: stop() says it once more
        with pytest.raises(HostError, match=f"(?s){text}"):
            recording.stop()
    recording.stop()
    with record(emu, out / "next.mp4", audio=False, _command=fake("slow")):
        run(emu, 2)
    assert (out / "next.mp4").stat().st_size == 8


# ---- U8: the silence goes to the right place; the target changes only when the file is whole ----
def test_u8_silence_fills_every_frame_without_sound(emu, out):
    with record(emu, out / "clip.png") as recording:
        run(emu, 4, sounding=(3, 4))        # the app's sound comes on inside a run
        emu._client.map.total += 5          # step(): frames outside any run
        run(emu, 2, sounding=(1, 2))
        run(emu, 3, sounding=(1,), lost=True)
        run(emu, 1, sounding=(1,))
    assert recording.audio_path == out / "clip.wav"
    with wave.open(str(recording.audio_path), "rb") as sound:
        assert (sound.getnchannels(), sound.getframerate()) == (2, RATE)
        left = array("h", sound.readframes(sound.getnframes()))[::2]

    def silent(frames):                     # samples for the first `frames` silent frames of the recording
        return frames * RATE * 100 // 5983

    expected = [0] * silent(2) + [1003] * PER_FRAME + [1004] * PER_FRAME
    expected += [0] * (silent(7) - silent(2)) + [1010] * PER_FRAME + [1011] * PER_FRAME
    expected += [0] * (silent(10) - silent(7)) + [1015] * PER_FRAME
    assert left.tolist() == expected
    assert sorted(p.name for p in out.iterdir()) == ["clip.png", "clip.wav"]


def test_u8_a_failed_join_leaves_the_old_file(emu, out, fake):
    (out / "clip.mp4").write_bytes(b"the old film")
    recording = record(emu, out / "clip.mp4", _command=fake("fine"))
    run(emu, 3)
    with pytest.raises(HostError, match="(?s)exit code 1.*join refused"):
        recording.stop()
    assert (out / "clip.mp4").read_bytes() == b"the old film"
    assert [p.name for p in out.iterdir()] == ["clip.mp4"] and not list(emu.workdir.iterdir())


# ---- U9: our arguments suit a real ffmpeg ----
def bar(frame):
    """A top screen with a white bar that moves 12 pixels a frame."""
    x = frame * 12
    return (SHADE * x + b"\xff" * 4 * 12 + SHADE * (400 - x - 12)) * 240


def test_u9_a_real_ffmpeg_makes_the_film(emu, out):
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("no ffmpeg and ffprobe on this machine")
    emu._client.map.picture = bar
    clip = out / "clip.mp4"
    with record(emu, clip, screens="top"):
        run(emu, 30)

    def probe(entries):
        args = [ffprobe, "-v", "error", "-count_frames", "-show_entries", entries, "-of", "csv=p=0", str(clip)]
        return subprocess.run(args, capture_output=True, text=True, check=True).stdout.split()

    streams = [line.split(",") for line in probe("stream=codec_type,duration,nb_read_frames")]
    assert [s[0] for s in streams] == ["video", "audio"] and streams[0][2] == "30"
    assert all(abs(float(s[1]) - 0.5) <= 0.05 for s in streams), streams
    args = [ffmpeg, "-v", "error", "-i", str(clip), "-vf", "select=eq(n\\,14)", "-frames:v", "1", "-f", "rawvideo",
            "-pix_fmt", "rgba", "-"]
    shown = subprocess.run(args, capture_output=True, check=True).stdout
    assert len(shown) == 400 * 240 * 4
    off = {n: sum(abs(a - b) for a, b in zip(shown[::4], bar(n)[::4])) for n in (14, 15, 16)}
    assert off[15] < min(off[14], off[16]), off         # picture 15 was taken at frame 15


# ---- the fixes of the as-built review ----
class FullDisk(io.FileIO):
    def write(self, data):
        raise OSError(errno.ENOSPC, "No space left on device")


@pytest.mark.parametrize("full", [".part.png", ".sound.wav"])
def test_a_full_disk_is_a_host_error_and_leaves_nothing(emu, out, monkeypatch, full):
    real = builtins.open

    def opening(path, mode="r", *args, **kwargs):
        if str(path).endswith(full):
            return io.BufferedWriter(FullDisk(path, "w"), 4096)     # bytes stay unwritten: close fails too
        return real(path, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", opening)
    emu._client.map.picture = lambda frame: random.Random(frame).randbytes(400 * 240 * 4)     # does not compress
    with pytest.raises(HostError, match="No space left"):
        with record(emu, out / "clip.png"):
            run(emu, 6, sounding=range(1, 7))
    assert not list(out.iterdir()) and emu._cutters == ()


@pytest.mark.parametrize("name, locked, kept, left", [
    ("clip.mp4", "clip.mp4", [".joined.mp4"], []),
    ("clip.png", "clip.wav", [".part.png", ".sound.wav"], []),       # nothing has its name yet
    ("clip.png", "clip.png", [".part.png"], ["clip.wav"]),
])
def test_a_failed_last_rename_keeps_the_finished_film(emu, out, fake, monkeypatch, name, locked, kept, left):
    real = os.replace

    def replace(source, target):
        if os.path.basename(target) == locked:
            raise PermissionError(errno.EACCES, "it is open in a player")
        real(source, target)

    monkeypatch.setattr(os, "replace", replace)
    recording = record(emu, out / name, _command=fake("joins") if name.endswith(".mp4") else None)
    run(emu, 3, sounding=(1, 2, 3))
    with pytest.raises(HostError, match="open in a player.*kept as") as failure:
        recording.stop()
    found = sorted(p.name for p in out.iterdir())
    temporaries = [p for p in found if ".lazpy-" in p]
    assert len(temporaries) == len(kept) and all(any(p.endswith(tail) for p in temporaries) for tail in kept), found
    assert all(p in str(failure.value) for p in temporaries), failure.value
    assert [p for p in found if p not in temporaries] == left and not list(emu.workdir.iterdir())


def test_ctrl_c_while_the_sound_is_joined_leaves_no_ffmpeg(emu, out, fake, tmp_path, monkeypatch):
    joiner = []

    def interrupted(proc, output, timeout, stderr):
        while not (output.exists() and output.stat().st_size):
            time.sleep(0.01)
        joiner.append(proc)
        raise KeyboardInterrupt

    wait = _record._wait_growing
    monkeypatch.setattr(_record, "_wait_growing", lambda proc, output, *rest:
                        (interrupted if ".joined" in output.name else wait)(proc, output, *rest))
    recording = record(emu, out / "clip.mp4", _command=fake("join_hangs"))
    run(emu, 3)
    with pytest.raises(KeyboardInterrupt):
        recording.stop()
    try:
        assert joiner[0].returncode is not None and not pid_alive(joiner[0].pid)     # killed and reaped
        assert not list(out.iterdir()) and not list(emu.workdir.iterdir())
    finally:
        joiner[0].kill()                    # the old code leaves it running


@pytest.mark.parametrize("every", [10, 2])     # 2: less than the margin is lost at each look, and it must still add up
def test_sound_that_comes_and_goes_between_two_looks_keeps_its_length(emu, out, every):
    with record(emu, out / "clip.png", every=every):
        run(emu, 600, sounding={30 * beep + n for beep in range(20) for n in range(2, 7)})
    with wave.open(str(out / "clip.wav"), "rb") as sound:
        assert abs(sound.getnframes() - 600 * RATE * 100 // 5983) <= 2 * PER_FRAME


def test_a_bare_ffmpeg_name_is_looked_up_on_path(tmp_path, monkeypatch):
    program = tmp_path / ("myff.exe" if sys.platform == "win32" else "myff")
    program.write_text("")
    program.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert find_ffmpeg("myff") == [str(program)]


def test_an_ffmpeg_that_cannot_start_leaves_nothing(emu, out, tmp_path):
    with pytest.raises(HostError, match="cannot start"):
        record(emu, out / "clip.mp4", _command=[str(tmp_path / "gone")])
    assert not list(emu.workdir.iterdir()) and not list(out.iterdir()) and emu._cutters == ()


def test_a_picture_that_cannot_be_taken_ends_the_recording(emu, out, monkeypatch):
    def refused(*args, **kwargs):
        raise HostError("raw shots need a 400x240 top screen")

    record(emu, out / "clip.png")
    monkeypatch.setattr(emu._client, "request", refused)
    with pytest.raises(HostError, match="the recording failed.*400x240"):
        run(emu, 3)
    assert emu._cutters == () and not list(out.iterdir())


def test_a_resolution_factor_that_cannot_be_filmed_is_refused(emu, out):
    emu._option_pairs = [("citra_resolution_factor", "1"), ("citra_resolution_factor", "2")]     # the last one wins
    with pytest.raises(ArgumentError, match="resolution_factor"):
        record(emu, out / "clip.png")
    assert emu._cutters == () and not list(out.iterdir())
