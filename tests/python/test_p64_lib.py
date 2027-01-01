"""Phase 64, rows L1 and L2: the list of call stops and the record of badly aligned atomics, then the lcov text from a
table made by hand. No emulator and no ELF."""
from __future__ import annotations

from typing import Any, List, Tuple

import pytest

from libazahar import _abi
from libazahar._atomics import BadAtomics, bad_atomics, line_of
from libazahar._callstop import CallFilter, CallStops, call_filter, parse_call
from libazahar._lcov import LineRange, lcov, line_ranges
from libazahar._lines import Lines
from libazahar.errors import ArgumentError

ADD, DEL, CLEAR = _abi.AZH_DBG_ADD, _abi.AZH_DBG_DEL, _abi.AZH_DBG_CLEAR


def test_call_filters_the_list_and_the_atomics_record() -> None:
    for text, args, expected, shown in (
            ("0x0A", (0x0A,), (1, 0x0A, ""), "svc 0x0A SleepThread"),
            ("ptm:u", ("ptm:u",), (2, 0, "ptm:u"), "ptm:u"),
            ("ptm:u/0x00070000", ("ptm:u", 0x00070000), (3, 0x00070000, "ptm:u"), "ptm:u/0x00070000"),
            ("/0x080200C2", (None, 0x080200C2), (4, 0x080200C2, ""), "/0x080200C2")):
        assert call_filter(*args) == parse_call(text) == CallFilter(*expected), text
        assert str(parse_call(text)) == shown

    for make, args, in_text in (
            (call_filter, (), "None"), (call_filter, (256,), "256"), (call_filter, (-1,), "-1"),
            (call_filter, (True,), "True"), (call_filter, (1.5,), "1.5"), (call_filter, (0x32, 7), "0x00000007"),
            (call_filter, ("",), "''"), (call_filter, ("twelve_chars",), "'twelve_chars'"),
            (call_filter, ("a\tb",), r"'a\tb'"), (call_filter, ("ptm:u", 1 << 32), "4294967296"),
            (call_filter, (None, False), "False"), (parse_call, ("ptm:u/",), "''"),
            (parse_call, ("0xZZ",), "'0xZZ'")):
        with pytest.raises(ArgumentError) as refused:
            make(*args)
        assert in_text in str(refused.value), args

    sent: List[Tuple[str, Any]] = []
    broken = False

    def request(op: str, args: Any) -> None:
        if broken:
            raise RuntimeError("gone")
        sent.append((op, args))

    stops = CallStops(request)
    stops.add("ptm:u", 0x00070000)
    stops.add(0x0A)
    stops.add(0x0A)                                            # already set: nothing sent
    assert sent == [("break_call", (ADD, 3, 0x00070000, "ptm:u")), ("break_call", (ADD, 1, 0x0A, ""))]
    stops.remove("ptm:u", 0x00070000)
    assert sent[-1] == ("break_call", (DEL, 3, 0x00070000, "ptm:u"))
    with pytest.raises(ArgumentError, match="ptm:u"):
        stops.remove("ptm:u")                                  # not set
    for number in range(7):
        stops.add(number + 0x20)
    assert len(stops) == 8
    before = len(sent)
    with pytest.raises(ArgumentError, match="at most 8"):
        stops.add("ninth")
    assert len(sent) == before and len(stops) == 8             # refused before anything was sent

    kept = list(stops)
    sent.clear()
    stops.reapply()
    assert sent == [("break_call", (ADD, *one)) for one in kept]

    broken = True
    for change in (lambda: stops.remove(0x0A), stops.clear):
        with pytest.raises(RuntimeError):
            change()
        assert list(stops) == kept
    broken = False
    stops.clear()
    assert sent[-1] == ("break_call", (CLEAR, 0, 0, "")) and not list(stops)
    broken = True
    with pytest.raises(RuntimeError):
        stops.add("ptm:u")
    assert len(stops) == 0

    found = bad_atomics([2, 1, 0x00123454, 2, 5])
    assert found == BadAtomics(2, 1, 0x00123454, "store", 5)
    assert line_of(found) == ("64-bit atomics not divisible by 8: loads 2, stores 1; first a store at 0x00123454 "
                              "by thread 5; run again with align_stop=True for the place")
    assert bad_atomics([1, 0, 0x08000004, 1, 0]).kind == "load"
    nothing = bad_atomics([0, 0, 0, 0, 0])
    assert nothing == BadAtomics(0, 0, None, None, None) and line_of(nothing) is None


_MAIN, _OTHER, _ONLY = ("a", "main.c"), ("b", "main.c"), ("c", "only.c")
_PLAIN, _COND, _BNE, _BXNE, _PLD = 0xE3A00000, 0x13A00001, 0x1A000001, 0x112FFF1E, 0xF5D0F000


class _Table(Lines):
    """A line table made by hand in place of one read from an ELF."""

    def _load(self) -> None:
        rows = [
            (0x100, 0x108, (_OTHER, 5)),                       # ran
            (0x108, 0x10C, (_MAIN, 20)),                       # did not run
            (0x10C, 0x110, (_MAIN, 11)),                       # only conditional
            (0x110, 0x118, (_MAIN, 12)),                       # mixed, not noted
            (0x118, 0x11C, (_MAIN, 13)),                       # conditional branch, not reached
            (0x11C, 0x120, (_MAIN, 14)),                       # conditional bx, not reached
            (0x120, 0x124, (_MAIN, 15)),                       # top bits 0xF
            (0x124, 0x128, (_MAIN, 16)),                       # Thumb in a noted word
            (0x128, 0x130, (_MAIN, 17)),                       # one instruction, then its literal pool
            (0x130, 0x134, (_MAIN, 10)),                       # a line with two ranges: the first did not run,
            (0x134, 0x138, None),
            (0x138, 0x140, (_MAIN, 10)),                       # the second did; this one ends past the next start
            (0x13C, 0x140, (_ONLY, 1)),                        # only conditional: its file has no row
        ]
        self._starts = [start for start, _end, _place in rows]
        self._ranges = [(end, place) for _start, end, place in rows]


def test_lines_to_lcov_text() -> None:
    ranges = line_ranges(_Table(None))                         # type: ignore[arg-type]
    assert len(ranges) == 12 and LineRange(0x138, 0x13C, "a/main.c", 10) in ranges

    ran = {0x100, 0x124, 0x138}
    words = {0x10C: _COND, 0x110: _PLAIN, 0x114: _COND, 0x118: _BNE, 0x11C: _BXNE, 0x120: _PLD, 0x12C: 0x00120000,
             0x13C: _COND}
    kinds = {0x124: "thumb", 0x12C: "data"}
    result = lcov(ranges, ran.__contains__, lambda addr: words.get(addr, _PLAIN), lambda addr: kinds.get(addr, "arm"), 3)
    assert result.text == ("TN:\nSF:a/main.c\nDA:10,1\nDA:13,0\nDA:14,0\nDA:15,0\nDA:17,0\nDA:20,0\n"
                           "LF:6\nLH:1\nend_of_record\n"
                           "TN:\nSF:b/main.c\nDA:5,1\nLF:1\nLH:1\nend_of_record\n")
    assert (result.undecided, result.thumb) == (3, 3)          # lines 11 and 12 of a/main.c, and c/only.c
