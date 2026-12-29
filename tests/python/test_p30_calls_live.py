"""The call log on a real core (phase 30, rows C1 to C4): one boot of the test app, which at its frame 60 makes two
refused requests and three calls nothing implements and starts a thread that sleeps once and spins, then starts a thread that sleeps over and over and hangs its main thread, both at its frame 100. The rows run
in file order on that one boot; C4 kills the worker."""
from __future__ import annotations

import collections
import re
from pathlib import Path

import pytest

import liveproc
import testapp_log
from conftest import need_source_app
from libazahar import Emulator, HostCrashed, HostError, _calls

pytestmark = pytest.mark.slow

C1_FRAME, C2_FRAME, BATTERY = 90, 400, 3
SLEEP, WAIT_SYNCH_1, SEND_SYNC = 0x0A, 0x24, 0x32
SPIN_SLEEP_NS, NO_COMMAND = 1234567, 0x07FF0000


class Run:
    def __init__(self, emu: Emulator, workdir: Path) -> None:
        self.emu, self.workdir = emu, workdir
        emu.run(C1_FRAME)
        try:
            self.rows = emu.calls.last(4096)     # taken now: the ring wraps later
        except HostError:
            self.rows = None                           # no readable log: each row's own test says what is missing
        self.log = (emu.sd / "testapp" / "log.txt").read_text().splitlines()

    def run_to(self, frame: int) -> None:
        if self.emu.frame_total < frame:
            self.emu.run(frame - self.emu.frame_total)

    def battery_rows(self, rows: "_calls.CallList") -> list:
        return [c for c in rows if c.function == "GetBatteryLevel"]

    def main_thread(self) -> int:
        return self.battery_rows(self.rows)[-1].thread

    def hang_frame(self) -> int:
        """The emulator's number of the frame in which the app hangs: its frame 100."""
        line = [line for line in self.log if line.startswith("sys f=")][-1]
        app_frame = int(re.match(r"sys f=(\d+)", line).group(1))
        return self.battery_rows(self.rows)[-1].frame + 100 - app_frame

    def main_wait(self) -> "_calls.ThreadWait":
        waits = [w for w in _calls.waiting(self.workdir) if w.thread == self.main_thread()]
        assert len(waits) == 1, f"the main thread is not among the waiting ones: {_calls.waiting(self.workdir)}"
        return waits[0]


@pytest.fixture(scope="module")
def run(host_paths, lazpy_core, tmp_path_factory):
    need_source_app()           # badcall=, busy= and hang= are not in the released app
    base = tmp_path_factory.mktemp("p30-calls")
    testapp_log.write_control(base / "seed", sys=1, badcall=60, busy=100, hang=100)
    with Emulator(host_paths.app, base / "w", sd_seed=base / "seed", core=lazpy_core, calls=True) as emu:
        emu.set_battery(BATTERY)
        yield Run(emu, base / "w")


def test_c1_rows_say_what_the_app_sent_and_got(run: Run) -> None:
    sys_line = [line for line in run.log if line.startswith("sys f=")][-1]
    assert f"batt={BATTERY}" in sys_line
    battery = run.battery_rows(run.rows)[-1]
    assert (battery.port, battery.status, battery.answer[2]) == ("ptm:u", "done", BATTERY), str(battery)
    writes = [c for c in run.rows if c.function == "Write" and "testapp/log.txt" in c.path]
    assert writes and writes[-1].result == 0
    bad = re.search(r"badcall f=60 none=(\w+) closed=(\w+)", "\n".join(run.log))
    none, closed = int(bad.group(1), 16), int(bad.group(2), 16)
    assert none & 0x8000_0000 and closed & 0x8000_0000 and none != closed
    refused = {(c.kind, c.svc, c.result): c for c in run.rows if c.status == "done" and c.result & 0x8000_0000}
    assert ("svc", SEND_SYNC, none) in refused, str(run.rows)
    assert ("service", SEND_SYNC, closed) in refused, str(run.rows)
    left = [c for c in run.rows
            if c.thread == run.main_thread() and c.kind == "service" and c.status not in ("done", "not_implemented")]
    assert not left, "\n".join(map(str, left))


def test_c1_a_call_azahar_does_not_implement_says_so(run: Run) -> None:
    unknown = [c for c in run.rows if c.status == "not_implemented"]
    service = [(c.port, c.function or c.request[0]) for c in unknown if c.kind == "service"]
    # the first is the app's own start: Azahar has no handler for it and answers success
    assert service == [("ptm:sysm", "ConfigureNew3DSCPU"), ("ptm:u", NO_COMMAND)], str(run.rows)
    assert sorted(c.svc for c in unknown if c.kind == "svc") == [0x04, 0xFF], str(run.rows)
    assert all(str(c).endswith("not implemented") and "->" not in str(c) for c in unknown), unknown


def test_c1_a_thread_that_woke_and_spins_is_not_waiting(run: Run) -> None:
    sleeps = [c for c in run.rows if c.kind == "svc" and c.svc == SLEEP and c.request[0] == SPIN_SLEEP_NS]
    assert len(sleeps) == 1, str(run.rows)
    assert sleeps[0].status == "unseen", str(sleeps[0])
    assert sleeps[0].thread not in [wait.thread for wait in _calls.waiting(run.workdir)]


def test_c2_a_hang_shows_the_call_it_waits_in(run: Run) -> None:
    run.run_to(C2_FRAME)
    assert _calls.last(run.workdir, 1).lost > 0         # the busy thread wrapped the ring
    wait = run.main_wait()
    assert (wait.call.kind, wait.call.svc, wait.call.status) == ("svc", WAIT_SYNCH_1, "waiting"), str(wait)
    assert wait.call.frame == run.hang_frame()
    assert f"waiting, {C2_FRAME - run.hang_frame()} frames" in str(wait)


def test_c3_a_load_and_a_reset_leave_marks_and_one_binding(run: Run) -> None:
    run.run_to(C2_FRAME)
    state = run.emu._control("raw_save")
    run.emu._control("raw_load", state)
    run.emu.run(1)
    rows = _calls.last(run.workdir, 4096)
    assert [c.path for c in rows if c.kind == "mark"][-1:] == ["state loaded"]
    assert run.main_wait().call.status == "before_log"
    run.emu.reset()
    _calls.watch(run.emu._control, run.workdir)         # a second watch in a row: still one binding
    run.emu.run(30)
    rows = list(_calls.last(run.workdir, 4096))
    start = max(i for i, c in enumerate(rows) if c.kind == "mark" and c.path == "reset")
    per_frame = collections.Counter(c.frame for c in run.battery_rows(rows[start:]))
    assert len(per_frame) >= 10 and set(per_frame.values()) == {1}, per_frame
    # bound twice, the second callback would close the first one's row as "result not seen"
    twice = [c for c in rows[start:] if c.kind == "service" and c.status == "unseen"]
    assert not twice, "\n".join(map(str, twice[:10]))


def test_c3_off_and_on_again_keeps_the_rows(run: Run) -> None:
    kept = _calls.last(run.workdir, 1)[0]
    run.emu.calls.watch(False)
    run.emu.run(2)
    run.emu.calls.watch(True)
    run.emu.run(1)
    rows = _calls.last(run.workdir, 4096)
    assert (kept.number, kept.frame, kept.thread) in [(c.number, c.frame, c.thread) for c in rows], f"gone: {kept}"


def test_c4_a_dead_worker_leaves_calls_txt(run: Run) -> None:
    run.run_to(C2_FRAME)
    frame = run.emu.frame_total
    liveproc.kill(run.emu.pid)
    with pytest.raises(HostCrashed) as caught:
        run.emu.run(1)
    text = run.workdir / "calls.txt"
    assert caught.value.calls_path == text, "no calls.txt for the error"
    lines = text.read_text(encoding="utf-8").splitlines()
    assert lines[0] == _calls.WARNING
    assert any(line.startswith(f"frame {frame}  thread ") for line in lines), "no row of the last frame"
    message = str(caught.value)
    assert not any(line in message for line in lines if line.startswith("frame "))
    assert str(text) in message
