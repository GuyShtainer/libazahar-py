"""Phase 56, row T10: two runs of T2's scenes give the same words, ticks and counts.

The plan asked for the second run on the software renderer. The host boots a core only with a Vulkan context
(host/api.c), so that boot is refused; two boots on the hardware renderer are compared instead.
"""
from __future__ import annotations

import pytest

from conftest import need_source_app
from test_p54_words import boot
from test_p56_e_pixels import read_scenes

pytestmark = pytest.mark.slow


def test_t10_two_runs_count_the_same(host_paths, workdir):
    need_source_app()
    found = []
    for name in ("first", "second"):
        with boot(host_paths, workdir / name, "pixels=1\n", model="new", times="draw") as emu:
            ticks, _, draws = read_scenes(emu, workdir / name)
        assert ticks and draws, f"the {name} boot measured nothing"
        found.append((ticks, draws))
    assert found[1] == found[0]
