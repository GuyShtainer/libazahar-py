"""Phase 56, rows T7 and T8: with ``times="cpu"`` a result that is not ready costs a console's cycles, and only then; a
state saved inside the chained loop, the same state in a second process, single instruction steps and a rewind count
the same ticks. A New console at 268 MHz."""
from __future__ import annotations

import pytest

from conftest import need_source_app
from libazahar import Emulator, Rewind
from test_p54_words import DONE, boot, peek, places, words

pytestmark = pytest.mark.slow

# The words of testapp/source/cycles.c.
NAMES = ("DONE", "PHASE", "PASSES", "MUL_CHAIN", "MUL_APART", "VMLA_CHAIN", "VMLA_APART", "LOAD", "LOCK", "EDGE",
         "LONG")
# Cycles a pass of the chained loops (plan 5.2; eight loads of 3.88), each within 2 %.
CHAINED = {"MUL_CHAIN": 39.0, "VMLA_CHAIN": 59.0, "LOAD": 8 * 3.88, "LOCK": 101.5}
# A once-a-frame handler of the app (16,982 ticks) falls into whichever loop is running then.
HANDLER = 20000


def _cycles(host_paths, work, **settings):
    with boot(host_paths, work, "cycles=1\n", model="new", **settings) as emu:
        got = dict(zip(NAMES, words(emu, "cycles")["cycles"]))
    print(got)
    return got


def test_t7_a_wait_is_charged_only_where_there_is_one(host_paths, workdir):
    need_source_app()
    plain = _cycles(host_paths, workdir / "plain")
    got = _cycles(host_paths, workdir / "cpu", times="cpu")
    passes = got["PASSES"]
    off = {name: got[name] / passes for name, want in CHAINED.items() if abs(got[name] / passes - want) > 0.02 * want}
    assert not off, f"cycles a pass: {off}, wanted {CHAINED}"
    for name in ("MUL_APART", "VMLA_APART"):
        assert abs(got[name] - plain[name]) <= HANDLER, (name, plain[name], got[name])
    # `vmul s0; loop: vadd s1, s0`: the 7 cycles of the first pass, charged on every one (the guide names it)
    assert abs((got["EDGE"] - plain["EDGE"]) - 7 * passes) <= HANDLER, (plain["EDGE"], got["EDGE"])


def _long_loop(emu):
    """Run until the app is inside its long chained loop; the place of the words."""
    for _ in range(600):
        emu.run(1)
        place = places(emu).get("cycles")
        if place and peek(emu, place)[1] == 1:
            return place
    raise AssertionError("the long loop never ran")


def _steps_in(emu, start, want=50):
    """Single steps until ``want`` of them ended inside the loop at ``start`` (after a load another thread may be the one
    that steps first); how many did."""
    inside = 0
    for _ in range(400):
        stop = emu.step(1 if inside else 50)
        if start + 8 <= stop.pc < start + 0x30:
            inside += 1
        if inside >= want:
            break
    return inside


def _finish(emu, place):
    for _ in range(100):
        emu.run(10)
        found = peek(emu, place)
        if found[0] == DONE:
            return found[NAMES.index("LONG")]
    raise AssertionError("the long loop never ended")


def test_t8_a_state_and_single_steps_count_the_same(host_paths, workdir):
    elf = need_source_app()
    state = workdir / "inside.state"
    with boot(host_paths, workdir, "cycles=1\n", model="new", times="cpu", elf=elf) as emu:
        place = _long_loop(emu)
        emu.save_state(state)
        ticks = {"whole": _finish(emu, place)}
        emu.load_state(state)
        ticks["loaded"] = _finish(emu, place)
        emu.load_state(state)
        inside = _steps_in(emu, emu.symbols["mul_chain"].addr)
        assert inside == 50, f"{inside} single steps inside the chained loop"
        ticks["stepped"] = _finish(emu, place)
    with boot(host_paths, workdir / "second", "cycles=1\n", model="new", times="cpu", elf=elf) as emu:
        emu.load_state(state)
        ticks["other process"] = _finish(emu, place)
    print(ticks)
    assert len(set(ticks.values())) == 1, ticks


def test_t8_a_rewind_counts_the_same_with_both_words(host_paths, workdir):
    elf = need_source_app()
    with boot(host_paths, workdir, "cycles=1\n", model="new", times="calls,cpu", elf=elf,
              rewind=Rewind(every=10, keep=200)) as emu:
        place = _long_loop(emu)
        inside = emu.frame_total
        whole = _finish(emu, place)
        emu.back(emu.frame_total - inside)
        assert peek(emu, place)[1] == 1, "not inside the long loop after the rewind"
        again = _finish(emu, place)
    print(whole, again)
    assert whole == again
