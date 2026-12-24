"""The GDB server of phase 22 without a boot: framing (row U5), the answers GDB needs and what reaches the core
(row U6), and every end of a session (row U7). The emulator is a fake that keeps the core's rules for registers, steps
and stops."""
from __future__ import annotations

import socket
import struct
import threading
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Deque, Dict, List, Optional, Tuple

import pytest

from libazahar import _gdb, _split, debug
from libazahar import _gdb_wire as wire
from libazahar.errors import ArgumentError, GuestError, GuestMemoryError, HostTimeout
from libazahar.results import Registers, RunResult, StopInfo, ThreadInfo

ADD, DEL = 1, 2                     # the core's list operations
TEXT, STACK = 0x100000, 0x0FFFF000
ROW_LIMIT_S = 10.0                  # a socket call, and every run or step of the fake: a hang turns the row red
NEXT = Path(__file__).resolve().parents[1] / "data" / "gdb-next.txt"


def raw_packet(body: bytes) -> bytes:
    """A packet as it is on the wire, its body taken as it is (already escaped)."""
    return b"$" + body + b"#%02x" % (sum(body) & 0xFF)


# ---- U5: framing ----
def test_framer_cuts_checks_unescapes_and_acks() -> None:
    framer = wire.Framer()
    packet = raw_packet(b"m100000,4")
    assert framer.feed(packet[:3]) == (b"", [])
    assert framer.feed(packet[3:-1]) == (b"", [])
    assert framer.feed(packet[-1:]) == (b"+", [(wire.PACKET, b"m100000,4")])
    assert framer.feed(b"+$g#00") == (b"-", [])                                  # a bad checksum
    body = b"X100,4:" + b"}\x03}\x5d}\x04\x03"                                   # # } $ escaped, 0x03 as data
    assert framer.feed(raw_packet(body)) == (b"+", [(wire.PACKET, b"X100,4:#}$\x03")])
    assert framer.feed(b"\x03-") == (b"", [(wire.INTERRUPT, b""), (wire.NAK, b"")])
    framer.no_ack = True
    assert framer.feed(packet) == (b"", [(wire.PACKET, b"m100000,4")])
    assert framer.feed(b"$g#00-") == (b"", [])
    assert framer.feed(b"$" + b"a" * (wire.PACKET_SIZE + 8)) == (b"", [(wire.TOO_LONG, b"")])
    assert framer.feed(packet) == (b"", [(wire.PACKET, b"m100000,4")])
    assert wire.frame(b"a}#") == raw_packet(b"a}\x5d}\x03")


def test_pack_g_keeps_the_order_of_the_registers() -> None:
    regs = Registers(r=tuple(range(0x100, 0x110)), cpsr=0x200, fpscr=0x300, fpexc=0x400,
                     vfp=tuple(range(0x500, 0x540)), tid=1)
    data = wire.pack_g(regs)
    assert len(data) == 200
    assert struct.unpack("<50I", data) == (*range(0x100, 0x110), 0x200, *range(0x500, 0x520), 0x300)
    numbered = [wire.reg_index(n) for n in (0, 15, 16, 17, 32, 33, 34)]
    assert numbered == [(0,), (15,), (16,), (17, 18), (47, 48), (81,), ()]


# ---- the fake emulator: the core's rules for registers, steps, lists and stops ----
class Thread:
    def __init__(self, tid: int, core: int, pc: int, current: bool, pid: int = 0x28) -> None:
        self.tid, self.core, self.pc, self.current, self.pid = tid, core, pc, current, pid


class FakeMemory:
    def __init__(self) -> None:
        self.regions = {TEXT: bytearray(0x10000), STACK: bytearray(0x1000)}

    def _at(self, addr: int, length: int) -> Tuple[bytearray, int]:
        for base, data in self.regions.items():
            if base <= addr and addr + length <= base + len(data):
                return data, addr - base
        raise GuestMemoryError("unmapped", addr, length)

    def read(self, addr: int, length: int) -> bytes:
        data, at = self._at(addr, length)
        return bytes(data[at:at + length])

    def write(self, addr: int, new: bytes) -> None:
        data, at = self._at(addr, len(new))
        data[at:at + len(new)] = new


class FakeClient:
    closed = False
    reply_pending = False

    def annotate(self, exc: BaseException) -> BaseException:
        return exc


class FakeCode:
    def section(self, name: str) -> Tuple[int, bytes]:
        return TEXT, bytes(0x10000)


class FakeEmu:
    """``script`` is what the guest does in the next runs, one entry per run; with no entry it runs on until a cutter
    stops it. ``switches`` is how many of the next steps block their thread."""

    def __init__(self, *threads: Thread) -> None:
        self._client, self.memory = FakeClient(), FakeMemory()
        self._in_callback, self._in_group = False, False
        self._rewind = self._gdb_servers = None
        self._cutters: Tuple[_split.Cutter, ...] = ()
        self._stop_request: Optional[str] = None
        self._stop: Optional[StopInfo] = None
        self.frame_total = 0
        self.by_tid: Dict[int, Thread] = {t.tid: t for t in threads}
        self.calls: List[tuple] = []
        self.script: Deque[tuple] = deque()
        self.switches = 0
        self.breakpoints = debug.Breakpoints(self._debug_request, lambda target: target)
        self.watchpoints = debug.Watchpoints(self._debug_request, lambda target: target)

    def _debug_request(self, op: str, args: tuple) -> None:
        self.calls.append((op, *args))

    def _refuse_in_group(self) -> None:
        pass

    def _code_map(self) -> FakeCode:
        return FakeCode()

    # the thread the core takes when none is named: the last stop's while it is current, else core 0's current one
    def _picked(self) -> Thread:
        if self._stop is not None and self.by_tid[self._stop.tid].current:
            return self.by_tid[self._stop.tid]
        for thread in self.by_tid.values():
            if thread.current and thread.core == 0:
                return thread
        raise ArgumentError("no thread on core 0")

    def regs(self, tid: Optional[int] = None) -> Registers:
        if tid is not None and tid not in self.by_tid:
            raise ArgumentError(f"no thread {tid}")
        thread = self._picked() if tid is None else self.by_tid[tid]
        return Registers(r=(thread.tid, *range(1, 15), thread.pc), cpsr=0x10, fpscr=0, fpexc=0, vfp=(0,) * 64,
                         tid=thread.tid)

    def set_reg(self, index: int, value: int, tid: Optional[int] = None) -> None:
        self.calls.append(("set_reg", index, value, tid))

    def threads(self) -> Tuple[ThreadInfo, ...]:
        return tuple(ThreadInfo(t.tid, t.pid, 0, "running", t.core, 48, t.current, t.pc, 0, STACK + 0x800, 0x10)
                     for t in self.by_tid.values())

    def _stand(self, reason: str, thread: Thread, addr: int = 0, size: int = 0) -> StopInfo:
        for other in self.by_tid.values():
            if other.core == thread.core:
                other.current = False
        thread.current = True
        self._stop = StopInfo(reason, addr or thread.pc, 0, size, thread.pc, True, thread.tid)
        return self._stop

    def step(self, n: int = 1) -> StopInfo:
        thread = self._picked()                                  # steps run over breakpoints
        self.calls.append(("step", thread.tid))
        assert len(self.calls) < 2000, "the row's step limit: the steps do not end"
        thread.pc += 4
        if not self.switches:
            self._stop = StopInfo("frames", 0, 0, 0, thread.pc, True, thread.tid)
            return self._stop
        self.switches -= 1
        stop = StopInfo("thread_switch", 0, 0, 0, thread.pc, True, thread.tid)
        thread.current = False
        self._stop = stop
        return stop

    def _guest(self) -> Tuple[str, Optional[StopInfo]]:
        """One part's worth of guest: the next scripted thing, else nothing happens."""
        if not self.script:
            return "frames", None
        kind, *what = self.script.popleft()
        if kind == "hit":
            tid, addr = what
            assert ("break", ADD, addr) in self.calls, f"the core has no breakpoint at {addr:#x}"
            self.by_tid[tid].pc = addr
            return "breakpoint", self._stand("breakpoint", self.by_tid[tid])
        if kind == "watch":
            tid, addr, size = what
            return "watchpoint", self._stand("watchpoint", self.by_tid[tid], addr, size)
        if kind == "timeout":
            raise HostTimeout("run", 1.0)
        if kind == "exit":
            return "guest_exited", None
        assert kind == "crash"
        return "guest_error", None

    def run(self, frames: int) -> RunResult:
        """The part loop of _split.run: the cutters' methods at the same moments and the same rules for the end."""
        def call(name: str, cutters: Tuple[_split.Cutter, ...], *args: object) -> None:
            self._in_callback = True
            try:
                for cutter in cutters:
                    getattr(cutter, name)(*args)
            finally:
                self._in_callback = False

        self._stop_request, self._stop = "", None
        limit = time.monotonic() + ROW_LIMIT_S
        done = 0
        call("run_started", self._cutters, self.frame_total + 1, frames)
        while True:
            assert time.monotonic() < limit, "the row's time limit: the run does not end"
            cutters = self._cutters
            call("before_part", cutters, self.frame_total, False)
            dues = [(cutter, cutter.next_cut(self.frame_total)) for cutter in cutters]
            length = min([frames - done] + [due - self.frame_total for _, due in dues])
            stopped_by, stop = self._guest()
            if stop is not None:
                length = 0
            first = self.frame_total + 1
            self.frame_total += length
            done += length
            time.sleep(0.001)
            call("part_done", cutters, _split.Part(first, length, int(stop is not None), None, b"", (), False))
            if stopped_by in ("guest_exited", "guest_error"):
                break
            call("at_cut", tuple(c for c, due in dues if due == self.frame_total), self.frame_total, stop is not None)
            if stopped_by != "frames":
                break
            if self._stop_request:
                stopped_by = self._stop_request
                break
            if done >= frames:
                break
        self._stop_request = None
        call("run_ended", self._cutters, None, None, 0)
        result = RunResult(done, stopped_by, 1, self.frame_total, self.frame_total, done, 0.0, stop=stop)
        if stopped_by == "guest_error":
            raise GuestError("the guest crashed", result)
        if stopped_by == "guest_exited":
            self._client.closed = True
        return result


# ---- GDB's side ----
class Gdb:
    def __init__(self, port: int, timeout: float = ROW_LIMIT_S) -> None:
        self.sock = socket.create_connection((_gdb.HOST, port), timeout=timeout)
        self.acks = True
        self.data = b""

    def send(self, packet: bytes) -> None:
        self.sock.sendall(wire.frame(packet))

    def receive(self) -> bytes:
        """The next packet's payload; acks before it are dropped."""
        while True:
            start = self.data.find(b"$")
            end = self.data.find(b"#", start)
            if start >= 0 and end >= 0 and len(self.data) >= end + 3:
                body = self.data[start + 1:end]
                self.data = self.data[end + 3:]
                if self.acks:
                    self.sock.sendall(b"+")
                return wire.unescape(body)
            more = self.sock.recv(65536)
            assert more, "the server closed the connection"
            self.data += more

    def ask(self, packet: bytes) -> bytes:
        self.send(packet)
        return self.receive()

    def close(self) -> None:
        self.sock.close()


def talk(emu: FakeEmu, script: Callable[[Gdb], None], first: Callable[[int], None] = lambda port: None) -> str:
    """Serve one session in this thread while ``script`` is GDB in another; ``first(port)`` runs before GDB connects.
    What ``serve`` returned."""
    failed: List[BaseException] = []
    with _gdb.GdbServer(emu) as server:                          # type: ignore[arg-type]
        def client() -> None:
            gdb = None
            try:
                first(server.port)
                gdb = Gdb(server.port)
                script(gdb)
            except BaseException as exc:                         # handed to the test's thread below
                failed.append(exc)
            finally:
                if gdb is not None:
                    gdb.close()

        thread = threading.Thread(target=client, daemon=True)
        thread.start()
        try:
            why = server.serve(wait=ROW_LIMIT_S)
        finally:                                                 # also when serve raises: the client has its answer
            thread.join(ROW_LIMIT_S)
    if failed:
        raise failed[0]
    assert not thread.is_alive()
    return why


def breaks(emu: FakeEmu) -> List[Tuple[int, int]]:
    """(operation, address) of every breakpoint call, without the DELs of address 0."""
    return [(call[1], call[2]) for call in emu.calls if call[0] == "break" and call[2]]


def steps(emu: FakeEmu) -> List[int]:
    return [call[1] for call in emu.calls if call[0] == "step"]


def three_threads() -> FakeEmu:
    return FakeEmu(Thread(0x10, 0, TEXT + 0x1000, True), Thread(0x11, 1, TEXT + 0x2000, True),
                   Thread(0x12, 0, TEXT + 0x3000, False), Thread(0x2, 1, 0x200000, False, pid=4))


# ---- U6: the answers GDB needs, and what reaches the core ----
def test_the_recorded_next_session() -> None:
    packets = NEXT.read_text().splitlines()
    assert len(packets) == 184
    emu = FakeEmu(Thread(1, 0, 0x102590, True))
    empty_ok = (b"qTStatus", b"vMustReplyEmpty", b"qOffsets", b"qSymbol::")

    def script(gdb: Gdb) -> None:
        set_last = 0
        for packet in (line.encode() for line in packets):
            if packet.startswith(b"Z0,"):
                set_last = int(packet.split(b",")[1], 16)
            if packet == b"vCont;c":
                emu.script.append(("hit", 1, set_last))
            if packet.startswith(b"vCont;r"):
                emu.by_tid[1].pc = int(packet[7:].split(b",")[0], 16)
            answer = gdb.ask(packet)
            if packet == b"QStartNoAckMode":
                gdb.acks = False
            if packet in empty_ok:
                assert answer == b"", packet
            elif packet.startswith((b"Z0", b"z0", b"H", b"D")):
                assert answer == b"OK", packet
            elif packet.startswith(b"vCont;"):
                assert answer == b"T05thread:1;", packet
            elif packet.startswith(b"qXfer"):
                assert answer == b"l" + wire.TARGET_XML
            else:
                assert answer and answer != b"E01", packet

    assert talk(emu, script) == "detached"
    assert breaks(emu) == [(ADD, 0x1036f4), (ADD, 0x10372c), (DEL, 0x10372c), (ADD, 0x103738), (DEL, 0x103738),
                           (ADD, 0x10374c), (DEL, 0x10374c), (ADD, 0x103754), (DEL, 0x1036f4), (DEL, 0x103754)]
    assert set(steps(emu)) == {1} and not list(emu.breakpoints)


def test_a_write_into_code_gets_one_del_at_the_resume() -> None:
    emu = three_threads()

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"X100000,0:") == b"OK"
        assert gdb.ask(b"X100000,4:}#$*") == b"OK"
        assert len(emu.calls) == 2                               # the constructor's and serve's probe
        assert gdb.ask(b"Z0,100100,4") == b"OK"
        for _ in range(2):
            emu.script.append(("hit", 0x10, TEXT + 0x100))
            assert gdb.ask(b"c") == b"T05thread:10;"
        assert gdb.ask(b"m100000,4") == b"7d23242a"
        assert gdb.ask(b"m90000000,4") == b"E01"
        assert gdb.ask(b"D") == b"OK"

    talk(emu, script)
    assert emu.calls[2:] == [("break", ADD, TEXT + 0x100), ("break", DEL, 0), ("break", DEL, TEXT + 0x100)]


def test_a_watchpoint_is_named_by_its_first_watched_byte_and_leaves_before_a_step() -> None:
    emu = three_threads()

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z2,ffff002,4") == b"OK"
        assert gdb.ask(b"Z3,ffff002,4") == b"E01"                # one watch per start address
        assert gdb.ask(b"Z2,90000000,4") == b"E01"               # not mapped
        emu.script.append(("watch", 0x10, STACK, 4))             # a word store from below the range
        assert gdb.ask(b"vCont;c") == b"T05watch:ffff002;thread:10;"
        assert gdb.ask(b"z2,ffff002,4") == b"OK"
        assert gdb.ask(b"vCont;s:10") == b"T05thread:10;"
        assert [call[:3] for call in emu.calls[2:]] == [("watch", ADD, STACK + 2), ("watch", DEL, STACK + 2),
                                                        ("step", 0x10)]
        assert gdb.ask(b"D") == b"OK"

    talk(emu, script)


def test_a_full_list_is_refused_at_the_packet() -> None:
    emu = three_threads()
    for n in range(63):
        emu.breakpoints.add(TEXT + 4 * n)
    before = len(emu.calls)

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z0,108000,4") == b"OK"
        assert gdb.ask(b"Z0,108004,4") == b"E01"
        assert gdb.ask(b"Z0,100000,4") == b"OK"                  # the user's own takes no slot
        assert gdb.ask(b"vKill;a410") == b"OK"

    assert talk(emu, script) == "killed"
    assert len(emu.breakpoints) == 63
    assert not [c for c in emu.calls[before:] if c[0] == "break" and c[2]]


def test_a_step_that_blocks_waits_for_the_thread_at_a_temporary_breakpoint() -> None:
    emu = three_threads()
    emu.switches = 1
    saved = TEXT + 0x1004                                        # behind the svc

    def script(gdb: Gdb) -> None:
        emu.script.extend([("hit", 0x12, saved), ("hit", 0x10, saved)])      # another thread passes it first
        assert gdb.ask(b"vCont;s:10;c") == b"T05thread:10;"
        assert gdb.ask(b"D") == b"OK"

    talk(emu, script)
    assert breaks(emu) == [(ADD, saved), (DEL, saved)]
    assert steps(emu) == [0x10] and not emu.script


def test_a_step_of_core_0_after_a_core_1_stop_moves_the_thread_asked_for() -> None:
    emu = three_threads()

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z0,102100,4") == b"OK"
        emu.script.append(("hit", 0x11, TEXT + 0x2100))
        assert gdb.ask(b"vCont;c") == b"T05thread:11;"
        assert gdb.ask(b"z0,102100,4") == b"OK"
        emu.script.append(("hit", 0x10, TEXT + 0x1000))          # 0x10 is current, but the core would step 0x11
        assert gdb.ask(b"vCont;s:10") == b"T05thread:10;"
        assert gdb.ask(b"D") == b"OK"

    talk(emu, script)
    assert steps(emu) == [0x10]
    assert emu.by_tid[0x10].pc == TEXT + 0x1004 and emu.by_tid[0x11].pc == TEXT + 0x2100


def test_a_range_step_ends_at_a_breakpoint_but_never_before_its_first_step() -> None:
    emu = three_threads()

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z0,101000,4") == b"OK"
        assert gdb.ask(b"Z0,101008,4") == b"OK"
        assert gdb.ask(b"vCont;r101000,101020:10;c") == b"T05thread:10;"
        assert gdb.ask(b"D") == b"OK"

    talk(emu, script)
    assert steps(emu) == [0x10, 0x10] and emu.by_tid[0x10].pc == TEXT + 0x1008


# ---- U7: every end leaves the user's things alone ----
USER = TEXT + 0x201                                              # odd, as a Thumb symbol's value is
OURS = TEXT + 0x100


def stopped_with_both(gdb: Gdb, emu: FakeEmu) -> None:
    """GDB sets one breakpoint of its own and one on the user's address, and the guest stops at its own."""
    assert gdb.ask(b"Z0,%x,4" % OURS) == b"OK"
    assert gdb.ask(b"Z0,%x,2" % (USER - 1)) == b"OK"
    emu.script.append(("hit", 1, OURS))
    assert gdb.ask(b"vCont;c") == b"T05thread:1;"
    assert list(emu.breakpoints) == [OURS, USER]


class StopRun(_split.Cutter):
    """A hook that calls stop_run() at the third frame it sees."""

    order = 60

    def next_cut(self, frame: int) -> int:
        return frame + 3

    def at_cut(self, frame: int, stopped: bool) -> None:
        if frame >= 3:
            _split.request_stop(self.emu, "callback")

    def __init__(self, emu: FakeEmu) -> None:
        self.emu = emu


def end_detach(gdb: Gdb, emu: FakeEmu, port: int) -> bytes:
    return gdb.ask(b"D")


def end_vanish(gdb: Gdb, emu: FakeEmu, port: int) -> None:
    gdb.send(b"vCont;c")                                         # gone while the guest runs


def end_interrupt(gdb: Gdb, emu: FakeEmu, port: int) -> bytes:
    gdb.send(b"vCont;c")
    time.sleep(0.05)
    gdb.sock.sendall(b"\x03")
    answer = gdb.receive()
    assert gdb.ask(b"D") == b"OK"
    return answer


def end_stop_run(gdb: Gdb, emu: FakeEmu, port: int) -> bytes:
    _split.attach(emu, StopRun(emu))
    answer = gdb.ask(b"vCont;c")
    assert gdb.ask(b"D") == b"OK"
    return answer


def end_second_client(gdb: Gdb, emu: FakeEmu, port: int) -> bytes:
    gdb.send(b"vCont;c")
    other = Gdb(port, timeout=3.0)
    other.acks = False
    busy = other.receive()
    other.close()
    gdb.sock.sendall(b"\x03")
    assert gdb.receive() == b"T02thread:1;"                      # the first one noticed nothing
    assert gdb.ask(b"D") == b"OK"
    return busy


def end_exit(gdb: Gdb, emu: FakeEmu, port: int) -> bytes:
    emu.script.append(("exit",))
    return gdb.ask(b"vCont;c")


def end_crash(gdb: Gdb, emu: FakeEmu, port: int) -> bytes:
    emu.script.append(("crash",))
    assert gdb.ask(b"vCont;c") == b"T0bthread:1;"
    assert gdb.ask(b"g")[:8] == b"01000000"                      # registers can still be read
    return gdb.ask(b"vCont;c")


def web_page(port: int) -> None:
    with socket.create_connection((_gdb.HOST, port), timeout=3.0) as page:
        page.sendall(b"GET / HTTP/1.1\r\n\r\n")
        assert page.recv(100) == b""


def silent(port: int) -> None:
    with socket.create_connection((_gdb.HOST, port), timeout=3.0) as quiet:
        assert quiet.recv(100) == b""                            # closed by the server, not by us


ENDS = [
    ("detach", end_detach, None, "detached", b"OK"),
    ("vanish", end_vanish, None, "vanished", None),
    ("ctrl-c", end_interrupt, None, "detached", b"T02thread:1;"),
    ("stop_run", end_stop_run, None, "detached", b"T05thread:1;"),
    ("second client", end_second_client, None, "detached", b"E.busy: another debugger is connected"),
    ("web page", end_detach, web_page, "detached", b"OK"),
    ("silent client", end_detach, silent, "detached", b"OK"),
    ("guest exit", end_exit, None, "exited", b"W00"),
    ("guest error", end_crash, None, "crashed", b"X0b"),
]


@pytest.mark.parametrize("name,end,first,why,last", ENDS, ids=[row[0] for row in ENDS])
def test_every_end(monkeypatch: pytest.MonkeyPatch, name: str, end: Callable, first: Optional[Callable], why: str,
                   last: Optional[bytes]) -> None:
    if first is silent:
        monkeypatch.setattr(_gdb, "FIRST_BYTE_S", 0.2)
    emu = FakeEmu(Thread(1, 0, TEXT + 0x1000, True))
    emu.breakpoints.add(USER)
    answers: List[Optional[bytes]] = []
    ports: List[int] = []

    def before(port: int) -> None:
        ports.append(port)
        if first is not None:
            first(port)

    def script(gdb: Gdb) -> None:
        stopped_with_both(gdb, emu)
        answers.append(end(gdb, emu, ports[0]))

    assert talk(emu, script, before) == why
    assert answers == [last]
    # after a guest exit the emulator is closed: there is no worker left to tell
    assert list(emu.breakpoints) == ([OURS, USER] if why == "exited" else [USER])
    assert not emu._cutters or name == "stop_run"


def test_an_error_of_a_hook_leaves_serve() -> None:
    """A ValueError too: it must not look like a packet that GDB got wrong."""
    class Broken(_split.Cutter):
        def next_cut(self, frame: int) -> int:
            return frame + 1

        def at_cut(self, frame: int, stopped: bool) -> None:
            raise ValueError("a hook's own mistake")

    emu = FakeEmu(Thread(1, 0, TEXT + 0x1000, True))
    emu.breakpoints.add(USER)
    _split.attach(emu, Broken())                                 # type: ignore[arg-type]
    with pytest.raises(ValueError, match="a hook's own mistake"):
        talk(emu, lambda gdb: gdb.send(b"vCont;c"))
    assert list(emu.breakpoints) == [USER]


# ---- the server's error paths ----
def test_a_run_that_times_out_answers_x09_and_sends_the_worker_nothing_more() -> None:
    emu = three_threads()
    answers: List[bytes] = []

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z0,100100,4") == b"OK"
        emu.script.append(("timeout",))
        answers.append(gdb.ask(b"vCont;c"))

    with pytest.raises(HostTimeout):
        talk(emu, script)
    assert answers == [b"X09"]
    assert breaks(emu) == [(ADD, TEXT + 0x100)]                  # no DEL


@pytest.mark.parametrize("unread", [True, False], ids=["a reply unread", "nothing unread"])
def test_a_ctrl_c_in_the_script_cleans_up_only_a_worker_that_answers(unread: bool) -> None:
    emu = three_threads()

    def interrupted_read(addr: int, length: int) -> bytes:
        emu._client.reply_pending = unread
        raise KeyboardInterrupt

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z0,100100,4") == b"OK"
        emu.script.append(("hit", 0x10, TEXT + 0x100))
        assert gdb.ask(b"c") == b"T05thread:10;"
        emu.memory.read = interrupted_read                       # type: ignore[method-assign]
        gdb.send(b"m100000,4")

    with pytest.raises(KeyboardInterrupt):
        talk(emu, script)
    assert list(emu.breakpoints) == ([TEXT + 0x100] if unread else [])


def test_the_interpreter_refuses_a_breakpoint_at_the_packet() -> None:
    class Interpreter(FakeEmu):
        def _debug_request(self, op: str, args: tuple) -> None:
            if op == "break":
                raise ArgumentError("the interpreter takes no breakpoint")

    emu = Interpreter(Thread(1, 0, TEXT + 0x1000, True))

    def script(gdb: Gdb) -> None:
        assert gdb.ask(b"Z0,100100,4") == b"E01"
        assert gdb.ask(b"D") == b"OK"

    talk(emu, script)


def test_serve_gives_up_after_its_wait_and_checks_it() -> None:
    answers: List[str] = []
    with _gdb.GdbServer(three_threads()) as server:              # type: ignore[arg-type]
        for bad in (float("nan"), "5"):
            with pytest.raises(ArgumentError, match="wait must be a number of seconds"):
                server.serve(wait=bad)                           # type: ignore[arg-type]
        # in a thread, so that a wait that never ends turns the row red
        thread = threading.Thread(target=lambda: answers.append(server.serve(wait=0.05)), daemon=True)
        thread.start()
        thread.join(3.0)
        assert answers == ["no_client"]


def test_the_looks_come_further_apart_while_quick_and_closer_when_slow(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [0.0]
    monkeypatch.setattr(_gdb, "time", SimpleNamespace(monotonic=lambda: now[0]))
    poll = _gdb.Poll(SimpleNamespace(look=lambda: None, interrupted=False, gone=False))   # type: ignore[arg-type]
    frame, lengths = 0, []
    for seconds_per_frame in [0.0001] * 8 + [0.03] * 3:          # 160 quick frames take 16 ms, 10 slow ones 0.3 s
        due = poll.next_cut(frame)
        poll.before_part(frame, False)
        now[0] += (due - frame) * seconds_per_frame
        poll.part_done(_split.Part(frame + 1, due - frame, 0, None, b"", (), False))
        lengths.append(due - frame)
        frame = due
    assert lengths == [10, 20, 40, 80, 160, 160, 160, 160, 160, 10, 10]
