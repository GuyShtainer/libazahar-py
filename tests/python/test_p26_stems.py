"""Stems (docs/plans/phase-26.md, row U4), on a fake Emulator whose sound is a sum of known voices."""
from __future__ import annotations

from array import array
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from libazahar import _controls, _stems, images
from libazahar._wav import write_wav
from libazahar.errors import GuestError, HostError, StateError
from libazahar.inputs import Buttons, Held, fold, held_after
from libazahar.results import RunResult

ALL_VOICES = (1 << 24) - 1
RATE = 32728
PER_FRAME = 4               # samples (two stereo pairs)
START, DRAIN, FRAMES = 100, 2, 6
ONE_FRAME = 3               # voice 5 sounds in this frame after the state, and nowhere else
LOUD = 4                    # here voices 0 and 1 together pass the 16-bit limit, in the frame's first sample


def sample(voice: int, frame: int, index: int) -> int:
    """What ``voice`` puts into sample ``index`` of ``frame`` (counted from the state)."""
    if voice == 0:
        return 30000 if (frame, index) == (LOUD, 0) else 100 * frame + index
    if voice == 1:
        return 30000 if (frame, index) == (LOUD, 0) else -7 * frame - index
    if voice == 5 and frame == ONE_FRAME:
        return 1000 + index
    return 0


def mixed(voices: tuple, frames: int = FRAMES) -> "array[int]":
    return array("h", [max(-32768, min(32767, sum(sample(voice, frame, index) for voice in voices)))
                       for frame in range(1, frames + 1) for index in range(PER_FRAME)])


def row(voice: int, frame: int) -> SimpleNamespace:
    """The voice table's row ``frame`` frames after the state. Voice 9 is idle but has old ids; voice 12 is
    only set up during the pass, as every voice is when an app switches its sound on."""
    fields = dict(enabled=0, sync_count=0, buffer_id=0, last_buffer_id=0)
    if voice in (0, 1):
        fields.update(enabled=1, sync_count=1, buffer_id=1)
    if voice == 5 and frame >= ONE_FRAME:           # over before the frame ends: only the last buffer id shows it
        fields.update(last_buffer_id=7)
    if voice == 9:
        fields.update(sync_count=4, last_buffer_id=2)
    if voice == 12 and frame >= ONE_FRAME:
        fields.update(sync_count=1)
    return SimpleNamespace(**fields)


class FakeVoices:
    def __init__(self, emu: "FakeEmu") -> None:
        self.emu = emu
        self.muted = 0

    def table(self) -> tuple:
        self.emu._live()
        return tuple(row(voice, self.emu.frame_total - START - DRAIN) for voice in range(24))

    def mute(self, *ids: int) -> None:
        self.emu._live()
        for voice in ids or range(24):
            self.muted |= 1 << voice

    def unmute(self, *ids: int) -> None:
        self.emu._live()
        for voice in ids or range(24):
            self.muted &= ~(1 << voice)

    def solo(self, voice: int) -> None:
        self.emu._live()
        self.muted = ALL_VOICES ^ (1 << voice)


class FakeEmu:
    """What stems uses of an Emulator. ``fail`` = (pass number, how) makes that pass end badly."""

    timeout = 5.0
    _mic = False
    _home = False
    _in_group = False
    _in_callback = False
    _cutters: tuple = ()
    breakpoints: tuple = ()
    watchpoints: tuple = ()

    def __init__(self, fail: tuple = (0, "")) -> None:
        self.voices = FakeVoices(self)
        self.frame_total = START
        self.closed = False
        self.fail = fail
        self.passes = 0
        self.held_at_start: list = []
        self._held = self.guest_held = Held(buttons=int(Buttons.X))
        self._client = SimpleNamespace(request=self._request, annotate=lambda exc: exc)

    def _request(self, op: str, args: tuple, wait: Any) -> tuple:
        assert op == "set_input"
        self._live()
        self.guest_held = Held(*args[0][1:])
        return "ok", None

    def _live(self) -> None:
        if self.closed:
            raise HostError("the emulator is closed")

    def _frame_is_open(self) -> bool:
        return False

    def _refuse_in_group(self) -> None:
        pass

    def save_raw_state(self) -> bytes:
        self._live()
        self.frame_total += DRAIN
        return str(self.frame_total).encode()

    def load_raw_state(self, state: bytes) -> None:
        self._live()
        self.frame_total = int(state)                # the held input is not part of a state

    def run(self, frames: int, *, inputs: list, audio: bool) -> RunResult:
        self._live()
        assert audio
        self.passes += 1
        self.held_at_start.append((self.guest_held, self._held))
        records, _ = fold(inputs, frames, self._held, self._home)
        self._held = self.guest_held = held_after(records, frames, self._held)
        failing, how = self.fail
        if self.passes == failing:
            if how == "guest_error":
                raise GuestError("fake guest error")
            self.closed = True
        first = self.frame_total + 1
        sound: "array[int]" = array("h")
        heard = tuple(voice for voice in (0, 1, 5) if not self.voices.muted >> voice & 1) if not self.closed else ()
        for done in range(1, frames + 1):
            self.frame_total += 1
            offset = self.frame_total - START - DRAIN
            sound.extend(mixed(heard, offset)[-PER_FRAME:])
            for cutter in self._cutters:
                if not self.closed and cutter.next_cut(self.frame_total - 1) == self.frame_total:
                    cutter.at_cut(self.frame_total, False)
        return RunResult(frames=frames, stopped_by="guest_exited" if self.closed else "frames", first_frame=first,
                         last_frame=self.frame_total, frame_total=self.frame_total, vblanks=frames, wall_s=0.0,
                         message="", shots={}, fault=None, audio=sound, audio_rate=RATE)


def samples_of(path: Path) -> "array[int]":
    return array("h", path.read_bytes()[44:])


def test_stems_voices_sums_clean_up_and_the_same_input_in_every_pass(tmp_path: Path) -> None:
    held = Held(buttons=int(Buttons.X))
    inputs = [(1, Buttons.A), (4, Buttons.B)]           # ends with B held

    def check_back(emu: FakeEmu, muted: int) -> None:
        assert emu.voices.muted == muted
        assert emu.frame_total == START + DRAIN
        assert (emu.guest_held, emu._held) == (held, held)
        assert emu._cutters == ()

    emu = FakeEmu()
    emu.voices.mute(1, 3)
    made = _stems.stems(emu, tmp_path / "good", FRAMES, inputs=iter(inputs))
    assert made.files == {voice: tmp_path.resolve() / "good" / f"voice-{voice:02d}.wav" for voice in (0, 1, 5)}
    assert (made.rate, made.frames, made.mix.name) == (RATE, FRAMES, "mix.wav")
    assert samples_of(made.mix) == mixed((0, 1, 5))     # the caller's mute mask is lifted for the mix
    for voice, path in made.files.items():
        assert samples_of(path) == mixed((voice,))
    assert (made.rest, made.clipped) == (0, 1)          # the one sample at the limit is left out
    assert emu.held_at_start == [(held, held)] * 4
    check_back(emu, 1 << 1 | 1 << 3)

    emu = FakeEmu(fail=(3, "guest_error"))              # nothing muted before; voices= leaves voice 1 out
    with pytest.raises(GuestError):
        _stems.stems(emu, tmp_path / "error", FRAMES, inputs=inputs, voices=(0, 5))
    assert sorted(path.name for path in (tmp_path / "error").iterdir()) == ["mix.wav", "voice-00.wav"]
    assert samples_of(tmp_path / "error" / "mix.wav") == mixed((0, 1, 5))
    assert emu.held_at_start == [(held, held)] * 3
    check_back(emu, 0)

    emu = FakeEmu(fail=(3, "guest_exited"))             # closed: nothing can be put back, the exit is what is raised
    with pytest.raises(GuestError, match="the app exited"):
        _stems.stems(emu, tmp_path / "exit", FRAMES, inputs=inputs)
    assert sorted(path.name for path in (tmp_path / "exit").iterdir()) == ["mix.wav", "voice-00.wav"]


@pytest.mark.parametrize("debug_list", ["breakpoints", "watchpoints"])
def test_an_armed_debug_stop_is_refused_before_anything_is_written(tmp_path: Path, debug_list: str) -> None:
    emu = FakeEmu()
    setattr(emu, debug_list, [0x100000])
    with pytest.raises(StateError, match="remove them first"):
        _stems.stems(emu, tmp_path / "out", FRAMES)
    assert not (tmp_path / "out").exists() and emu.frame_total == START


def test_voices_stems_hands_everything_to_the_emulator() -> None:
    calls: list = []
    voices = _controls.Voices(None, None, lambda *args, **more: calls.append((args, more)) or "made")
    assert voices.stems("out", 30, inputs=[(1, Buttons.A)], voices=(2,)) == "made"
    assert calls == [(("out", 30), {"inputs": [(1, Buttons.A)], "voices": (2,)})]
    with pytest.raises(StateError):
        _controls.Voices(None, None).stems("out")


def test_s4_a_full_disk_keeps_the_older_file_whole(tmp_path: Path, monkeypatch) -> None:
    write = Path.write_bytes

    def full(path: Path, data: bytes) -> int:
        write(path, data[:4])                               # what a full disk leaves behind
        raise OSError(28, "No space left on device")

    for name in ("mix.wav", "t.png"):
        (tmp_path / name).write_bytes(b"older")
    monkeypatch.setattr(Path, "write_bytes", full)
    with pytest.raises(OSError):
        write_wav(tmp_path / "mix.wav", array("h", [1, 2]), 32000)
    with pytest.raises(OSError):
        images._write_png_rows(tmp_path / "t.png", 1, [bytes(4)])
    assert sorted((path.name, path.read_bytes()) for path in tmp_path.iterdir()) == \
        [("mix.wav", b"older"), ("t.png", b"older")]
