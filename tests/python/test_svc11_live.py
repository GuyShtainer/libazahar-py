"""E2 (docs/plans/phase-9.md row 904): svc 0x11 (GetProcessorID / GetCurrentProcessorNumber) returns the id of the core
the calling thread runs on: 0 for the probe's main thread (docs/research/p9-design.md, item 4)."""
from __future__ import annotations

import pytest

import p9_probe as pp

pytestmark = pytest.mark.slow


def test_e2_svc11_returns_core_zero(lazpy3_core, probe_app, workdir):
    with pp.boot_probe(probe_app, lazpy3_core, workdir) as emu:
        emu.run(30)
        header = pp.read_ring(emu).header
        pp.note(f"e2 svc11 called={header.svc11_called} frame={header.svc11_frame} value={header.svc11_value}")
        assert header.svc11_called == 1, "the probe never reached its svc 0x11 call"
        assert header.svc11_value == 0
