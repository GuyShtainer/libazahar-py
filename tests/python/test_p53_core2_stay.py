"""Phase 53, C5 (core half) and U6: with ``citra_lazpy_stay`` an undefined instruction, a data fault, an svcBreak and an
end stop the program and nothing else: one report in the log, the picture goes on, memory reads, ``reset()`` works.
No window, no network. Set ``LAZ_CORE`` to a lazpy.10 core."""
from __future__ import annotations

import pytest

from conftest import need_source_app
from libazahar import GuestError
from test_p53_core2_events import CRASH, CRASHED, END, ENDED, RUNNING, START, ask, boot, events
from test_p53_core2_events import raw_events  # noqa: F401

pytestmark = pytest.mark.slow

STAY = {"citra_lazpy_stay": "on"}
CASES = [  # control key, event, state, the report's title in host.log (None: the core writes no report for it)
    ("undef=60", CRASH, CRASHED, "Undefined Instruction"),
    ("abort=60", CRASH, CRASHED, None),
    ("break_at=60", CRASH, CRASHED, "Break"),
    ("exit_at=60", END, ENDED, None),
]


def reports(work) -> int:
    return (work / "run" / "host.log").read_bytes().count(b"Exception Type")


@pytest.mark.parametrize("control, kind, state, report", CASES, ids=[c[0] for c in CASES])
def test_stay_stops_the_program_and_only_it(host_paths, workdir, control, kind, state, report):
    if control.startswith(("undef", "abort")):
        need_source_app()  # the released test app knows neither key
    with boot(host_paths, workdir, control + "\n", options=STAY) as emu:
        first = emu.run(120, stop_on_fault=control.startswith("abort"))
        got = events(emu)
        running = ask(emu, "running")
        print("events:", control, got, "stopped_by:", first.stopped_by, "state:", running["state"])
        assert [k for k, _, _, _ in got] == [START, kind], got
        assert running["state"] == state, running
        log = (emu.sd / "testapp" / "log.txt").read_text()
        after = emu.run(600)
        assert after.stopped_by == "frames", (after.stopped_by, after.message)
        assert (emu.sd / "testapp" / "log.txt").read_text() == log, "the program ran on after it stopped"
        assert len(emu.memory.read(0x00100000, 16)) == 16
        assert any(thread.pid == running["pid"] for thread in emu.threads()), "the program's threads are gone"
        assert events(emu) == []
        assert reports(workdir) == (1 if report else 0)
        emu.reset()
        emu.run(20)
        again = events(emu)
        assert [k for k, _, _, _ in again] == [START], again
        assert ask(emu, "running")["state"] == RUNNING


def test_without_stay_a_crash_writes_one_report(host_paths, workdir):
    """The slice ends at the first exception: without it the report repeats to the slice's end, tens of megabytes."""
    need_source_app()  # the released test app does not know undef=
    with boot(host_paths, workdir, "undef=60\n") as emu:
        with pytest.raises(GuestError):
            emu.run(120)
    text = (workdir / "run" / "host.log").read_bytes()
    print("events: one report, host.log bytes", len(text))
    assert text.count(b"exception_handler.cpp:LogException") == 1
    assert len(text) < 200_000 and b"dropped" not in text
