"""Phase 53, the core's HOME half and what must not change: C6 (a held HOME stands, resumes, closes and is saved), U6
(frames go on after the close), C3 (lazpy.8 and lazpy.9 states load), C9 (HOME in a program that maps no video memory)
and C10 (another run is as with lazpy.9). No window, no network. Set ``LAZ_CORE`` to a lazpy.10 core."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

import libazahar.emulator
from conftest import need_source_app
from libazahar import Emulator

from test_p53_core2_events import END, ENDED, HOME, RESUME, RUNNING, SUSPEND, SUSPENDED, ask, boot, events
from test_p53_core2_events import raw_events  # noqa: F401

pytestmark = pytest.mark.slow

HELD = {"citra_lazpy_stay": "on"}


@pytest.fixture
def held_home(monkeypatch):
    """home=True passes citra_lazpy_home=on over any option; until lane L2 gives the public switch for "hold"."""
    monkeypatch.setattr(libazahar.emulator, "HOME_OPTION", ("citra_lazpy_home", "hold"))


def picture(emu: Emulator) -> bytes:
    return b"".join(shot.tobytes() for shot in emu.screens())


def app_log(emu: Emulator) -> list:
    lines = (emu.sd / "testapp" / "log.txt").read_text().splitlines()
    return [line for line in lines if line.startswith(("suspend", "restore"))]


def hold(emu: Emulator) -> None:
    emu.run(30)
    events(emu)
    emu.run(30, inputs=[(1, HOME), (8, 0)])
    assert [k for k, _, _, _ in events(emu)] == [SUSPEND]


def refused(emu: Emulator, op: str) -> str:
    with pytest.raises(Exception) as caught:
        ask(emu, op)
    return f"{type(caught.value).__name__}: {caught.value}"


def test_a_held_home_stands_and_resumes(host_paths, workdir, held_home):
    need_source_app()  # the released test app logs no suspend line
    with boot(host_paths, workdir, "home=2\n", home=True, options=HELD) as emu:
        hold(emu)
        assert ask(emu, "running")["state"] == SUSPENDED
        held = picture(emu)
        emu.run(120, inputs=[(20, HOME), (8, 0)])  # a second press is not passed on
        assert picture(emu) == held and events(emu) == [], app_log(emu)
        assert [line.split()[0] for line in app_log(emu)] == ["suspend"], app_log(emu)
        ask(emu, "home_resume")
        emu.run(30)
        got, log = events(emu), app_log(emu)
        print("events:", got, "log:", log, "again:", refused(emu, "home_resume"))
        assert [k for k, _, _, _ in got] == [RESUME] and ask(emu, "running")["state"] == RUNNING
        assert picture(emu) != held
        # the program's own frame counter did not move while it was held
        assert log[0].split()[0] == "suspend" and log[1] == "restore " + log[0].split()[1], log


def test_a_held_home_is_saved_and_can_be_closed(host_paths, workdir, held_home):
    with boot(host_paths, workdir, "home=2\n", home=True, options=HELD) as emu:
        nothing = refused(emu, "home_close")
        hold(emu)
        held = picture(emu)
        emu.save_state(workdir / "held.state")
        ask(emu, "home_resume")
        emu.run(30)
        emu.load_state(workdir / "held.state")
        running = ask(emu, "running")
        emu.run(60)
        assert running["state"] == SUSPENDED and picture(emu) == held and events(emu) == [], running
        ask(emu, "home_close")
        result = emu.run(600)
        got = events(emu)
        print("nothing held:", nothing, "events:", got, "frames:", result.frames, result.stopped_by)
        assert [(k, d) for k, _, d, _ in got] == [(END, "closed")] and ask(emu, "running")["state"] == ENDED, got
        assert result.stopped_by == "app_ended" and result.frames < 600     # with stay the run stops at the end
        emu.memory.u32(0x1FF80040)
        emu.reset()
        emu.run(30)
        assert ask(emu, "running")["state"] == RUNNING


@pytest.mark.parametrize("made_by", ["lazpy8", "lazpy9"])
def test_an_older_state_loads_with_its_picture(host_paths, workdir, made_by):
    states = os.environ.get("LAZ_P53_STATES")
    if not states:
        pytest.skip("C3 needs LAZ_P53_STATES")
    with Emulator(host_paths.app, workdir / "run") as emu:
        emu.run(10)
        emu.load_state(Path(states) / f"{made_by}.state")
        emu.run(1)
        got = picture(emu)
        assert any(got) and got == (Path(states) / f"{made_by}.rgb").read_bytes()
        assert ask(emu, "running")["state"] == RUNNING
        emu.run(30)


def test_home_in_a_program_without_video_memory_runs_on(files_app, workdir):
    """C9. Red on lazpy.8, whose HOME dies on such a program."""
    with Emulator(files_app[0], workdir / "run", home=True) as emu:
        emu.run(60)
        emu.run(90, inputs=[(1, HOME), (8, 0)])
        before = sum(emu.busy)
        result = emu.run(60)
        assert result.frames == 60 and sum(emu.busy) > before


def test_a_run_without_the_new_keys_is_as_with_lazpy9(host_paths, workdir):
    """C10: the app logs every frame's VBlank and system tick, so equal logs are equal timing."""
    reference = os.environ.get("LAZ_REF_CORE")
    if not reference:
        pytest.skip("C10 needs LAZ_REF_CORE")
    seen = []
    for name, core in (("new", host_paths.core), ("ref", Path(reference))):
        with boot(host_paths._replace(core=core), workdir / name, "draw=3d\ncube=1\n", core=core) as emu:
            emu.run(3600)
            seen.append((picture(emu), (emu.sd / "testapp" / "log.txt").read_bytes()))
    (picture_new, log_new), (picture_ref, log_ref) = seen
    print("C10 log lines:", log_new.count(b"\n"), log_ref.count(b"\n"))
    assert any(picture_new) and picture_new == picture_ref
    assert log_new == log_ref
