"""Running backwards on the counted hits of core lazpy.13: what ``emu.past.last()``, ``cont()`` and ``step()`` do, and
with them GDB's reverse commands.

A query replays one saved stretch of the history after another and lets the core count every hit of the breakpoints
and watchpoints asked for, then replays once more up to the hit it wants. A step back replays to shortly before where
the guest stands, inside the same turn of the thread, and steps forward to one instruction short of it. Either way the
place becomes part of the history, so the next replay comes to it again.
"""
from __future__ import annotations

from array import array
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Optional, Tuple

from . import _abi
from ._client import Wait
from ._past import _DEBUG_STOPS, _FRAME_IGNORED, _MOVES, Diverged, Entry, Walk, _Found, _raw_of, _stop_data, differs
from .errors import ArgumentError, NeedsLazpyCore, StateError
from .results import Place

if TYPE_CHECKING:
    from ._past import Past

_LEARN_MARGIN, _LEARN_TURNS = 2, 8    # frames past a run's own, parts of one frame, looked at for its stop
_STOPS = (_abi.AZH_STOP_BREAKPOINT, _abi.AZH_STOP_WATCHPOINT)     # a counted hit can stop with these
_KIND_BREAK, _KIND_READ, _KIND_WRITE = 1, 2, 3
_KINDS_OF = {"b": (_KIND_BREAK,), "r": (_KIND_READ,), "w": (_KIND_WRITE,), "rw": (_KIND_READ, _KIND_WRITE),
             "f": (4, 5)}
_WATCH_CLASS = {_abi.AZH_WATCH_READ: "r", _abi.AZH_WATCH_WRITE: "w", _abi.AZH_WATCH_RW: "rw"}
_EXACT = 1                  # a hit's flag: the guest can stand before the instruction
_ROWS = 1024                # the newest hits the core keeps
_UNTIL_END = 0xFFFFFFFF     # ticks no turn reaches: it ends where it would have
BACK_TICKS = 2000           # how far before the present a walk starts stepping
_NEAR = 256                 # ticks: stepped and run code count them a few apart
_BLOCK = 1 << 16            # ticks: at a watch stop inside a block the clock is still that of the block's start
_ONE_STEP = 10000           # the most one azh_step takes
_STEP_MARGIN = 5000         # steps past the ticks to be walked before the walk gives up


@dataclass(frozen=True)
class Matcher:
    """What a hit is asked to be: ``cls`` "b" a breakpoint, "r", "w" or "rw" a watch, "f" an unmapped access."""

    cls: str
    addr: Optional[int]         # None: any unmapped access
    length: int = 1

    def takes(self, row: tuple) -> bool:
        kind, addr = row[1], row[2]
        if kind not in _KINDS_OF[self.cls]:
            return False
        if self.cls in ("b", "f"):
            return self.addr in (None, addr)
        return addr < self.addr + self.length and self.addr < addr + row[8]     # any byte of the access


@dataclass(frozen=True)
class Found:
    """One place a query came by: the ``number``-th counted hit, met in frame ``piece`` of the ``entry``-th entry; or
    (``number`` 0) at the ``piece``-th single step of a step entry."""

    entry: int
    piece: int
    matcher: Matcher
    number: int = 0
    exact: bool = True
    addr: int = 0               # of the access
    pc: int = 0


def _covers(new: tuple, old: tuple) -> bool:
    """Whether the row ``new`` has all the bytes of the row ``old``: (number, kind, addr, ..., size)."""
    return new[2] <= old[2] and new[2] + new[8] >= old[2] + old[8]


class _Again(Exception):
    """A replay has learnt where one of the script's stops is: it starts over."""


class Counted(Walk):
    """A walk that counts every hit of the script's lists and of the query's, and stops only where the history did.

    ``known`` holds the hit numbers of stops learnt by an earlier attempt, ``goal`` (entry, frame of it, hit number)
    the place to stop at, raising _Found."""

    def __init__(self, rewinder: Any, point: Any, matchers: Tuple[Matcher, ...] = (),
                 known: Optional[Dict[int, int]] = None,
                 goal: Optional[Tuple[Entry, int, int]] = None) -> None:
        super().__init__(rewinder, point)
        self.matchers = matchers
        self.known = {} if known is None else known
        self.goal = goal
        self.found: List[Found] = []                    # the last two places of the query
        self.first_fault: Optional[Found] = None        # the first unmapped access of the query ...
        self.before_fault: Optional[Found] = None       # ... and the last of its breakpoints before it
        self._last_break: Optional[Found] = None
        self.stopped_at: Dict[int, int] = {}            # id(entry): the number of the hit that stopped it
        self.index_of: Dict[int, int] = {}
        self._flags = _abi.AZH_PAST_FAULTS if any(m.cls == "f" for m in matchers) else 0
        self._seen = 0                                  # hits whose rows have been read
        # (row, entry index, frame of it, exact) of a stop inside an instruction
        self._halted: Optional[Tuple[tuple, int, int, bool]] = None
        self._ops: List[Entry] = []
        self.piece_hits = 0                             # hits before the frame being sent

    # ---- the lists ----
    def status(self) -> tuple:
        return self.send("past_read", (_abi.AZH_PAST_STATUS, 0, 1))[0]

    def enter(self) -> None:
        super().enter()
        self.send("past_aim", (True, 0, 0, 0, self._flags))
        self._add_query()

    def _add_query(self) -> None:
        for matcher in self.matchers:
            self._ask(matcher, _abi.AZH_DBG_ADD)

    def item(self, matcher: Matcher) -> Optional[Tuple[str, tuple]]:
        """(list, arguments of its add) of one of the query's items; None when the walk's lists hold it already."""
        if matcher.cls == "b":
            return None if matcher.addr in self.breaks else ("break", (_abi.AZH_DBG_ADD, matcher.addr))
        if matcher.cls == "f":
            return None
        kind = next(kind for kind, cls in _WATCH_CLASS.items() if cls == matcher.cls)
        if (matcher.addr, matcher.length, kind) in self.watches:
            return None
        return ("watch", (_abi.AZH_DBG_ADD, matcher.addr, matcher.length, kind))

    def _ask(self, matcher: Matcher, action: int) -> None:
        """Set or drop one of the query's items, where the script's own lists do not hold it."""
        item = self.item(matcher)
        if item is not None:
            (self._add if action == _abi.AZH_DBG_ADD else self.send)(item[0], (action, *item[1][1:]))

    def _alone(self, on: bool) -> None:
        for matcher in self.matchers:
            self._ask(matcher, _abi.AZH_DBG_DEL if on else _abi.AZH_DBG_ADD)

    def _listed(self, kind: str, args: tuple) -> None:
        super()._listed(kind, args)
        if args[0] != _abi.AZH_DBG_ADD:
            self._add_query()

    def _matchers_of_script(self) -> List[Matcher]:
        return ([Matcher("b", addr) for addr in self.breaks]
                + [Matcher(_WATCH_CLASS[kind], addr, length) for addr, length, kind in sorted(self.watches)])

    # ---- counting ----
    def _restart(self) -> None:
        super()._restart()
        self._seen = 0      # the hits are numbered from one again; the core keeps the row of a stopped instruction

    def _aim(self) -> None:
        assert self.running is not None
        entry, piece = self.running
        hits = self.status()[2]
        if self.goal is not None and entry is self.goal[0] and piece == self.goal[1]:
            ahead = self.goal[2] - hits
        elif entry.data is not None and entry.data[0] in _STOPS:
            ahead = self.known[id(entry)] - hits if id(entry) in self.known else 1
        else:
            ahead = 0
        self.send("past_aim", (True, ahead, 0, 0, self._flags))

    def rows(self, first: int) -> List[tuple]:
        """The hits from number ``first`` on that the core still keeps."""
        out: List[tuple] = []
        total = self.status()[2]
        first = max(first, total - _ROWS + 1, 1)
        while first <= total:
            rows = self.send("past_read", (_abi.AZH_PAST_HITS, first, _ROWS))
            if not rows:
                break
            out.extend(rows)
            first += len(rows)
        return out

    def _one(self, batch: bytes, records: "array[int]", events: tuple) -> "_abi.Result":
        assert self.running is not None
        entry, piece = self.running
        before = self.status()
        self.piece_hits = before[2]
        try:
            raw = super()._one(batch, records, events)
        finally:
            self._take(entry, piece)
        after = self.status()
        self.raw = raw
        if after[8] == 1:                               # a counted hit stopped it
            if self.goal is not None and entry is self.goal[0] and after[2] == self.goal[2]:
                raise _Found
            self._halt(after[2], self.index_of.get(id(entry), -1), piece, True)
            if entry.data is not None and (_stop_data(raw) != entry.data or not self._scripts(entry, after[2])):
                self._learn(entry, before[2], batch)
            self.stopped_at[id(entry)] = after[2]
        return raw

    def replay(self, ops: List[Entry]) -> None:
        while True:
            try:
                self.play(ops)
                return
            except _Again:              # a stop of the script's was found out: from the start, knowing it
                self.done, self.running = [], None
                self.found, self.stopped_at, self._seen, self._halted = [], {}, 0, None
                self.first_fault = self.before_fault = self._last_break = None
                self.enter()

    def _take(self, entry: Entry, piece: int) -> None:
        """Read the hits since the last look and keep the query's."""
        self._widened()
        for row in self.rows(self._seen + 1):
            self._seen = row[0]
            for matcher in self.matchers:
                if matcher.takes(row):
                    self._keep(Found(self.index_of.get(id(entry), -1), piece, matcher, row[0], bool(row[6] & _EXACT),
                                     row[2], row[3]))
                    break

    def _halt(self, number: int, index: int, piece: int, exact: bool) -> None:
        """Hit ``number`` stopped the guest inside its instruction, with only the words met so far in its row."""
        rows = self.rows(number)
        if rows and rows[0][0] == number:
            self._halted = (rows[0], index, piece, exact)

    def _widened(self) -> None:
        """The instruction of the last stop has run on since: its row may now say words that are the query's."""
        if self._halted is None:
            return
        old, index, piece, exact = self._halted
        rows = self.send("past_read", (_abi.AZH_PAST_HITS, 0, 1))    # first 0: the repeated instruction's row
        same = rows and rows[0][:2] == old[:2] and rows[0][3:8] == old[3:8]      # all but where and how many bytes
        if not same or rows[0] == old or not _covers(rows[0], old):
            return
        for matcher in self.matchers:
            if matcher.takes(rows[0]):
                if not matcher.takes(old):
                    self._halted = None
                    self._keep(Found(index, piece, matcher, old[0], exact, rows[0][2], rows[0][3]))
                break

    def _keep(self, found: Found) -> None:
        if found.number and found.entry >= 0 and self._ops[found.entry].kind == "step":
            found = replace(found, number=0)    # a step's place is gone to by instructions, not by a hit number
        self.found = [*self.found[-1:], found]
        if found.matcher.cls == "b":
            self._last_break = found
        elif found.matcher.cls == "f" and self.first_fault is None:
            self.first_fault, self.before_fault = found, self._last_break

    def _scripts(self, entry: Entry, number: int) -> bool:
        """Whether hit ``number`` can be the script's own stop: another word written at the same pc is not."""
        if id(entry) in self.known or entry.mark is not None:
            return True
        return any(m.takes(row) for m in self._matchers_of_script() for row in self.rows(number)[:1])

    def _learn(self, entry: Entry, start: int, batch: bytes) -> None:
        """A hit of the query stopped a run that the script's own stop ended: count on, over as many frames as the run
        had, to find that stop's number, then start over. What runs from here on is thrown away."""
        assert self.running is not None
        piece = self.running[1]
        records, events = array("i"), ()                # the part under way already has its own
        self.send("past_aim", (True, 0, 0, 0, self._flags))
        matchers = self._matchers_of_script()
        wanted = entry.mark[4] if entry.mark is not None else 1
        last = entry.frames + entry.open + _LEARN_MARGIN
        for _ in range(_LEARN_TURNS * last):
            raw = super()._one(batch, records, events)
            records, events = array("i"), ()
            for row in self.rows(start + 1):
                start = row[0]
                wide = self.send("past_read", (_abi.AZH_PAST_HITS, 0, 1))    # a store of several words, repeated
                if wide and wide[0][:2] == row[:2] and wide[0][3:8] == row[3:8] and _covers(wide[0], row):
                    row = wide[0]
                if any(matcher.takes(row) for matcher in matchers):
                    wanted -= 1
                    if not wanted:
                        if self.known.get(id(entry)) != row[0]:
                            self.known[id(entry)] = row[0]
                            raise _Again
                        raise Diverged(self.agreed, self.emu.frame_total, "one of your stops was not met again")
            if not raw.frame_open:
                piece += 1
                if piece > last:
                    break
                records, events = self._rows(entry, piece), self._events(entry, piece)
        raise Diverged(self.agreed, self.emu.frame_total, "one of your stops was not met again")

    def compare(self, expected: dict, settle: bool = False) -> None:
        """You stand inside a store whose earlier words are written. This walk, asked for one of them, stopped before
        it: from there to your word the bytes are taken from where you stand, going on writes them again."""
        if "below" in expected and self._halted is not None:
            pc, low, data = expected["below"]
            row = self._halted[0]
            if row[3] == pc and low <= row[2] < low + len(data):
                self.emu.memory.write(row[2], data[row[2] - low:])
        super().compare(expected, settle)

    def play(self, ops: List[Entry], target: Optional[int] = None) -> List[Entry]:
        self.index_of = {id(entry): index for index, entry in enumerate(ops)}
        self._ops = ops
        return super().play(ops, target)

    def _marked(self, entry: Entry) -> Entry:
        goal = self.goal is not None and entry is self.goal[0]
        if entry.mark is not None and entry.mark[0] in ("hit", "slice") and goal:
            # the place looked for lies inside a run the past ended itself: stop there, short of the run's own mark
            self.running = (entry, 1)
            batch, rows, events = self._batch(entry), self._rows(entry, 1), self._events(entry, 1)
            self._restart()
            self._aim()
            self._to_stop(batch, rows, events)              # raises _Found at the goal's hit
            raise Diverged(self.agreed, self.emu.frame_total, "the hit was not met again")
        if entry.mark is not None and entry.mark[0] == "hit" and id(entry) in self.known:
            self.running = (entry, 1)
            batch, rows, events = self._batch(entry), self._rows(entry, 1), self._events(entry, 1)
            self._restart()                 # the number learnt was counted from this run's start
            self._aim()
            raw = self._one(batch, rows, events)
            if _stop_data(raw) != entry.data:
                raise Diverged(self.agreed, self.emu.frame_total, "a run stopped at another place")
            self.running = None
            return entry
        return super()._marked(entry)

    # ---- single steps ----
    def _step(self, entry: Entry) -> None:
        """The script's step, one instruction at a time: a breakpoint a step goes over is a place too, and a step is
        not counted as a hit of one."""
        emu = self.emu
        index, total = self.index_of.get(id(entry), -1), _taken(entry)
        breaks = {m.addr: m for m in self.matchers if m.cls == "b"}
        start = emu.frame_total
        self.running = (entry, 0)
        raw = None
        for number in range(1, total + 1):
            if breaks and (number > 1 or not self._after_breakpoint(index)):
                pc = self._stands()[0]
                if pc in breaks:
                    self._keep(Found(index, number, breaks[pc]))
            hits = self.status()[2]
            self._aim()
            raw = _raw_of(self.send("step", (1,))[0])
            emu._stop, emu._open_frame = emu._stop_info(raw), raw.frame_open
            self._widened()
            if self.status()[8] == 1:
                self._halt(self.status()[2], index, number, False)
            for row in self.rows(hits + 1):
                self._seen = row[0]
                for matcher in self.matchers:
                    if matcher.cls != "b" and matcher.takes(row):
                        self._keep(Found(index, number, matcher, exact=False))
                        break
        if raw is not None and entry.data is not None and _stop_data(raw) != entry.data:
            raise Diverged(self.agreed, emu.frame_total, "a step ended at another place")
        self.running = None
        if emu.frame_total > start and raw is not None and not raw.frame_open:
            self.on_frame(emu.frame_total)

    def _after_breakpoint(self, index: int) -> bool:
        """Whether the entry starts where a breakpoint stopped a run: that place was passed then, not again."""
        before = next((e for e in reversed(self._ops[:max(index, 0)]) if e.kind in ("stop", *_MOVES)), None)
        return before is not None and before.data is not None and before.data[0] == _abi.AZH_STOP_BREAKPOINT


def _steps(at: int, count: int, mark: Optional[tuple]) -> List[Entry]:
    """The history entries of ``count`` single steps."""
    return [Entry("step", at, (n,), note=n, mark=mark)
            for n in [_ONE_STEP] * (count // _ONE_STEP) + ([count % _ONE_STEP] if count % _ONE_STEP else [])]


def _current(emu: Any) -> Optional[int]:
    """The thread the guest stands in, None between two."""
    emu._drop_domains()
    try:
        return emu.regs().tid
    except ArgumentError:
        return None


def _taken(entry: Entry) -> int:
    """The single steps a step entry took."""
    return entry.args[0] if entry.note is None else entry.note


def _last_move(ops: List[Entry]) -> Optional[int]:
    return next((j for j in range(len(ops) - 1, -1, -1) if ops[j].kind in _MOVES), None)


class Reverse:
    """The work of one ``Past`` call that moves or looks backwards."""

    def __init__(self, past: "Past", what: str) -> None:
        self.past = past
        self.emu = past._ready(what)
        self.r = past._r
        if not self.emu._exact_watch:
            raise ArgumentError(f"{what}() needs a boot with exact_watch=True")
        if not self.r.recorder.counts():
            raise NeedsLazpyCore(f"{what}() needs core lazpy.13 or newer")
        self.loose = False          # a step back was placed by the thread's registers alone

    # ---- places ----
    def _place(self, reason: str, **more: Any) -> Place:
        """Where the guest stands now."""
        emu = self.emu
        frame = emu.frame_total + (1 if emu._frame_is_open() else 0)
        try:
            regs = emu.regs()
        except ArgumentError:
            return Place(frame, reason, None, None, None, **more)
        return Place(frame, reason, regs.pc, emu._place(regs.pc), regs.tid, stack=tuple(emu.backtrace(regs.tid)),
                     **more)

    def _oldest(self) -> int:
        """The index of the oldest point a replay can start from and reach the present."""
        points = self.r.ring.points
        first = len(points) - 1
        title = self.emu._title_now
        while first > 0:
            older = points[first - 1]
            if older.journal.broken_at is not None or (older.title and title and older.title != title):
                break
            first -= 1
        return first

    def _to_start(self) -> None:
        index = self._oldest()
        self.past._walk_to(index, [], None)

    # ---- last() and cont() ----
    def search(self, matchers: Tuple[Matcher, ...]) -> Tuple[Optional[tuple], Dict[int, int]]:
        """((point, its history, the place) of the last hit before where the guest stands, or None; the hit numbers of
        your stops learnt on the way)."""
        self.r._here()                      # before the walks count the points: see _stretch
        newest = [True]
        known: Dict[int, int] = {}

        def make(rewinder: Any, point: Any) -> Counted:
            return Counted(rewinder, point, matchers, known)

        def look(walk: Counted, ops: List[Entry], check: Any) -> Any:
            is_newest, newest[0] = newest[0], False
            walk.replay(ops)
            check()
            found = list(walk.found)
            last = _last_move(ops)
            if is_newest and last is not None:      # the hit the guest stands at does not count
                found = [f for f in found if not self._is_present(walk, ops, last, f)]
            return (walk.point, ops, found[-1]) if found else None

        answer, _ = self.past._search(look, make)
        return answer, known

    @staticmethod
    def _is_present(walk: Counted, ops: List[Entry], last: int, found: Found) -> bool:
        entry = ops[last]
        if found.entry != last:
            return False
        if entry.kind == "step":
            return (entry.data is not None and entry.data[0] in _STOPS and found.piece == _taken(entry)
                    and found.matcher.cls != "b")
        return found.number == walk.stopped_at.get(id(entry))

    def visit(self, answer: tuple, matchers: Tuple[Matcher, ...], known: Dict[int, int], go: bool,
              look: Any) -> Any:
        """Walk to ``found``, call ``look()`` there, and stay (``go``) or put the guest back."""
        past, r, emu = self.past, self.r, self.emu
        point, ops, found = answer
        client = emu._client
        index = r.ring.points.index(point)
        saved = (emu._stop, emu._open_frame, emu._held, emu._crashed, client._crash)
        here = r._here()
        now_print = None
        entry = ops[found.entry]
        emu._drop_domains()
        past._quiet(r, True)
        stayed = False
        try:
            if here is None and not go:
                now_print = Walk(r, r.ring.points[-1]).fingerprint()
            if found.number:
                walk = Counted(r, point, matchers, known, goal=(entry, found.piece, found.number))
                walk.enter()
                try:
                    walk.play(ops)
                    raise Diverged(walk.agreed, emu.frame_total, "the hit was not met again")
                except _Found:
                    pass
                keep = self._history(walk, found)
            else:                                       # before a single step of the script's
                walk = Walk(r, point)
                walk.enter()
                keep = ops[:found.entry]
                if found.piece > 1:
                    keep.append(Entry("step", entry.at, (found.piece - 1,), note=found.piece - 1,
                                      mark=("walk",)))
                walk.play(keep)
                keep = walk.done
            answer = look()
            if go:
                stayed = True
                past._quiet(r, False)
                self._commit(index, keep)
            return answer
        except Diverged as exc:
            raise client.annotate(StateError(f"{exc}; the guest now stands at frame {emu.frame_total}")) from exc
        finally:
            if not stayed:
                if not client.closed and not client.reply_pending:
                    past._put_back(here, saved, now_print)
                past._quiet(r, False)

    def _history(self, walk: Counted, found: Found) -> List[Entry]:
        """The history of a walk that stopped at ``found``, inside the frame ``found.piece`` of its entry."""
        entry = walk.goal[0]                            # type: ignore[index]
        emu = self.emu
        stop = _stop_data(walk.raw)
        keep = list(walk.done)
        if entry.mark is None and found.piece > 1:
            keep.append(walk.trimmed(entry, found.piece - 1))
        matcher = found.matcher
        args: Tuple[Any, ...] = (walk._rows(entry, found.piece).tobytes(), entry.args[1])
        if len(entry.args) > 3:
            args += (None, walk._events(entry, found.piece))
        opened = walk.raw.frame_open                    # 0: the stop came in the frame's last turn
        at = emu.frame_total - (0 if opened else 1)
        # a marked run is sent again from its start, so its hits are numbered from there
        # the query's own items, listed only around the run: a replay must count the same hits as this walk did
        extras = [item for item in map(walk.item, walk.matchers) if item is not None]
        keep.extend(Entry(kind, at, args_) for kind, args_ in extras)
        keep.append(Entry("run", at, args, emu._held, 1 - opened, opened, _abi.STOP_NAMES[stop[0]], data=stop,
                          mark=("hit", matcher.cls, matcher.addr, matcher.length,
                                found.number - (walk.piece_hits if entry.mark is None else 0))))
        keep.append(Entry("stop", emu.frame_total, data=stop))
        for kind, args_ in extras:
            off = (_abi.AZH_DBG_DEL, *args_[1:])
            walk.send(kind, off)
            keep.append(Entry(kind, emu.frame_total, off))
        return keep

    def _commit(self, index: int, keep: List[Entry]) -> None:
        from . import _split

        r = self.r
        r._busy = True
        try:
            self.past._stand(index, keep)
            _split.changed(self.emu, "load", ())
        finally:
            r._busy = False

    def last(self, matcher: Matcher, go: bool) -> Place:
        emu = self.emu
        listed = emu.watchpoints._entries.get(matcher.addr)
        if matcher.cls != "b" and listed is not None and listed != (matcher.length, matcher.cls):
            raise ArgumentError(f"a watchpoint of yours at {matcher.addr:#x} has another length or kind")
        answer, known = self.search((matcher,))
        if answer is None:              # nothing found: the guest and the past stay as they are, ``go`` or not
            return Place(self.r.ring.points[self._oldest()].frame, "history_start", None, None, None)
        return self.visit(answer, (matcher,), known, go, lambda: self._here_is(answer[2]))

    def cont(self) -> Place:
        emu = self.emu
        matchers = tuple([Matcher("b", addr) for addr in emu.breakpoints]
                         + [Matcher(kind, addr, length)
                            for addr, (length, kind) in sorted(emu.watchpoints._entries.items())])
        answer, known = self.search(matchers) if matchers else (None, {})
        if answer is None:
            self._to_start()
            return self._place("history_start")
        return self.visit(answer, matchers, known, True, lambda: self._here_is(answer[2]))

    def _here_is(self, found: Found) -> Place:
        """The place the walk for ``found`` stands at."""
        matcher = found.matcher
        if matcher.cls == "b":
            return self._place("breakpoint", addr=matcher.addr)
        value = bytes(self.emu.memory.read(matcher.addr, matcher.length))
        place = self._place("watchpoint", addr=matcher.addr, value=value)
        if found.exact or not found.number:     # before the instruction, or before the single step that ran it
            return place
        return replace(place, pc=found.pc, function=self.emu._place(found.pc),
                       note="this instruction has already run: the value is the one after it")

    # ---- step() ----
    def step_back(self, count: int) -> None:
        left = count
        while left:
            left -= self._back(left)

    def _stretch(self) -> Tuple[int, List[Entry], int]:
        """(the point, its history, the index of the last run or step in it) that brought the guest where it stands."""
        # a way back to here is saved before the walks: saving it later could push out the oldest point and move them all
        self.r._here()
        points = self.r.ring.points
        for index in range(len(points) - 1, self._oldest() - 1, -1):
            ops = points[index].journal.ops
            last = _last_move(ops)
            if last is not None:
                return index, ops, last
        raise self.emu._client.annotate(StateError(self.past._cannot()))

    def _back(self, left: int) -> int:
        """Go back up to ``left`` instructions; return how many."""
        index, ops, last = self._stretch()
        entry = ops[last]
        if entry.kind == "step" and _taken(entry) > 0:
            taken = _taken(entry)
            back = min(left, taken)
            keep = ops[:last]
            keep.extend(_steps(entry.at, taken - back, entry.mark))
            self.past._walk_to(index, keep, None)
            return back
        if entry.kind == "step":                    # it took none
            self.past._walk_to(index, ops[:last], None)
            return 0
        self.past._walk_to(index, self._walk_back(index, ops[:last + 1]), None)
        return 1

    def _walk_back(self, index: int, ops: List[Entry]) -> List[Entry]:
        """The history that ends one instruction before the end of ``ops``, whose last entry is a run."""
        past, r, emu = self.past, self.r, self.emu
        client = emu._client
        point = r.ring.points[index]
        try:
            tid: Optional[int] = emu.regs().tid
        except ArgumentError:
            tid = None
        status = r.recorder.send("past_read", (_abi.AZH_PAST_STATUS, 0, 1), Wait(total=emu.timeout))[1][0]
        hint = status[7] if status[0] and status[6] == tid else None    # ticks into the turn you stand in
        emu._drop_domains()
        saved = (emu._stop, emu._open_frame, emu._held, emu._crashed, client._crash)
        stands = None if tid is None else (emu.frame_total, _State.of(emu, tid, None))
        here = r._here()
        past._quiet(r, True)
        done = False
        now_print = None
        try:
            if here is None:
                now_print = Walk(r, point).fingerprint()
            mid = ops[-1].stopped in ("breakpoint", "watchpoint", "slice")      # inside a turn of the thread
            target, begun = None, []
            if mid and tid is not None:
                # the frame you stand in is replayed as the walks below will run it, or the two differ by some cycles
                walk = self._at(point, ops, (ops[-1], ops[-1].frames + ops[-1].open))
                begun = walk.listed()               # the turns of that frame, up to the one you stand in
                target = _State.of(emu, tid, walk.fingerprint())
                if ops[-1].stopped == "watchpoint":     # every instruction of a walk is counted, so it comes out later
                    target = replace(target, over=_BLOCK)
                frame, present = stands
                if (emu.frame_total != frame or target.regs != present.regs
                        or abs(target.cycles - present.cycles) > _NEAR):
                    raise Diverged(walk.agreed, frame, "the replay did not arrive where you stand")
            keep = self._find(point, ops, tid, target, hint, begun)
            done = True
            return keep
        except Diverged as exc:
            raise client.annotate(StateError(f"{exc}; the guest now stands at frame {emu.frame_total}")) from exc
        finally:
            if not done and not client.closed and not client.reply_pending:
                past._put_back(here, saved, now_print)
            past._quiet(r, False)

    @staticmethod
    def _pieces(ops: List[Entry]) -> Iterator[Tuple[int, Entry, int]]:
        """(index, entry, frame of it) of every frame the runs of ``ops`` went through, newest first."""
        for at in range(len(ops) - 1, -1, -1):
            entry = ops[at]
            if entry.kind == "run":
                for piece in range(1 if entry.mark else entry.frames + entry.open, 0, -1):
                    yield at, entry, piece

    def _find(self, point: Any, ops: List[Entry], tid: Optional[int], target: Optional["_State"],
              hint: Optional[int], begun: List[tuple]) -> List[Entry]:
        """Look for the instruction before the present in the thread's turns, newest first. ``target`` is the present
        when it lies inside a turn; with none, you stand behind the thread's last turn. ``tid`` None: between two
        threads, the last turn of any."""
        for at, entry, piece in self._pieces(ops):
            prefix = self._prefix(ops, at, piece)
            place = (entry, piece)
            turns = begun or self._turns(point, ops, at, piece)
            begun = []
            if tid is None and turns:
                tid = turns[-1][1]
            for number, _, _, length in reversed([row for row in turns if row[1] == tid]):
                if target is None:
                    ticks, goal = [length], self._end_of_turn(point, prefix, place, number, tid)
                else:
                    ticks, goal = [t for t in (hint, length) if t is not None], target
                # a system call's ticks come in one step: a start inside them lands after it, so also further back
                starts: List[Optional[int]] = [t - back for t in ticks for back in (BACK_TICKS, 8 * BACK_TICKS)
                                               if t > back]
                for budget in [*starts, None]:
                    keep, first = self._walk_from(point, prefix, place, number, tid, budget, goal, length)
                    if keep is not None:
                        return keep
                    if first:       # you stand before this turn's first instruction: the end of the one before
                        target = None
                        break
                hint = None
        raise self.emu._client.annotate(StateError(f"the thread last ran before frame {point.frame + 1}"))

    @staticmethod
    def _prefix(ops: List[Entry], at: int, piece: int) -> List[Entry]:
        """The history up to the start of frame ``piece`` of the run ``ops[at]``."""
        keep = ops[:at]
        if piece > 1:
            keep.append(Walk.trimmed(ops[at], piece - 1))
        return keep

    def _turns(self, point: Any, ops: List[Entry], at: int, piece: int) -> List[tuple]:
        """The turns that frame ``piece`` of the run ``ops[at]`` began, up to where the run stopped."""
        entry = ops[at]
        if entry.mark is None and piece < entry.frames + entry.open:
            entry = Walk.trimmed(entry, piece)
        return self._at(point, [*ops[:at], entry], (entry, piece)).listed()

    def _slice_entry(self, place: tuple, nth: int, ticks: int, pc: Optional[int]) -> Entry:
        entry, piece = place[0], place[1]
        scratch = Walk(self.r, self.r.ring.points[-1])
        args: Tuple[Any, ...] = (scratch._rows(entry, piece).tobytes(), entry.args[1])
        if len(entry.args) > 3:
            args += (None, scratch._events(entry, piece))
        return Entry("run", entry.at + piece - 1, args, entry.held, 0, 1, "slice", mark=("slice", nth, ticks, pc))

    def _at(self, point: Any, ops: List[Entry], fresh: Optional[Tuple[Entry, int]] = None) -> Walk:
        walk = Walk(self.r, point)
        walk.fresh = fresh
        walk.enter()
        walk.play(ops)
        return walk

    def _end_of_turn(self, point: Any, prefix: List[Entry], place: tuple, rel: int, tid: int) -> "_State":
        entry = self._slice_entry(place, rel, _UNTIL_END, None)
        walk = self._at(point, [*prefix, entry])
        return _State.of(walk.emu, tid, None)

    @staticmethod
    def _short_of(walk: Walk, place: tuple, steps: int) -> List[Entry]:
        """The history of ``walk`` and one step less than ``steps``."""
        return [*walk.done, *_steps(place[0].at, steps - 1, ("walk",))]

    def _walk_from(self, point: Any, prefix: List[Entry], place: tuple, rel: int, tid: int, budget: Optional[int],
                   goal: "_State", length: int) -> Tuple[Optional[List[Entry]], bool]:
        """Stand ``budget`` ticks into the turn (None: before its first instruction) and step forward to ``goal``.
        Returns (the history one instruction short of it, or None; whether the goal is the turn's first instruction).
        (None, False): this start is not before the goal."""
        emu = self.emu
        if budget is not None:
            keep = [*prefix, self._slice_entry(place, rel, budget, None)]
        else:
            before = self._at(point, [*prefix, self._slice_entry(place, rel - 1, _UNTIL_END, None)] if rel else prefix)
            if not rel and _current(before.emu) == tid:
                keep = prefix               # the turn is under way where this frame's run starts
            else:
                keep = [*prefix, self._slice_entry(place, rel, 0, before.emu.regs(tid).pc)]
        walk = self._at(point, keep)
        if walk.send("cycles", ()) > goal.cycles + goal.over:      # this start lies past the goal
            return None, False
        loose = 0               # the newest step count where only the thread's registers are the goal's
        best: Optional[Tuple[int, int]] = None      # (ticks off, steps) of the nearest match in guest time
        for steps in range(length - (budget or 0) + _STEP_MARGIN):
            match = goal.met(walk, tid)
            now = walk.send("cycles", ())
            if match == _State.SAME and (best is None or abs(now - goal.cycles) < best[0]):
                best = (abs(now - goal.cycles), steps)
            if match == _State.REGS:
                loose = steps
            # nobody to step, past the goal, or past any step that could be nearer to it than the best one
            if _current(emu) is None or now > goal.cycles + (goal.over if best is None else best[0]):
                break
            walk.send("past_aim", (True, 0, 0, 0, 0))
            raw = _raw_of(walk.send("step", (1,))[0])
            emu._stop, emu._open_frame = emu._stop_info(raw), raw.frame_open
        if best is not None:
            if not best[1]:
                return None, budget is None
            return self._short_of(walk, place, best[1]), False
        if loose:
            # another core does not move under single steps as it does under a run: go by the thread alone
            self.loose = True
            return self._short_of(self._at(point, keep), place, loose), False
        if budget is None:
            raise emu._client.annotate(StateError("the walk from the place before did not meet where you stand"))
        return None, False


@dataclass(frozen=True)
class _State:
    """What a walk looks for: the thread's registers, about this guest time, and (the present) all of memory."""

    regs: tuple
    cycles: int
    print: Optional[dict]
    over: int = _NEAR       # how far past ``cycles`` a walk's clock may be at the same place

    @staticmethod
    def of(emu: Any, tid: int, fingerprint: Optional[dict]) -> "_State":
        emu._drop_domains()
        regs = emu.regs(tid)
        return _State((tuple(regs.r), regs.cpsr), emu.cycles, fingerprint)

    NOT, REGS, SAME = 0, 1, 2

    def met(self, walk: Walk, tid: int) -> int:
        """SAME: the thread's registers, the guest time and (where asked) all of memory are the goal's. REGS: all but
        memory or another thread's registers."""
        emu = walk.emu
        emu._drop_domains()
        regs = emu.regs(tid)
        if (tuple(regs.r), regs.cpsr) != self.regs or not -_NEAR <= walk.send("cycles", ()) - self.cycles <= self.over:
            return self.NOT
        if self.print is None:
            return self.SAME
        found = walk.fingerprint()
        return self.SAME if differs(dict(self.print, cycles=found["cycles"]), found) is None else self.REGS
