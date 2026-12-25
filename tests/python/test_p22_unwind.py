"""Lane p22-B (laz-2200), no emulator: the call stack of ``_unwind.walk``. Rows U3 and U4 of docs/plans/phase-22.md.

Both rows use the source-built ``build/testapp.elf``; devkitARM's ``readelf`` and ``objdump`` are the judges.
"""
from __future__ import annotations

import re
import struct
import tracemalloc
from pathlib import Path
from typing import Dict, List, NamedTuple, Tuple

import pytest

from libazahar import _unwind
from libazahar._code import Code
from libazahar._lines import Lines
from libazahar.elf import _sections
from libazahar.errors import ArgumentError, GuestMemoryError
from libazahar.results import Registers
from test_p22_code import _CALL, ELF, _run, app_chain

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


def test_early_exit_after_a_push_in_the_text(code: Code, listing: str) -> None:
    address = _symbol(code, "memcpy") + 0xD8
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


class MadeStack(NamedTuple):
    memory: Memory
    start: int                 # the pc of the first frame
    real: List[int]            # the return addresses of the others
    record: int                # one more, for lr


def _made_stack(code: Code, listing: str) -> MadeStack:
    table = re.search(r"^\s*([0-9a-f]+):\t.*\tadd\tpc, pc.*$",
                      listing[listing.index("<_svfprintf_r>:"):], re.MULTILINE)
    behind_table = min(ret for ret in _returns(listing) if ret > int(table[1], 16) + 4)
    record = _return_after(listing, code, "record_fmt_bp", "<snprintf>")
    thumb = _return_after(listing, code, "bp_thumb", "<bp_thumb_leaf>") | 1
    ctru_exit = _symbol(code, "__ctru_exit")
    app = app_chain(listing)
    callers = [name for name, _size in app[1:]]
    # For each frame but the last, from the prologues of record_fmt_bp, bp_thumb, _svfprintf_r, snprintf and the app's
    # own functions: (the return address it saved, its size, how far below its top that address lies).
    chain = [(thumb, 24, 4),
             (behind_table, 4, 4),
             (_return_after(listing, code, "snprintf", "<_svfprintf_r>"), 792, 4),
             (record, 152, 12),
             (_return_after(listing, code, "hooks_frame", "<record_fmt_bp>"), 24, 4),
             *((_return_after(listing, code, caller, f"<{name}>"), size, 4)
               for (name, size), caller in zip(app, callers)),
             (ctru_exit, app[-1][1], 4)]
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
    return MadeStack(memory, _symbol(code, "record_fmt_bp") + 0x20, real, record)


def test_walk_of_a_made_stack(code: Code, listing: str) -> None:
    memory, start, real, record = _made_stack(code, listing)
    app = [name for name, _size in app_chain(listing)]
    frames = _unwind.walk(memory.read, _registers(start, STACK, 0), code, None, 64)
    assert [frame.pc for frame in frames] == [start] + real
    assert [frame.function for frame in frames] == [
        "record_fmt_bp", "bp_thumb", "_svfprintf_r", "snprintf", "record_fmt_bp", *app]
    assert [frame.how for frame in frames] == ["pc", "cfi", "prologue", "prologue", "prologue"] + ["cfi"] * len(app)
    assert [frame.guessed for frame in frames] == [False] * 3 + [True] * (2 + len(app))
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


# --- damaged and packed files ----------------------------------------------------------------------------------------


def test_a_compressed_elf_gives_the_same_frames(code: Code, listing: str, tmp_path: Path) -> None:
    packed = tmp_path / "packed.elf"
    _run("objcopy", "--compress-debug-sections", str(ELF), str(packed))
    data = bytearray(packed.read_bytes())
    headers = [header for header in _sections(bytes(data), packed) if header[2] & 0x800]
    assert len(headers) >= 2
    memory, start, _real, _record = _made_stack(code, listing)
    registers = _registers(start, STACK, 0)
    plain = _unwind.walk(memory.read, registers, code, Lines(code), 64)
    assert plain[-1].how == "cfi" and plain[-1].line is not None
    squeezed = Code(packed)
    assert _unwind.walk(memory.read, registers, squeezed, Lines(squeezed), 64) == plain

    # Every compressed section now states one byte more than 256 MB: refused by that number.
    for header in headers:
        struct.pack_into("<I", data, header[4] + 4, 256 * 1024 * 1024 + 1)
    packed.write_bytes(bytes(data))
    with pytest.raises(ArgumentError, match=r"\.debug_frame: states 268435457 bytes"):
        _unwind.walk(memory.read, registers, Code(packed), None, 64)


def test_guest_code_that_differs_gives_guessed_frames(code: Code, listing: str) -> None:
    memory, start, real, _record = _made_stack(code, listing)
    registers = _registers(start, STACK, 0)
    same = _unwind.walk(memory.read, registers, code, None, 64)
    assert not same[0].guessed
    # Another word at the pc, or at the call of the last frame: the same frames, none of them certain.
    for address in (start, real[-1] - 4):
        word = memory.read(address, 4)
        memory.put(address, bytes(byte ^ 0xFF for byte in word))
        frames = _unwind.walk(memory.read, registers, code, None, 64)
        assert [frame.pc for frame in frames] == [frame.pc for frame in same]
        assert all(frame.guessed for frame in frames)
        memory.put(address, word)

    def unreadable(address: int, length: int) -> bytes:
        if address == start:
            raise GuestMemoryError("unmapped", address, length)
        return memory.read(address, length)

    assert all(frame.guessed for frame in _unwind.walk(unreadable, registers, code, None, 64))


def _debug_frame(cie_program: bytes, fde_program: bytes) -> "_Sections":
    """A stand-in for ``Code``: one CIE and one FDE of 8 bytes at the start of a made ``.text``."""
    cie = struct.pack("<I", 0xFFFFFFFF) + bytes((1, 0, 1, 0x7C, 14)) + cie_program
    fde = struct.pack("<III", 0, 0x100000, 8) + fde_program
    frame = b"".join(struct.pack("<I", len(entry)) + entry for entry in (cie, fde))
    sections = {".text": (0x100000, bytes(16)), ".debug_frame": (0, frame)}
    return _Sections(sections)


class _Sections:
    """``Code`` as far as the unwind rules and the line table use it."""

    def __init__(self, sections: Dict[str, Tuple[int, bytes]]) -> None:
        self.section = sections.__getitem__


def test_programs_that_advance_too_far_are_left_out() -> None:
    cfa, step = bytes((0x0C, 13, 0)), bytes((0x41,))          # def_cfa sp+0; advance by 1
    offset = bytes((0x0E, 8))                                 # def_cfa_offset 8
    assert _unwind._rule_at(_debug_frame(cfa, offset), 0x100000) == (13, 8, {})
    assert _unwind._rule_at(_debug_frame(cfa + step, offset), 0x100000) is None       # the CIE advances
    assert _unwind._rule_at(_debug_frame(cfa, offset + step * 9), 0x100000) is None   # past its 8 bytes


def test_an_endless_number_is_cut_short() -> None:
    cursor = _unwind._Cursor(b"\xff" * 200_000)
    with pytest.raises(ValueError, match="too long"):
        cursor.uleb()
    assert cursor.at == 10


def test_a_long_directory_is_not_copied_for_every_file() -> None:
    directory, files = b"d" * 20_000, 8_000
    table = directory + b"\0\0" + b"f\0\x01\x00\x00" * files + b"\0"
    header = bytes((4, 1, 1, 0xFB, 14, 13)) + bytes((0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 1)) + table
    # set_address 0x100000, set_file 8000, copy, advance_pc 4, end_sequence
    program = (bytes((0, 5, 2)) + struct.pack("<I", 0x100000) + bytes((4, 0xC0, 0x3E, 1, 2, 4, 0, 1, 1)))
    unit = struct.pack("<HI", 4, len(header)) + header + program
    sections = {".text": (0x100000, bytes(16)), ".debug_line": (0, struct.pack("<I", len(unit)) + unit)}
    stand_in = _Sections(sections)
    tracemalloc.start()
    try:
        place = Lines(stand_in).at(0x100000)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert place == (directory.decode() + "/f", 1)
    assert peak < 10_000_000, peak          # one joined name per file would be 160 MB
