"""run(..., audio=True) on the tone app: nothing before frame 60, then 440 Hz left and 660 Hz right at the core's rate."""
from __future__ import annotations

from pathlib import Path

import pytest

from dsp_component import write_component
from libazahar import Emulator

try:
    import numpy as np
except ImportError:                                   # the zero-crossing fallback below
    np = None

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
TONE = REPO / "build" / "testapp-tone.3dsx"
START_FRAME = 60                                      # the app starts its sound at this guest frame
FRAMES = 240
GUEST_FPS = 59.83                                     # the 3DS screen's frame rate


@pytest.fixture
def tone_app() -> Path:
    if not TONE.is_file():
        pytest.skip(f"needs {TONE}: run make testapp-tone")
    return TONE


def _rows(audio):
    """(left, right) lists of ints from either audio form."""
    if hasattr(audio, "ndim") and audio.ndim == 2:
        return audio[:, 0].astype(int).tolist(), audio[:, 1].astype(int).tolist()
    return list(audio[0::2]), list(audio[1::2])


def _frequency(left, rate):
    """The tone's frequency in Hz: the FFT peak with numpy, else rising zero crossings."""
    if np is not None:
        x = np.asarray(left, dtype=np.float64)
        spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        return float(np.argmax(spec)) * rate / len(x)
    crossings = sum(1 for a, b in zip(left, left[1:]) if a < 0 <= b)
    return crossings * rate / len(left)


def test_tone_is_captured(tone_app, workdir):
    seed = workdir / "seed"
    write_component(seed)
    emu = Emulator(tone_app, workdir / "run", sd_seed=seed)
    try:
        before = emu.run(START_FRAME, audio=True)         # guest frames 0..59: nothing plays yet
        rest = emu.run(FRAMES, audio=True)
        plain = emu.run(10)
    finally:
        emu.close()
    rate = rest.audio_rate
    assert abs(rate - 32728) < 50

    pre_l, pre_r = _rows(before.audio)
    assert len(pre_l) == 0 and len(pre_r) == 0                # the core emits no samples until the sound starts

    left, right = _rows(rest.audio)
    assert len(left) == len(right) > 0                        # one sample per channel per stereo frame
    # The bound is measured, wider than the plan's one-frame gate: 3 guest frames short and 1 over. The sound starts
    # about 1.6 guest frames after the app calls its sound start (the DSP needs a moment to begin mixing), and the
    # steady rate is 59.83 guest frames per second, so the count is short by that start lag and at most one frame long.
    one_frame = rate / GUEST_FPS
    expected = FRAMES * one_frame
    assert expected - 3 * one_frame <= len(left) <= expected + one_frame
    # the app plays 440 Hz at amplitude 12000 on the left and 660 Hz at 6000 on the right: a swapped or duplicated
    # channel fails the pitch and the peak of either side
    peak_l, peak_r = max(abs(v) for v in left), max(abs(v) for v in right)
    assert 8000 < peak_l < 16000
    assert 4000 < peak_r < 8000
    assert abs(_frequency(left, rate) - 440.0) <= 0.02 * 440.0
    assert abs(_frequency(right, rate) - 660.0) <= 0.02 * 660.0
    assert plain.audio is None and plain.audio_rate == 0


def test_no_component_file_gives_silence(tone_app, workdir):
    emu = Emulator(tone_app, workdir / "run")
    try:
        res = emu.run(FRAMES, audio=True)
        log = (emu.sd / "tone" / "log.txt").read_text(errors="replace").splitlines()
    finally:
        emu.close()
    left, right = _rows(res.audio)
    assert len(left) == 0 and len(right) == 0                 # no component file: the sound never starts, no samples
    assert log
    for line in log:
        fields = dict(tok.split("=", 1) for tok in line.split())
        assert fields["ndsp_started"] == "0"
    started = [dict(t.split("=", 1) for t in ln.split()) for ln in log if int(ln.split()[0].split("=")[1]) >= START_FRAME]
    assert started and all(int(f["ndspInit_rc"], 16) != 0 for f in started)


def test_split_batches_join_and_repeat(tone_app, workdir):
    """Runs split in batches by the caller and by a callback give the samples of the same run in one batch (no gap or
    repeat at the seam), and the pitch is within 1% on both channels (measured on the Mac: 0.001%)."""
    seed = workdir / "seed"
    write_component(seed)

    def capture(name, plan, every=0):
        emu = Emulator(tone_app, workdir / name, sd_seed=seed)
        try:
            if every:
                emu.on_frame(lambda frame: None, every=every)
            parts = [emu.run(n, audio=True) for n in plan]
        finally:
            emu.close()
        rows = [_rows(p.audio) for p in parts]
        left = [v for r in rows for v in r[0]]
        right = [v for r in rows for v in r[1]]
        return left, right, parts[0].audio_rate

    split_a = capture("a", [60, 100, 140])
    split_b = capture("b", [300], every=11)
    whole = capture("c", [300])
    assert split_b[:2] == whole[:2]                         # the callback's parts are joined right (phase 20)
    assert split_a[:2] == whole[:2]                         # the seam adds, drops and repeats nothing
    left, right, _ = split_a
    assert len(left) > 0
    rate = split_a[2] or 32728
    assert abs(_frequency(left, rate) - 440.0) <= 0.01 * 440.0
    assert abs(_frequency(right, rate) - 660.0) <= 0.01 * 660.0
