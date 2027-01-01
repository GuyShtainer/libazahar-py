"""``emu.watch_threads()``: a thread of the app that is ready to run and gets no time (core lazpy.17; docs/USING.md).

Every 30 frames it looks at the threads. The rule is :func:`judge`: a pure function of what the looks saw."""
from __future__ import annotations

import operator
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

from . import _abi, _split
from .errors import ArgumentError

if TYPE_CHECKING:
    from .emulator import Emulator
    from .results import RunResult

__all__ = ["Starved", "ThreadWatch"]

LOOK_EVERY = 30                                 # frames between two looks
FRAMES_PER_SECOND = 268111856 / 4481136         # of the emulated console
SECONDS = 2.0
_RUNNING, _READY = 0, 1                         # ThreadStatus
_ENDED = (8, 9)                                 # dormant, dead
_CODE_TOP = 0x08000000                          # a program's code lies below (as in _inject)


class Starved(NamedTuple):
    """One thread that was ready and got no time: for ``seconds`` of the emulated console, from frame ``first_frame``
    on, seen at ``pc`` in ``function``. ``running_tid`` is the thread that held its core, in
    ``running_function`` (both None when no thread as strong ran at the look or had run since the look before)."""

    tid: int
    core: int
    priority: int
    seconds: float
    first_frame: int
    pc: int
    function: str
    running_tid: Optional[int]
    running_function: Optional[str]


class Row(NamedTuple):
    """One thread at one look."""

    tid: int
    status: int
    flags: int              # bit 0: it may be scheduled
    tick: int               # when it last ran
    frame: int


class Seen(NamedTuple):
    tick: int
    first: Optional[int]    # the frame it was first seen ready with this tick, None when it was not
    told: bool


def judge(seen: Dict[int, Seen], rows: Iterable[Row], seconds: float) -> List[Tuple[int, float, int]]:
    """``(tid, seconds, first_frame)`` of the threads that are now starved and were not told yet; ``seen`` is kept
    between the looks. A thread is forgotten when its tick changed (it ran), when it runs, and when it may not be
    scheduled. Seeing it wait with the same tick forgets nothing: the limiter of core 1 puts a ready thread to sleep
    without running it."""
    out: List[Tuple[int, float, int]] = []
    there = set()
    for row in rows:
        there.add(row.tid)
        old = seen.get(row.tid)
        if old is not None and old.tick != row.tick:
            old = None
        if row.status == _RUNNING or row.status in _ENDED:
            seen.pop(row.tid, None)
            continue
        if not row.flags & _abi.AZH_RUN_SCHEDULABLE:
            seen[row.tid] = Seen(row.tick, None, old is not None and old.told)
            continue
        if row.status != _READY:
            if old is not None:
                seen[row.tid] = old
            else:
                seen.pop(row.tid, None)
            continue
        if old is None or old.first is None:
            seen[row.tid] = Seen(row.tick, row.frame, old is not None and old.told)
            continue
        waited = (row.frame - old.first) / FRAMES_PER_SECOND
        if waited >= seconds and not old.told:
            out.append((row.tid, waited, old.first))
            seen[row.tid] = old._replace(told=True)
        else:
            seen[row.tid] = old
    for tid in [tid for tid in seen if tid not in there]:
        del seen[tid]
    return out


def _function(code: Any, pc: int) -> Optional[str]:
    """The function of the ELF that holds ``pc``; None outside every function or with no ELF (``code`` None)."""
    found = None if code is None else code.function_at(pc)
    return None if found is None else found.name


def _name_of(code: Any, pc: int) -> str:
    return _function(code, pc) or f"0x{pc:08x}"


def _holder(threads: Any, starved: Any, moved: Set[int]) -> Any:
    """The thread that keeps ``starved`` off its core, or None. A look is at the end of a frame, where a strong thread
    of the system has often just woken for a moment; so it is not the one running now, but the weakest of those on the
    core that get time and are at least as strong: running, or ready with a tick in ``moved`` (it ran since the look
    before). A thread that is only ready is starved itself and holds nothing."""
    wanting = [t for t in threads if t.core == starved.core and t.tid != starved.tid
               and (t.status == _RUNNING or t.status == _READY and t.tid in moved)
               and t.priority <= starved.priority]
    return max(wanting, key=lambda t: (t.priority, t.is_current), default=None)


def _app_pid(code: Any, threads: Any) -> Optional[int]:
    """The app's process: that of the lowest tid that stands in a function of the ELF, else in program code (the
    addresses under the libraries and the heap), as ``inject`` picks it."""
    ordered = sorted(threads, key=lambda t: t.tid)
    mine = [t for t in ordered if _function(code, t.pc) is not None] \
        or [t for t in ordered if t.pc < _CODE_TOP]
    return mine[0].pid if mine else None


class _Watcher(_split.Cutter):
    order = 55

    def __init__(self, emu: "Emulator", seconds: float) -> None:
        self.done = False
        self.found: List[Starved] = []
        self._emu, self._seconds = emu, seconds
        self._seen: Dict[int, Seen] = {}
        self._ticks: Dict[int, int] = {}            # of every thread at the look before
        self._pid: Optional[int] = None
        self._start = emu.frame_total

    def next_cut(self, frame: int) -> int:
        return _split.NEVER if self.done else frame + LOOK_EVERY - (frame - self._start) % LOOK_EVERY

    def at_cut(self, frame: int, stopped: bool) -> None:
        if self.done or (frame - self._start) % LOOK_EVERY:
            return
        threads = self._emu.threads()
        runs = {tid: (flags, tick) for tid, flags, tick in self._emu._thread_runs()}
        moved = {tid for tid, (_, tick) in runs.items() if self._ticks.get(tid, tick) != tick}
        self._ticks = {tid: tick for tid, (_, tick) in runs.items()}
        code = self._emu._code_map()
        if self._pid is None:
            self._pid = _app_pid(code, threads)
        mine = [t for t in threads if t.pid == self._pid and t.tid in runs]
        rows = [Row(t.tid, t.status, *runs[t.tid], frame) for t in mine]
        by_tid = {t.tid: t for t in mine}
        for tid, waited, first in judge(self._seen, rows, self._seconds):
            thread = by_tid[tid]
            running = _holder(threads, thread, moved)
            self.found.append(Starved(
                tid, thread.core, thread.priority, waited, first, thread.pc, _name_of(code, thread.pc),
                None if running is None else running.tid,
                None if running is None else _name_of(code, running.pc)))

    def changed(self, kind: str, args: tuple) -> None:
        if kind in ("load", "raw_load", "reset"):       # another past: the ticks of the looks before say nothing
            self._seen.clear()
            self._ticks.clear()
            self._pid = None
            self._start = self._emu.frame_total

    def run_ended(self, result: "Optional[RunResult]", samples: Any, rate: int) -> None:
        if self._emu._client.closed:                    # the worker died: nothing more will come
            self.finish()

    def emulator_closing(self) -> None:
        self.finish()

    def finish(self) -> None:
        if not self.done:
            self.done = True
            _split.detach(self._emu, self)


class ThreadWatch:
    """A running watch. ``found`` at any time; ``stop()``, or leaving the ``with`` block, ends it."""

    def __init__(self, watcher: _Watcher) -> None:
        self._watcher = watcher

    @property
    def found(self) -> Tuple[Starved, ...]:
        """The starved threads so far, in the order they were found; each thread once until it runs again."""
        return tuple(self._watcher.found)

    def stop(self) -> None:
        _split.refuse_in_callback(self._watcher._emu, "ThreadWatch.stop")
        self._watcher.finish()

    def __enter__(self) -> "ThreadWatch":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self._watcher.finish()


def start(emu: "Emulator", seconds: object = SECONDS) -> ThreadWatch:
    """``Emulator.watch_threads``."""
    try:
        wanted = float(operator.index(seconds) if not isinstance(seconds, float) else seconds)
    except TypeError:
        raise ArgumentError("seconds is a number of emulated seconds, more than 0") from None
    if not 0 < wanted < 1e9:                            # also nan
        raise ArgumentError("seconds is a number of emulated seconds, more than 0")
    emu._live()
    _split.refuse_in_callback(emu, "watch_threads")
    emu._thread_runs()                                  # an older core is refused here, not at the first look
    watcher = _Watcher(emu, wanted)
    _split.attach(emu, watcher)                         # refuses a copy in a Wireless link
    return ThreadWatch(watcher)


def warning(found: Starved) -> str:
    """The warning ``run --starved`` prints."""
    who = "no thread seen" if found.running_tid is None else f"thread {found.running_tid} in {found.running_function}"
    return (f"warning: thread {found.tid} (core {found.core}, priority {found.priority}) was ready and got no time for "
            f"{found.seconds:.1f} s from frame {found.first_frame} on, in {found.function}; its core was held by {who}")
