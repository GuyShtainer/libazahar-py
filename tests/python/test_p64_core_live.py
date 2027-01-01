# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 64, the core and host half: 64-bit atomics at an address that does not divide by 8 (patch 0081), the stop before
a chosen system call (0082) and which ARM instructions ran (0083): rows C1 to C5 and C7 of the phase plan, through the host's
own calls (the public methods come later). Our own test app only; no window, no sound, one copy at a time.

Needs LAZ_CORE (the core under test) and build/testapp.3dsx with its ELF. LAZ_P64_RUN is the folder the runs are made
in. LAZ_P64_STATES keeps the states made 5 frames before a scene starts (made once per core and app, with their recipe),
so later runs load them instead of booting up to there. A core built with faults turns a test red per fault named in
LAZPY_FAULT: align_all, align_cas (C1, the worker dies), align_norestore (C2, C3), align_cond (C3), call_pc,
call_nopass (C4), ran_every (C5)."""
from __future__ import annotations

import ctypes
import hashlib
import os
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

import libazahar._client as _client
from libazahar import ArgumentError, Emulator, RunResult, _abi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_p60_core_live import BUILD, CORE, _boot, _lines, pytestmark, runs  # noqa: E402,F401

SCENE = 60                              # the frame the app's scene starts at
MARKER = 0x5AFE5AFE                     # testapp/source/align.h ALIGN_MARKER
STOP_ON = {"citra_lazpy_align_stop": "on"}
LDREXD = (0x0FF00FFF, 0x01B00F9F)       # mask and bits of the two ARM words
STREXD = (0x0FF00FF0, 0x01A00F90)
PTM_BATTERY = 0x00070000                # the command word of PTMU_GetBatteryLevel
CMDBUF = 0x1FF82080                     # the main thread's command buffer (its first TLS block + 0x80)
# align_cond by hand (testapp/source/align.c): push, mov, add, cmp, beq, addeq, ldrexdeq, ldrexdne, clrex, pop, bx.
# The three with a condition of their own (not a branch) are left out of the table.
COND_SURE = {0, 4, 8, 12, 16, 32, 36, 40}
COND_BYTES = 44

# the worker operation of this test: the host's new calls, which no Emulator method reaches yet
_OP = """
def _p64_install():
    import ctypes, faulthandler, os
    from libazahar import _abi, _host, _worker

    if os.environ.get("LAZPY_FAULT"):       # a planted fault may crash the worker: no crash window
        faulthandler.enable()
        here = ctypes.CDLL(None) if os.name != "nt" else None
        if here is not None:
            here.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
            for number in (4, 5, 6, 10, 11):
                here.signal(number, ctypes.cast(here._exit, ctypes.c_void_p))

    def p64(lib, args):
        what = args[0]
        if what == "align":
            info = _abi.AlignInfo()
            _host.call(lib, "azh_align", ctypes.byref(info))
            return {name: getattr(info, name) for name, _ in info._fields_}
        if what == "call":
            return _host.call(lib, "azh_break_call", *args[1:])
        if what == "ran":
            return _host.call(lib, "azh_cover_ran_watch", *args[1:])
        if what == "read":
            out = (ctypes.c_uint8 * args[1])()
            count = _host.call(lib, "azh_cover_ran_read", out, args[1])
            return bytes(out[:count])
        raise ValueError(what)

    _worker._OPS["p64"] = p64


_p64_install()
"""
_HEAD = "import sys\nsys.path.insert(0, sys.argv[2])\n"


@pytest.fixture(autouse=True)
def _worker_with_p64(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_client, "_WORKER_SNIPPET", _HEAD + _OP + _client._WORKER_SNIPPET)


def _host(emu: Emulator, *args: Any) -> Any:
    _, said = emu._client.request("p64", args, _client.Wait(total=30.0))
    return said


def _stop_at(emu: Emulator, kind: int, number: int, port: str = "") -> None:
    assert _host(emu, "call", _abi.AZH_DBG_ADD, kind, number, port.encode("ascii")) == 0


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def _at_scene(emu: Emulator, keys: Dict[str, object], work: Path) -> None:
    """Stand 5 frames before the scene: load the kept state of these keys, core and app, or walk there and keep it."""
    folder = Path(os.environ.get("LAZ_P64_STATES") or work.parent / "states")
    folder.mkdir(parents=True, exist_ok=True)
    told = " ".join(f"{key}={value}" for key, value in sorted(keys.items()))
    app, core = _hash(BUILD / "testapp.3dsx"), _hash(Path(CORE))
    name = f"{hashlib.sha256(told.encode()).hexdigest()[:8]}-{core}-{app}"
    state = folder / f"{name}.state"
    if state.is_file():
        emu.load_state(state)
        return
    _run(emu, SCENE - 5)
    emu.save_state(state)
    (folder / f"{name}.txt").write_text(
        f"testapp.3dsx {app}, core {core}; control lines: {told}; boot, {SCENE - 5} frames with no input, save_state\n")


def _run(emu: Emulator, frames: int) -> None:
    result = emu.run(frames)
    assert result.stopped_by == "frames", result


def _words(emu: Emulator) -> Dict[str, int]:
    said = _lines(emu, "words name=align ")
    assert said, "the scene did not start"
    at = int(said[-1].split("addr=")[1].split()[0], 16)
    names = ("done", "ld", "st", "add", "status", "add_low", "add_high", "runs")
    return dict(zip(names, struct.unpack("<8I", emu.memory.read(at, 32))))


def _find(emu: Emulator, function: str, pattern: Tuple[int, int]) -> int:
    """The address of the first instruction of ``function`` that matches."""
    symbol = emu.symbols[function]
    code = emu.memory.read(symbol.addr, symbol.size)
    for at, (word,) in enumerate(struct.iter_unpack("<I", code)):
        if word & pattern[0] == pattern[1]:
            return symbol.addr + 4 * at
    raise AssertionError(f"no such instruction in {function}")


def _abort(emu: Emulator, result: RunResult, pc: int, address: int, what: str) -> None:
    text = f"data abort: 64-bit {what} at 0x{address:08X}: alignment fault (FSR 1)"
    assert result.stopped_by == "app_crashed", result
    crash = [event for event in result.events if event.kind == "crash"]
    assert [(e.detail, e.pc) for e in crash] == [(text, pc)], result.events


# ---- C1: off, counted, and nothing else counts ----
def test_c1_the_stop_off_counts_and_the_app_lives(runs: Path) -> None:
    keys = {"align": f"{SCENE}:ld+st+add+plain+cond+w+h"}
    with _boot("testapp", runs / "c1", keys) as emu:
        _at_scene(emu, keys, runs / "c1")
        _run(emu, 30)
        info, words = _host(emu, "align"), _words(emu)
    print("C1", info, words)
    assert (info["loads"], info["stores"]) == (2, 2)
    assert (info["addr"], info["kind"]) == (words["ld"], 1) and words["ld"] % 8 == 4
    assert info["tid"] > 0
    assert (words["add_low"], words["add_high"], words["runs"]) == (0, 2, 7)


# ---- C2, C3: on, the run ends before the access, with the registers as they were ----
def _aborted(runs: Path, name: str, modes: str, function: str, pattern: Tuple[int, int],
             what: str, variable: str) -> Tuple[Any, Any, Dict[str, int], Dict[str, int]]:
    keys = {"align": f"{SCENE}:{modes}"}
    with _boot("testapp", runs / name, keys, options=STOP_ON, after_end="stay") as emu:
        _at_scene(emu, keys, runs / name)
        pc = _find(emu, function, pattern)
        emu.breakpoints.add(pc)
        first = emu.run(30)
        assert first.stopped_by == "breakpoint" and first.stop.pc == pc, first
        before = emu.regs()
        result = emu.run(30)
        after = emu.regs(before.tid)
        info, words = _host(emu, "align"), _words(emu)
        _abort(emu, result, pc, words[variable], what)
    print(name, info, words, "before", before.r, hex(before.cpsr), "after", after.r, hex(after.cpsr))
    return before, after, info, words


def test_c2_a_load_ends_the_run_at_the_instruction(runs: Path) -> None:
    keys = {"align": f"{SCENE}:atomic"}      # the address is read from the register of the ldrexd
    with _boot("testapp", runs / "c2", keys, options=STOP_ON, after_end="stay") as emu:
        _at_scene(emu, keys, runs / "c2")
        pc = _find(emu, "align_atomic", LDREXD)
        word = struct.unpack("<I", emu.memory.read(pc, 4))[0]
        emu.breakpoints.add(pc)
        first = emu.run(30)
        assert first.stopped_by == "breakpoint" and first.stop.pc == pc, first
        before = emu.regs()
        address = before.r[(word >> 16) & 15]
        result = emu.run(30)
        after, info = emu.regs(before.tid), _host(emu, "align")
        _abort(emu, result, pc, address, "load")
    print("C2", hex(pc), hex(address), info, before.r, after.r, hex(before.cpsr), hex(after.cpsr))
    assert address % 8 == 4
    assert after.r == before.r and after.cpsr == before.cpsr
    assert (info["loads"], info["stores"], info["addr"], info["kind"]) == (1, 0, address, 1)


def test_c3_a_store_is_undone_and_skipped_and_plain_ones_pass(runs: Path) -> None:
    before, after, info, words = _aborted(runs, "c3", "plain+cond+st", "align_st", STREXD, "store", "st")
    assert words["runs"] == 2                       # plain and cond went through
    assert after.r == before.r and after.cpsr == before.cpsr
    assert after.r[6] == MARKER                     # the status register of the strexd
    assert (info["loads"], info["stores"], info["addr"], info["kind"]) == (0, 1, words["st"], 2)


def _stops(emu: Emulator) -> Tuple[List[Tuple[int, int]], int, int]:
    """Run 20 frames, going on at every stop: (system call, pc) of the call stops in laz_ask, the others, the breakpoints."""
    inside: List[Tuple[int, int]] = []
    others = breaks = 0
    last = 0
    while last < SCENE + 10:
        result = emu.run(5)
        assert result.stopped_by in ("call", "breakpoint", "frames"), (result, inside, others)
        last = result.last_frame
        if result.stopped_by == "breakpoint":
            breaks += 1
        if result.stopped_by == "call":
            pc = emu.regs().r[15]
            word = struct.unpack("<I", emu.memory.read(pc, 4))[0]
            assert word & 0x0F000000 == 0x0F000000, (hex(pc), hex(word))     # pc is on the svc
            if any(frame.function == "laz_ask" for frame in emu.backtrace()):
                inside.append((word & 0xFF, pc))
            else:
                others += 1
            assert len(inside) + others < 40, (inside, others)
    return inside, others, breaks


# ---- C4 and C5: a chosen call stops before it is made; which instructions ran ----
def _asked(emu: Emulator) -> Tuple[List[int], List[int]]:
    """The frames of the log rows of the two calls laz_ask makes."""
    rows = emu.calls.last(4000)
    return ([row.frame for row in rows if row.kind == "svc" and row.svc == 0x11],
            [row.frame for row in rows if row.port == "ptm:u" and row.request[:1] == (PTM_BATTERY,)])


def test_c4_c5_calls_stop_and_go_on_and_the_lines_are_right(runs: Path) -> None:
    keys: Dict[str, object] = {"align": f"{SCENE}:cond", "ask": SCENE}
    with _boot("testapp", runs / "c45", keys) as emu:
        _at_scene(emu, keys, runs / "c45")
        cond = emu.symbols["align_cond"].addr
        assert _host(emu, "ran", cond, COND_BYTES) == 0
        emu.breakpoints.add(cond + 12)          # the cmp: it runs in the single step over the breakpoint
        emu.calls.watch(True)
        with pytest.raises(ArgumentError):
            _stop_at(emu, _abi.AZH_CALLSTOP_PORT, 0, "a-name-too-long")
        _stop_at(emu, _abi.AZH_CALLSTOP_SVC, 0x11)
        _stop_at(emu, _abi.AZH_CALLSTOP_PORT_WORD, PTM_BATTERY, "ptm:u")
        inside, others, breaks = _stops(emu)
        ran = _host(emu, "read", 64)
        svc_frames, ptm_frames = _asked(emu)
        said = _lines(emu, "ask f=")
        # again, with a breakpoint on the same svc: the breakpoint, the call stop, and the call once
        emu.breakpoints.remove(cond + 12)
        _at_scene(emu, keys, runs / "c45")
        ptm_pc = inside[-1][1]
        _stop_at(emu, _abi.AZH_CALLSTOP_PORT, 0, "ptm:u")
        emu.breakpoints.add(ptm_pc)
        # svcSendSyncRequest is one instruction for every service: the breakpoint stops at it for other requests too
        before = len(_asked(emu)[1])
        order: List[Tuple[str, int, int]] = []          # (stopped by, r0: the session handle, calls made so far)
        extra = 0
        while extra < 3:
            result = emu.run(20)
            assert result.stopped_by in ("breakpoint", "call"), (result, order[-5:])
            assert emu.regs().r[15] == ptm_pc
            order.append((result.stopped_by, emu.regs().r[0], len(_asked(emu)[1]) - before))
            extra += 1 if any(stop == "call" for stop, _, _ in order) else 0
            assert len(order) < 500, order[-5:]
    marked = {4 * bit for bit in range(COND_BYTES // 4) if ran[bit // 8] >> (bit % 8) & 1}
    print("C4", [(n, hex(p)) for n, p in inside], "others", others, svc_frames, ptm_frames, said, len(order), order[-6:])
    print("C5", sorted(marked), "breaks", breaks)
    assert [n for n, _ in inside] == [0x11, 0x32], (inside, others)
    assert len(said) == 1 and said[0].startswith(f"ask f={SCENE} core=0 rc=00000000 "), said
    assert ptm_frames == [SCENE + 1] or ptm_frames == [SCENE], ptm_frames
    assert [f for f in svc_frames if f in ptm_frames] == ptm_frames
    stops = [stop for stop, _, _ in order]
    assert stops.count("call") == 1, stops
    at = stops.index("call")
    assert order[at - 1] == ("breakpoint", order[at][1], 0), order[at - 1:at + 1]   # the same request, not yet made
    assert order[at + 1][1] != order[at][1], order[at - 1:]      # going on does not stop at the same request again
    assert order[-1][2] == 1, order[at:]                         # made once
    assert breaks == 1 and marked == COND_SURE


# ---- C7: a read watch on the command buffer together with a filter that reads the request's first word ----
def test_c7_the_filter_look_fires_no_read_watch(runs: Path) -> None:
    keys: Dict[str, object] = {"ask": SCENE}
    with _boot("testapp", runs / "c7", keys) as emu:
        _at_scene(emu, keys, runs / "c7")
        emu.watchpoints.add(CMDBUF, 4, "r")
        _stop_at(emu, _abi.AZH_CALLSTOP_PORT_WORD, PTM_BATTERY, "ptm:u")
        stops: List[Tuple[str, int]] = []       # (stopped by, system call number or watched address)
        last = 0
        while last < SCENE + 10 and len(stops) < 20:
            result = emu.run(5)
            last = result.last_frame
            if result.stopped_by == "frames":
                continue
            stops.append((result.stopped_by, result.stop.addr))
            if stops == [("call", 0x32)]:
                # this is the watched buffer, and the request is not made yet: its answer is read by the guest itself
                assert struct.unpack("<I", emu.memory.read(CMDBUF, 4))[0] == PTM_BATTERY
                emu.watchpoints.add(CMDBUF + 4, 4, "r")
            elif result.stopped_by == "watchpoint" and result.stop.addr == CMDBUF + 4:
                emu.watchpoints.remove(CMDBUF + 4)
        said = _lines(emu, "ask f=")
    print("C7", stops, last, said)
    assert stops == [("call", 0x32), ("watchpoint", CMDBUF + 4)], stops
    assert last >= SCENE + 10
    assert len(said) == 1 and said[0].startswith(f"ask f={SCENE} core=0 rc=00000000 "), said
