"""Phase 53 rows A4 to A7: reboot, picture(), injected faults, the read-only card and installed= on a real core."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from conftest import need_source_app
from libazahar import Emulator, GuestError, Rewind, StateError

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
TITLE = 0x000400000FF3FE00                      # testapp-files/app.rsf


def core_version(emu: Emulator) -> None:
    """Every live run says which core it used."""
    lines = (emu.workdir / "host.log").read_text(errors="replace").splitlines()
    print(next(line for line in lines if " core " in line and "version" in line), file=sys.stderr)


def apps() -> "tuple[Path, Path]":
    elf = need_source_app()
    return elf.with_suffix(".3dsx"), elf


def seed(tmp_path: Path, control: str) -> Path:
    folder = tmp_path / "seed"
    (folder / "testapp").mkdir(parents=True)
    (folder / "testapp" / "control.txt").write_text(control)
    return folder


def check_reboot_keeps_the_card(emu: Emulator) -> None:
    """A4: a new boot of the same program on the same card, with the count of starts one higher."""
    (emu.sd / "p53_a4.txt").write_text("kept")
    before = emu.starts
    emu.reboot()
    assert (emu.sd / "p53_a4.txt").read_text() == "kept"
    assert emu.starts == before + 1
    assert not emu.closed
    assert emu.run(30).frames == 30
    assert emu.frame_total == 30


def test_reboot_after_a_crash_and_after_an_exit(tmp_path: Path) -> None:
    app, elf = apps()
    seen: "list[int]" = []
    with Emulator(app, tmp_path / "work", elf=elf, sd_seed=seed(tmp_path, "undef=60\n"), fresh_sd=True,
                  rewind=Rewind(every=20)) as emu:
        core_version(emu)
        emu.on_frame(seen.append)
        with pytest.raises(GuestError) as crash:
            emu.run(120)
        print(str(crash.value).splitlines()[0], "| where:", crash.value.where, file=sys.stderr)
        assert crash.value.where is not None
        check_reboot_keeps_the_card(emu)
        assert seen[-30:] == list(range(1, 31)), "the on_frame hook went with the reboot"
        assert emu.rewind_range[1] <= 30, "rewind points of the old boot are left"
        (emu.sd / "testapp" / "control.txt").write_text("exit_at=40\n")
        emu.reboot()
        assert emu.run(120).stopped_by == "guest_exited" and emu.closed
        check_reboot_keeps_the_card(emu)
        (emu.sd / "testapp" / "control.txt").write_text("watch=1\n")   # the app writes g_frame_pub only for some keys
        emu.watchpoints.add("g_frame_pub", 4, "w")
        emu.reboot()
        assert emu.run(120).stopped_by == "watchpoint", "the watchpoint was not put back"
    with pytest.raises(StateError, match="close"):
        emu.reboot()


def counter(emu: Emulator) -> int:
    """The main loop's frame number (the boot needs control key watch=1 to write it)."""
    return emu.memory.u32("g_frame_pub")


def check_picture_flags(emu: Emulator) -> None:
    """A5: moving, still, after a reset."""
    emu.run(60)
    assert emu.picture().top_changed, "the first picture"
    emu.run(30)
    moving = emu.picture()
    still = emu.picture()
    assert not still.top_changed and not still.bottom_changed, "nothing ran in between"
    assert moving.frame == still.frame == emu.frame_total
    assert moving.top_changed, "the picture did not change while the program moved"
    emu.reboot()
    emu.run(30)
    before = emu.picture()
    emu.reset()
    emu.run(30)
    after = emu.picture()                       # the same frame of the same boot: only forgetting makes it "changed"
    print("top changed while moving:", moving.top_changed, "| same pixels after reset:",
          bool((before.top == after.top).all()), file=sys.stderr)
    assert (before.top == after.top).all() and (before.bottom == after.bottom).all(), "the check needs equal pictures"
    assert after.top_changed and after.bottom_changed, "the picture before the reset is still remembered"


def check_nobody_part_way(emu: Emulator, injected: Any) -> None:
    """Another thread ran into the injected code (all threads share that wrapper): undo sent it back to its start."""
    pc = injected.pc
    left = {(t.tid, t.pc) for t in emu.threads() if pc < t.pc <= pc + 12} - injected._there
    assert not left, f"after undo a thread still stands part way in the code at {pc:#x}: {left}"


def check_injected_faults(emu: Emulator, state: Path) -> None:
    """A6, first half: a hang, a break and an abort, each undone."""
    emu.run(60)
    with emu.inject("hang") as hang:
        emu.run(5)
        stood = counter(emu)
        emu.run(30)
        assert counter(emu) == stood, "the hang did not hold the program"
        with pytest.raises(StateError, match="injected hang is active"):
            emu.save_state(state)
        print(f"hang at {hang.pc:#010x}, thread {hang.tid}, counter stands at {stood}", file=sys.stderr)
    emu.run(30)
    assert counter(emu) > stood, "the program did not go on after undo"
    emu.save_state(state)

    injected = emu.inject("break")
    assert emu.run(30).stopped_by == "guest_break"
    injected.undo()
    check_nobody_part_way(emu, injected)
    stood = counter(emu)
    assert emu.run(30).stopped_by == "frames" and counter(emu) > stood

    injected = emu.inject("abort")
    result = emu.run(30, stop_on_fault=True)
    print(f"abort injected at {injected.pc:#010x}: {result.stopped_by}, fault {result.fault}", file=sys.stderr)
    assert result.stopped_by == "fault" and result.fault.addr == 0
    assert injected.pc <= result.fault.pc < injected.pc + 16
    injected.undo()
    check_nobody_part_way(emu, injected)
    stood = counter(emu)
    assert emu.run(30, stop_on_fault=True).stopped_by == "frames" and counter(emu) > stood


def check_read_only_card(emu: Emulator) -> None:
    """A6, second half: the program opens its log anew at every start, which a read-only card refuses; it then
    leaves at once, so the second half is a reboot."""
    log = emu.sd / "testapp" / "log.txt"
    with log.open("a") as handle:
        handle.write("MARK\n")
    emu.sd_read_only(True)
    emu.reset()
    result = emu.run(60)
    print("read-only card:", result.stopped_by, "after", result.frames, "frames", file=sys.stderr)
    assert b"MARK" in log.read_bytes(), "the program wrote to a read-only card"
    emu.sd_read_only(False)
    emu.reboot()
    assert emu.run(60).stopped_by == "frames"
    assert b"MARK" not in log.read_bytes(), "the program cannot write after sd_read_only(False)"


def test_picture_faults_and_read_only_card(tmp_path: Path) -> None:
    app, elf = apps()
    with Emulator(app, tmp_path / "work", elf=elf, sd_seed=seed(tmp_path, "watch=1\n")) as emu:
        core_version(emu)
        check_picture_flags(emu)
        check_injected_faults(emu, tmp_path / "state")
        if sys.platform != "win32":                    # Windows has no sd_read_only
            check_read_only_card(emu)


def test_jump_to_an_installed_title(tmp_path: Path) -> None:
    """A7: the program jumps to the .cia that installed= put on the card."""
    app, elf = apps()
    cia = REPO / "build" / "testapp-files.cia"
    assert cia.is_file(), "run make testapp-files"
    with Emulator(app, tmp_path / "work", elf=elf, home=True, installed=[cia],
                  sd_seed=seed(tmp_path, f"jump=60:{TITLE:016x}\n")) as emu:
        core_version(emu)
        emu.run(300)
        named = f"Program ID: {TITLE:016X}"
        log = (emu.workdir / "host.log").read_text(errors="replace")
        print([line for line in log.splitlines() if "Program ID" in line], file=sys.stderr)
        assert named in log, "the program did not reach the installed title"
