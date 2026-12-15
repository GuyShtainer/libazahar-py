"""Lane p13-app (laz-1300 L0), no emulator: the phase 13 test app hooks keep their symbols in build/testapp.elf.

S1-S3 and C2 look these up by name to set breakpoints and watchpoints, so each must be a defined symbol of the right
kind. A target the compiler inlined away has no symbol: that is the RED (bp_target marked inline).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Dict

import pytest

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
FUNCTIONS = ("bp_target", "bp_thumb", "bp_loop", "bp_core1", "bp_svc_site")
DATA = ("watch_word",)


def _nm() -> str:
    for cand in (shutil.which("arm-none-eabi-nm"), "/opt/devkitpro/devkitARM/bin/arm-none-eabi-nm"):
        if cand and Path(cand).is_file():
            return cand
    pytest.skip("no arm-none-eabi-nm (devkitARM)")


def symbols(elf: Path) -> Dict[str, str]:
    """name -> nm type letter for every symbol of ``elf`` (the address is not needed here)."""
    out = subprocess.run([_nm(), str(elf)], capture_output=True, text=True, check=True).stdout
    table: Dict[str, str] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            table[parts[2]] = parts[1]
    return table


def test_the_hook_targets_are_symbols_in_the_elf():
    if not ELF.is_file():
        pytest.skip("build/testapp.elf missing: run make testapp")
    table = symbols(ELF)
    for name in FUNCTIONS:
        assert table.get(name) == "T", f"{name} is not a defined text symbol in {ELF.name}"
    for name in DATA:
        assert table.get(name) in ("B", "D"), f"{name} is not a defined data symbol in {ELF.name}"
