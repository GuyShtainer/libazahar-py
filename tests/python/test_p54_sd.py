"""Phase 54, rows C1 to C3: with ``times="sd"`` the SD card takes a console's times, the same ones every run, and a
state saved inside a wait ends it when it was due. Real core lazpy.11 or later (``LAZ_CORE``), four boots."""
from __future__ import annotations

import pytest

from conftest import need_source_app
from libazahar import Emulator
from test_p54_words import TICKS_PER_MS, boot, core_line, peek, places, words

pytestmark = pytest.mark.slow      # boots a lazpy.11 core

pytestmark = pytest.mark.slow

# The model of plan 5.3, in ms. The words of sdtime, by their place (the enum in testapp/source/times.c).
ROWS = {2: ("write 4 KB", 96), 3: ("write 64 KB", 105), 4: ("write 1 MB", 263), 5: ("read 4 KB", 50),
        6: ("read 64 KB", 57), 7: ("read 1 MB", 155), 8: ("open, write 5 KB, close", 96), 9: ("stat", 50)}
PHASE, W0_RC, BADW, BADW_RC, FAILED = 1, 11, 12, 13, 14
WRITING = 1


def _sdtime(paths, work):
    with boot(paths, work, "sdtime=1\n", model="new", times="sd") as emu:
        return words(emu, "sdtime")["sdtime"]


def test_c1_and_c2_each_row_takes_the_models_time_twice(host_paths, workdir):
    need_source_app()
    first = _sdtime(host_paths, workdir / "one")
    print({name: round(first[at] / TICKS_PER_MS, 2) for at, (name, _) in ROWS.items()})
    for at, (name, ms) in ROWS.items():
        assert first[at] / TICKS_PER_MS == pytest.approx(ms, rel=0.05), name
    assert first[W0_RC] == 0, "a write of 0 bytes comes back"
    assert first[BADW_RC] != 0 and first[BADW] / TICKS_PER_MS < 1, "a refused write costs nothing"
    assert first[FAILED] == 0
    assert _sdtime(host_paths, workdir / "two") == first, "two runs are equal to the tick"


def test_c3_a_state_saved_inside_a_write_loads_in_a_new_process(host_paths, workdir):
    need_source_app()
    control = _sdtime(host_paths, workdir / "control")
    state = workdir / "state"
    with boot(host_paths, workdir / "cut", "sdtime=1\n", model="new", times="sd") as emu:
        for _ in range(600):
            emu.run(1)
            found = places(emu)
            if "sdtime" in found and peek(emu, found["sdtime"])[PHASE] == WRITING:
                break
        else:
            raise AssertionError("the app never wrote")
        emu.run(2)                                          # inside a write of 96 ms or more
        assert peek(emu, found["sdtime"])[PHASE] == WRITING
        emu.save_state(state)
    # the same working folder: a state does not carry the SD card's files
    with Emulator(host_paths.app, workdir / "cut" / "run", core=host_paths.core, state=state, times="sd") as emu:
        core_line(workdir / "cut")
        for _ in range(120):
            emu.run(30)
            if peek(emu, found["sdtime"])[0]:
                break
        assert peek(emu, found["sdtime"]) == control
