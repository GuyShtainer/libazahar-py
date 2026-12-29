"""A3 (docs/plans/phase-53.md): a crash of the guest names type, pc and the first fault. Three boots of the test app with
its ``abort`` and ``undef`` keys. ``where`` stays None here: function names are filled by the library's own half."""
from __future__ import annotations

from pathlib import Path

import pytest

from conftest import need_source_app
from libazahar import Emulator, GuestError

pytestmark = pytest.mark.slow

AT = 60
LOG_CAP = 5 * 1024 * 1024


def boot(tmp_path: Path, control: str) -> Emulator:
    seed = tmp_path / "seed" / "testapp"
    seed.mkdir(parents=True)
    (seed / "control.txt").write_text(control, encoding="utf-8")
    return Emulator(need_source_app(), tmp_path / "work", sd_seed=tmp_path / "seed", fresh_sd=True)


def inside(emu: Emulator, pc: int, name: str) -> bool:
    symbol = emu.symbols[name]
    return symbol.addr <= pc < symbol.addr + max(symbol.size, 4)


def check_log(emu: Emulator) -> None:
    log = emu.workdir / "host.log"
    line = next(text for text in log.read_text(errors="replace").splitlines() if text.startswith("[info] core "))
    print(f"{line} | host.log {log.stat().st_size} bytes")
    assert log.stat().st_size < LOG_CAP


def test_a_crash_names_type_pc_and_thread(tmp_path):
    with boot(tmp_path, f"undef={AT}\n") as emu:
        with pytest.raises(GuestError) as caught:
            emu.run(AT + 10)
        error = caught.value
        print(str(error).splitlines()[0])
        assert error.exception == "Undefined Instruction" and error.thread is not None and error.lr is not None
        assert inside(emu, error.pc, "crash_undef"), hex(error.pc or 0)
        assert error.fault is None and error.where is None
        check_log(emu)


def test_a_bad_read_stops_with_its_place(tmp_path):
    with boot(tmp_path, f"abort={AT}\n") as emu:
        result = emu.run(AT + 10, stop_on_fault=True)
        print(result.stopped_by, result.fault)
        assert result.stopped_by == "fault" and result.fault is not None and result.fault.kind == "load"
        assert inside(emu, result.fault.pc, "crash_abort"), hex(result.fault.pc)
        check_log(emu)


def test_a_crash_after_a_bad_read_names_it_without_stop_on_fault(tmp_path):
    with boot(tmp_path, f"abort={AT}\nundef={AT}\n") as emu:
        with pytest.raises(GuestError) as caught:
            emu.run(AT + 10)
        error = caught.value
        print(str(error).splitlines()[0])
        assert error.exception == "Undefined Instruction"
        assert error.fault is not None and error.fault.kind == "load"
        assert inside(emu, error.fault.pc, "crash_abort"), hex(error.fault.pc)
        check_log(emu)
