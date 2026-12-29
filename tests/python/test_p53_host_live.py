"""A3 (docs/plans/phase-53.md): a crash of the guest names type, pc and the first fault. Three boots of the test app with
its ``abort`` and ``undef`` keys. ``where`` is the function's name, from the app's ELF."""
from __future__ import annotations

from pathlib import Path

import pytest

from conftest import need_source_app
from libazahar import Emulator, GuestError
from libazahar._client import Wait

pytestmark = pytest.mark.slow

AT = 60
LOG_CAP = 5 * 1024 * 1024


def boot(tmp_path: Path, control: str, **kwargs) -> Emulator:
    seed = tmp_path / "seed" / "testapp"
    seed.mkdir(parents=True)
    (seed / "control.txt").write_text(control, encoding="utf-8")
    return Emulator(need_source_app(), tmp_path / "work", sd_seed=tmp_path / "seed", fresh_sd=True, **kwargs)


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
        assert error.fault is None and error.where == "crash_undef", error.where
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


@pytest.fixture(autouse=True)
def raw_events(monkeypatch):
    """These tests read the host's own rows, so ``run()`` does not take them first (test_p53_lib_w2_live.py does)."""
    monkeypatch.setattr(Emulator, "_take_events", lambda emu: ())


def rows(emu: Emulator) -> list:
    return [(r["kind"], r["detail"].decode()) for r in emu._client.request("app_events", (), Wait(total=30.0))[1][0]]


@pytest.mark.parametrize("control, stop, exception", [
    ("exit_at", "app_ended", None), ("abort", "app_crashed", "unmapped load at 0x00000000"),
    ("undef", "app_crashed", "Undefined Instruction")], ids=["end", "bad-read", "undefined"])
def test_with_stay_the_run_says_ended_or_crashed(tmp_path, control, stop, exception):
    """Lazpy.10. A bad read with ``stop_on_fault`` is a crash too: stay wins."""
    with boot(tmp_path, f"{control}={AT}\n", options={"citra_lazpy_stay": "on"}) as emu:
        result = emu.run(AT + 10, stop_on_fault=control == "abort")
        got = rows(emu)
        print(result.stopped_by, repr(result.message.splitlines()[:1]), got)
        assert result.stopped_by == stop and result.frames < AT + 10 and len(got) == 2
        if exception is not None:
            assert exception.replace(" ", "") in result.message.replace(" ", ""), result.message
        assert (result.fault is not None) == (control == "abort")


def test_without_stay_the_end_row_is_read_before_the_close(tmp_path, monkeypatch):
    """The end shuts the machine down: the rows are still there until the emulator closes (lazpy.10)."""
    taken: list = []
    end_run = Emulator._end_run

    def reading(emu, result):
        taken.extend(rows(emu))
        return end_run(emu, result)

    monkeypatch.setattr(Emulator, "_end_run", reading)
    with boot(tmp_path, f"exit_at={AT}\n") as emu:
        result = emu.run(AT + 10)
        print(result.stopped_by, taken)
        assert result.stopped_by == "guest_exited" and emu.closed
        assert [kind for kind, _ in taken] == [1, 2], taken
