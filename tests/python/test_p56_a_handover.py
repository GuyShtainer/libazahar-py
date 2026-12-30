"""Phase 56, row T6: with ``times="calls"`` four system calls cost a console's ticks and a sleep with every thread
asleep ends when it did. Two boots of a New console at 268 MHz."""
from __future__ import annotations

import pytest

from conftest import need_source_app
from test_p54_words import boot, words

pytestmark = pytest.mark.slow

# The words of testapp/source/handover.c.
NAMES = ("DONE", "TICK_PAIR", "SLEEP0", "SIGNAL", "WAIT", "TRIPS0", "TRIPS1", "SLEEP", "END", "FAILED")
CALLS = 1000
# Ticks of one call: what it cost, what it costs (plan 5.1). A tick_pair holds one GetSystemTick.
COSTS = {"TICK_PAIR": (340, 189, 1), "SLEEP0": (946, 756, CALLS), "SIGNAL": (3285, 1984, CALLS),
         "WAIT": (4005, 2420, CALLS)}
# Ticks of the 200 round trips with `calls`, wide: they are guest ticks, and without the word both are above the bound
# (measured 2.94M and 28.4M without it, 1.79M and 13.9M with it).
TRIPS = {"TRIPS0": (1_300_000, 2_300_000), "TRIPS1": (9_000_000, 20_000_000)}


def _handover(host_paths, work, **settings):
    with boot(host_paths, work, "handover=1\n", model="new", **settings) as emu:
        got = dict(zip(NAMES, words(emu, "handover")["handover"]))
    print(got)
    assert got["FAILED"] == 0
    return got


def test_t6_the_four_call_costs(host_paths, workdir):
    need_source_app()
    plain = _handover(host_paths, workdir / "plain")
    got = _handover(host_paths, workdir / "calls", times="calls")
    saved = {name: (plain[name] - got[name]) / count for name, (_, _, count) in COSTS.items()}
    off = {name: (saved[name], old - new) for name, (old, new, _) in COSTS.items()
           if abs(saved[name] - (old - new)) > 0.01 * new}
    assert not off, f"ticks saved a call, (got, wanted): {off}"
    trips = {name: got[name] for name, (low, high) in TRIPS.items() if not low <= got[name] <= high}
    assert not trips, f"ticks of the round trips: {trips}, wanted {TRIPS}"
    # the sleep itself ends at the same tick: what is left of the difference is the two cheaper calls around it
    cheaper = sum(COSTS[name][0] - COSTS[name][1] for name in ("TICK_PAIR", "SLEEP0"))
    assert abs((plain["SLEEP"] - got["SLEEP"]) - cheaper) <= 200, (plain["SLEEP"], got["SLEEP"])
