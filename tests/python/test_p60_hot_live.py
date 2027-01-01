# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 60, time by function (patch 0078), through the host's own calls (``emu.hot`` comes later). The app is testapp's
scene ``hot=1``: every function of it has a number of guest ticks per call that was worked out by hand.

Needs LAZ_CORE (the core under test) and build/testapp.3dsx with its ELF. LAZ_P60_PREHOT is the core before patch 0078
(C6); LAZ_P60_RUN is the folder the runs are made in. A core built with faults turns a test red per fault named in
LAZPY_FAULT: hot_late, hot_seen (H1), hot_front (H4: the run does not end), hot_tick (C5), hot_always (C6),
hot_forget (load and reset), hot_hold (going back), hot_no_outside (rows and busy), hot_unscaled (speedup)."""
from __future__ import annotations

import ctypes
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

import testapp_log
import libazahar._client as _client
from libazahar import Emulator, HostError, NeedsLazpyCore, _abi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_p57_core_live import hits, past, status  # noqa: E402
from test_p60_core_live import BUILD, CORE, _boot, _everything, _lines, pytestmark, runs  # noqa: E402,F401

# hand values: guest ticks of one call (hot_c: of one call, on the second thread), worked out before the first run
PER_CALL = {"hot_leaf": 16_000 * 3, "hot_a": 12_005, "hot_b": 72_005, "hot_chain": 61, "hot_c": 14_023}
BP_CORE1_PER_CALL = 7
B_PASSES = 12_000                      # passes of hot_b's loop in one frame: its first instruction is conditional

_OP = """
def _hot_install():
    import ctypes, sys
    sys.path.insert(0, %r)
    import p57_ops
    from libazahar import _abi, _host, _worker

    def hot(lib, args):
        if args[0] == "op":
            return _host.call(lib, "azh_hot", args[1])
        first, room = args[1], args[2]
        rows, info = (_abi.HotRow * room)(), _abi.HotInfo()
        count = _host.call(lib, "azh_hot_read", first, rows, room, ctypes.byref(info))
        said = [(r.block, r.thread, r.core, r.ticks) for r in rows[:count]]
        return said, (info.total, info.rows, info.on, info.held)

    p57_ops.register()
    _worker._OPS["hot_test"] = hot


_hot_install()
""" % str(Path(__file__).resolve().parent)
_HEAD = "import sys\nsys.path.insert(0, sys.argv[2])\n"

Row = Tuple[int, int, int, int]        # block, thread, core, ticks


@pytest.fixture(autouse=True)
def _worker_with_hot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_client, "_WORKER_SNIPPET", _HEAD + _OP + _client._WORKER_SNIPPET)


def _hot(emu: Emulator, op: int) -> None:
    emu._client.request("hot_test", ("op", op), _client.Wait(total=30.0))


def _table(emu: Emulator, page: int = 4096) -> Tuple[List[Row], Dict[str, int]]:
    """Every row, read in pages of ``page``, and the info."""
    rows: List[Row] = []
    while True:
        _, (got, info) = emu._client.request("hot_test", ("read", len(rows), page), _client.Wait(total=30.0))
        rows += got
        if len(got) < page:
            return rows, dict(zip(("total", "rows", "on", "held"), info))


def _inside(emu: Emulator, rows: List[Row], name: str) -> List[Row]:
    symbol = emu.symbols[name]
    start = symbol.addr & ~1
    assert symbol.size > 0, name
    return [row for row in rows if start <= row[0] < start + symbol.size]


def _ticks(emu: Emulator, rows: List[Row], name: str) -> int:
    return sum(row[3] for row in _inside(emu, rows, name))


def _calls(emu: Emulator) -> Tuple[int, int]:
    """The app's own counts: frames of work started, and calls of hot_c that have returned."""
    said = [line for line in _lines(emu, "words name=hot ")]
    assert said, "the scene did not start"
    at = int(said[-1].split("addr=")[1].split()[0], 16)
    words = [int.from_bytes(emu.memory.read(at + 4 * i, 4), "little") for i in range(5)]
    assert words[0] == 0x600D0054 and words[3:] == [4000, 2000], words
    return words[1], words[2]


def _want(main_calls: int, second_calls: int) -> Dict[str, int]:
    return {name: each * (second_calls if name == "hot_c" else main_calls) for name, each in PER_CALL.items()}


def _got(emu: Emulator, rows: List[Row]) -> Dict[str, int]:
    return {name: _ticks(emu, rows, name) for name in PER_CALL}


def _run(emu: Emulator, frames: int) -> None:
    result = emu.run(frames)
    assert result.stopped_by == "frames", result


# ---- H1 ----
def test_h1_every_tick_to_its_function_and_thread(runs: Path) -> None:
    with _boot("testapp", runs / "h1", {"hot": 1}) as emu:
        _run(emu, 60)
        rows, info = _table(emu)
        assert rows == [] and info == {"total": 0, "rows": 0, "on": 0, "held": 0}, info
        before = _calls(emu)
        _hot(emu, _abi.AZH_HOT_START)
        _run(emu, 300)
        after = _calls(emu)
        rows, info = _table(emu)
        paged, _ = _table(emu, page=7)
        got = _got(emu, rows)
        threads = {name: {(r[1], r[2]) for r in _inside(emu, rows, name)} for name in PER_CALL}
        _hot(emu, _abi.AZH_HOT_STOP)
        _run(emu, 10)
        stopped, off = _table(emu)
        _hot(emu, _abi.AZH_HOT_CLEAR)
        cleared, none = _table(emu)
        _hot(emu, _abi.AZH_HOT_START)
        _run(emu, 5)
        again_calls = _calls(emu)
        again, _ = _table(emu)
        again_got = _got(emu, again)
    calls = (after[0] - before[0], after[1] - before[1])
    print("H1", calls, got, info, "want", _want(*calls), threads)
    assert calls == (300, 300)
    assert got == _want(*calls)
    assert sum(r[3] for r in rows) <= info["total"] and info["rows"] == len(rows) and info["on"] == 1
    assert paged == rows and len({(r[0], r[1], r[2]) for r in rows}) == len(rows)
    main, second = threads["hot_a"], threads["hot_c"]
    assert len(main) == 1 and len(second) == 1 and main != second, threads
    assert threads["hot_leaf"] == threads["hot_b"] == threads["hot_chain"] == main
    assert {core for _, core in main | second} == {0}
    assert stopped == rows and off == dict(info, on=0)
    assert cleared == [] and none == {"total": 0, "rows": 0, "on": 0, "held": 0}
    assert again_got == _want(5, 5) and again_calls[0] - after[0] == 15


def test_h1_the_interpreter_is_refused(runs: Path) -> None:
    with _boot("testapp", runs / "interp", {"hot": 1}, options={"citra_use_cpu_jit": "disabled"}) as emu:
        with pytest.raises(HostError, match="interpreter"):
            _hot(emu, _abi.AZH_HOT_START)
        rows, info = _table(emu)
    assert rows == [] and info["on"] == 0


# ---- a second processor core ----
def test_two_cores_each_books_its_own(runs: Path) -> None:
    with _boot("testapp", runs / "cores", {"hot": 1, "bp": 2}, fixed_ids=True) as emu:
        _run(emu, 135)
        first = emu.memory.read("g_core1_calls", 4)
        _hot(emu, _abi.AZH_HOT_START)
        _run(emu, 100)
        calls = int.from_bytes(emu.memory.read("g_core1_calls", 4), "little") - int.from_bytes(first, "little")
        rows, info = _table(emu)
        other = _inside(emu, rows, "bp_core1") + _inside(emu, rows, "core1_main")
        ticks = _ticks(emu, rows, "bp_core1")
        hot_rows = [r for name in PER_CALL for r in _inside(emu, rows, name)]
    print("2C calls", calls, "bp_core1", ticks, {(r[1], r[2]) for r in other}, info)
    assert calls == 10 and ticks == BP_CORE1_PER_CALL * calls
    assert {r[2] for r in other} == {1} and len({r[1] for r in other}) == 1
    assert {r[2] for r in hot_rows} == {0} and {r[1] for r in other}.isdisjoint(r[1] for r in hot_rows)
    assert sum(r[3] for r in rows) <= info["total"]


# ---- load, reset, going back ----
def test_a_load_and_a_reset_keep_counting(runs: Path) -> None:
    state = runs / "keep.state"
    with _boot("testapp", runs / "keep", {"hot": 1}, fixed_ids=True) as emu:
        _run(emu, 60)
        start = _calls(emu)
        _hot(emu, _abi.AZH_HOT_START)
        _run(emu, 100)
        saved = _calls(emu)
        emu.save_state(state)
        _run(emu, 50)
        gone = _calls(emu)
        before, info = _table(emu)
        emu.load_state(state)
        loaded, after_load = _table(emu)
        _run(emu, 50)
        replayed = _calls(emu)
        rows, _ = _table(emu)
        after_run = _got(emu, rows)
        emu.reset()
        kept, _ = _table(emu)
        kept_got = _got(emu, kept)
        _run(emu, 90)
        fresh = _calls(emu)
        rows, last = _table(emu)
        after_reset = _got(emu, rows)
    main = (gone[0] - start[0]) + (replayed[0] - saved[0])
    second = (gone[1] - start[1]) + (replayed[1] - saved[1])
    print("KEEP", main, second, fresh, after_run, after_reset)
    assert loaded == before and after_load == info
    assert main == 200 and after_run == _want(main, second)
    assert kept_got == after_run
    assert fresh[0] > 0 and after_reset == _want(main + fresh[0], second + fresh[1])
    assert last["on"] == 1 and sum(r[3] for r in rows) <= last["total"]


def test_frames_run_again_are_not_counted_twice(runs: Path) -> None:
    """What going back does to the table: hold, load, run the same frames, resume (``emu.back`` does it later)."""
    state = runs / "back.state"
    with _boot("testapp", runs / "back", {"hot": 1}, fixed_ids=True) as emu:
        _run(emu, 60)
        start = _calls(emu)
        _hot(emu, _abi.AZH_HOT_START)
        emu.save_state(state)
        _run(emu, 50)
        there = _calls(emu)
        before, info = _table(emu)
        _hot(emu, _abi.AZH_HOT_HOLD)
        emu.load_state(state)
        _run(emu, 30)
        held, held_info = _table(emu)
        _hot(emu, _abi.AZH_HOT_RESUME)
        resumed_from = _calls(emu)
        _run(emu, 10)
        end = _calls(emu)
        rows, _ = _table(emu)
        got = _got(emu, rows)
    assert held == before and held_info == dict(info, held=1)
    want = _want(there[0] - start[0] + end[0] - resumed_from[0], there[1] - start[1] + end[1] - resumed_from[1])
    print("BACK", got, want)
    assert got == want and there[0] - start[0] == 50 and end[0] - resumed_from[0] == 10


# ---- together with the other probes ----
def _busy(emu: Emulator, frames: int) -> None:
    for _ in range(frames // 10):
        _run(emu, 10)


def test_h4_with_a_counted_breakpoint_cover_an_exact_watch_and_calls(runs: Path) -> None:
    said: Dict[str, Dict[str, Any]] = {}
    for name, probes, hot in (("probes", True, False), ("hot", False, True), ("all", True, True)):
        with _boot("testapp", runs / "h4", {"hot": 1}, fixed_ids=True, exact_watch=True) as emu:
            _run(emu, 100)
            start = _calls(emu)
            block = (emu.symbols["hot_b"].addr & ~1) + 0x10
            if probes:
                word = int(_lines(emu, "words name=hot ")[-1].split("addr=")[1].split()[0], 16) + 8
                emu.breakpoints.add(block)
                emu.watchpoints.add(word, 4, "w")
                past(emu)
                emu.cover.start()
                emu.calls.watch()
            if hot:
                _hot(emu, _abi.AZH_HOT_START)
            _busy(emu, 70)
            end = _calls(emu)
            one: Dict[str, Any] = {"frames": end[0] - start[0], "cycles": emu.cycles}
            if probes:
                one["hits"] = status(emu)["hits"]
                one["at_block"] = sum(1 for h in hits(emu, one["hits"] - 1000 + 1, 1000) if h["addr"] == block)
                one["ran"] = sorted(n for n in emu.cover.functions() if n.startswith("hot_"))
                one["svcs"] = len(emu.calls.last(20))
            if hot:
                rows, info = _table(emu)
                one["got"], one["want"] = _got(emu, rows), _want(end[0] - start[0], end[1] - start[1])
                one["sum"] = (sum(r[3] for r in rows), info["total"])
            said[name] = one
    print("H4", said)
    assert said["all"]["frames"] == said["hot"]["frames"] == said["probes"]["frames"] == 70
    assert said["probes"]["hits"] == 70 * (B_PASSES + 1)
    for key in ("hits", "at_block", "ran", "svcs"):
        assert said["all"][key] == said["probes"][key], key
    assert said["all"]["got"] == said["hot"]["got"] == said["all"]["want"]
    assert said["all"]["sum"][0] <= said["all"]["sum"][1]


def test_an_ordinary_breakpoint_on_a_conditional_block_stops_and_the_sums_hold(runs: Path) -> None:
    with _boot("testapp", runs / "stop", {"hot": 1}, fixed_ids=True) as emu:
        _run(emu, 60)
        start = _calls(emu)
        block = (emu.symbols["hot_b"].addr & ~1) + 0x10
        _hot(emu, _abi.AZH_HOT_START)
        emu.breakpoints.add(block)
        stops = 0
        while stops < 40:
            result = emu.run(5)
            assert result.stopped_by == "breakpoint" and result.stop.pc == block, result
            stops += 1
        emu.breakpoints.clear()
        for _ in range(3):                             # the stopped frame ends first
            _run(emu, 10)
        end = _calls(emu)
        rows, info = _table(emu)
        got = _got(emu, rows)
    print("STOP", stops, got, _want(end[0] - start[0], end[1] - start[1]))
    assert got == _want(end[0] - start[0], end[1] - start[1]) and sum(r[3] for r in rows) <= info["total"]


# ---- C5: probes move nothing ----
def _frame(emu: Emulator) -> Tuple[Any, ...]:
    end = emu.symbols["__end__"].addr
    return (emu.cycles, hashlib.sha256(emu.memory.read(0x00100000, end - 0x00100000)).hexdigest(),
            repr(emu.threads()))


@pytest.mark.parametrize("scene", [{"hot": 1}, {"draw": "3d"}], ids=["hot", "3d"])
def test_c5_probes_move_nothing(runs: Path, scene: Dict[str, object]) -> None:
    said: Dict[str, Tuple[List[Any], Dict[str, Any], List[Row]]] = {}
    for name in ("off", "dropped", "probe", "again"):
        with _boot("testapp", runs / "c5", scene, fixed_ids=True) as emu:
            _run(emu, 60)
            if name == "dropped":
                emu.cover.start()                      # drops the translated code and adds none
            elif name != "off":
                _hot(emu, _abi.AZH_HOT_START)
            frames = []
            for _ in range(300):
                _run(emu, 1)
                frames.append(_frame(emu))
            rows = _table(emu)[0]
            said[name] = (frames, _everything(emu, runs / f"c5-{name}.state"), rows)

    def first_other(a: str, b: str) -> int:
        return next((i for i, (x, y) in enumerate(zip(said[a][0], said[b][0])) if x != y), -1)

    print("C5", scene, "first frame that differs: off/dropped", first_other("off", "dropped"),
          "dropped/probe", first_other("dropped", "probe"), "probe/again", first_other("probe", "again"),
          "rows", len(said["probe"][2]), "cycles", said["probe"][0][-1][0])
    if said["probe"][1] != said["dropped"][1] or said["again"][1] != said["probe"][1]:
        kept = Path(tempfile.mkdtemp(prefix="p60-c5-kept-"))       # a state that differs: the bytes can be listed
        for name in said:
            shutil.copy(runs / f"c5-{name}.state", kept)
        print("C5 the states differ, kept in", kept)
    assert first_other("dropped", "probe") == -1 and said["probe"][1] == said["dropped"][1]
    assert first_other("probe", "again") == -1 and said["again"][2] == said["probe"][2] != []
    assert said["off"][2] == said["dropped"][2] == []


# ---- C6: not used is not there ----
def test_c6_hot_not_used_is_not_there(runs: Path) -> None:
    base = os.environ.get("LAZ_P60_PREHOT", "")
    if not base:
        pytest.skip("needs LAZ_P60_PREHOT, the core before patch 0078")
    said = []
    for core in (base, base, CORE):
        with _boot("testapp", runs / "c6hot", {"draw": "3d"}, core=core, fixed_ids=True) as emu:
            _run(emu, 300)
            said.append(_everything(emu, runs / "c6hot.state"))
            if len(said) < 3:
                with pytest.raises(NeedsLazpyCore):
                    _table(emu)
            else:
                assert _table(emu) == ([], {"total": 0, "rows": 0, "on": 0, "held": 0})
    print("C6hot", said)
    assert said[0] == said[1] == said[2]


# ---- the rows against emu.busy ----
def _busy_and_spots(emu: Emulator, frames: int) -> Tuple[List[int], List[Any]]:
    """The busy ticks of each core over ``frames`` counted frames, and the table's spots."""
    before = emu.busy
    emu.hot.start()
    _run(emu, frames)
    emu.hot.stop()
    after = emu.busy
    return [b - a for a, b in zip(before, after)], emu.hot.spots()


def test_the_rows_and_not_booked_add_up_to_busy(runs: Path) -> None:
    with _boot("testapp", runs / "busy", {"hot": 1}, fixed_ids=True) as emu:
        _run(emu, 100)
        busy, found = _busy_and_spots(emu, 300)
        table = emu.hot.table()
    ticks = sum(spot.ticks for spot in found)
    print("BUSY", busy, ticks, found[-1])
    assert found[-1].function == "(not booked)" and found[-1].core == found[-1].thread == -1
    assert found[-1].ticks > 0.01 * ticks, "the scene makes no system calls worth the name"
    assert abs(ticks - sum(busy)) <= 0.003 * sum(busy), (busy, ticks)
    assert "(not booked)" in table and "-1" not in table


def test_with_speedup_the_shares_are_of_the_clock(runs: Path) -> None:
    with _boot("testapp", runs / "fast", {"fast": 1, "load": 5000}, speedup=True, fixed_ids=True) as emu:
        _run(emu, 60)
        busy, found = _busy_and_spots(emu, 120)
    share = {core: sum(spot.share for spot in found if spot.core == core) for core in {s.core for s in found} - {-1}}
    ticks = sum(spot.ticks for spot in found)
    print("SPEEDUP", busy, ticks, share)
    assert 0.7 < share[0] and all(part <= 1.01 for part in share.values()), share
    assert abs(ticks - sum(busy)) <= 0.01 * sum(busy), (busy, ticks)


def test_the_command_reads_the_counts_of_an_app_that_ended(runs: Path) -> None:
    seed = runs / "ends-seed"
    testapp_log.write_control(seed, exit_at=100)
    done = subprocess.run(
        [sys.executable, "-m", "libazahar", "hot", str(BUILD / "testapp.3dsx"), "--elf", str(BUILD / "testapp.elf"),
         "--sd-seed", str(seed), "--skip", "30", "--frames", "200"],
        capture_output=True, text=True, timeout=600, env=dict(os.environ, LAZ_CORE=CORE))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "the app ended while the frames were counted" in done.stdout and "not speed on a real 3DS" in done.stdout
