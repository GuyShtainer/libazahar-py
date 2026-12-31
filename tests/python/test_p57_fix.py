"""Phase 57 part 1, what its as-built review found, without a boot: a question leaves the present alone, ``sure`` is
said only when the named store's bytes are the bytes seen, and what go=True leaves can be replayed."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from libazahar import _abi, _past, _rewind
from libazahar.errors import ArgumentError, StateError

from test_p21_rewind import make as plain_emulator
from test_p57_past import DebugClient

BP, WP = _abi.AZH_STOP_BREAKPOINT, _abi.AZH_STOP_WATCHPOINT
FRAME, ADDR = 8, 0x1000                 # the app stores to ADDR in frame FRAME, ``writes`` times


class Client(DebugClient):
    """A guest that does the same on every replay. The byte at ADDR: the number of stores made so far; ``late`` is
    what another writer leaves after them; ``stops``: the frames a breakpoint is met in."""

    writes, late, hit, step_stores, broke = 1, None, 0, False, 0
    _crash = None
    idle = False                        # no thread is current: ``regs`` refuses, a step works
    other_watch = False                 # a step ends at a watch of the script's on another address
    pc, after_step = 0x200, 1           # where the stopped thread stands; the thread that is current after a step

    def __init__(self, sd):
        super().__init__(sd)
        self.watches: dict = {}
        self.stops: set = set()

    def _stop(self, reason, frames, **fields):
        self.final_frame_total += frames
        return "ok", bytes(_abi.Result(frames_run=frames, stop_reason=reason, frame_open=1, **fields))

    def request(self, op, args, wait, frame_before=0):
        done = self.final_frame_total
        if op == "watch":
            action, addr, length, kind = args
            if not isinstance(kind, int):
                raise ArgumentError(f"watch: argument 5: TypeError: wrong type ({kind!r})")     # as the worker does
            if action == _abi.AZH_DBG_ADD:
                self.watches[addr] = (length, kind)
            elif action == _abi.AZH_DBG_DEL:
                self.watches.pop(addr, None)
            return "ok", 0
        if op == "load_state":
            self.hit, self.broke = 0, 0
            self.watches.clear()
        if op == "read":
            value = self.late if done >= FRAME and self.late is not None else self.writes if done >= FRAME else self.hit
            return "ok", bytes([value]) * args[1]
        if op == "set_reg":
            self.pc = args[-1]
        if op == "regs":
            if self.idle:
                raise ArgumentError(f"tid {_abi.AZH_TID_STOPPED:#x} names no thread")
            words = [0] * 84
            words[15], words[83] = self.pc, 1
            return "ok", tuple(words)
        if op == "step":
            self.requests.append((op, args))
            if self.step_stores and done == FRAME - 1:
                self.hit = self.writes
            if self.other_watch:
                return "ok", (bytes(_abi.Result(stop_reason=WP, stop_pc=0x7700, stop_tid=5, stop_addr=ADDR + 0x100,
                                                stop_size=4, frame_open=1)), args[0])
            return "ok", (bytes(_abi.Result(stop_reason=_abi.AZH_STOP_THREAD_SWITCH, stop_pc=0x7700, stop_tid=self.after_step,
                                             frame_open=1)), args[0])
        if op == "run":
            frames = _abi.Batch.from_buffer_copy(args[1]).frames
            if ADDR in self.watches and done < FRAME <= done + frames and self.hit < self.writes and not self.step_stores:
                self.requests.append((op, args))
                self.hit += 1
                return self._stop(WP, FRAME - 1 - done, stop_addr=ADDR, stop_size=4, stop_pc=0x300 + 4 * self.hit,
                                  stop_pc_exact=1, stop_tid=1)
            met = [f for f in self.stops if done < f <= done + frames and f != self.broke]
            if met:
                self.requests.append((op, args))
                self.broke = min(met)
                if self.broke == FRAME and not self.step_stores:
                    self.hit = self.writes
                return self._stop(BP, self.broke - 1 - done, stop_pc=0x200, stop_tid=1)
        return super().request(op, args, wait, frame_before)


@pytest.fixture
def make(tmp_path, monkeypatch):
    monkeypatch.setattr(_past.Walk, "fingerprint",
                        lambda self: {"memory": {0: [self.emu.frame_total]}, "threads": {}, "cycles": 0})

    def build(**options):
        folder = tmp_path / str(len(list(tmp_path.iterdir())))
        folder.mkdir()
        emu, _ = plain_emulator(folder)
        client = emu._client = Client(emu._sd)
        emu.backtrace = lambda tid=None: ()
        emu._address = lambda a: a
        emu._memory = SimpleNamespace(read=lambda a, n: client.request("read", (a, n), None)[1],
                                      invalidate=lambda: None)
        _rewind.attach(emu, _rewind.Rewind(**{**dict(every=100_000, debug=True), **options}))
        return emu, client

    return build


def stop_in(emu, client, frames):
    """Run ``frames`` whole frames and stop at a breakpoint inside the next."""
    client.stops = client.stops | {emu.frame_total + frames + 1}
    emu.run(frames + 2)


def test_sure_only_when_the_stores_bytes_are_the_bytes_seen(make):
    emu, client = make()
    client.late = 9                     # a file read or the GPU after the store, in the same frame
    emu.run(1)
    emu.run(11)
    change = emu.past.changed(ADDR)
    assert (change.by, change.sure, change.pc) == ("store", False, 0x304), change
    assert "another write came after it" in change.note


def test_a_write_by_the_scripts_own_step_is_seen(make):
    emu, client = make()
    client.step_stores = True
    emu.run(1)
    emu.run(5)
    stop_in(emu, client, 1)             # inside frame 8
    emu.step()
    emu.run(3)
    change = emu.past.changed(ADDR)
    assert (change.by, change.frame, change.hits, change.pc) == ("store", FRAME, 1, 0x200), change
    assert not change.sure and "your own step()" in change.note, change         # another core writes during a step too


def test_a_step_is_named_by_the_thread_and_place_it_started_from(make):
    emu, client = make()
    client.step_stores, client.after_step = True, 5     # the step blocks: another thread is current after it
    emu.run(1)
    emu.run(5)
    stop_in(emu, client, 1)
    emu.set_reg(15, 0x900)
    emu.step()
    emu.run(3)
    client.pc = 0x200                                   # the replay sets it again
    change = emu.past.changed(ADDR)
    assert (change.pc, change.thread, change.sure) == (0x900, 1, False), change


@pytest.mark.parametrize("what, named", [("idle", (None, None)), ("other_watch", (0x200, 1))])
def test_a_step_with_no_current_thread_or_met_by_another_watch(make, what, named):
    emu, client = make()
    client.step_stores = True
    setattr(client, what, True)
    emu.run(1)
    emu.run(5)
    stop_in(emu, client, 1)
    emu.step()
    emu.run(3)
    change = emu.past.changed(ADDR)
    assert (change.pc, change.thread) == named and not change.sure and change.hits == 1, change


def test_the_scripts_write_elsewhere_is_not_the_answer(make):
    emu, client = make()
    emu.run(1)
    emu.run(5)
    stop_in(emu, client, 1)             # inside frame 8, after the app's store
    emu._debug_request("write", (0x7000, b"x"))
    emu.run(3)
    assert emu.past.changed(ADDR).by == "store"


def test_a_users_watchpoint_is_kept_through_a_question(make):
    emu, client = make()
    emu.watchpoints.add(0x5000, 4, "w")
    emu.watchpoints.add(ADDR, 4, "w")               # the very value that is asked about
    emu.run(1)
    emu.run(30)                                     # stops at the watched store, as the guest would
    emu.run(31 - emu.frame_total)
    before = dict(client.watches)
    assert emu.past.changed(ADDR).by == "store"
    assert client.watches == before and emu.frame_total == 31
    with pytest.raises(StateError, match="in the way"):
        emu.past.changed(ADDR + 2)                  # another range over the watched one
    assert client.watches == before and emu.frame_total == 31
    emu.back(5)
    assert emu.frame_total == 26


def test_back_to_the_frame_before_a_stop(make):
    emu, client = make()
    emu.run(1)
    emu.run(1)
    stop_in(emu, client, 3)                         # frames 3 to 5 whole, stopped inside 6
    emu.run(3)
    assert emu.back(emu.frame_total - 5) == 5 and emu._stop is None
    client.stops = set()
    emu.run(2)
    emu.back(1)                                     # a replay of what that back left
    assert emu.frame_total == 6
    emu, client = make()
    emu.run(1)
    emu.run(1)
    stop_in(emu, client, 3)
    assert emu.back(0) == 5 and emu._stop is None and not emu._open_frame


def test_a_question_with_no_way_back_loads_nothing(make):
    emu, client = make(every=600)
    emu.run(1)
    emu.run(40)
    (emu._sd / "new").write_bytes(b"hello")         # the history ends here
    emu.run(10)
    stop_in(emu, client, 2)
    del client.requests[:]
    with pytest.raises(StateError, match="cannot go back past"):
        emu.past.changed(ADDR)
    assert "load_state" not in [op for op, _ in client.requests]
    assert emu.frame_total == 53 and emu._stop is not None


@pytest.mark.parametrize("writes, keep", [(2, 0), (70, 1)])
def test_go_leaves_a_history_that_replays(make, writes, keep):
    emu, client = make()
    client.writes = writes
    emu.run(1)
    emu.run(11)
    change = emu.past.changed(ADDR, go=True)
    assert (change.hits, change.pc, change.sure) == (writes, 0x300 + 4 * writes, False), change
    assert emu.frame_total == FRAME - 1 and emu._stop.pc == change.pc
    ops = emu._rewind.ring.points[-1].journal.ops
    assert [e.kind for e in ops if e.kind in ("run", "stop")][1:] == ["run", "stop"] * writes
    emu.run(3)
    again = emu.past.changed(ADDR)
    assert (again.hits, again.pc) == (writes, change.pc), again


def test_asking_does_not_cost_an_older_point(make, monkeypatch):
    emu, client = make(every=10, max_mb=1)
    size = [200_000]
    monkeypatch.setattr(_rewind, "_file_bytes", lambda path: size[0] if path.suffix == "" else 0)
    emu.run(1)
    emu.run(31)
    size[0] = 700_000
    kept = [point.frame for point in emu._rewind.ring.points]
    emu.past.changed(ADDR)
    assert [point.frame for point in emu._rewind.ring.points][:len(kept)] == kept
