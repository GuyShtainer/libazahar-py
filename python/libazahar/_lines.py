"""Which source line an address of ``.text`` belongs to: the ``.debug_line`` table of an app's ELF, DWARF 2 to 5.

No emulator and standard library only. The table is read as linked (relocations are ignored). The file is untrusted
input: every read is bounded by its unit, and every unit and opcode moves forward.
"""
from __future__ import annotations

import posixpath
from bisect import bisect_right
from typing import Dict, List, Optional, Set, Tuple

from ._code import Code
from .errors import ArgumentError

__all__ = ["Lines"]

# DWARF 5 forms an entry of the directory or file table may use; the number is the size of the fixed-size ones.
_FIXED = {0x0B: 1, 0x05: 2, 0x06: 4, 0x07: 8, 0x1E: 16}       # data1, data2, data4, data8, data16
_STRING, _BLOCK, _STRP, _UDATA, _LINE_STRP = 0x08, 0x09, 0x0E, 0x0F, 0x1F
_PATH, _DIRECTORY = 1, 2                                       # DW_LNCT_path, DW_LNCT_directory_index

_File = Tuple[str, str]                                        # directory, name: joined only when asked for
_Place = Optional[Tuple[_File, int]]                           # (file, line) or None
_Row = Tuple[int, _Place]                                      # address, place


class _Damaged(Exception):
    """Why the table cannot be read."""


class _Reader:
    """A cursor over ``data[pos:end]``; reading past ``end`` raises ``_Damaged``."""

    def __init__(self, data: bytes, pos: int, end: int) -> None:
        self.data, self.pos, self.end = data, pos, end

    def take(self, size: int) -> bytes:
        if size > self.end - self.pos:
            raise _Damaged("a unit ends in the middle of a value")
        self.pos += size
        return self.data[self.pos - size:self.pos]

    def number(self, size: int) -> int:
        return int.from_bytes(self.take(size), "little")

    def uleb(self) -> int:
        return self._leb()[0]

    def sleb(self) -> int:
        value, bits = self._leb()
        return value - (1 << bits) if value >> (bits - 1) else value

    def _leb(self) -> Tuple[int, int]:
        value = bits = 0
        while True:
            byte = self.number(1)
            value |= (byte & 0x7F) << bits
            bits += 7
            if not byte & 0x80:
                return value, bits
            if bits >= 70:
                raise _Damaged("a LEB128 number is too long")

    def string(self) -> str:
        end = self.data.find(b"\0", self.pos, self.end)
        if end < 0:
            raise _Damaged("a name is not terminated")
        text = self.data[self.pos:end].decode("utf-8", "replace")
        self.pos = end + 1
        return text


class Lines:
    """The line table of ``code``'s ELF, parsed at the first ``at``."""

    def __init__(self, code: Code) -> None:
        """Reads nothing yet."""
        self._code = code
        self._starts: Optional[List[int]] = None
        self._ranges: List[Tuple[int, _Place]] = []                        # (end, place) per start

    def at(self, addr: int) -> Optional[Tuple[str, int]]:
        """``(file, line)`` of the instruction at ``addr`` (bit 0 ignored), None where the table says nothing.

        ``file`` is joined with its directory when the table gives one. Raises ``ArgumentError`` naming the ELF when
        the length of a unit is damaged; a unit that is damaged inside gives no lines, the others stay."""
        if self._starts is None:
            self._load()
        addr &= ~1
        index = bisect_right(self._starts, addr) - 1
        if index < 0:
            return None
        end, place = self._ranges[index]
        if addr >= end or place is None:
            return None
        return posixpath.join(*place[0]), place[1]

    def files(self, start: int, end: int) -> Set[str]:
        """Every file the table names for an instruction from ``start`` up to ``end``, as :meth:`at` gives it, so
        code inlined from another file counts."""
        if self._starts is None:
            self._load()
        found: Set[str] = set()
        index = max(bisect_right(self._starts, start) - 1, 0)
        while index < len(self._starts) and self._starts[index] < end:
            stop, place = self._ranges[index]
            if stop > start and place is not None:
                found.add(posixpath.join(*place[0]))
            index += 1
        return found

    def _load(self) -> None:
        text_start, text = self._code.section(".text")
        ranges: Dict[int, Tuple[int, _Place]] = {}
        try:
            for rows, end in self._sequences():
                if not text_start <= rows[0][0] < text_start + len(text):
                    continue
                # Of several rows at one address only the last one has a length, so only it is kept.
                for (start, place), following in zip(rows, [row[0] for row in rows[1:]] + [end]):
                    if following > start:
                        ranges[start] = (following, place)
        except _Damaged as exc:
            raise ArgumentError(f"{self._code.path}: damaged .debug_line: {exc}") from exc
        self._starts = sorted(ranges)
        self._ranges = [ranges[start] for start in self._starts]

    def _sequences(self) -> List[Tuple[List[_Row], int]]:
        """Every sequence of every unit as ``(rows, end address)``."""
        data = self._code.section(".debug_line")[1]
        found: List[Tuple[List[_Row], int]] = []
        offset = 0
        while offset < len(data):
            head = _Reader(data, offset, len(data))
            length = head.number(4)
            if length >= 0xFFFFFFF0:
                raise _Damaged("64-bit or reserved unit length")
            end = head.pos + length
            if end > len(data):
                raise _Damaged("a unit is longer than the section")
            if length:
                try:
                    found += self._unit(_Reader(data, head.pos, end))
                except _Damaged:
                    pass                       # only this unit's lines are lost: its length says where the next is
            offset = end                       # always past the 4 bytes of the length
        return found

    def _unit(self, unit: _Reader) -> List[Tuple[List[_Row], int]]:
        """The sequences of one unit: its header, then its line number program."""
        version = unit.number(2)
        if not 2 <= version <= 5:
            raise _Damaged(f"version {version}")
        if version >= 5:
            unit.take(2)                       # address size, segment selector size
        header_length = unit.number(4)
        program = unit.pos + header_length
        if program > unit.end:
            raise _Damaged("the header is longer than its unit")
        min_length = unit.number(1)
        if version >= 4:
            unit.take(1)                       # operations per instruction: 1 on ARM
        unit.take(1)                           # default is_stmt
        line_base = int.from_bytes(unit.take(1), "little", signed=True)
        line_range, opcode_base = unit.number(1), unit.number(1)
        if not line_range or not opcode_base:
            raise _Damaged("line_range or opcode_base is 0")
        operands = unit.take(opcode_base - 1)
        files = self._files_v5(unit) if version >= 5 else self._files_old(unit)
        # File numbers start at 0 from version 5 and at 1 before it.
        first = 0 if version >= 5 else 1

        unit.pos = program
        sequences: List[Tuple[List[_Row], int]] = []
        rows: List[_Row] = []
        address, file, line = 0, 1, 1

        def add_row() -> None:
            if not 0 <= file - first < len(files):
                raise _Damaged(f"file number {file} is not in the table")
            rows.append((address, (files[file - first], line) if line > 0 else None))

        while unit.pos < unit.end:
            opcode = unit.number(1)
            if opcode >= opcode_base:          # special: advance both, then a row
                advance, step = divmod(opcode - opcode_base, line_range)
                address += advance * min_length
                line += line_base + step
                add_row()
            elif opcode == 0:                  # extended
                size = unit.uleb()
                body = _Reader(unit.data, unit.pos, unit.pos + len(unit.take(size)))
                sub = body.number(1)
                if sub == 1:                   # end_sequence
                    if rows:
                        sequences.append((rows, address))
                    rows, address, file, line = [], 0, 1, 1
                elif sub == 2:                 # set_address
                    address = body.number(size - 1)
                elif sub == 3 and version < 5:  # define_file
                    name = body.string()
                    files.append(("", name))
            elif opcode == 1:                  # copy
                add_row()
            elif opcode == 2:                  # advance_pc
                address += unit.uleb() * min_length
            elif opcode == 3:                  # advance_line
                line += unit.sleb()
            elif opcode == 4:                  # set_file
                file = unit.uleb()
            elif opcode == 8:                  # const_add_pc
                address += (255 - opcode_base) // line_range * min_length
            elif opcode == 9:                  # fixed_advance_pc
                address += unit.number(2)
            else:                              # nothing we keep: skip its operands
                for _ in range(operands[opcode - 1]):
                    unit.uleb()
        return sequences

    @staticmethod
    def _files_old(unit: _Reader) -> List[_File]:
        """The file table before DWARF 5. Directory 0 is the compilation directory, which the table does not give."""
        directories = [""]
        while True:
            directory = unit.string()
            if not directory:
                break
            directories.append(directory)
        files: List[_File] = []
        while True:
            name = unit.string()
            if not name:
                return files
            directory = unit.uleb()
            unit.uleb()                        # time
            unit.uleb()                        # length
            if directory >= len(directories):
                raise _Damaged(f"directory number {directory} is not in the table")
            files.append((directories[directory], name))

    def _files_v5(self, unit: _Reader) -> List[_File]:
        """The file table of DWARF 5: directories, then files, each with its own entry format."""
        directories = [entry.get(_PATH, "") for entry in self._entries(unit)]
        files: List[_File] = []
        for entry in self._entries(unit):
            name, directory = entry.get(_PATH), entry.get(_DIRECTORY, 0)
            if not isinstance(name, str) or not isinstance(directory, int) or directory >= len(directories):
                raise _Damaged("a file entry has no name or no such directory")
            files.append((str(directories[directory]), name))
        return files

    def _entries(self, unit: _Reader) -> List[dict]:
        """One DWARF 5 table: ``{content type: str or int}`` per entry."""
        formats = [(unit.uleb(), unit.uleb()) for _ in range(unit.number(1))]
        count = unit.uleb()
        # Every entry takes at least one byte, so a count past the unit's end cannot be true.
        if count and (not formats or count > unit.end - unit.pos):
            raise _Damaged("an entry count that cannot fit")
        entries = []
        for _ in range(count):
            entry: dict = {}
            for content, form in formats:
                entry[content] = self._value(unit, form)
            entries.append(entry)
        return entries

    def _value(self, unit: _Reader, form: int) -> object:
        if form == _STRING:
            return unit.string()
        if form in (_STRP, _LINE_STRP):
            strings = self._code.section(".debug_str" if form == _STRP else ".debug_line_str")[1]
            return _Reader(strings, unit.number(4), len(strings)).string()
        if form == _UDATA:
            return unit.uleb()
        if form == _BLOCK:
            return unit.take(unit.uleb())
        if form in _FIXED:
            return unit.number(_FIXED[form])
        raise _Damaged(f"unknown form {form:#x}")
