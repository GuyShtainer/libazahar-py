"""Lane p22-D (laz-2200), no emulator: ``_disasm.disassemble`` over the ``.text`` of ``build/testapp.elf``.

Row U2 of docs/plans/phase-22.md. objdump judges addresses and sizes; the instruction's text is typed.
"""
from __future__ import annotations

import re
import sys

import pytest

from libazahar import elf
from libazahar._code import Code
from libazahar._disasm import disassemble
from libazahar.errors import ArgumentError
from test_p22_code import _run, elf_path  # noqa: F401  (a fixture)

_LINE = re.compile(r"^\s*([0-9a-f]+):\t([0-9a-f]+(?: [0-9a-f]+)?)\s*\t")
ADD_R3_100 = (0xE2833064).to_bytes(4, "little")


def _objdump(path, function: str) -> list:
    """``(address, size)`` of each instruction and literal of one function, as ``objdump -d`` cuts it."""
    listing = _run("objdump", "-d", f"--disassemble={function}", str(path))
    return [(int(found.group(1), 16), len(found.group(2).replace(" ", "")) // 2)
            for found in map(_LINE.match, listing.splitlines()) if found]


def test_u2_code_literals_thumb_and_patched_bytes(elf_path):  # noqa: F811
    pytest.importorskip("capstone", reason="capstone is not installed")
    code = Code(elf_path)
    symbols = elf.symbols(elf_path)
    start, text = code.section(".text")
    memory = bytearray(text)
    target = symbols["bp_target"].addr
    memory[target - start + 8:target - start + 12] = ADD_R3_100        # its third instruction, patched

    def read(addr: int, size: int) -> bytes:
        return bytes(memory[addr - start:addr - start + size])

    found = {}
    for name in ("bp_target", "bp_thumb"):
        expected = _objdump(elf_path, name)
        found[name] = disassemble(read, symbols[name].addr, len(expected), code, None)
        assert [(one.addr, one.size) for one in found[name]] == expected, name
    assert len(found["bp_target"]) == 9
    assert found["bp_target"][2].text == "add r3, r3, #0x64"
    literal = re.search(r"\t\.word\t(0x[0-9a-f]{8})", _run("objdump", "-d", "--disassemble=bp_target", str(elf_path)))
    assert found["bp_target"][-1].text == f".word {literal[1]}"


def test_u2_outside_text_the_caller_chooses_the_mode(elf_path):  # noqa: F811
    pytest.importorskip("capstone", reason="capstone is not installed")
    code = Code(elf_path)
    outside = 0x08000000
    assert not code.covers(outside)

    def read(addr: int, size: int) -> bytes:
        return (b"\x70\x47" * 4)[:size]            # Thumb "bx lr", twice in every word

    assert [(one.size, one.text) for one in disassemble(read, outside, 2, code, True)] == [(2, "bx lr")] * 2
    assert disassemble(read, outside, 1, code, None)[0].size == 4


def test_u2_without_capstone_the_error_names_the_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "capstone", None)

    def read(addr: int, size: int) -> bytes:
        raise AssertionError("nothing is read without capstone")

    with pytest.raises(ArgumentError, match=re.escape("pip install libazahar-py[disasm]")):
        disassemble(read, 0x100000, 1, None, None)
