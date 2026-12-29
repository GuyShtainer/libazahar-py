"""What the as-built review of phase 53 found, on the real core (lazpy.10): a jump to address 0, a read-only card and a
state load, a crash inside a wireless link."""
from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

import pytest

from conftest import need_source_app
from libazahar import Emulator, GuestError, StateError, _cli
from libazahar.wireless import Wireless

pytestmark = pytest.mark.slow

AT = 40
UNDEF, JUMP_0 = struct.pack("<I", 0xE7F000F0), struct.pack("<I", 0xE3A0F000)      # the app's udf; mov pc, #0


def seed(folder: Path, control: str) -> Path:
    (folder / "testapp").mkdir(parents=True)
    (folder / "testapp" / "control.txt").write_text(control, encoding="utf-8")
    return folder


def null_app(folder: Path) -> Path:
    """The test app whose undefined instruction is a jump to address 0 instead."""
    built = Path(need_source_app())
    code = built.read_bytes()
    assert UNDEF in code
    app = folder / f"null{built.suffix}"
    app.write_bytes(code.replace(UNDEF, JUMP_0))
    return app


def test_a_jump_to_0_keeps_its_address_and_the_caller(tmp_path, capsys):
    app, card = null_app(tmp_path), seed(tmp_path / "seed", f"undef={AT}\n")
    with Emulator(app, tmp_path / "plain", sd_seed=card) as emu:
        with pytest.raises(GuestError) as caught:
            emu.run(AT + 10)
    error = caught.value
    print(error.first_line())
    assert (error.exception, error.pc) == ("Undefined Instruction", 0) and error.lr
    assert f"at 0x00000000, called from 0x{error.lr:08x}" in error.first_line()
    with Emulator(app, tmp_path / "stay", sd_seed=card, after_end="stay") as emu:
        crash = emu.run(AT + 10).crash
    assert (crash.exception, crash.pc, crash.lr) == (error.exception, 0, error.lr), "the same crash has the same words"
    capsys.readouterr()
    code = _cli.main(["run", str(app), "--workdir", str(tmp_path / "cli"), "--sd-seed", str(card), "--frames",
                      str(AT + 10), "--stay"])
    out = capsys.readouterr().out
    assert code == 11 and f"crash Undefined Instruction pc=0x0 lr={error.lr:#x}" in out, out


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no sd_read_only")
def test_a_read_only_card_and_a_state_load(tmp_path):
    with Emulator(need_source_app(), tmp_path / "work", sd_seed=seed(tmp_path / "seed", "watch=1\nlog=1\n")) as emu:
        emu.run(60)
        emu.save_state(tmp_path / "before")
        emu.sd_read_only(True)
        emu.run(5)
        emu.save_state(tmp_path / "locked")
        with pytest.raises(StateError, match="read-only"):
            emu.load_state(tmp_path / "before")
        assert emu.run(5).stopped_by == "frames", "a refused load leaves the program running"
        emu.sd_read_only(False)
        emu.load_state(tmp_path / "locked")
        log = emu.sd / "testapp" / "log.txt"
        assert os.access(log, os.W_OK), "the state of a read-only card has a card that can be written"
        size = log.stat().st_size
        emu.run(120)
        assert log.stat().st_size > size


def test_a_crash_in_a_link_says_where(tmp_path):
    app = need_source_app()
    with Emulator(app, tmp_path / "a", sd_seed=seed(tmp_path / "sa", f"undef={AT}\n"), after_end="stay") as a, \
            Emulator(app, tmp_path / "b", after_end="stay") as b, Wireless([a, b]) as link:
        result = link.run(AT + 40)
        print(result.stopped_by, result.stopped, result.crash, result.events)
        assert (result.stopped_by, result.stopped) == ("app_crashed", 0)
        assert result.crash.exception == "Undefined Instruction" and result.crash.pc
        assert "crash" in [event.kind for event in result.events[a]] and a._crashed
        assert "crash" not in [event.kind for event in result.events[b]]
