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
from libazahar.errors import GuestMemoryError
from libazahar.results import Registers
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


def test_prologue_reader_equals_cfi_at_every_return_address(code: Code, listing: str) -> None:
    compared = guessed = 0
    failed: Dict[str, int] = {}
    for address in (ret - 1 for ret in _returns(listing)):
        rule = _unwind._rule_at(code, address)
        if rule is None:
            continue
        function = code.function_at(address)
        found = _unwind._read_prologue(code, function, address)
        compared += 1
        expected = (rule.cfa_reg, rule.cfa_offset, {number: -offset for number, offset in rule.saved.items()})
        if found is not None:
            saved = dict(found.saved)
            if found.lr is not None:
                saved[14] = found.lr
            guessed += not found.sure
            if (13, found.depth, saved) == expected:
                continue
        failed[function.name] = failed.get(function.name, 0) + 1
    print(f"return addresses with rules: {compared}, guessed: {guessed}, not equal or without an answer: {failed}")
    assert compared > 1000
    assert set(failed) <= {"archive_rename"}


@pytest.mark.parametrize("name, offset", [("memcpy", 0xD8), ("memcpy", 0xFC), ("strchr", 0xB0), ("strchr", 0x108),
                                          ("strchr", 0x128)])
def test_early_exit_after_a_push_in_the_text(code: Code, listing: str, name: str, offset: int) -> None:
    address = _symbol(code, name) + offset
    assert re.search(rf"^\s*{address:x}:\t.*\tbx(eq)?\tlr", listing, re.MULTILINE), "no bx lr there any more"
    found = _unwind._read_prologue(code, code.function_at(address), address)
    assert found is not None
    assert (found.depth, found.lr, found.sure) == (0, None, True)


# --- U4 --------------------------------------------------------------------------------------------------------------


class Memory:
    """``read`` over the pages of the ELF's sections and of one made stack; any other page is unmapped."""

    def __init__(self, code: Code) -> None:
        self.pages: Dict[int, bytearray] = {}
        for name in (".text", ".rodata"):
            start, body = code.section(name)
            self.put(start, body)
        self.put(STACK, bytes(PAGE))

    def put(self, address: int, body: bytes) -> None:
        for index, byte in enumerate(body):
            page = self.pages.setdefault((address + index) & ~(PAGE - 1), bytearray(PAGE))
            page[(address + index) % PAGE] = byte

    def read(self, address: int, length: int) -> bytes:
        out = bytearray()
        while len(out) < length:
            at = address + len(out)
            page = self.pages.get(at & ~(PAGE - 1))
            if page is None:
                raise GuestMemoryError("unmapped", address, length)
            out += page[at % PAGE:at % PAGE + length - len(out)]
        return bytes(out)


def _registers(pc: int, sp: int, lr: int) -> Registers:
    r = [0] * 16
    r[13], r[14], r[15] = sp, lr, pc
    return Registers(tuple(r), 0x10, 0, 0, (0,) * 64)


def _return_after(listing: str, code: Code, caller: str, pattern: str) -> int:
    """The address after the first call in ``caller`` whose line holds ``pattern``."""
    for ret in _returns(listing):
        function = code.function_at(ret - 1)
        if function and function.name == caller and re.search(rf"^\s*{ret - 4:x}:\t.*{pattern}", listing, re.MULTILINE):
            return ret
    raise AssertionError(f"no call of {pattern} in {caller}")


def test_walk_of_a_made_stack(code: Code, listing: str) -> None:
    table = re.search(r"^\s*([0-9a-f]+):\t.*\tadd\tpc, pc.*$",
                      listing[listing.index("<_svfprintf_r>:"):], re.MULTILINE)
    behind_table = min(ret for ret in _returns(listing) if ret > int(table[1], 16) + 4)
    record = _return_after(listing, code, "record_fmt_bp", "<snprintf>")
    thumb = _return_after(listing, code, "bp_thumb", "<bp_thumb_leaf>") | 1
    ctru_exit = _symbol(code, "__ctru_exit")
    # For each frame but the last, from the prologues of record_fmt_bp, bp_thumb, _svfprintf_r, snprintf, hooks_frame,
    # run_hooks and main: (the return address it saved, its size, how far below its top that address lies).
    chain = [(thumb, 24, 4),
             (behind_table, 4, 4),
             (_return_after(listing, code, "snprintf", "<_svfprintf_r>"), 792, 4),
             (record, 152, 12),
             (_return_after(listing, code, "hooks_frame", "<record_fmt_bp>"), 24, 4),
             (_return_after(listing, code, "run_hooks", "<hooks_frame>"), 552, 4),
             (_return_after(listing, code, "main", "<run_hooks>"), 576, 4),
             (ctru_exit, 312, 4)]
    memory = Memory(code)
    top = STACK
    for value, size, distance in chain:
        top += size
        memory.put(top - distance, value.to_bytes(4, "little"))
    # Words that point into code and follow no call: a function's start, the same as if Thumb, a literal, no code.
    junk = [_symbol(code, "bp_loop"), _symbol(code, "bp_loop") + 5, _symbol(code, "__ctru_exit") + 0x10, 0x07FFFFFC]
    for index, value in enumerate(junk):
        memory.put(STACK + 0x40 + 4 * index, value.to_bytes(4, "little"))
    real = [value & ~1 for value, _size, _distance in chain[:-1]]
    start = _symbol(code, "record_fmt_bp") + 0x20

    frames = _unwind.walk(memory.read, _registers(start, STACK, 0), code, None, 64)
    assert [frame.pc for frame in frames] == [start] + real
    assert [frame.function for frame in frames] == [
        "record_fmt_bp", "bp_thumb", "_svfprintf_r", "snprintf", "record_fmt_bp", "hooks_frame", "run_hooks", "main"]
    assert [frame.how for frame in frames] == ["pc", "cfi", "prologue", "prologue", "prologue", "cfi", "cfi", "cfi"]
    assert [frame.guessed for frame in frames] == [False] * 3 + [True] * 5
    assert _unwind.walk(memory.read, _registers(start, STACK, 0), code, None, 3) == frames[:3]

    scanned = _unwind.walk(memory.read, _registers(start, STACK, 0), None, None, 64)
    assert [frame.pc for frame in scanned] == [start] + real
    assert [(frame.how, frame.guessed, frame.function) for frame in scanned[1:]] == [("scan", True, None)] * len(real)

    # A jump through a null pointer: lr gives frame 1, and the walk goes on from the same sp.
    for elf in (code, None):
        lost = _unwind.walk(memory.read, _registers(0, STACK, record), elf, None, 64)
        assert [frame.pc for frame in lost] == [0, record] + real
        assert (lost[1].how, lost[1].guessed) == ("lr", True)
        # An unmapped stack: what is known without it, and nothing raised.
        cut = _unwind.walk(memory.read, _registers(0, 0x08000000, record), elf, None, 64)
        assert [frame.pc for frame in cut] == [0, record]
