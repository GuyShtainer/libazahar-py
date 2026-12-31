"""Phase 53 rows C4 to C7 (docs/plans/phase-53.md section 9) through the public API, on core lazpy.10: app events and
the title of a state, ``after_end="stay"``, a held HOME and the network switch. No window; nothing leaves the computer."""
from __future__ import annotations

import shutil
import sys
import tempfile
import threading
import os
from pathlib import Path
from typing import Any, Dict, List

import pytest

from libazahar import Emulator, Rewind, StateError, _settings
from libazahar.inputs import Buttons
from test_p53_core2_events import NO_TITLE, jump_app
from test_p53_lib_live import REPO, TITLE, apps, core_version, seed

pytestmark = pytest.mark.slow


def kinds(result: Any) -> "list[str]":
    return [event.kind for event in result.events]


def pictures(emu: Emulator) -> bytes:
    return b"".join(screen.tobytes() for screen in emu.screens())


def test_c4_a_jump_to_an_installed_title_and_its_states(tmp_path: Path) -> None:
    app, elf = apps()
    cia = REPO / "build" / "testapp-files.cia"
    assert cia.is_file(), "run make testapp-files"
    with Emulator(app, tmp_path / "work", elf=elf, home=True, installed=[cia], rewind=Rewind(every=20),
                  sd_seed=seed(tmp_path, f"jump=60:{TITLE:016x}\n")) as emu:
        core_version(emu)
        first = emu.run(30)
        booted = emu.running
        assert kinds(first) == ["start"] and booted.state == "running" and booted.file == emu.app, (first.events, booted)
        emu.save_state(tmp_path / "before")
        assert not (tmp_path / "before.title").exists()
        later = emu.run(270)
        now = emu.running
        print("events:", first.events + later.events, "\nrunning:", booted, now, file=sys.stderr)
        assert kinds(later).count("start") == 1 and "jump" in kinds(later), later.events
        assert later.events[-1].title_id == TITLE or now.title_id == TITLE, later.events
        assert now.title_id == TITLE and now.file == cia.resolve(), now
        emu.save_state(tmp_path / "after")
        assert (tmp_path / "after.title").read_text().strip() == f"{TITLE:016x}"

        sent: "list[str]" = []
        request = emu._client.request
        emu._client.request = lambda op, *a, **k: (sent.append(op), request(op, *a, **k))[1]
        refusal = f"this state was saved in title {booted.title_id:016x}, this emulator runs {TITLE:016x}"
        with pytest.raises(StateError, match=refusal):
            emu.load_state(tmp_path / "before")
        with pytest.raises(StateError, match=refusal):
            emu.back(emu.frame_total - 25)                  # a point from before the jump
        assert sent == [], sent
        emu._client.request = request
        emu.load_state(tmp_path / "after")
        assert emu.running.title_id == TITLE
    with pytest.raises(StateError, match="state= boots the app's own"):
        Emulator(app, tmp_path / "other", state=tmp_path / "after")


def test_c4_a_missing_title_and_the_end_without_stay(tmp_path: Path) -> None:
    """A jump to a title that is not there starts the same again; a plain end is one ``end``, and is still in the
    result when the emulator closes on it."""
    (tmp_path / "jump").mkdir()
    cxi = jump_app(tmp_path / "jump")
    with Emulator(cxi, tmp_path / "work",
                  sd_seed=seed(tmp_path, f"jump=60:{NO_TITLE:016X}\nexit_at=120\n")) as emu:
        core_version(emu)
        first = emu.run(90)
        print("events:", first.events, file=sys.stderr)
        assert kinds(first) == ["start", "jump", "start"], first.events
        assert first.events[1].title_id == NO_TITLE and first.events[1].detail == "not found, same title again"
        assert first.events[2].title_id == first.events[0].title_id
    with Emulator(cxi, tmp_path / "work2", sd_seed=seed(tmp_path / "second", "exit_at=40\n")) as emu:
        result = emu.run(200)
        print("end without stay:", result.events, result.stopped_by, "closed:", emu.closed, file=sys.stderr)
        assert kinds(result) == ["start", "end"], result.events


CASES = [  # control key, stopped_by, event, state, the report's type
    ("undef=60", "app_crashed", "crash", "crashed", True),
    ("abort=60", "app_crashed", "crash", "crashed", True),
    ("break_at=60", "app_crashed", "crash", "crashed", True),
    ("exit_at=60", "app_ended", "end", "ended", False),
]


def test_c5_stay_stops_the_program_and_keeps_the_emulator(tmp_path: Path) -> None:
    app, elf = apps()
    with Emulator(app, tmp_path / "work", elf=elf, after_end="stay", sd_seed=seed(tmp_path, CASES[0][0] + "\n")) as emu:
        core_version(emu)
        for number, (control, stopped, kind, state, crashed) in enumerate(CASES):
            if number:
                (emu.sd / "testapp" / "control.txt").write_text(control + "\n")
                emu.reboot()
            first = emu.run(120, stop_on_fault=control.startswith("abort"))
            print(control, "->", first.stopped_by, first.frames, first.crash, "fault:", first.fault, file=sys.stderr)
            assert first.stopped_by == stopped and first.frames < 120 and not emu.closed, first
            assert kinds(first) == ["start", kind] and emu.running.state == state, (first.events, emu.running)
            if crashed:
                assert first.crash.exception and first.crash.pc and first.crash.where, first.crash
            else:
                assert first.crash is None, first.crash
            if control.startswith("abort"):
                assert first.fault is not None and first.fault.addr == 0, first.fault
            held = pictures(emu)
            after = emu.run(60)
            assert after.stopped_by == "frames" and after.frames == 60 and after.events == (), after
            assert pictures(emu) == held and len(emu.memory.read(0x00100000, 16)) == 16 and emu.threads()
            report = (emu.workdir / "host.log").read_bytes().count(b"Exception Type")
            assert report <= 1, f"{report} crash reports"
        (emu.sd / "testapp" / "control.txt").write_text("watch=1\n")
        emu.reboot()
        assert emu.run(60).stopped_by == "frames" and emu.running.state == "running"


def counter(emu: Emulator) -> int:
    return emu.memory.u32("g_frame_pub")


def press_home(emu: Emulator) -> None:
    emu.run(30)
    result = emu.run(30, inputs=[(1, Buttons.HOME), (8, 0)])
    assert kinds(result) == ["suspend"] and emu.suspended, (result.events, emu.running)


def test_c6_a_held_home_stands_resumes_is_saved_and_replays(tmp_path: Path) -> None:
    app, elf = apps()
    with Emulator(app, tmp_path / "work", elf=elf, home="hold", after_end="stay", rewind=Rewind(every=500),
                  sd_seed=seed(tmp_path, "home=2\nwatch=1\n")) as emu:
        core_version(emu)
        with pytest.raises(StateError, match="press HOME first"):
            emu.resume_app()
        press_home(emu)
        stood, held = counter(emu), pictures(emu)
        emu.run(120)
        assert counter(emu) == stood and pictures(emu) == held, "the program ran while it was held"
        emu.save_state(tmp_path / "held")
        emu.resume_app()
        resumed = emu.run(60)
        assert kinds(resumed) == ["resume"] and counter(emu) > stood and not emu.suspended, resumed.events
        end, after = emu.frame_total, (counter(emu), pictures(emu))
        emu.back(1)                                         # from the point at the boot: the press and the resume again
        emu.run(1)
        assert emu.frame_total == end and not emu.suspended and (counter(emu), pictures(emu)) == after, \
            "the replay did not resume the program"
        emu.load_state(tmp_path / "held")
        assert emu.suspended and emu.run(60).events == () and pictures(emu) == held
        _settings.CALLS["app"](emu, _settings.parse("app=resume"))          # the recipe's row
        assert kinds(emu.run(30)) == ["resume"]
        press_home(emu)
        closed = emu.close_app()
        print("closed:", closed.frames, closed.stopped_by, closed.events, file=sys.stderr)
        assert closed.stopped_by == "app_ended" and closed.frames < 600 and emu.running.state == "ended"
        assert [(e.kind, e.detail) for e in closed.events] == [("end", "closed")], closed.events


def test_c6_close_app_without_stay_closes_the_emulator(tmp_path: Path) -> None:
    app, elf = apps()
    with Emulator(app, tmp_path / "work", elf=elf, home="hold",
                  sd_seed=seed(tmp_path, "home=2\nwatch=1\n")) as emu:
        press_home(emu)
        closed = emu.close_app()
        print("without stay:", closed.frames, closed.stopped_by, kinds(closed), "closed:", emu.closed, file=sys.stderr)
        assert "end" in kinds(closed), closed


# ---- C7 ----
def net_walk(host: str, name: str, boot_mode: str, order: "tuple[str, ...]") -> "Dict[str, Any]":
    """One boot of testapp-connect aimed at ``host`` with ``net=boot_mode``; in each step of ``order`` the mode is set
    by ``set_net`` (``reset`` keeps the mode and resets the program)."""
    import test_p53_core1_net as net
    from conftest import need_connect_app

    need_connect_app()
    server = net._Server((host, 0), net._Answer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    folder = Path(tempfile.mkdtemp(prefix="p53net-", dir=os.environ.get("LAZ_P53_RUN")))
    seen: "Dict[str, Any]" = {}
    try:
        control = folder / "seed" / "connect" / "control.txt"
        control.parent.mkdir(parents=True)
        lines = [f"port={server.server_address[1]}", "mode=walk", f"every={net.EVERY}", f"addr={host}"]
        control.write_text("\n".join(lines + ([f"name={name}"] if name else [])) + "\n")
        with Emulator(net.APP, folder / "run", sd_seed=folder / "seed", net=boot_mode) as emu:
            core_version(emu)
            for step in order:
                if step == "reset":
                    emu.reset()
                elif step != "boot":
                    emu.set_net(step.split()[0])
                emu.run(net.EVERY)                              # a probe under way ends
                count = server.seen
                emu.run(10 * net.EVERY)
                seen[step] = net._words(emu.sd / "connect" / "log.txt")
                seen[step + " seen"] = server.seen - count
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(folder, ignore_errors=True)
    print("C7", "lan" if name else "loopback host", boot_mode, seen, file=sys.stderr)
    return seen


def check(seen: "Dict[str, Any]", step: str, reached: bool) -> None:
    import test_p53_core1_net as net

    ok = net._all_fine if reached else net._all_refused
    assert ok(seen[step]) and (seen[step + " seen"] > 0) == reached, (step, seen[step], seen[step + " seen"])


def test_c7_set_net_on_the_loopback_server() -> None:
    seen = net_walk("127.0.0.1", "", "on", ("boot", "loopback", "off", "reset", "on"))
    for step, reached in (("boot", True), ("loopback", True), ("off", False), ("reset", False), ("on", True)):
        check(seen, step, reached)


def test_c7_net_loopback_refuses_the_lan() -> None:
    import test_p53_core1_net as net

    address = net._lan_address()
    if not address or net._firewall_on():
        pytest.skip("no LAN address, or the macOS firewall is on")
    seen = net_walk(address, net._local_name(), "loopback", ("boot", "on"))
    check(seen, "boot", False)
    check(seen, "on", True)
