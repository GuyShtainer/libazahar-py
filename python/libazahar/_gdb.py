"""The GDB connection of an Emulator: ``emu.gdb_server()`` (docs/plans/phase-22.md 3.2 to 3.6).

:class:`Session` answers one GDB. Everything runs in the thread of the caller of ``serve``, because the worker's client
is not thread safe. GDB's breakpoints and watchpoints are only a wanted set until the guest goes on."""
from __future__ import annotations

import contextlib
import select
import socket
from collections import deque
from typing import TYPE_CHECKING, Callable, Deque, Dict, Iterator, List, NamedTuple, Optional, Set, Tuple

from . import _abi
from . import _gdb_wire as wire
from .debug import BREAK_MAX, WATCH_LEN_MAX, WATCH_MAX
from .errors import ArgumentError, GuestError, GuestMemoryError, HostCrashed, HostError, HostTimeout, StateError
from .results import StopInfo, ThreadInfo

if TYPE_CHECKING:
    from .emulator import Emulator

MEM_MAX = 0x2000                    # the longest ``m``: PacketSize / 2
_REFUSED = (ArgumentError, GuestMemoryError, HostError, StateError)     # a request that failed: GDB gets E01
_WATCH_KINDS = {2: "w", 3: "r", 4: "rw"}                                # Z2 watch, Z3 rwatch, Z4 awatch
_NO_PID = 0xFFFFFFFF
_WATCH_NAMES = {2: b"watch", 3: b"rwatch", 4: b"awatch"}
_ERROR, _OK = b"E01", b"OK"
_SIGINT, _SIGTRAP, _SIGSEGV = 2, 5, 11
RUN_FRAMES = 100_000_000            # the most one ``run`` takes; a longer session is several runs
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
        self.own_watches: Dict[int, Tuple[int, str]] = {}   # what we put into emu.watchpoints: address -> (length, kind)
        self.code_written = False                           # the translated code is stale until a DEL
        self.temporary: Optional[int] = None                # our breakpoint while we wait for a thread
        self.interrupted = False                            # a 0x03 came since the guest went on
        self.gone = False                                   # the client closed its end
        self.crashed = False                                # the guest raised GuestError
        self.dead = False                                   # the worker is gone: nothing can be cleaned up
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
        except (ValueError, *_REFUSED):         # ArgumentError is a ValueError too
            answer = _ERROR
        if answer is not None:
            self.reply(answer)

    def _answer(self, packet: bytes) -> Optional[bytes]:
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
            return b"PacketSize=%x;QStartNoAckMode+;qXfer:features:read+" % wire.PACKET_SIZE
        if packet.startswith(b"qXfer:features:read:target.xml:"):
            offset, length = _range(packet.rsplit(b":", 1)[1])
            chunk = wire.TARGET_XML[offset:offset + length]
            return (b"m" if offset + length < len(wire.TARGET_XML) else b"l") + chunk
        if name == b"qAttached":
            return b"1"
        if name == b"qfThreadInfo":
            return b"m" + b",".join(b"%x" % t.tid for t in self.threads())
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
            self.emu.memory.write(addr, data)
            self.code_written = True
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

    def _resume(self, packet: bytes) -> bytes:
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
        return self._halt_reply(halt)

    @contextlib.contextmanager
    def _worker(self) -> Iterator[None]:
        """Around a call that lets the guest go: after one of these errors the worker answers nothing more."""
        try:
            yield
        except (HostTimeout, HostCrashed, KeyboardInterrupt):
            self.dead = True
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
        try:
            with self._worker():
                result = self.emu.run(RUN_FRAMES)
        except GuestError:
            self.crashed = True
            return _Halt(_SIGSEGV)
        if self.emu._client.closed or result.stopped_by == "guest_exited":
            return _Halt(exited=True)
        if result.stop is not None:
            return _Halt(stop=result.stop)
        if result.stopped_by == "interrupt":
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
