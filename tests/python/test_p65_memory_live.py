# SPDX-License-Identifier: GPL-3.0-or-later
"""Free memory on the real core: every look is the tone app's own figure, and watching changes nothing in the app."""
from __future__ import annotations

from pathlib import Path

import pytest

from dsp_component import write_component
from libazahar import Emulator, _memuse

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
TONE = REPO / "build" / "testapp-tone.3dsx"
TONE_ELF = REPO / "build" / "testapp-tone.elf"
CONTROL = "pieces=1000\nleak=linear,4096\ncache=65536,8\nhold=vram,65536\n"
STATE_FRAME, LOOKS, EVERY = 100, 60, 60


@pytest.fixture
def tone_files():
    for path in (TONE, TONE_ELF):
        if not path.is_file():
            pytest.skip(f"needs {path}: run make testapp-tone")
    return TONE, TONE_ELF


def _app_figures(emu):
    """The app's own global ``g_mem``: frame, arena, uordblks, fordblks, linear free, VRAM free."""
    raw = emu.memory.read("g_mem", 24)
    return [int.from_bytes(raw[i:i + 4], "little") for i in range(0, 24, 4)]


def _play(emu, state, watched):
    """3,600 frames from ``state``: the samples, the app's log, each look beside the app's figures, the watch."""
    emu.load_state(state)
    watch = _memuse.watch(emu, every=EVERY) if watched else None
    samples, looks = [], []
    for _ in range(LOOKS):
        result = emu.run(EVERY, audio=True)
        samples.append(bytes(memoryview(result.audio)))
        if watched:
            looks.append((_memuse.look(emu), _app_figures(emu)))
    found = None
    if watch is not None:
        found = watch.result
        watch.stop()
    return b"".join(samples), (emu.sd / "tone" / "log.txt").read_bytes(), looks, found


def test_the_figures_are_the_apps_own(tone_files, workdir):
    app, elf = tone_files
    seed = workdir / "seed"
    write_component(seed)
    (seed / "tone").mkdir()
    (seed / "tone" / "control.txt").write_text(CONTROL)
    emu = Emulator(app, workdir / "run", sd_seed=seed, elf=elf)
    try:
        emu.run(STATE_FRAME)
        state = workdir / "at100.state"
        emu.save_state(state)
        plain_samples, plain_log, _, _ = _play(emu, state, False)
        samples, log, looks, found = _play(emu, state, True)
    finally:
        emu.close()
    for use, (_frame, _arena, uordblks, _fordblks, linear_free, vram_free) in looks:
        assert (use.heap.used, use.linear.free, use.vram.free) == (uordblks, linear_free, vram_free)
    assert found.skipped == 0 and found.heap.looks == found.linear.looks == LOOKS + 1
    assert found.heap.last == looks[-1][0].heap.used and found.linear.last == looks[-1][0].linear.used
    assert found.linear.trend == "keeps rising"
    assert found.linear.per_minute / 1024 == pytest.approx(240, rel=0.05)
    assert found.heap.trend == "rose, then flattened"
    assert plain_samples and samples == plain_samples
    assert log == plain_log
