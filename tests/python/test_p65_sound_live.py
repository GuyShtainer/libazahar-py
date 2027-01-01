"""Faults in the emulator's real sound are found at their place: the tone app is told to make one of each."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from dsp_component import write_component
from libazahar import Emulator, _sound

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
TONE = REPO / "build" / "testapp-tone.3dsx"
CONTROL = "sound=chord\nsilent=100,142\nloud=200,230\nlate=300,200\n"     # the late one last: it moves what follows
NEAR = 320                                                                # samples, two blocks of the sound chip


def test_faults_are_found_at_their_place(workdir):
    if not TONE.is_file():
        pytest.skip(f"needs {TONE}: run make testapp-tone")
    seed = workdir / "seed"
    write_component(seed)
    (seed / "tone").mkdir()
    (seed / "tone" / "control.txt").write_text(CONTROL)
    emu = Emulator(TONE, workdir / "run", sd_seed=seed)
    try:
        first_run = emu.run(90, audio=True)                                # the sound starts inside this one
        second = emu.run(810, audio=True)
        log = (emu.sd / "tone" / "log.txt").read_text()
    finally:
        emu.close()
    logged = {name: (int(at), int(length))
              for name, at, length in re.findall(r"fault=(\w+) sample=(\d+) length=(\d+)", log)}
    assert sorted(logged) == ["late", "loud", "silent"]

    got = _sound.sound_of([first_run, second])
    data = _sound._as_array(first_run.audio) + _sound._as_array(second.audio)
    # the app counts from its first buffer; the sound has a short silence before that
    start = next(i for i, (a, b) in enumerate(zip(data[0::2], data[1::2])) if abs(a) > 8 or abs(b) > 8)
    at = {name: start + sample for name, (sample, _) in logged.items()}

    silence = got.longest_silence
    assert abs(silence.sample - at["silent"]) <= NEAR and abs(silence.length - logged["silent"][1]) <= NEAR
    assert len(got.gaps) == 1, got.gaps
    gap = got.gaps[0]
    assert abs(gap.sample - at["late"]) <= NEAR
    assert got.clipped and abs(got.clipped[0].sample - at["loud"]) <= NEAR
    assert got.clipped[-1].sample <= at["loud"] + logged["loud"][1] + NEAR
    quiet = got.silent * len(data) / 2                                     # nothing else is quiet
    assert abs(quiet - (start + silence.length + gap.length)) <= NEAR

    assert silence.frame is None and got.why_no_frames                     # the first run began without sound
    alone = _sound.sound_of(second)
    assert alone.why_no_frames is None
    assert len(alone.gaps) == 1 and 298 <= alone.gaps[0].frame <= 315, alone.gaps
