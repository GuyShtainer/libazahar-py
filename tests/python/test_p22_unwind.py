"""Lane p22-B (laz-2200), no emulator: the call stack of ``_unwind.walk``. Rows U3 and U4 of docs/plans/phase-22.md.

Both rows use the source-built ``build/testapp.elf``; devkitARM's ``readelf`` and ``objdump`` are the judges.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from libazahar import _unwind
from libazahar._code import Code
from test_p22_code import _CALL, ELF, _run

_FDE = re.compile(r" FDE cie=\S+ pc=([0-9a-f]+)\.\.")
STACK = 0x0FFF0000
PAGE = 0x1000


@pytest.fixture(scope="module")
def code() -> Code:
    if not ELF.is_file():
        pytest.skip("build/testapp.elf missing: run make testapp")
    return Code(ELF)


@pytest.fixture(scope="module")
def listing(code: Code) -> str:
    return _run("objdump", "-d", str(ELF))


def _returns(listing: str) -> List[int]:
    """The address after every ``bl`` and ``blx``."""
    calls = (_CALL.match(line) for line in listing.splitlines())
    return [int(call[1], 16) + len(call[2].replace(" ", "")) // 2 for call in calls if call]


def _symbol(code: Code, name: str) -> int:
    return next(function.start for function in code._functions if function.name == name)


# --- U3 --------------------------------------------------------------------------------------------------------------


def test_cfi_rows_equal_readelf(code: Code) -> None:
    text_start, text = code.section(".text")
    in_text, columns, rows = False, [], 0
    wrong = []
    for line in _run("readelf", "--debug-dump=frames-interp", str(ELF)).splitlines():
        fields = line.split()
        header = _FDE.search(line)
        if header or " CIE " in line:
            in_text = bool(header) and text_start <= int(header[1], 16) < text_start + len(text)
        elif fields[:2] == ["LOC", "CFA"]:
            columns = fields[2:]
        elif in_text and fields:
            register, offset = re.fullmatch(r"r(\d+)\+(-?\d+)", fields[1]).groups()
            saved = {}
            for column, value in zip(columns, fields[2:]):
                number = 14 if column == "ra" else int(column[1:]) if re.fullmatch(r"r([4-9]|1[01])", column) else None
                if number is not None and value != "u":
                    saved[number] = int(value[1:])
            expected = (int(register), int(offset), saved)
            address = int(fields[0], 16)
            found = _unwind._rule_at(code, address)
            rows += 1
            # An FDE with only nops has no rules for us: the row readelf prints for it is the entry state.
            if (tuple(found) if found else (13, 0, {})) != expected:
                wrong.append((hex(address), expected, found))
    print(f"CFI rows compared: {rows}")
    assert rows > 1000
    assert not wrong, f"{len(wrong)} of {rows}: {wrong[:5]}"
