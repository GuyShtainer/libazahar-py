"""Phase 56, row T10: the scenes of rows T2 to T4 give the same counts and ticks on the software renderer."""
from __future__ import annotations

import pytest

from conftest import need_source_app
from test_p54_words import boot
from test_p56_e_pixels import read_scenes

pytestmark = pytest.mark.slow


def test_t10_the_software_renderer_counts_the_same(host_paths, workdir):
    need_source_app()
    found = {}
    for name, options in (("hardware", None), ("software", {"citra_graphics_api": "Software"})):
        with boot(host_paths, workdir / name, "pixels=1\n", model="new", times="draw", options=options) as emu:
            ticks, _, draws = read_scenes(emu, workdir / name)
        found[name] = (ticks, draws)
    log = (workdir / "software" / "run" / "host.log").read_text(errors="replace")
    assert "Vulkan hw renderer" not in log, "the second boot did not use the software renderer"
    assert found["software"] == found["hardware"]
