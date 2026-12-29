"""Phase 53, C4 (core half): with core lazpy.10 the application's start, jump, suspension, resume and end come out as
events, one end per start, and ``running`` says what runs. No window, no network. Set ``LAZ_CORE`` to a lazpy.10 core."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from libazahar import Emulator
from libazahar._client import Wait

pytestmark = pytest.mark.slow

START, END, JUMP, SUSPEND, RESUME, CRASH = 1, 2, 3, 4, 5, 6
NONE, RUNNING, SUSPENDED, ENDED, CRASHED = 0, 1, 2, 3, 4
NO_TITLE = 0x0004000000ABCD00
HOME = 1 << 12


@pytest.fixture(autouse=True)
def raw_events(monkeypatch):
    """These tests read the host's own rows, so ``run()`` does not take them first (test_p53_lib_w2_live.py does)."""
    monkeypatch.setattr(Emulator, "_take_events", lambda emu: ())


def jump_app(work: Path) -> Path:
    """``LAZ_JUMP_ELF`` (with its .smdh) packed as a title. The released test app cannot reach the jump: libctru's
    chainloader asks APT to jump only when a HOME Menu is registered, so this app is the test app with ``jump=`` made
    to call APT_PrepareToDoApplicationJump and APT_DoApplicationJump itself."""
    makerom = os.environ.get("LAZ_MAKEROM") or shutil.which("makerom")
    elf = os.environ.get("LAZ_JUMP_ELF")
    if not makerom or not elf:
        pytest.skip("set LAZ_MAKEROM to makerom and LAZ_JUMP_ELF to the jumping test app")
    repo = Path(__file__).resolve().parents[2]
    (work / "romfs").mkdir()
    (work / "romfs" / "x").write_text("x")
    out = work / "testapp.cxi"
    subprocess.run([makerom, "-f", "ncch", "-o", out, "-elf", elf, "-rsf", repo / "testapp-files" / "app.rsf",
                    "-target", "t", "-exefslogo", "-icon", Path(elf).with_suffix(".smdh"),
                    f"-DAPP_ROMFS={work / 'romfs'}"], check=True)
    return out


def boot(paths, work, control: str, app=None, **kwargs) -> Emulator:
    (work / "seed" / "testapp").mkdir(parents=True)
    (work / "seed" / "testapp" / "control.txt").write_text(control)
    return Emulator(app or paths.app, work / "run", sd_seed=work / "seed", **kwargs)


def ask(emu: Emulator, op: str, *args):
    """One worker operation (plan 5.1) until the public methods of lane L2 exist."""
    return emu._client.request(op, args, Wait(total=60.0))[1]


def events(emu: Emulator) -> list:
    rows, dropped = ask(emu, "app_events")
    assert dropped == 0
    return [(r["kind"], r["title_id"], r["detail"].decode(), r["frame"]) for r in rows]


def test_start_then_jump_to_a_missing_title_starts_the_same_again(host_paths, workdir):
    with boot(host_paths, workdir, f"jump=60:{NO_TITLE:016X}\n", app=jump_app(workdir)) as emu:
        emu.run(30)
        first = events(emu)
        running = ask(emu, "running")
        assert [(k, d) for k, _, d, _ in first] == [(START, "")], first
        assert running["state"] == RUNNING and running["name"] != b"", running
        emu.run(60)
        later = events(emu)
        print("events:", first, later, "running:", running)
        assert [(k, t, d) for k, t, d, _ in later] == [
            (JUMP, NO_TITLE, "not found, same title again"), (START, first[0][1], "")], later
        assert ask(emu, "running")["state"] == RUNNING


def test_end_by_return_is_one_end(host_paths, workdir):
    """With stay on: without it the machine shuts down in the frame of the end and the emulator is closed."""
    with boot(host_paths, workdir, "exit_at=40\n", options={"citra_lazpy_stay": "on"}) as emu:
        result = emu.run(200)
        got = events(emu)
        running = ask(emu, "running")
        print("events:", got, "stopped_by:", result.stopped_by, "running:", running)
        assert [k for k, _, _, _ in got] == [START, END] and running["state"] == ENDED, (got, running)


def test_home_press_is_a_suspend_and_a_resume(host_paths, workdir):
    with boot(host_paths, workdir, "home=2\n", home=True) as emu:
        emu.run(30)
        events(emu)
        emu.run(90, inputs=[(1, HOME), (8, 0)])
        got = events(emu)
        print("events:", got, "log:", [l for l in (emu.sd / "testapp" / "log.txt").read_text().splitlines()
                                        if l.startswith(("suspend", "restore"))])
        assert [k for k, _, _, _ in got] == [SUSPEND, RESUME], got
