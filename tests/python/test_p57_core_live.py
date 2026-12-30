# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, the core's counted debugger hits (patch 0074; rows B1 to B6 of the plan), through azh_past_set and
azh_past_read (azhost.h, the AZH_PAST_* block). The Emulator has no methods for them yet, so two operations are added
to its worker process (p57_ops.py). Each test compares the counting with something the counting does not touch: a run with
nothing listed, the ordinary debugger's stops, or the program's own words."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, List, Tuple

import pytest

import testapp_log as tl
from conftest import need_source_app
from libazahar import Emulator, _abi, _client
from libazahar import elf as elfmod
from libazahar._client import Wait

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
STATUS = ("on", "faults", "hits", "slices", "slice", "core", "tid", "ticks", "why", "stop_hit", "stop_slice",
          "stop_ticks")
HIT = ("number", "kind", "addr", "pc", "tid", "core", "flags", "slice")
SLICE = ("number", "tid", "core", "ticks")


@pytest.fixture(autouse=True)
def _worker_with_past(monkeypatch: pytest.MonkeyPatch) -> None:
    need_source_app(ELF)
    here = Path(__file__).resolve()
    snippet = ("import sys; sys.path[:0] = [sys.argv[2], %r]; import p57_ops; p57_ops.register(); "
               "from libazahar._worker import main; sys.exit(main(int(sys.argv[1])))" % str(here.parent))
    monkeypatch.setattr(_client, "_WORKER_SNIPPET", snippet)


# ------------------------------------------------------------------ helpers

def request(emu: Emulator, op: str, *args: Any) -> Any:
    return emu._client.request(op, args, Wait(total=emu.timeout))[1]


def past(emu: Emulator, op: int = _abi.AZH_PAST_START, hit: int = 0, slice_: int = 0, ticks: int = 0,
         faults: bool = False) -> None:
    request(emu, "past_set", op, hit, slice_, ticks, _abi.AZH_PAST_FAULTS if faults else 0)


def status(emu: Emulator) -> dict:
    return dict(zip(STATUS, request(emu, "past_read", _abi.AZH_PAST_STATUS, 0, 1)[0]))


def hits(emu: Emulator, first: int = 1, max_rows: int = 1024) -> List[dict]:
    rows = request(emu, "past_read", _abi.AZH_PAST_HITS, first, max_rows)
    assert rows is not None, f"hit {first} is no longer kept"
    return [dict(zip(HIT, row)) for row in rows]


def slices(emu: Emulator, first: int, max_rows: int) -> List[dict]:
    rows = request(emu, "past_read", _abi.AZH_PAST_SLICES, first, max_rows)
    assert rows is not None, f"slice {first} is no longer kept"
    return [dict(zip(SLICE, row)) for row in rows]


def sym(name: str) -> int:
    return elfmod.symbols(need_source_app(ELF))[name].addr & ~1


def boot(host_paths: Any, core: Path, folder: Path, frames: int = 115, **control: object) -> Emulator:
    """A fresh boot with the given control keys, ``frames`` frames in."""
    seed = folder / "seed"
    tl.write_control(seed, **control)
    emu = Emulator(host_paths.app, folder / "run", sd_seed=seed, core=core, elf=ELF, exact_watch=True, fixed_ids=True)
    emu.run(frames)
    return emu


def registers(emu: Emulator, tid: Any = None) -> Tuple[Any, ...]:
    r = emu.regs(tid) if tid is not None else emu.regs()
    return (tuple(r.r), r.cpsr)


def word(emu: Emulator, target: str, offset: int = 0) -> int:
    return int.from_bytes(emu.memory.read(sym(target) + offset, 4), "little")


def loop_breakpoints() -> List[int]:
    """In bp_loop: a conditional branch in the middle of a block, a block's first instruction, a store and another
    conditional branch; in bp_thumb a Thumb instruction after its conditional branch, and one of its leaf."""
    loop, thumb = sym("bp_loop"), sym("bp_thumb")
    return [loop + 0x10, loop + 0x14, loop + 0x18, loop + 0x34, thumb + 0xA, thumb - 8 + 4]


def busy_breakpoints() -> List[int]:
    """Hot code with key bp=2: the loop of bp_spin (frame 130), the core-1 thread's busy wait and, in that thread,
    a conditional compare."""
    return [sym("bp_spin") + 0x14, sym("bp_spin") + 0x28, sym("core1_main") + 0x74, sym("core1_main") + 0x44,
            sym("bp_core1") + 4]


# ------------------------------------------------------------------ B1: counting does not disturb

def test_b1_counting_does_not_disturb(host_paths, lazpy_core: Path, workdir: Path):
    seen, run_slices = {}, {}
    for name in ("plain", "counted"):  # both number their slices; only "counted" lists something
        with boot(host_paths, lazpy_core, workdir / name, frames=100, bp=2, watch=1) as emu:
            if name == "counted":
                for address in loop_breakpoints() + busy_breakpoints():
                    emu.breakpoints.add(address)
                emu.watchpoints.add("watch_word", 4, "rw")
                emu.watchpoints.add("g_loop_counter", 4, "w")
                emu.watchpoints.add("g_frame_pub", 4, "rw")
            past(emu)
            frames = []
            for _ in range(70):
                stop = emu.run(1)
                assert stop.stop is None, stop
                frames.append((emu.cycles, [(t.tid, registers(emu, t.tid)) for t in emu.threads()]))
            if name == "counted":
                total = status(emu)["hits"]
                rows = hits(emu, max(1, total - 1023))
                print(f"B1 hits {total} slices {status(emu)['slices']} kinds {sorted({r['kind'] for r in rows})}")
                assert {1, 3} <= {r["kind"] for r in rows} and total > 100000
            seen[name] = frames
            run_slices[name] = slices(emu, 0, status(emu)["slices"])
    cycles = sum(1 for a, b in zip(seen["plain"], seen["counted"]) if a[0] != b[0])
    regs = sum(1 for a, b in zip(seen["plain"], seen["counted"]) if a[1] != b[1])
    print(f"B1 frames 70, cycles differ at {cycles}, registers differ at {regs}, threads {len(seen['plain'][-1][1])}")
    a, b = run_slices["plain"], run_slices["counted"]
    other = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
    print(f"B1 slices {len(a)} and {len(b)}, first different slice {other}")
    assert (cycles, regs) == (0, 0) and a == b, (cycles, regs, other)


# ------------------------------------------------------------------ B2: stop at the N-th hit

def ordinary_stops(emu: Emulator, frames: int) -> List[Tuple[Any, ...]]:
    """Every stop of the next ``frames`` frames: (pc, registers)."""
    seen, end = [], emu.frame_total + frames
    while emu.frame_total < end:
        stop = emu.run(end - emu.frame_total)
        if stop.stopped_by == "breakpoint":
            seen.append((emu.regs().pc, registers(emu)))
    return seen


def test_b2_stop_at_the_nth_hit_is_the_nth_ordinary_stop(host_paths, lazpy_core: Path, workdir: Path):
    listed = loop_breakpoints()
    with boot(host_paths, lazpy_core, workdir / "ordinary", bp=1) as emu:
        for address in listed:
            emu.breakpoints.add(address)
        want = ordinary_stops(emu, 10)
    total = len(want)
    assert total > len(listed) and {pc for pc, _ in want} == set(listed), (total, {hex(p) for p, _ in want})

    with boot(host_paths, lazpy_core, workdir / "count", bp=1) as emu:
        for address in listed:
            emu.breakpoints.add(address)
        past(emu)
        emu.run(10)
        assert status(emu)["hits"] == total
        assert [row["addr"] for row in hits(emu)] == [pc for pc, _ in want]

    first_of = {pc: n for n, (pc, _) in reversed(list(enumerate(want, 1)))}
    for n in sorted({1, total - 1, total, *first_of.values()}):
        with boot(host_paths, lazpy_core, workdir / f"at{n}", bp=1) as emu:
            for address in listed:
                emu.breakpoints.add(address)
            past(emu, hit=n)
            stop = emu.run(10)
            assert stop.stopped_by == "breakpoint", (n, stop)
            now = status(emu)
            assert (now["why"], now["hits"]) == (1, n), (n, now)
            print(f"B2 N={n} pc {emu.regs().pc:#x} r3 {emu.regs().r[3]}")
            assert (emu.regs().pc, registers(emu)) == want[n - 1], n
            if n == total - 1:  # going on from a counted stop reaches the next hit
                past(emu, _abi.AZH_PAST_TARGET, hit=total)
                assert emu.run(5).stopped_by == "breakpoint"
                assert (emu.regs().pc, registers(emu)) == want[total - 1] and status(emu)["hits"] == total


# ------------------------------------------------------------------ B3: a watch stop stands before the write

F = 40                                        # key origin=F (testapp/source/origin.c): the stores are in frame F-4
STM, SECOND_STORE = 0x2B4, 0x2C4              # in origin_frame: `stm r0, {r2, r3}`; the second of three stores
LOAD = 8                                      # in origin_use: `ldr r2, [r2]` of an unmapped address
BAD = 0x000BAD00                              # LAZ_ORIGIN_BAD


def at_breakpoint(host_paths: Any, core: Path, folder: Path, address: int, target: str) -> Tuple[Any, ...]:
    """The reference: the ordinary debugger's first stop at ``address``, (registers, the 8 bytes of ``target``)."""
    with boot(host_paths, core, folder, frames=30, origin=F) as emu:
        emu.breakpoints.add(address)
        stop = emu.run(20)
        assert stop.stopped_by == "breakpoint", stop
        return registers(emu), emu.memory.read(sym(target), 8)


@pytest.mark.parametrize("target,size,hit,offset,total", [
    ("origin_pair", 8, 1, STM, 1),            # one instruction over two watched words is one hit
    ("origin_thrice", 4, 2, SECOND_STORE, 3),
])
def test_b3_a_watch_stop_stands_before_the_write(host_paths, lazpy_core: Path, workdir: Path,
                                                 target: str, size: int, hit: int, offset: int, total: int):
    address = sym("origin_frame") + offset
    want_regs, before = at_breakpoint(host_paths, lazpy_core, workdir / "ref", address, target)
    with boot(host_paths, lazpy_core, workdir / "count", frames=30, origin=F) as emu:
        emu.watchpoints.add(target, size, "w")
        past(emu, hit=hit)
        stop = emu.run(20)
        assert stop.stopped_by == "watchpoint", stop
        row = hits(emu, hit)[0]
        now = emu.memory.read(sym(target), 8)
        print(f"B3 {target} N={hit} pc {row['pc']:#x} memory {now.hex()} before {before.hex()} flags {row['flags']}")
        assert (status(emu)["hits"], row["kind"], row["pc"], row["flags"]) == (hit, 3, address, 1), row
        assert (registers(emu), now) == (want_regs, before)
        past(emu, _abi.AZH_PAST_TARGET)       # no target any more: go on
        assert emu.run(1).stop is None
        after = emu.memory.read(sym(target), 8)
        print(f"B3 {target} going on: {after.hex()} hits {status(emu)['hits']}")
        assert status(emu)["hits"] == total
        if target == "origin_pair":
            pair = [int.from_bytes(after[i:i + 4], "little") for i in (0, 4)]
            assert pair[0] >> 16 == 0x4444 and pair[1] >> 16 == 0x5555, pair
        else:  # the value before is f; the two stores that run now leave f+2
            assert int.from_bytes(after[:4], "little") == int.from_bytes(before[:4], "little") + 2


# ------------------------------------------------------------------ B4: hits on two cores are in order

def test_b4_hits_on_two_cores_are_in_order(host_paths, lazpy_core: Path, workdir: Path):
    listed = [sym("bp_core1") + 4, sym("hooks_frame")]

    def stops(emu: Emulator, frames: int) -> List[Tuple[Any, ...]]:
        seen, end = [], emu.frame_total + frames
        while emu.frame_total < end:
            stop = emu.run(end - emu.frame_total)
            if stop.stopped_by == "breakpoint":
                seen.append((stop.stop.pc, stop.stop.tid, emu.frame_total, registers(emu)))
        return seen

    def fresh(name: str) -> Emulator:
        emu = boot(host_paths, lazpy_core, workdir / name, frames=135, bp=2)
        for address in listed:
            emu.breakpoints.add(address)
        return emu

    with fresh("ordinary") as emu:
        want = stops(emu, 30)
    last = max(n for n, row in enumerate(want, 1) if row[0] == listed[0])
    assert last < len(want), "the run must end behind the last core-1 hit"

    with fresh("count") as emu:
        past(emu)
        emu.run(30)
        rows = hits(emu)
        assert [(r["addr"], r["tid"]) for r in rows] == [(row[0], row[1]) for row in want]
        cores = {r["addr"]: r["core"] for r in rows}
        assert [cores[a] for a in listed] == [1, 0], cores

    for n in (last, last + 1):
        with fresh(f"at{n}") as emu:
            past(emu, hit=n)
            stop = emu.run(30)
            assert stop.stopped_by == "breakpoint", (n, stop)
            row = hits(emu, n)[0]
            print(f"B4 N={n} of {len(want)} core {row['core']} tid {row['tid']} frame {emu.frame_total}")
            assert (stop.stop.pc, stop.stop.tid, emu.frame_total, registers(emu)) == want[n - 1], n
            assert (status(emu)["hits"], row["core"]) == (n, cores[stop.stop.pc]), row


# ------------------------------------------------------------------ B5: the exact pc of an unmapped access

def test_b5_an_unmapped_access_is_a_hit_with_its_own_pc(host_paths, lazpy_core: Path, workdir: Path):
    address = sym("origin_use") + LOAD
    with boot(host_paths, lazpy_core, workdir, frames=30, origin=F) as emu:
        past(emu, hit=1, faults=True)
        stop = emu.run(20)
        assert stop.stop is not None, stop
        row, r = hits(emu)[0], emu.regs()
        print(f"B5 kind {row['kind']} addr {row['addr']:#x} pc {row['pc']:#x} stands at {r.pc:#x} r2 {r.r[2]:#x}")
        assert (row["kind"], row["addr"], row["pc"], row["flags"]) == (4, BAD, address, 1), row
        assert (r.pc, r.r[2]) == (address, BAD)   # before the load: its address register still holds the address


# ------------------------------------------------------------------ B6: stop in a slice, after a budget of ticks
# A slice ends in a system call, whose ticks come in one step (about half of the long slices here): a budget that falls
# in it stops at the slice's end. The place asked for lies in front of it.

def test_b6_a_slice_stops_after_its_budget(host_paths, lazpy_core: Path, workdir: Path):
    def fresh(name: str) -> Emulator:
        return boot(host_paths, lazpy_core, workdir / name, frames=30, origin=F)

    with fresh("count") as emu:
        main = min(t.tid for t in emu.threads())
        past(emu)
        emu.run(F - 1 - emu.frame_total)
        count = status(emu)["slices"]
        picked = [s for s in slices(emu, 0, count) if s["tid"] == main and s["ticks"] > 20000][-1]
        print(f"B6 {count} slices, picked slice {picked['number']} of thread {main}, {picked['ticks']} ticks")

    with fresh("stop") as emu:
        target = picked["ticks"] // 2  # a place inside the slice; asked for 2,000 ticks in front of it
        past(emu, slice_=picked["number"], ticks=target - 2000)
        stop = emu.run(F - 1 - emu.frame_total)
        assert stop.stop is not None, stop
        now, row = status(emu), slices(emu, picked["number"], 1)[0]
        early = target - row["ticks"]
        print(f"B6 stopped in slice {now['slice']} thread {row['tid']} after {row['ticks']} ticks, {early} early of {target}")
        assert (now["why"], now["slice"], row["tid"], stop.stop.tid) == (2, picked["number"], main, main), now
        assert 0 < early <= 2000, early
