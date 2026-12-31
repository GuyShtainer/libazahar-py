"""Phase 56, row T5 at 268 MHz: with ``times="draw"`` a clear (drawing time, and from C3D_FrameEnd to done, the
program's own wait with it) and a 1 MB fill take a console's time, and a cache clean of 4 KB costs what it did on lazpy.11."""
from __future__ import annotations

import pytest

from conftest import need_source_app
from test_p54_words import TICKS_PER_MS, boot, words

pytestmark = pytest.mark.slow

# The words of testapp/source/times.c (GpuWord) and pixels.c (PW_CLEAN4K) used here.
CLEAR, FILL_LINEAR, CLEAN4K, CLEAR_DONE = 4, 10, 2, 39


def check(host_paths, work, clock, clear_ms, done_ticks, fill_ticks, clean_ticks, control="", **settings):
    need_source_app()
    with boot(host_paths, work / "gpu", "gputime=1\n" + control, model="new", times="draw", **settings) as emu:
        gpu = words(emu, "gputime")["gputime"]
    with boot(host_paths, work / "clean", "pixels=1\n" + control, model="new", times="draw", **settings) as emu:
        pixels = words(emu, "pixels")["pixels"]
    clean = pixels[CLEAN4K]
    print(clock, "MHz: clear", gpu[CLEAR], "to done", pixels[CLEAR_DONE], "fill", gpu[FILL_LINEAR], "clean 4 KB", clean)
    assert gpu[CLEAR] == pytest.approx(clear_ms * TICKS_PER_MS, rel=0.15)
    assert pixels[CLEAR_DONE] == pytest.approx(done_ticks, rel=0.15)
    assert gpu[FILL_LINEAR] == pytest.approx(fill_ticks, rel=0.15)
    assert clean == clean_ticks


def test_t5_the_programs_own_wait_at_268(host_paths, workdir):
    check(host_paths, workdir, 268, 0.738, 255025, 124224, 16656)      # console rows; lazpy.11's clean
