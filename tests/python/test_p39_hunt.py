"""The crash hunter's pure parts (plan docs/plans/phase-39.md section 6, H1): moves, shrinking, keys and the runner's
rules, against stand-ins. No emulator."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import hunt
from libazahar.elf import Symbol
from libazahar.errors import BootError, HostCrashed, SlotTimeout
from libazahar.inputs import Buttons

EVENTS = [f"press A {i + 1}; wait 1" for i in range(30)]
BOTH = {EVENTS[7], EVENTS[19]}
# What host.log got from a real crash report (the registers' lines), with the PC inside an svc wrapper.
REPORT = """[error] LogException: Fatal Error encountered (14):
Thread: testapp-main (ID: 1)
Exception Type: Break
Registers:
    SP    0x08007940     LR    0x00102AD0     PC    0x00112A80
"""
SYMBOLS = {s.name: s for s in (Symbol("game_over", 0x102A00, 0x100, "func", False),
                               Symbol("svcBreak", 0x112A7C, 0x10, "func", False))}


def test_same_seed_same_events_of_exactly_the_length_asked():
    events = hunt.make_events(7, 900)
    assert events == hunt.make_events(7, 900) != hunt.make_events(8, 900)
    assert sum(map(hunt.event_frames, events)) == 900
    narrow = "; ".join(hunt.make_events(7, 900, ["L", "R"], touch=False))
    words = {step.split()[0] for step in narrow.split("; ")}
    assert words <= {"press", "circle", "wait"}
    assert {k for s in narrow.split("; ") if s.startswith("press") for k in s.split()[1].split("+")} <= {"L", "R"}


def test_shrink_reaches_the_two_events_that_are_needed():
    seen = []

    def run(events):
        seen.append(list(events))
        there = BOTH & set(events)
        key = "fault:wanted" if there == BOTH else "fault:other" if there else ""
        return hunt.Outcome("fault" if there else "ok", key)

    total = sum(map(hunt.event_frames, EVENTS))
    found = hunt.Outcome("fault", "fault:wanted", sum(map(hunt.event_frames, EVENTS[:20])))
    short, runs = hunt.shrink(EVENTS, found, run)
    assert seen[0] == [f"wait {total}"]
    assert [e for e in short if not hunt.is_wait(e)] == [EVENTS[7], EVENTS[19]]
    assert short == [EVENTS[7], EVENTS[19]]                      # the waits between are not needed
    assert runs == len(seen) <= hunt.SHRINK_RUNS
    assert len({tuple(s) for s in seen}) == len(seen)            # none run twice


def test_the_key_of_a_report_inside_an_svc_wrapper_is_the_caller():
    assert hunt.log_key("guest_error", REPORT, SYMBOLS, "") == "guest_error:game_over"
    assert hunt.log_key("guest_error", REPORT, {}, "") == "guest_error:0x00112A80"
    assert hunt.log_key("guest_break", "", SYMBOLS, "error 0x1F at 12\nmore") == "guest_break:error N at N"


class Stand:
    """An emulator with a still picture that changes only when ``reacts`` is pressed."""

    symbols: dict = {}
    screen_raises = None

    def __init__(self, *_args, reacts=None, raises=None, **_kw):
        self.closed, self.reacts, self.raises, self.picture = False, reacts, raises, b"a"

    def set_input(self, **_kw):
        pass

    def load_state(self, _path):
        pass

    def run(self, count, *, inputs=(), **_kw):
        if self.raises is not None:
            raise self.raises
        if count == hunt.PROBE and any(item == self.reacts for _, item in inputs):
            self.picture += b"a"
        return type("Result", (), {"stopped_by": "frames", "frames": count})()

    def screens(self):
        if self.screen_raises is not None:
            raise self.screen_raises
        return self.picture, b""

    def shot(self, _prefix):
        pass

    def threads(self):
        return []

    def close(self):
        self.closed = True


def _runner(tmp_path: Path, factory):
    return hunt.EmulatorRunner(Path("app.3dsx"), Path("s.state"), "title", tmp_path, factory=factory)


def test_a_slot_timeout_is_no_finding(tmp_path):
    full = SlotTimeout(1.0, 4, tmp_path)
    with _runner(tmp_path, lambda *a, **k: Stand(raises=full)) as run:
        with pytest.raises(SlotTimeout):
            run(["press A 2; wait 600"])


def test_a_closed_emulator_is_opened_again(tmp_path):
    made = []
    with _runner(tmp_path, lambda *a, **k: made.append(Stand()) or made[-1]) as run:
        run(["wait 10"])
        run(["wait 10"])
        assert len(made) == 1
        made[0].closed = True
        assert run(["wait 10"]).kind == "ok"
    assert len(made) == 2 and made[1].closed


@pytest.mark.parametrize("reacts, kind", [(None, "stuck"), (Buttons.START, "ok")])
def test_a_still_picture_that_reacts_to_start_is_not_stuck(tmp_path, reacts, kind):
    with _runner(tmp_path, lambda *a, **k: Stand(reacts=reacts)) as run:
        outcome = run(["press A 2; wait 4", "wait 1794"])
    assert outcome.kind == kind
    if kind == "stuck":
        assert outcome.frame == 300 and outcome.key.startswith("stuck:title:")


class Library:
    """What ``hunt`` asks of a state library."""

    def __init__(self, folder: Path):
        self.app = folder / "app.3dsx"

    def path(self, _name, make=False):
        return self.app.with_name("s.state")


def test_an_error_outside_run_keeps_the_report_and_only_own_folders_go(tmp_path, monkeypatch):
    out = tmp_path / "project"
    (out / "work").mkdir(parents=True)
    (out / "work" / "mine.txt").write_text("keep")
    opened, said = [], []

    def factory(*_args, **_kw):
        if opened:
            raise BootError("the app is gone")
        opened.append(Stand())
        opened[0].screen_raises = HostCrashed(-11, 11)
        return opened[0]

    monkeypatch.setattr(hunt, "Emulator", factory)
    with pytest.raises(BootError):
        hunt.hunt(Library(tmp_path), tmp_path / "lib.ini", ["title"], sessions=2, frames=600, copies=1, out=out,
                  say=said.append)
    assert said[-1] == f"1 finding(s); report: {out / 'report.md'}"
    report = (out / "report.md").read_text(encoding="utf-8")
    assert "Ended early: BootError the app is gone (1 of 2 sessions finished)" in report
    steps = (out / "finding-01-HostCrashed" / "steps.txt").read_text(encoding="utf-8")
    assert "HostCrashed:signal 11" in report and "# unconfirmed: not tried again, the hunt ended early" in steps
    assert sorted(p.name for p in out.iterdir()) == ["finding-01-HostCrashed", "report.md", "work"]
    assert (out / "work" / "mine.txt").read_text() == "keep"
