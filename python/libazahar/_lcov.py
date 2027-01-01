"""Which source lines ran, as the text of an lcov file: ARM code only.

Standard library only, no emulator: the caller says which addresses ran, what word is at one and whether it is ARM
code, Thumb code or data.
"""
from __future__ import annotations

import posixpath
from typing import TYPE_CHECKING, Callable, Dict, Iterable, List, NamedTuple, Tuple

if TYPE_CHECKING:
    from ._lines import Lines

__all__ = ["LineRange", "Lcov", "line_ranges", "lcov"]


class LineRange(NamedTuple):
    """The code from ``start`` up to but not including ``end`` belongs to ``line`` of ``file``."""

    start: int
    end: int
    file: str
    line: int


class Lcov(NamedTuple):
    """``text`` of the lcov file; ``undecided`` lines got no row because nobody can say whether they ran; ``thumb``
    functions were left out."""

    text: str
    undecided: int
    thumb: int


def line_ranges(lines: "Lines") -> List[LineRange]:
    """Every range of the line table that has a place, sorted by start; a range ends where the next one starts, as
    ``Lines.at`` reads the table. Raises ``ArgumentError`` as ``Lines.at`` does."""
    if lines._starts is None:
        lines._load()
    found: List[LineRange] = []
    following = lines._starts[1:] + [1 << 32]
    for start, next_start, (end, place) in zip(lines._starts, following, lines._ranges):
        if place is not None:
            found.append(LineRange(start, min(end, next_start), posixpath.join(*place[0]), place[1]))
    return found


def _conditional(word: int) -> bool:
    """Whether the ARM instruction ``word`` may be skipped unseen: it has a condition and is no branch (a branch is
    noted when it is reached, taken or not)."""
    if word >> 28 >= 0xE:
        return False
    branch = word & 0x0E000000 == 0x0A000000                  # B, BL
    branch_register = word & 0x0FFFFFD0 == 0x012FFF10         # BX, BLX of a register
    return not (branch or branch_register)


def lcov(ranges: Iterable[LineRange], ran: Callable[[int], bool], word_at: Callable[[int], int],
         kind_at: Callable[[int], str], thumb: int = 0) -> Lcov:
    """The lcov text for the lines of ``ranges`` that hold ARM code, looked at in 4-byte steps where ``kind_at`` says
    ``"arm"``. ``ran(addr)`` says whether the instruction there was noted, ``word_at(addr)`` gives its 32 bits.

    A line with a noted step gets ``DA:n,1``; with none noted and none conditional ``DA:n,0``; otherwise no row, and
    it counts as ``undecided``. A file without a row is left out. ``thumb`` is handed through."""
    steps: Dict[Tuple[str, int], List[int]] = {}
    for found in ranges:
        arm = [addr for addr in range((found.start + 3) & ~3, found.end, 4) if kind_at(addr) == "arm"]
        if arm:
            steps.setdefault((found.file, found.line), []).extend(arm)

    rows: Dict[str, List[Tuple[int, int]]] = {}
    undecided = 0
    for (file, line), addrs in sorted(steps.items()):
        hit = any(ran(addr) for addr in addrs)
        if not hit and any(_conditional(word_at(addr)) for addr in addrs):
            undecided += 1
            continue
        rows.setdefault(file, []).append((line, int(hit)))

    text = []
    for file, found_rows in rows.items():
        text.append(f"TN:\nSF:{file}\n")
        text.extend(f"DA:{line},{hit}\n" for line, hit in found_rows)
        text.append(f"LF:{len(found_rows)}\nLH:{sum(hit for _line, hit in found_rows)}\nend_of_record\n")
    return Lcov("".join(text), undecided, thumb)
