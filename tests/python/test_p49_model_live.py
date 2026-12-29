"""The Old 3DS model on the real core (phase 49): an Old boot, its two kinds of state, and the state opened again without
model=. Only testapp boots as Old: an app that uses core 2 would end the worker. The other console's state is never
loaded here (the core dies on it): test_p49_model.py refuses it against a stand-in."""
from __future__ import annotations

import pytest

from libazahar import Emulator, state_model
from libazahar._model import raw_model

pytestmark = pytest.mark.slow

MEMORY_TYPE = 0x1FF80030                # config memory: 2 is the 96 MB application mode of an Old 3DS, 6 of a New one


def test_an_old_boot_and_its_states(host_paths, workdir):
    path = workdir / "st" / "state"
    with Emulator(host_paths.app, workdir / "a", model="old") as emu:
        emu.run(10)
        assert emu.model == "old" and emu.memory.read(MEMORY_TYPE, 1)[0] == 2
        emu.save_state(path)
        raw = emu.save_raw_state()
        assert (state_model(path), raw_model(raw)) == ("old", "old")
        emu.load_raw_state(raw)
    with Emulator(host_paths.app, workdir / "b", state=path) as emu:
        assert emu.model == "old"
        emu.run(10)
        assert emu.memory.read(MEMORY_TYPE, 1)[0] == 2
