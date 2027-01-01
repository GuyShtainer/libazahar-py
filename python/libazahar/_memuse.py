"""An app's free memory, now and over time: heap, linear memory and VRAM (docs/plans/phase-65.md section 4).

It reads the lists of libctru and of its C library, by their names in the app's ELF. "Keeps rising" is a leak or a
cache that is not full yet: play the same round again and again, and longer.

The lists are read from guest memory between two frames, while the app stands still; nothing is run or written in the
app. Only a change that a thread had half made before the stop can spoil a look, and such a look is refused, never
guessed at: the C library's lock must be free, every free piece of the heap must be linked both ways and lie in the
heap, and the free pieces of the linear memory and of VRAM (which have no lock) must lie in order, apart, inside their
pool. 1 KB here is 1,024 bytes; time is frames / 59.83.

Standard library only. The word of a trend (:func:`trend_of`) needs no emulator.
"""
from __future__ import annotations

import operator
import struct
from typing import TYPE_CHECKING, Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

from . import _split
from ._smooth import Check
from .errors import ArgumentError, GuestMemoryError, NeedsLazpyCore, StateError

if TYPE_CHECKING:
    from .emulator import Emulator

EVERY = 60                      # frames between two looks (a look costs a few ms; docs/plans/phase-65.md)
FPS = 59.83
KB = 1024
STEP_BYTES = KB                 # a step between two sixths above this counts as a rise
STEADY_BYTES = 16 * KB          # a whole rise under this is "steady"; also the height of a late load
MIN_LOOKS = 30
MIN_FRAMES = 3600
PARTS = 6
MAX_PIECES = 4096               # a walk of a list ends here
_PAGE = 4096
_BINS = 128                     # the C library's bins; bin 0 holds the top piece
_VRAM_BASE = 0x1F000000
_VRAM_HALF = 0x300000           # VRAM is two pools of 3 MB

STEADY, FLATTENED, RISING, UNSURE = "steady", "rose, then flattened", "keeps rising", "cannot tell"
FULL = "full all the time"      # linear memory: every look was read and showed no free piece

NO_ELF = "give elf= for the free bytes"
WRONG_ELF = "if this stays so, the ELF does not belong to this build"
HALF_DONE = f"a thread of the app was changing its memory: run one more frame; {WRONG_ELF}"
NOT_STARTED = f"the app has not set up its memory yet: run one more frame; {WRONG_ELF}"
ENDED = "the app has ended: its memory cannot be read any more"
EMPTY_LIST = "never used, or no byte free"
FLOOR = "steady = less than 16 KB more in this run, and no more than about 1 KB in each sixth of it."
RISING_MEANS = ("'Keeps rising' is a leak or a cache that is not full yet: play the same round again and again, "
                "and longer.")
PLAY_LONGER = "play longer, at least six rounds"

_NAMES = ("__ctru_heap", "__ctru_heap_size", "__malloc_current_mallinfo", "__malloc_av_", "__malloc_recursive_mutex",
          "__ctru_linear_heap", "__ctru_linear_heap_size", "_ZL11sLinearPool", "_ZL10sVramPoolA", "_ZL10sVramPoolB")


class Pool(NamedTuple):
    """One kind of memory, in bytes. A figure that is not known is None (an empty list of free pieces means that the
    memory was never used, or that no byte of it is free). ``at_least``: a list was too long to read whole, so ``free``
    and ``largest`` are the smallest they can be, and ``used`` the largest."""

    total: int
    used: Optional[int]
    free: Optional[int]
    largest: Optional[int]          # the largest free piece
    at_least: bool = False


class MemoryUse(NamedTuple):
    """One look: the C heap (``malloc``), the linear memory (``linearAlloc``) and VRAM (``vramAlloc``)."""

    heap: Pool
    linear: Pool
    vram: Pool


class Trend(NamedTuple):
    """The use of one kind of memory over a run. ``per_minute`` is the bytes a minute over the second half, None with
    too few looks; ``first`` and ``last`` are the bytes used at the first and last look."""

    trend: str                      # "steady", "rose, then flattened", "keeps rising", "cannot tell" or FULL
    per_minute: Optional[float]
    first: Optional[int]
    last: Optional[int]
    looks: int


class MemoryResult(NamedTuple):
    """What a watch has seen. ``skipped``: looks left out (a list half changed, or too long to read whole);
    ``restarted``: how often a load or a reset began a new series, and the result speaks of the last one.
    ``not_started``: looks that found no heap set up; ``last``: the figures of the last good look, or None."""

    heap: Trend
    linear: Trend
    skipped: int = 0
    restarted: int = 0
    not_started: int = 0
    last: Optional[MemoryUse] = None

    def check(self, limit: float = 0) -> Check:
        """"fail" when the heap or the linear memory keeps rising by more than ``limit`` bytes a minute; else "cannot
        tell" when one of the two cannot be told (never "pass" then); else "pass"."""
        failed, unsure = [], []
        for name, trend in (("heap", self.heap), ("linear memory", self.linear)):
            if trend.trend == RISING and (trend.per_minute is None or trend.per_minute > limit):
                failed.append(f"{name} keeps rising, {_rate(trend.per_minute)}")
            elif trend.trend == UNSURE:
                unsure.append(f"{name}: cannot tell")
        if failed:
            return Check("fail", tuple(failed))
        if unsure:
            return Check("cannot tell", tuple(unsure))
        return Check("pass", ())

    def to_dict(self) -> Dict[str, Any]:
        last = None if self.last is None else {name: pool._asdict() for name, pool in self.last._asdict().items()}
        return {"heap": self.heap._asdict(), "linear": self.linear._asdict(), "skipped": self.skipped,
                "restarted": self.restarted, "not_started": self.not_started, "last": last}


# ---- one look ----
class _Refused(Exception):
    """The lists do not hold together: a change was half made, or the memory is damaged."""


class _NotStarted(Exception):
    """The app has not set up its heap yet."""


def _need(ok: bool) -> None:
    if not ok:
        raise _Refused


class _Reader:
    """Guest memory read a 4 KB page at a time and kept for one look, so that most list pieces cost no request. A page
    is the unit of the guest's map, so a block never reaches past the mapped region it starts in."""

    def __init__(self, memory: Any) -> None:
        self._memory = memory
        self._pages: Dict[int, bytes] = {}
        self.reads = 0

    def _page(self, base: int) -> bytes:
        page = self._pages.get(base)
        if page is None:
            self.reads += 1
            try:
                page = self._memory.read(base, _PAGE)
            except (GuestMemoryError, ArgumentError):
                raise _Refused from None        # a pointer out of the guest's memory
            self._pages[base] = page
        return page

    def words(self, addr: int, count: int = 1) -> Tuple[int, ...]:
        """``count`` little-endian u32 at ``addr``."""
        data = b""
        end = addr + 4 * count
        at = addr
        while at < end:
            base = at - at % _PAGE
            data += self._page(base)[at - base:end - base]
            at = base + _PAGE
        return struct.unpack(f"<{count}I", data)

    def word(self, addr: int) -> int:
        return self.words(addr)[0]


def _addresses(emu: "Emulator") -> Dict[str, int]:
    """The guest addresses of the names the reader needs. StateError without an ELF or when a name is missing."""
    symbols = emu.symbols
    if not symbols:
        raise StateError(NO_ELF)
    found = {}
    for name in _NAMES:
        symbol = symbols.get(name)
        if symbol is None:
            raise StateError(f"the ELF has no {name}: free memory is read only for libctru with its C library "
                             "(not the one made for small size)")
        found[name] = symbol.addr
    return found


def _heap(read: _Reader, at: Dict[str, int]) -> Pool:
    """The C heap: what the C library has taken from the system, less the free pieces inside that."""
    heap, size = read.word(at["__ctru_heap"]), read.word(at["__ctru_heap_size"])
    if heap == 0:
        raise _NotStarted
    _need(read.word(at["__malloc_recursive_mutex"] + 8) == 0)           # a thread is inside malloc
    taken = read.word(at["__malloc_current_mallinfo"])
    end = heap + size
    _need(taken <= size)
    av = at["__malloc_av_"]
    top = read.word(av + 8)
    top_size = 0
    if top != av:                                                       # av: nothing was ever allocated
        _need(heap <= top <= end - 8)
        top_size = read.word(top + 4) & ~3
        _need(top + top_size <= end)
    free, largest, pieces, capped = top_size, 0, 0, False
    for index in range(1, _BINS):
        head = av + 8 * index                                           # a bin's head: fd at +8, bk at +12
        before, piece = head, read.word(head + 8)
        while piece != head:
            if pieces == MAX_PIECES:
                capped = True
                break
            _need(heap <= piece <= end - 16)
            bytes_ = read.word(piece + 4) & ~3
            ahead, back = read.words(piece + 8, 2)
            # back links that hold also mean that no piece is met twice
            _need(back == before and 16 <= bytes_ <= end - piece)
            free, largest, pieces = free + bytes_, max(largest, bytes_), pieces + 1
            before, piece = piece, ahead
        else:
            _need(read.word(head + 12) == before)
        if capped:
            break
    _need(free <= taken)
    used = taken - free
    # the top piece and what the system has not handed out yet are one free stretch
    return Pool(size, used, size - used, max(largest, top_size + size - taken), capped)


class _List(NamedTuple):
    free: int
    largest: int
    capped: bool


def _pool(read: _Reader, pool: int, heap: Tuple[int, int], base: int, size: int) -> Optional[_List]:
    """The free pieces of one libctru pool ({first, last} at ``pool``; a piece is {prev, next, base, size} in the
    heap). None for an empty list."""
    first, last = read.words(pool, 2)
    if first == 0:
        _need(last == 0)
        return None
    node, before, end = first, 0, None
    free = largest = pieces = 0
    while node:
        if pieces == MAX_PIECES:
            return _List(free, largest, True)
        _need(heap[0] <= node <= heap[1] - 16 and node % 4 == 0)
        prev, ahead, start, bytes_ = read.words(node, 4)
        _need(prev == before and bytes_ > 0 and base <= start and start + bytes_ <= base + size)
        _need(end is None or start > end)       # rising, and not touching (so the walk also ends)
        free, largest, pieces = free + bytes_, max(largest, bytes_), pieces + 1
        before, node, end = node, ahead, start + bytes_
    _need(before == last)
    return _List(free, largest, False)


def _from_list(total: int, found: Optional[_List]) -> Pool:
    if found is None:
        return Pool(total, None, None, None)
    return Pool(total, total - found.free, found.free, found.largest, found.capped)


def _vram(a: Optional[_List], b: Optional[_List]) -> Pool:
    total = 2 * _VRAM_HALF
    if a is None and b is None:
        return Pool(total, None, None, None)
    # both halves are set up together, so one empty list beside a used one is a full half
    a, b = a or _List(0, 0, False), b or _List(0, 0, False)
    return _from_list(total, _List(a.free + b.free, max(a.largest, b.largest), a.capped or b.capped))


def _read_use(read: _Reader, at: Dict[str, int]) -> MemoryUse:
    heap = _heap(read, at)
    start, size = read.word(at["__ctru_heap"]), read.word(at["__ctru_heap_size"])
    nodes = (start, start + size)               # libctru takes its list pieces with malloc
    linear_base, linear_size = read.word(at["__ctru_linear_heap"]), read.word(at["__ctru_linear_heap_size"])
    linear = _from_list(linear_size, _pool(read, at["_ZL11sLinearPool"], nodes, linear_base, linear_size))
    vram = _vram(_pool(read, at["_ZL10sVramPoolA"], nodes, _VRAM_BASE, _VRAM_HALF),
                 _pool(read, at["_ZL10sVramPoolB"], nodes, _VRAM_BASE + _VRAM_HALF, _VRAM_HALF))
    return MemoryUse(heap, linear, vram)


def _ended(emu: "Emulator") -> bool:
    """True when the core says the app has ended or crashed (``after_end="stay"`` keeps the emulator open)."""
    try:
        running = getattr(emu, "running", None)     # a stand-in emulator of a test has none
    except NeedsLazpyCore:
        return False
    return running is not None and running.state in ("ended", "crashed")


def look(emu: "Emulator") -> MemoryUse:
    """``Emulator.memory_use``: the memory in use now. StateError without an ELF, when a name is missing from it, before
    the app has set up its heap, when a thread was changing the memory (run one more frame) and when the app has
    ended."""
    at = _addresses(emu)
    try:
        return _read_use(_Reader(emu.memory), at)
    except _NotStarted:
        raise StateError(ENDED if _ended(emu) else NOT_STARTED) from None
    except _Refused:
        raise StateError(ENDED if _ended(emu) else HALF_DONE) from None


# ---- the word of a series ----
def trend_of(rows: Sequence[Tuple[int, int]]) -> Trend:
    """The trend of ``(frame, used bytes)`` looks in frame order. Of each sixth of the looks the second lowest use
    counts, so that loads that come and go and one spoiled look fall out. "keeps rising" only when all five steps
    between the sixths rise. "cannot tell" with fewer than 30 looks or 3,600 frames, when not all five steps rise but
    one of the last three does, and after a late load."""
    count = len(rows)
    first = rows[0][1] if rows else None
    last = rows[-1][1] if rows else None
    if count < MIN_LOOKS or rows[-1][0] - rows[0][0] < MIN_FRAMES:
        return Trend(UNSURE, None, first, last, count)
    marks = [sorted(rows[count * i // PARTS:count * (i + 1) // PARTS], key=operator.itemgetter(1))[1]
             for i in range(PARTS)]
    levels = [used for _frame, used in marks]
    rises = [levels[i] - levels[i - 1] > STEP_BYTES for i in range(1, PARTS)]
    (start_frame, start), (end_frame, end) = marks[PARTS // 2 - 1], marks[-1]
    per_minute = (end - start) * 60.0 * FPS / (end_frame - start_frame)
    if all(rises):
        word = RISING
    elif any(rises[PARTS // 2 - 1:]):               # the last three steps
        word = UNSURE
    else:
        word = STEADY if levels[-1] - levels[0] < STEADY_BYTES else FLATTENED
        before_last = max(used for _frame, used in rows[:count * (PARTS - 1) // PARTS])
        if last > before_last + STEADY_BYTES:       # a load too late to say whether it stays or goes on
            word = UNSURE
    return Trend(word, per_minute, first, last, count)


# ---- the watch ----
class _Watcher(_split.Cutter):
    order = 80              # after the callbacks of on_frame, which may load a state

    def __init__(self, emu: "Emulator", every: int) -> None:
        self._emu = emu
        self._every = every
        self._at = _addresses(emu)                  # fail now, not at the first look
        self._restarted = 0
        self.done = False
        self._begin()

    def _begin(self) -> None:
        """A new series, from the frame the emulator is on."""
        self._start = self._emu.frame_total
        self._heap: List[Tuple[int, int]] = []
        self._linear: List[Tuple[int, int]] = []
        self._looks = 0
        self._skipped = 0
        self._not_started = 0
        self._last: Optional[MemoryUse] = None

    def take(self, frame: int) -> None:
        """One look at ``frame``. A look that cannot be trusted is counted, not used."""
        try:
            use = _read_use(_Reader(self._emu.memory), self._at)
        except _NotStarted:
            self._not_started += 1                  # the first frames of a boot or a reset: nothing to miss
            return
        except _Refused:
            self._skipped += 1
            return
        if any(pool.at_least for pool in use[:2]):
            self._skipped += 1
            return
        self._looks += 1
        self._last = use
        for rows, pool in ((self._heap, use.heap), (self._linear, use.linear)):
            if pool.used is not None:
                rows.append((frame, pool.used))

    def next_cut(self, frame: int) -> int:
        return self._start + (max(frame - self._start, 0) // self._every + 1) * self._every

    def at_cut(self, frame: int, stopped: bool) -> None:
        self.take(frame)

    def changed(self, kind: str, args: tuple) -> None:
        if kind in ("load", "raw_load", "reset"):   # another past: the looks before say nothing
            self._restarted += 1
            self._begin()
            self.take(self._start)

    def result(self) -> MemoryResult:
        heap, linear = trend_of(self._heap), trend_of(self._linear)
        if self._looks and not self._linear:        # read well and no free piece, at every look
            linear = Trend(FULL, None, None, None, self._looks)
        if self._skipped * 4 > self._skipped + self._looks:     # over a quarter left out
            heap, linear = (Trend(UNSURE, None, t.first, t.last, t.looks) for t in (heap, linear))
        return MemoryResult(heap, linear, self._skipped, self._restarted, self._not_started, self._last)

    def emulator_closing(self) -> None:
        self.finish()

    def finish(self) -> None:
        if not self.done:
            self.done = True
            _split.detach(self._emu, self)


class MemoryWatch:
    """A running watch. ``result`` at any time; ``stop()`` (safe twice), or leaving the ``with`` block, ends it."""

    def __init__(self, watcher: _Watcher) -> None:
        self._watcher = watcher

    @property
    def result(self) -> MemoryResult:
        return self._watcher.result()

    def stop(self) -> None:
        _split.refuse_in_callback(self._watcher._emu, "MemoryWatch.stop")
        self._watcher.finish()

    def __enter__(self) -> "MemoryWatch":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self._watcher.finish()


def watch(emu: "Emulator", every: int = EVERY) -> MemoryWatch:
    """``Emulator.watch_memory``: a look now and every ``every`` frames of the runs that follow. A load or a reset
    begins a new series. StateError without an ELF or when a name is missing from it, and in a Wireless link."""
    try:
        wanted = operator.index(every)
    except TypeError:
        raise ArgumentError("every is a number of frames, 1 or more") from None
    if wanted < 1:
        raise ArgumentError("every is a number of frames, 1 or more")
    emu._live()
    _split.refuse_in_callback(emu, "watch_memory")
    watcher = _Watcher(emu, wanted)
    watcher.take(watcher._start)                    # before attaching: a look that fails leaves no watch behind
    _split.attach(emu, watcher)                     # refuses a copy in a Wireless link
    return MemoryWatch(watcher)


# ---- for the command line ----
def _kb(value: int) -> str:
    return f"{value / KB:,.1f} KB"


def _rate(per_minute: Optional[float]) -> str:
    return "rate not known" if per_minute is None else f"{per_minute / KB:,.1f} KB a minute"


def _pool_line(name: str, pool: Pool) -> str:
    if pool.used is None or pool.free is None or pool.largest is None:
        return f"{name}: used and free not known ({EMPTY_LIST}); {_kb(pool.total)} in all"
    least = "at least " if pool.at_least else ""
    return (f"{name}: {'at most ' if pool.at_least else ''}{_kb(pool.used)} used of {_kb(pool.total)}, "
            f"{least}{_kb(pool.free)} free, largest free piece {least}{_kb(pool.largest)}")


def _trend_line(name: str, trend: Trend) -> str:
    if trend.trend == FULL:
        return f"{name}: {FULL} (no free piece at any of {trend.looks} looks: {EMPTY_LIST})"
    text = f"{name}: {trend.trend}"
    if trend.per_minute is not None:
        text += f", {_rate(trend.per_minute)}"
    if trend.first is not None and trend.last is not None:
        text += f" (used {_kb(trend.first)}, then {_kb(trend.last)}; {trend.looks} looks)"
    elif not trend.looks:
        text += " (no look has a figure)"
    if trend.trend == STEADY:
        text += f"; {FLOOR}"
    elif trend.trend == UNSURE:
        text += f"; {PLAY_LONGER}"
    return text


def lines(found: "MemoryUse | MemoryResult") -> List[str]:
    """The text of a look or of a watch's result, a line for each kind of memory and then what else must be said."""
    if isinstance(found, MemoryUse):
        return [_pool_line("heap", found.heap), _pool_line("linear memory", found.linear),
                _pool_line("VRAM", found.vram)]
    unread = found.skipped + found.not_started
    if not found.heap.looks and unread >= MIN_LOOKS:        # "play longer" would not help
        out = [f"{name}: {UNSURE}; none of {unread} looks could be read: {WRONG_ELF}"
               for name in ("heap", "linear memory")]
    else:
        out = [_trend_line("heap", found.heap), _trend_line("linear memory", found.linear)]
    if found.last is not None:
        out += [f"last look, {line}" for line in lines(found.last)]
    if RISING in (found.heap.trend, found.linear.trend):
        out.append(RISING_MEANS)
    if found.skipped:
        out.append(f"looks left out: {found.skipped} (the app was changing its memory, or a list was too long)")
    if found.restarted:
        out.append("a load or a reset began a new series: this speaks of the last one")
    return out
