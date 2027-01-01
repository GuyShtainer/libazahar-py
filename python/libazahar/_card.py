"""``emu.card_work``: what the file service was asked for (core lazpy.17; docs/USING.md).

Opens, reads, writes and bytes of the SD card, of the RomFS and of the rest. They are counts of requests, not times."""
from __future__ import annotations

from typing import List, NamedTuple, Optional, Sequence

from ._pace import NOT_CONSOLE_SPEED


class CardGroup(NamedTuple):
    """One group's counts since the boot; a load or a reset changes nothing. ``read_bytes`` and ``written_bytes`` are the bytes really moved; a read that
    was refused counts as a request with none. The difference of two readings is ``later - earlier``."""

    opens: int
    reads: int
    read_bytes: int
    writes: int
    written_bytes: int

    def __sub__(self, earlier: "CardGroup") -> "CardGroup":
        return CardGroup(*(after - before for after, before in zip(self, earlier)))


class CardWork(NamedTuple):
    """``sd``: the SD card. ``romfs``: the app's RomFS (and other titles' RomFS and system data). ``rest``: save data,
    extra data, ExeFS and everything else. The difference of two readings is ``later - earlier``."""

    sd: CardGroup
    romfs: CardGroup
    rest: CardGroup

    def __sub__(self, earlier: "CardWork") -> "CardWork":
        return CardWork(self.sd - earlier.sd, self.romfs - earlier.romfs, self.rest - earlier.rest)


def of(values: Sequence[int]) -> CardWork:
    """The reading from the 15 numbers of the host, in the order of the groups and of :class:`CardGroup`."""
    return CardWork(*(CardGroup(*values[at:at + 5]) for at in (0, 5, 10)))


def _size(count: float) -> str:
    if count >= 1 << 20:
        return f"{count / (1 << 20):.1f} MB"
    if count >= 1 << 10:
        return f"{count / (1 << 10):.0f} KB"
    return f"{count:.0f} bytes"


def _many(count: int, what: str) -> str:
    return f"{count:,} {what}" + ("" if count == 1 else "s")


def _group(group: CardGroup) -> str:
    reads = _many(group.reads, "read")
    if group.reads:
        reads += f" ({_size(group.read_bytes)}, {_size(group.read_bytes / group.reads)} each)"
    writes = _many(group.writes, "write")
    if group.writes:
        writes += f" ({_size(group.written_bytes)})"
    return f"{_many(group.opens, 'open')}, {reads}, {writes}"


def lines(work: Optional[CardWork]) -> List[str]:
    """What ``run`` prints: the SD card's line, the RomFS's when it was used, and the sentence on counts."""
    if work is None:
        return []
    out = [f"card: {_group(work.sd)}"]
    if any(work.romfs):
        out.append(f"card, RomFS: {_group(work.romfs)}")
    return [*out, NOT_CONSOLE_SPEED]
