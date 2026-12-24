"""The wiring of phase 22 (laz-2200): what ``Emulator.disasm``, ``backtrace`` and ``gdb_server`` hand to their modules.

No emulator: the instance is made without ``__init__`` and its registers and memory are typed.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List

import pytest

from libazahar import ArgumentError, Emulator, Registers, _disasm, _unwind
from test_p22_code import elf_path  # noqa: F401  (a fixture)

PC, THUMB = 0x00100200, 0x20


@pytest.fixture
def emu(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Emulator:
    made = Emulator.__new__(Emulator)
    made._app, made._symbols = tmp_path / "app.3dsx", {}
    made._client = SimpleNamespace(closed=False)
    monkeypatch.setattr(Emulator, "_live", lambda self: None)
    monkeypatch.setattr(Emulator, "memory", SimpleNamespace(read=lambda addr, size: bytes(size)))
    monkeypatch.setattr(Emulator, "regs", lambda self, tid=None: Registers(
        r=(0,) * 13 + (0x0FFFF000, 0, PC), cpsr=THUMB, fpscr=0, fpexc=0, vfp=(0,) * 64, tid=7 if tid is None else tid))
    return made


def test_disasm_chooses_the_address_and_the_mode(emu: Emulator, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: List[Any] = []
    monkeypatch.setattr(_disasm, "disassemble", lambda read, addr, count, code, thumb: seen.append((addr, count, thumb)))
    emu.disasm()                                    # the pc, in the state of its thread
    emu.disasm(PC, 3)
    emu.disasm(PC, thumb=False)                     # told
    emu.disasm(0x00100301)                          # bit 0
    emu.disasm(0x00100300)                          # nobody says
    assert seen == [(PC, 10, True), (PC, 3, True), (PC, 10, False), (0x00100301, 10, True), (0x00100300, 10, None)]
    with pytest.raises(ArgumentError, match="no ELF given"):
        emu.disasm("main")


def test_backtrace_hands_over_the_elf_and_the_limit(emu: Emulator, elf_path: Path, tmp_path: Path,  # noqa: F811
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    seen: List[Any] = []
    monkeypatch.setattr(_unwind, "walk", lambda read, regs, code, lines, limit: seen.append((regs.tid, code, lines, limit)))
    emu.backtrace(9, limit=2)                       # no ELF
    assert seen == [(9, None, None, 2)]
    with pytest.raises(ArgumentError, match="at least 1"):
        emu.backtrace(limit=0)

    copy = Path(shutil.copy(elf_path, tmp_path / "app.elf"))
    assert "main" in emu._load_symbols(copy)
    emu.backtrace()
    emu.backtrace()
    (_tid, code, lines, limit), again = seen[1:]
    assert (code.path, limit) == (copy, 64) and lines.at(emu._load_symbols(copy)["main"].addr) is not None
    assert again[1] is code and again[2] is lines   # read once


def test_an_elf_that_changed_since_the_boot_is_refused(emu: Emulator, elf_path: Path, tmp_path: Path) -> None:  # noqa: F811
    copy = Path(shutil.copy(elf_path, tmp_path / "app.elf"))
    emu._load_symbols(copy)
    os.utime(copy, ns=(1, 1))
    with pytest.raises(ArgumentError, match="app.elf changed since the boot"):
        emu.backtrace()
    copy.unlink()
    with pytest.raises(ArgumentError, match="cannot read .*app.elf"):
        emu.disasm(PC)
