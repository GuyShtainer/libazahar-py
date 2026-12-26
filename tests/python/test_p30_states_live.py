"""Row S4 of phase 30 (docs/plans/roadmap-3.md): a save the packer fails is a StateError and leaves no file; the next one
loads.

Needs a dev core (fault switches on): LAZPY_FAULT=pack_fail_once makes its packer (patch 0037) fail one time. A released
core has no switch and the test skips."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import Emulator, StateError

pytestmark = pytest.mark.slow


def test_s4_a_failed_save_is_an_error_and_the_next_one_loads(lazpy_core, host_paths, workdir, monkeypatch):
    if b"LAZPY_FAULT" not in Path(lazpy_core).read_bytes():
        pytest.skip("needs a core with the fault switches on (a dev build)")
    monkeypatch.setenv("LAZPY_FAULT", "pack_fail_once")
    state = workdir / "state"
    with Emulator(host_paths.app, workdir, core=lazpy_core) as emu:
        emu.run(100)
        with pytest.raises(StateError):
            emu.save_state(state)
        assert not state.exists(), "the failed save left a file"
        info = emu.save_state(state)
        emu.run(30)
        emu.load_state(state)
        assert emu.frame_total == info.frame_total
        assert emu.run(30).frames == 30
