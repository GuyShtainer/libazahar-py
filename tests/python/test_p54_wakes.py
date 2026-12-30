"""Phase 54, the fixes of its review (core patches 0064 and 0065): a timed wait that is woken succeeds with a console's
settings, a card read costs what it read, and no host time enters a file read. Real core lazpy.11 or later with both
patches (``LAZ_CORE``)."""
from __future__ import annotations

import struct

import pytest

from conftest import need_source_app
from libazahar import Emulator
from test_p54_words import TICKS_PER_MS, boot, core_line, peek, places, words

pytestmark = pytest.mark.slow      # boots a lazpy.11 core

# wakes=1, the enum of testapp/source/times.c
(DONE, PHASE, ALL_RC, ONE_RC, ONE, OUT_RC, OUT, NOSLEEP_RC, SHORT, SHORT_GOT, END, END_GOT, FAILED,
 BADOPEN_RC) = range(14)
SUCCESS, TIMEOUT = 0, 0x09401BFE
STILL_OUT = 0xFFFFFFFF


def _ms(ticks):
    return ticks / TICKS_PER_MS


def _wakes(paths, work, **settings):
    need_source_app()
    with boot(paths, work, "wakes=1\n", model="new", **settings) as emu:
        got = words(emu, "wakes", frames=600)["wakes"]
        emu.run(30)                                         # the last open is made after word 0
        return peek(emu, places(emu)["wakes"]) if got else got


@pytest.mark.parametrize("settings, woken", [({"strict": True}, SUCCESS), ({"times": "draw"}, SUCCESS), ({}, TIMEOUT)],
                         ids=["strict", "draw", "no-setting"])
def test_w1_a_timed_wait_that_is_signalled(host_paths, workdir, settings, woken):
    got = _wakes(host_paths, workdir, **settings)
    print([hex(got[at]) for at in (ALL_RC, ONE_RC, OUT_RC, NOSLEEP_RC)], round(_ms(got[ONE]), 2), "ms")
    assert got[FAILED] == 0
    assert (got[ALL_RC], got[ONE_RC]) == (woken, woken), "signalled: all waiters, and one"
    assert 99 < _ms(got[ONE]) < 130, "ended by its signal, not by the wake-up of the wait before it"
    assert (got[OUT_RC], got[NOSLEEP_RC]) == (TIMEOUT, TIMEOUT), "run out, and never asleep"
    assert 4.9 < _ms(got[OUT]) < 20
    # with any settings, also none (patch 0065): a core without it never answers
    assert got[BADOPEN_RC] not in (SUCCESS, STILL_OUT), "an open on no archive comes back, refused"


@pytest.mark.parametrize("settings, woken", [({"strict": True}, SUCCESS), ({"times": "draw"}, SUCCESS), ({}, TIMEOUT)],
                         ids=["same", "draw", "none"])
def test_w2_a_state_saved_inside_a_timed_wait_ends_it_right(host_paths, workdir, settings, woken):
    """Saved with ``strict``; loaded with it, or with no setting, where the wait ends when due with that answer."""
    need_source_app()
    state = workdir / "state"
    with boot(host_paths, workdir / "cut", "wakes=1\n", model="new", strict=True) as emu:
        for _ in range(600):
            emu.run(1)
            found = places(emu)
            if "wakes" in found and peek(emu, found["wakes"])[PHASE] == 1:
                break
        else:
            raise AssertionError("the app never waited")
        emu.run(2)                                          # inside a wait of 100 ms
        assert peek(emu, found["wakes"])[PHASE] == 1
        emu.save_state(state)
    with Emulator(host_paths.app, workdir / "cut" / "run", core=host_paths.core, state=state, **settings) as emu:
        core_line(workdir / "cut")
        emu.run(60)
        got = peek(emu, found["wakes"])
    assert got[DONE] and got[ONE_RC] == woken and got[OUT_RC] == TIMEOUT, [hex(word) for word in got]
    assert 99 < _ms(got[ONE]) < 130


def test_w3_a_card_read_costs_what_it_read(host_paths, workdir):
    got = _wakes(host_paths, workdir, times="sd")
    print({name: round(_ms(got[at]), 3) for name, at in (("short", SHORT), ("end", END))})
    assert (got[SHORT_GOT], got[END_GOT], got[FAILED]) == (10, 0, 0)
    # each asked for 1 MB, which is 105 ms of the card
    assert all(_ms(got[at]) < 1 for at in (SHORT, END))


FILES_BIG = struct.Struct("<5I16s16s2I")    # files_state of testapp-files/source/main.c


def test_w4_a_large_romfs_read_takes_the_same_ticks_twice(host_lib, lazpy_core, files_app, tmp_path):
    cia, elf = files_app
    ticks = []
    for name in ("one", "two", "three"):
        with Emulator(cia, tmp_path / name / "run", core=lazpy_core, elf=elf) as emu:
            core_line(tmp_path / name)
            emu.run(60)
            *_, got, took = FILES_BIG.unpack(emu.memory.read(emu.symbols["g_files"].addr, FILES_BIG.size))
        assert got == 0x10000
        ticks.append(took)
    print(ticks)
    assert len(set(ticks)) == 1, "equal runs, equal to the tick"
