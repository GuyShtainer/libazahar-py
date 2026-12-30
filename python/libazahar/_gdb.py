"""The GDB connection of an Emulator: ``emu.gdb_server()`` (docs/plans/phase-22.md 3.2 to 3.6).

:class:`GdbServer` listens on 127.0.0.1, :class:`Session` answers one GDB and :class:`Poll` looks at the sockets between
two frames. Everything runs in the thread of the caller of ``serve``, because the worker's client is not thread safe.
GDB's breakpoints and watchpoints are only a wanted set until the guest goes on; a session removes what it added."""
from __future__ import annotations

import contextlib
import os
import select
import socket
import time
import weakref
from collections import deque
from typing import TYPE_CHECKING, Callable, Deque, Dict, Iterator, List, NamedTuple, Optional, Set, Tuple

from . import _abi, _split
from . import _gdb_wire as wire
from .debug import BREAK_MAX, WATCH_LEN_MAX, WATCH_MAX
from .errors import (ArgumentError, GuestError, GuestMemoryError, HostCrashed, HostError, HostTimeout, NeedsLazpyCore,
                     StateError)
from .results import Place, StopInfo, ThreadInfo

if TYPE_CHECKING:
    from .emulator import Emulator

HOST = "127.0.0.1"                  # never another address: the protocol has no password
FIRST_BYTE_S = 5.0                  # a connection silent for this long does not count
SELECT_S = 0.5                      # one wait for a socket while the guest stands, so that Ctrl-C is seen
SEND_S = 10.0
QUICK_PART_S = 0.1                  # while a part takes less, the next look comes after twice as many frames
FIRST_CUT, LAST_CUT = 10, 160       # frames between two looks
_FIRST_BYTES = b"+$-\x03"           # how GDB's side may begin; a web page's request does not
_BUSY = b"E.busy: another debugger is connected"

MEM_MAX = 0x2000                    # the longest ``m``: PacketSize / 2
_REFUSED = (ArgumentError, GuestMemoryError, HostError, StateError)     # a request that failed: GDB gets E01
_WATCH_KINDS = {2: "w", 3: "r", 4: "rw"}                                # Z2 watch, Z3 rwatch, Z4 awatch
_NO_PID = 0xFFFFFFFF
_WATCH_NAMES = {2: b"watch", 3: b"rwatch", 4: b"awatch"}
_ERROR, _OK = b"E01", b"OK"
_SIGINT, _SIGTRAP, _SIGSEGV = 2, 5, 11
RUN_FRAMES = 100_000                # frames of one ``run``, which keeps a result per part; then it just runs again
LOOK_EVERY = 200                    # steps of a range step between two looks at the socket


def _range(text: bytes) -> Tuple[int, int]:
    """``addr,len`` of a packet, both hex. ValueError for anything else."""
    addr, length = (int(part, 16) for part in text.split(b","))
    if not (0 <= addr <= 0xFFFFFFFF and length >= 0):
        raise ValueError(text)
    return addr, length


class _Halt(NamedTuple):
    """Why the guest stands: the signal GDB is told, the core's stop when there is one, or ``exited``."""

    signal: int = _SIGTRAP
    stop: Optional[StopInfo] = None
    exited: bool = False


class Session:
    """One connected GDB. ``ended`` is None while the session goes on, else the word ``serve`` returns."""

    def __init__(self, emu: "Emulator", sock: socket.socket, turn_away: Callable[[], None] = lambda: None) -> None:
        """``turn_away`` answers a second client that waits to be let in."""
        self.emu, self.sock, self.turn_away = emu, sock, turn_away
        self.framer = wire.Framer()
        self.events: Deque[wire.Event] = deque()
        self.ended: Optional[str] = None
        self.jit = True                                     # False: the interpreter, which takes no breakpoint
        self.breaks: Set[Tuple[int, int]] = set()           # GDB's (Z type, address with bit 0 cleared)
        self.watches: Dict[int, Tuple[int, int]] = {}       # GDB's address -> (Z type, length)
        self.own_breaks: Set[int] = set()                   # what we put into emu.breakpoints
        self.own_watches: Dict[int, Tuple[int, str]] = {}   # ours in emu.watchpoints: address -> (length, kind)
        self.code_written = False                           # the translated code is stale until a DEL
        self.temporary: Optional[int] = None                # our breakpoint while we wait for a thread
        self.interrupted = False                            # a 0x03 came since the guest went on
        self.gone = False                                   # the client closed its end
        self.crashed = False                                # the guest raised GuestError
        self.dead = False                                   # the worker is gone: nothing can be cleaned up
        self.run_error: Optional[Exception] = None          # what a run raised, a user's hook most likely
        self.stop_signal = _SIGTRAP
        self.stop_tid: Optional[int] = None                 # the thread of the last stop we told GDB
        self.g_thread = 0                                   # ``Hg``; 0: the stop's thread
        self.c_thread = 0                                   # ``Hc``, for a bare ``s``
        self._app_pid: Optional[int] = None
        self._last_reply = b""

    # ---- bytes ----
    def send_raw(self, data: bytes) -> None:
        """Send ``data``; a client that is gone ends the session."""
        try:
            self.sock.sendall(data)
        except OSError:
            self.ended = self.ended or "vanished"

    def reply(self, payload: bytes) -> None:
        self._last_reply = wire.frame(payload)
        self.send_raw(self._last_reply)

    def feed(self, data: bytes) -> None:
        """Take bytes from the socket: acks go out now, events are queued."""
        acks, events = self.framer.feed(data)
        if acks:
            self.send_raw(acks)
        self.events.extend(events)

    def look(self) -> None:
        """A look at the sockets while the guest runs: a 0x03, a client that is gone, a second client. Packets are
        kept for later."""
        self.turn_away()
        if self.gone or not select.select([self.sock], [], [], 0)[0]:
            return
        try:
            data = self.sock.recv(4096)
        except OSError:
            data = b""
        if data:
            self.feed(data)
            self.take_interrupts()
        else:
            self.gone = True

    def take_interrupts(self) -> None:
        for event in [e for e in self.events if e[0] == wire.INTERRUPT]:
            self.events.remove(event)
            self.interrupted = True

    # ---- the session ----
    def serve(self, first: bytes) -> str:
        """Answer until the session is over and return why; ``first`` holds the bytes already read."""
        self.feed(first)
        while self.ended is None:
            while self.events and self.ended is None:
                kind, data = self.events.popleft()
                if kind == wire.PACKET:
                    with self._worker():
                        self.handle(data)
                elif kind == wire.NAK:
                    self.send_raw(self._last_reply)
                elif kind == wire.TOO_LONG:
                    self.ended = "vanished"
                # else a 0x03 while the guest stands: dropped
            if self.ended is None:
                self.turn_away()
                if select.select([self.sock], [], [], SELECT_S)[0]:
                    try:
                        data = self.sock.recv(4096)
                    except OSError:
                        data = b""
                    if data:
                        self.feed(data)
                    else:
                        self.ended = "vanished"
        return self.ended

    def cleanup(self) -> None:
        """Take out what this session put in, and nothing of the user's. Nothing is sent to a worker that is gone."""
        self.drop_temporary()
        if self.dead or self.emu._client.closed:
            return
        self.breaks.clear()
        self.watches.clear()
        self._apply_breaks()
        self._apply_watches()
        self.flush_code()                   # a write that no resume followed

    # ---- threads ----
    def _app(self, threads: Tuple[ThreadInfo, ...]) -> Optional[int]:
        """The app's pid: that of the lowest tid whose pc is in the ELF's ``.text``, else that of the thread ``regs()``
        reads; None (show every thread) when neither gives one."""
        try:
            code = self.emu._code_map()
        except ArgumentError:                   # the ELF changed on disk: GDB has its own
            code = None
        found: List[ThreadInfo] = []
        if code is not None:
            base, data = code.section(".text")
            found = [t for t in threads if base <= t.pc < base + len(data)]
        if not found:
            tid = self._regs_tid()
            found = [t for t in threads if t.tid == tid]
        pid = min(found, key=lambda t: t.tid).pid if found else _NO_PID
        return None if pid == _NO_PID else pid

    def _regs_tid(self) -> Optional[int]:
        try:
            return self.emu.regs().tid
        except _REFUSED:                        # no thread to read: between two frames
            return None

    def threads(self) -> List[ThreadInfo]:
        """The app's threads, and the last stop's thread whosever it is (GDB must be told of it)."""
        threads = self.emu.threads()
        if self._app_pid is None:
            self._app_pid = self._app(threads)
        return [t for t in threads if self._app_pid in (None, t.pid) or t.tid == self.stop_tid]

    def current_tid(self) -> Optional[int]:
        """The last stop's thread, else core 0's current one, else the lowest tid GDB sees."""
        tids = [t.tid for t in self.threads()]
        for tid in (self.stop_tid, self._regs_tid()):
            if tid in tids:
                return tid
        return min(tids, default=None)

    def _g_tid(self) -> Optional[int]:
        return self.g_thread if self.g_thread > 0 else self.current_tid()

    def stop_reply(self, watch: bytes = b"") -> bytes:
        """``T<signal>``, the watch field if any, and the thread."""
        tid = self.current_tid()
        return b"T%02x" % self.stop_signal + watch + (b"" if tid is None else b"thread:%x;" % tid)

    # ---- packets ----
    def handle(self, packet: bytes) -> None:
        """Answer one packet. A packet we do not know gets the empty answer; one that cannot be done gets E01."""
        try:
            answer = self._answer(packet)
        except (ValueError, *_REFUSED) as exc:  # ArgumentError is a ValueError too
            if exc is self.run_error:           # not a bad packet: the script must see it
                raise
            answer = _ERROR
        if answer is not None:
            self.reply(answer)

    def _answer(self, packet: bytes) -> Optional[bytes]:
        if packet in (b"bs", b"bc") and self.goes_back():   # before the crash's X0b: from a crash one can go back
            return self._backwards(packet)
        head, rest = packet[:1], packet[1:]
        if head == b"q":
            return self._query(packet)
        if head == b"m":
            return self._read(rest)
        if head in (b"M", b"X"):
            return self._write(rest, binary=head == b"X")
        if head in (b"Z", b"z"):
            return self._point(head == b"Z", rest)
        if head == b"g" and not rest:
            return wire.pack_g(self.emu.regs(self._g_tid())).hex().encode()
        if head == b"P":
            return self._write_register(rest)
        if head == b"H":
            if rest[:1] == b"g":
                self.g_thread = int(rest[1:], 16)
            elif rest[:1] == b"c":
                self.c_thread = int(rest[1:], 16)
            return _OK
        if head == b"T":
            return _OK if int(rest, 16) in [t.tid for t in self.threads()] else _ERROR
        if head in (b"c", b"C", b"s", b"S") or packet.startswith(b"vCont;"):
            return self._resume(packet)
        if packet == b"vCont?":
            return b"vCont;c;C;s;S;r"
        if packet == b"?":
            return self.stop_reply()
        if packet == b"QStartNoAckMode":
            self.reply(_OK)
            self.framer.no_ack = True
            return None
        if head == b"D":
            self.ended = "detached"
            return _OK
        if packet.startswith(b"vKill"):
            self.ended = "killed"
            return _OK
        if packet == b"k":
            self.ended = "killed"
            return None
        return b""

    def _query(self, packet: bytes) -> bytes:
        name = packet.split(b":", 1)[0].split(b",", 1)[0]
        if name == b"qSupported":
            features = b"PacketSize=%x;QStartNoAckMode+;qXfer:features:read+" % wire.PACKET_SIZE
            return features + (b";ReverseStep+;ReverseContinue+" if self.goes_back() else b"")
        if packet.startswith(b"qXfer:features:read:target.xml:"):
            offset, length = _range(packet.rsplit(b":", 1)[1])
            chunk = wire.TARGET_XML[offset:offset + length]
            return (b"m" if offset + length < len(wire.TARGET_XML) else b"l") + chunk
        if name == b"qAttached":
            return b"1"
        if name == b"qfThreadInfo":
            tids = [b"%x" % t.tid for t in self.threads()]
            return b"m" + b",".join(tids) if tids else b"l"
        if name == b"qsThreadInfo":
            return b"l"
        if name == b"qC":
            tid = self.current_tid()
            return b"" if tid is None else b"QC%x" % tid
        if name == b"qThreadExtraInfo":
            tid = int(packet.split(b",", 1)[1], 16)
            info = next((t for t in self.threads() if t.tid == tid), None)
            return _ERROR if info is None else f"core {info.core} {info.status_name}".encode().hex().encode()
        return b""

    def _read(self, rest: bytes) -> bytes:
        addr, length = _range(rest)
        if not 1 <= length <= MEM_MAX:
            return _ERROR
        return self.emu.memory.read(addr, length).hex().encode()

    def _write(self, rest: bytes, *, binary: bool) -> bytes:
        where, data = rest.split(b":", 1)
        addr, length = _range(where)
        if not binary:
            data = bytes.fromhex(data.decode("ascii"))
        if len(data) != length:
            return _ERROR
        if data:                                    # GDB probes with "X addr,0:"
            self.code_written = True         # first: a write that fails halfway has changed code too
            self.emu.memory.write(addr, data)
        return _OK

    def _write_register(self, rest: bytes) -> bytes:
        number, value = rest.split(b"=", 1)
        indexes = wire.reg_index(int(number, 16))
        data = bytes.fromhex(value.decode("ascii"))
        if not indexes or len(data) != 4 * len(indexes):
            return _ERROR
        tid = self._g_tid()
        for at, index in enumerate(indexes):
            self.emu.set_reg(index, int.from_bytes(data[4 * at:4 * at + 4], "little"), tid)
        return _OK

    # ---- breakpoints and watchpoints: checked here, applied when the guest goes on ----
    def _point(self, add: bool, rest: bytes) -> bytes:
        """``Z``/``z``: change the wanted set. Everything the core would refuse later is refused now, because at the
        resume GDB has already been told OK."""
        fields = rest.split(b";", 1)[0].split(b",")
        kind, addr, length = (int(field, 16) for field in fields)
        if kind in (0, 1):
            entry = (kind, addr & ~1)
            if not add:
                self.breaks.discard(entry)
            elif self._break_fits(entry[1]):
                self.breaks.add(entry)
            else:
                return _ERROR
        elif kind in _WATCH_KINDS:
            if not add:
                if self.watches.get(addr) == (kind, length):
                    del self.watches[addr]
            elif self._watch_fits(kind, addr, length):
                self.watches[addr] = (kind, length)
            else:
                return _ERROR
        else:
            return b""
        return _OK

    def user_breaks(self) -> Set[int]:
        return {a & ~1 for a in self.emu.breakpoints if a not in self.own_breaks and a != self.temporary}

    def wanted_breaks(self) -> Set[int]:
        return {addr for _, addr in self.breaks}

    def _break_fits(self, addr: int) -> bool:
        if not (self.jit and 0 <= addr <= 0xFFFFFFFF):
            return False
        user, wanted = self.user_breaks(), self.wanted_breaks()
        listed = sum(a not in self.own_breaks for a in self.emu.breakpoints) + len(wanted - user)
        return addr in user | wanted or listed < BREAK_MAX

    def user_watches(self) -> Dict[int, Tuple[int, str]]:
        return {a: (n, k) for a, n, k in self.emu.watchpoints if self.own_watches.get(a) != (n, k)}

    def _watch_fits(self, kind: int, addr: int, length: int) -> bool:
        if not (1 <= length <= WATCH_LEN_MAX and 0 <= addr and addr + length <= 1 << 32):
            return False
        user = self.user_watches()
        if self.watches.get(addr, (kind, length)) != (kind, length):
            return False
        if user.get(addr, (length, _WATCH_KINDS[kind])) != (length, _WATCH_KINDS[kind]):
            return False
        if addr not in user and addr not in self.watches and len(set(user) | set(self.watches)) >= WATCH_MAX:
            return False
        self.emu.memory.read(addr, length)          # an unmapped range raises: E01
        return True

    # ---- resuming ----
    def probe(self) -> None:
        """The interpreter takes no breakpoint: a DEL of address 0, which is not set, tells. It costs nothing else."""
        try:
            self.emu._debug_request("break", (_abi.AZH_DBG_DEL, 0))
        except ArgumentError:
            self.jit = False

    def _apply_breaks(self) -> None:
        """Make our part of ``emu.breakpoints`` the wanted set less the user's: removals before additions."""
        desired = self.wanted_breaks() - self.user_breaks()
        present = set(self.emu.breakpoints)
        for addr in sorted(self.own_breaks - desired):
            if addr in present:                     # a hook may have removed it
                self.emu.breakpoints.remove(addr)
            self.own_breaks.discard(addr)
        for addr in sorted(desired - (self.own_breaks & present)):
            self.emu.breakpoints.add(addr)
            self.own_breaks.add(addr)

    def _apply_watches(self) -> None:
        user = self.user_watches()
        desired = {a: (n, _WATCH_KINDS[t]) for a, (t, n) in self.watches.items() if a not in user}
        present = {a: (n, k) for a, n, k in self.emu.watchpoints}
        for addr, entry in list(self.own_watches.items()):
            if desired.get(addr) != entry:
                if present.get(addr) == entry:
                    self.emu.watchpoints.remove(addr)
                del self.own_watches[addr]
        for addr, entry in sorted(desired.items()):
            if self.own_watches.get(addr) != entry or present.get(addr) != entry:
                self.emu.watchpoints.add(addr, *entry)
                self.own_watches[addr] = entry

    def flush_code(self) -> None:
        """After a write into memory: a DEL, listed or not, clears the translated code on every core."""
        if self.code_written and self.jit:
            self.emu._debug_request("break", (_abi.AZH_DBG_DEL, 0))
        self.code_written = False

    def _resume(self, packet: bytes) -> Optional[bytes]:
        """``c``, ``s`` and ``vCont``; the signal of ``C`` and ``S`` is ignored. The answer is the next stop."""
        if packet.startswith(b"vCont;"):
            actions = [action.partition(b":") for action in packet[6:].split(b";") if action]
        else:
            actions = [(packet[:1], b"", b"")]
        step = next((a for a in actions if a[0][:1] in (b"s", b"S", b"r")), None)
        if step is None:
            go = self._continue
        else:                                       # only the named thread moves, whatever else the packet says
            action, _, thread = step
            tid = int(thread, 16) if thread else self.c_thread
            if tid <= 0:
                tid = self.current_tid() or 0
            low, high = _range(action[1:]) if action[:1] == b"r" else (0, 0)
            go = lambda: self._step(tid, low, high)
        if self.crashed:
            self.ended = "crashed"
            return b"X0b"
        self.interrupted = False
        self.take_interrupts()                      # one that came right behind the resume counts
        try:
            halt = go()
        except (HostTimeout, HostCrashed):
            self.reply(b"X09")
            raise
        if self.gone and not halt.exited:
            self.ended = "vanished"
            return None
        return self._halt_reply(halt)

    @contextlib.contextmanager
    def _worker(self) -> Iterator[None]:
        """Around a call that reaches the worker: it answers nothing more after a timeout, a crash, or a Ctrl-C that
        left a reply unread."""
        try:
            yield
        except (HostTimeout, HostCrashed):
            self.dead = True
            raise
        except KeyboardInterrupt:
            self.dead = self.dead or self.emu._client.reply_pending
            raise

    def _continue(self) -> _Halt:
        self._apply_breaks()
        self._apply_watches()
        self.flush_code()
        while True:
            halt = self._run()
            if halt is not None:
                return halt

    def _run(self) -> Optional[_Halt]:
        """One ``emu.run``. None: its frames all ran and nothing stopped it."""
        poll = Poll(self)
        _split.attach(self.emu, poll)
        try:
            with self._worker():
                result = self.emu.run(RUN_FRAMES)
        except GuestError:
            self.crashed = True
            return _Halt(_SIGSEGV)
        except Exception as exc:
            self.run_error = exc
            raise
        finally:
            _split.detach(self.emu, poll)
        if self.emu._client.closed or result.stopped_by == "guest_exited":
            return _Halt(exited=True)
        if result.stopped_by == "app_crashed" and self.goes_back():      # a kept past reports the crash like this
            self.crashed = True
            return _Halt(_SIGSEGV)
        if self.gone:                           # the guest stays where it is
            return _Halt(_SIGINT)
        if result.stop is not None:
            return _Halt(stop=result.stop)
        if self.interrupted or result.stopped_by == "interrupt":
            return _Halt(_SIGINT)
        return None if result.stopped_by == "frames" else _Halt()

    def _step(self, tid: int, low: int, high: int) -> _Halt:
        """One step of ``tid``; with a range, steps until the pc leaves it or stands on a breakpoint."""
        self._apply_watches()
        self.flush_code()
        steps = 0
        while True:
            halt, plain = self._step_one(tid)
            if not plain or halt.stop is None:
                return halt
            pc = halt.stop.pc & ~1
            if not low <= pc < high or pc in self.wanted_breaks() | self.user_breaks():
                return halt
            steps += 1
            if steps % LOOK_EVERY == 0:
                self.look()
                if self.interrupted or self.gone:
                    return _Halt(_SIGINT, halt.stop)

    def _step_one(self, tid: int) -> Tuple[_Halt, bool]:
        """One instruction of thread ``tid``. The bool is True for a step that simply ran; False when the thread blocked
        or something else ended it, which also ends a range.

        The core steps the thread ``regs()`` reads, so ``emu.step`` is called only when that is ``tid``; else, and when
        the step blocked the thread, the guest runs until ``tid`` is back at its saved pc."""
        switched: Optional[StopInfo] = None
        while True:
            if switched is None and self._regs_tid() == tid:
                try:
                    with self._worker():
                        stop = self.emu.step(1)
                except GuestError:
                    self.crashed = True
                    return _Halt(_SIGSEGV), False
                if stop.reason != "thread_switch":
                    return _Halt(stop=stop), stop.reason == "frames"
                switched = stop
            thread = next((t for t in self.emu.threads() if t.tid == tid), None)
            if thread is None:
                return _Halt(), False
            arrived, halt = self._wait_for(tid, thread.pc & ~1, _Halt(stop=switched))
            if not arrived or switched is not None:
                return halt, False

    def _wait_for(self, tid: int, addr: int, give_up: _Halt) -> Tuple[bool, _Halt]:
        """Run until thread ``tid`` hits ``addr``, with a breakpoint of our own there that is removed again. (True, that
        stop), or (False, why the run ended first); (False, ``give_up``) when no breakpoint can be set."""
        self._apply_breaks()
        self._apply_watches()
        if addr not in {a & ~1 for a in self.emu.breakpoints}:
            if not self.jit or len(self.emu.breakpoints) >= BREAK_MAX:
                return False, give_up
            self.emu.breakpoints.add(addr)
            self.temporary = addr
        try:
            while True:
                halt = self._run()
                if halt is None:
                    continue
                stop = halt.stop
                if stop is None or stop.reason != "breakpoint" or stop.pc & ~1 != addr:
                    return False, halt
                if stop.tid == tid:
                    return True, halt
                if addr in self.wanted_breaks() | self.user_breaks():
                    return False, halt
        finally:
            self.drop_temporary()

    def drop_temporary(self) -> None:
        addr, self.temporary = self.temporary, None
        if addr is not None and not self.dead and not self.emu._client.closed and addr in set(self.emu.breakpoints):
            self.emu.breakpoints.remove(addr)

    # ---- backwards ----
    def goes_back(self) -> bool:
        """Whether GDB is offered reverse step and continue: a boot that keeps the past (Rewind(debug=True))."""
        rewind = self.emu._rewind
        return rewind is not None and rewind.recorder is not None and rewind.recorder.counts() and self.emu._exact_watch

    def _backwards(self, packet: bytes) -> bytes:
        """``bs`` and ``bc``. A refusal is shown as console text and followed by where the guest stands: GDB shows an
        E packet here as an ordinary stop."""
        self.interrupted = False
        stood = self._stands() if packet == b"bs" else None
        stuck = False
        try:
            place = self._step_back() if packet == b"bs" else self._continue_back()
        except (HostTimeout, HostCrashed):
            self.reply(b"X09")
            raise
        except (NeedsLazpyCore, *_REFUSED) as exc:
            place = None
            self._say(f"backwards: {exc}")
            # GDB asks again and again while the line it stands in does not change: tell it the log ends here
            stuck = packet == b"bs" and not self.emu._client.closed and self._stands() == stood
        if self.emu._client.closed:
            self.ended = "exited"
            return b"X09"
        self.look()                                 # a 0x03 sent during the walk ends it with that signal
        self.take_interrupts()
        pressed, self.interrupted = self.interrupted, False
        self.crashed = self.emu._crashed
        self.stop_signal, self.g_thread = _SIGINT if pressed else _SIGTRAP, 0
        if place is not None:
            self.stop_tid = place.thread
            if place.note:
                self._say(f"backwards: {place.note}")
        self.stop_tid = self.current_tid()
        if pressed:                                 # no log field: GDB would show the end of the log, not the signal
            return self.stop_reply(b"")
        if stuck:
            return self.stop_reply(b"replaylog:begin;")
        return self.stop_reply(b"" if place is None else self._place_field(place))

    def _stands(self) -> tuple:
        """Where the guest is: the same before and after means it did not move."""
        return self.emu.frame_total, self.emu.cycles

    def _step_back(self) -> Place:
        tid = self.c_thread if self.c_thread > 0 else self.current_tid()
        standing = self._regs_tid()
        if tid != standing:
            raise StateError(f"only thread {standing}, the one the guest stands in, can step backwards, not {tid}")
        return self.emu.past.step()

    def _continue_back(self) -> Place:
        self._apply_breaks()
        self._apply_watches()
        self.flush_code()
        return self.emu.past.cont()

    def _place_field(self, place: Place) -> bytes:
        """What a backwards stop says beside its thread: the watch of GDB's that was met, or the start of the past."""
        if place.reason == "history_start":
            return b"replaylog:begin;"
        if place.reason != "watchpoint" or place.addr not in self.watches:
            return b""
        return b"%s:%x;" % (_WATCH_NAMES[self.watches[place.addr][0]], place.addr)

    def _say(self, text: str) -> None:
        """Text on GDB's console, ahead of the stop reply."""
        self.reply(b"O" + (text + "\n").encode().hex().encode())

    def _halt_reply(self, halt: _Halt) -> bytes:
        if halt.exited:
            self.ended = "exited"
            return b"W00"
        self.stop_signal, self.g_thread = halt.signal, 0
        if halt.stop is not None:
            self.stop_tid = halt.stop.tid
        self.stop_tid = self.current_tid()
        return self.stop_reply(self._watch_field(halt.stop))

    def _watch_field(self, stop: Optional[StopInfo]) -> bytes:
        """``watch:<addr>;`` for a stop in one of GDB's watched ranges: the first watched byte of the overlap, since GDB
        matches by address and the access may start below the range. A watch that is only the user's gives nothing."""
        if stop is None or stop.reason != "watchpoint":
            return b""
        end = stop.addr + max(stop.size, 1)
        for addr, (kind, length) in sorted(self.watches.items()):
            if stop.addr < addr + length and addr < end:
                return b"%s:%x;" % (_WATCH_NAMES[kind], max(addr, stop.addr))
        return b""


class Poll(_split.Cutter):
    """Looks at the sockets between two frames of one run, and ends the run for a 0x03 or a client that is gone. The
    first look comes after 10 frames; the distance doubles up to 160 while a part is quick and shrinks again, down to
    10, after a slow one."""

    order = 70

    def __init__(self, session: Session) -> None:
        self.session = session
        self._due = 0
        self._distance = FIRST_CUT
        self._began = 0.0

    def next_cut(self, frame: int) -> int:
        if self._due <= frame:              # a fixed frame: another cutter's shorter parts must not push it away
            self._due = frame + self._distance
        return self._due

    def before_part(self, frame: int, is_open: bool) -> None:
        self._stop_if_asked()
        self._began = time.monotonic()

    def part_done(self, part: _split.Part) -> None:
        took = time.monotonic() - self._began
        if took >= QUICK_PART_S:
            self._distance = max(FIRST_CUT, int(self._distance * QUICK_PART_S / took))
        elif part.first - 1 + part.frames >= self._due:
            self._distance = min(2 * self._distance, LAST_CUT)
        self.session.look()
        self._stop_if_asked()

    def _stop_if_asked(self) -> None:
        if self.session.interrupted or self.session.gone:
            _split.request_stop(self.session.emu, "interrupt")


def _listen(port: int) -> socket.socket:
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Windows would let a second program bind the same port; elsewhere a fixed port must be free again at once
        option = socket.SO_EXCLUSIVEADDRUSE if os.name == "nt" else socket.SO_REUSEADDR
        listener.setsockopt(socket.SOL_SOCKET, option, 1)
        listener.bind((HOST, port))
        listener.listen(4)
        listener.settimeout(1.0)
    except OSError:
        listener.close()
        raise
    return listener


def _refuse_rewind(emu: "Emulator") -> None:
    """A server goes with a kept past (Rewind(debug=True)), which records what GDB does; not with plain rewind=."""
    if emu._rewind is not None and emu._rewind.recorder is None:
        raise emu._client.annotate(StateError(
            "gdb_server() does not go with rewind=: boot without rewind= (or with Rewind(debug=True))"))


class GdbServer:
    """A GDB remote server for one Emulator, on 127.0.0.1 only: ``target remote 127.0.0.1:<port>``. It has no password:
    while it is open, any program on this computer can connect and then read and change the guest."""

    def __init__(self, emu: "Emulator", port: int = 0) -> None:
        """Listen on ``port`` (0: any free one, see :attr:`port`). ArgumentError for a bad port, NeedsLazpyCore on a
        core without debugging, HostError when the port cannot be had."""
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 0xFFFF:
            raise ArgumentError(f"port {port!r} must be an integer 0..65535")
        emu._refuse_in_group()
        _refuse_rewind(emu)
        _split.refuse_in_callback(emu, "gdb_server")
        with contextlib.suppress(ArgumentError):            # the interpreter refuses it; NeedsLazpyCore goes out
            emu._debug_request("break", (_abi.AZH_DBG_DEL, 0))
        self._emu = emu
        try:
            self._listener: Optional[socket.socket] = _listen(port)
        except OSError as exc:
            raise emu._client.annotate(HostError(f"cannot listen on {HOST}:{port}: {exc}")) from exc
        self.port: int = self._listener.getsockname()[1]
        if emu._gdb_servers is None:
            emu._gdb_servers = weakref.WeakSet()
        emu._gdb_servers.add(self)

    def serve(self, *, wait: Optional[float] = None) -> str:
        """Take one GDB and answer it in this thread until that session is over: ``"detached"``, ``"killed"``,
        ``"vanished"``, ``"exited"`` or ``"crashed"``; ``"no_client"`` when none came in ``wait`` seconds (None: for
        ever). The breakpoints and watchpoints GDB set are removed at the end; yours stay. An error of a run (a hook's,
        HostTimeout, HostCrashed) leaves this call."""
        emu = self._emu
        if self._listener is None:
            raise emu._client.annotate(StateError("this GdbServer is closed"))
        emu._refuse_in_group()
        _refuse_rewind(emu)
        _split.refuse_in_callback(emu, "serve")
        if wait is not None:
            from .emulator import _seconds          # here: emulator imports this module
            wait = _seconds(wait, "wait")
        if emu._client.closed:
            raise emu._client.annotate(HostError("the emulator is closed"))
        client = self._accept(None if wait is None else time.monotonic() + wait)
        if client is None:
            return "no_client"
        sock, first = client
        with sock:
            sock.settimeout(SEND_S)
            session = Session(emu, sock, self._turn_away)
            try:
                session.probe()
                return session.serve(first)
            finally:
                session.cleanup()

    def _accept(self, deadline: Optional[float]) -> Optional[Tuple[socket.socket, bytes]]:
        """The next connection that starts like GDB, with its first bytes; None at ``deadline``."""
        assert self._listener is not None
        while True:
            left = SELECT_S if deadline is None else max(0.0, min(SELECT_S, deadline - time.monotonic()))
            if select.select([self._listener], [], [], left)[0]:
                with contextlib.suppress(OSError):          # gone before it was taken
                    sock = self._listener.accept()[0]
                    first = self._first_bytes(sock)
                    if first:
                        return sock, first
                    sock.close()
            if deadline is not None and time.monotonic() >= deadline:
                return None

    @staticmethod
    def _first_bytes(sock: socket.socket) -> bytes:
        """b"" for a connection that says nothing in time, is gone, or does not speak the protocol."""
        sock.settimeout(FIRST_BYTE_S)
        try:
            data = sock.recv(4096)
        except OSError:
            return b""
        return data if data and data[0] in _FIRST_BYTES else b""

    def _turn_away(self) -> None:
        """Tell a second client that the place is taken, and close it."""
        if self._listener is None or not select.select([self._listener], [], [], 0)[0]:
            return
        with contextlib.suppress(OSError):
            with self._listener.accept()[0] as other:
                other.settimeout(1.0)
                other.sendall(b"+" + wire.frame(_BUSY))
                other.shutdown(socket.SHUT_WR)

    def close(self) -> None:
        """Stop listening. Safe to call twice."""
        if self._listener is not None:
            self._listener.close()
            self._listener = None

    def __enter__(self) -> "GdbServer":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
