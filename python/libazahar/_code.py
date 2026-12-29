"""What an app's ``.elf`` says about its code: functions, ARM/Thumb/data marks and raw sections.

No emulator and standard library only. ``elf.symbols`` drops the mapping symbols and names with two addresses, so
this module reads the symbol table itself, with ``elf``'s checked readers. The file is untrusted input.
"""
from __future__ import annotations

import struct
import zlib
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

from .elf import (SHT_NOBITS, SHT_STRTAB, STB_GLOBAL, STT_FUNC, STT_NOTYPE, _EHDR, _SYM, _cstring, _pick_table,
                  _sections, _slice)
from .errors import ArgumentError

__all__ = ["Function", "Code"]

_KINDS = {"$a": "arm", "$t": "thumb", "$d": "data"}
_SHF_COMPRESSED = 0x800
_CHDR = struct.Struct("<III")                  # compression type (1 is zlib), unpacked size, alignment
_MAX_UNPACKED = 256 * 1024 * 1024


class Function(NamedTuple):
    """One function of ``.text``: ``start`` (bit 0 clear) up to but not including ``end``; ``thumb`` is its state."""

    name: str
    start: int
    end: int
    thumb: bool


class Code:
    """The functions, mapping marks and sections of the ELF at ``path``, read once."""

    def __init__(self, path: Path) -> None:
        """Raises ``ArgumentError`` naming ``path`` when the file cannot be read, is not an ELF32 little-endian ARM
        file, has no symbol table, or has a header, section or name that lies outside it."""
        self.path = path
        try:
            data = Path(path).read_bytes()
        except OSError as exc:
            raise ArgumentError(f"cannot read {path}: {exc.strerror or exc}") from exc
        headers = _sections(data, path)
        self._sections, text_index = _load_sections(data, headers, path)
        text_start, text = self.section(".text")
        self._text_start, self._text_end = text_start, text_start + len(text)
        functions, marks = _load_symbols(data, headers, text_index, path)
        self._functions = _to_functions(functions, self._text_end)
        self._starts = [function.start for function in self._functions]
        # The furthest end of any function up to each index: how far back an enclosing function can be.
        self._reach = list(accumulate((function.end for function in self._functions), max))
        self._mark_addrs = [addr for addr, _kind in marks]
        self._mark_kinds = [kind for _addr, kind in marks]

    @property
    def functions(self) -> List[Function]:
        """Every function of ``.text``, sorted by start."""
        return self._functions

    def function_at(self, addr: int) -> Optional[Function]:
        """The function that holds ``addr`` (bit 0 ignored), the innermost when one lies inside another, else None."""
        addr &= ~1
        index = bisect_right(self._starts, addr) - 1
        while index >= 0 and self._reach[index] > addr:
            if addr < self._functions[index].end:
                return self._functions[index]
            index -= 1
        return None

    def kind_at(self, addr: int) -> str:
        """``"arm"``, ``"thumb"`` or ``"data"`` for an address of ``.text``; ``"arm"`` outside it or with no mark."""
        index = bisect_right(self._mark_addrs, addr) - 1
        if index < 0 or not self.covers(addr):
            return "arm"
        return self._mark_kinds[index]

    def covers(self, addr: int) -> bool:
        """Whether ``addr`` lies in ``.text``, the only section ``kind_at`` knows."""
        return self._text_start <= addr < self._text_end

    def label(self, addr: int) -> Optional[str]:
        """``"name"`` or ``"name+0x4"`` for ``addr`` (bit 0 ignored), None outside every function."""
        function = self.function_at(addr)
        if function is None:
            return None
        offset = (addr & ~1) - function.start
        return f"{function.name}+{offset:#x}" if offset else function.name

    def section(self, name: str) -> Tuple[int, bytes]:
        """``(address, bytes)`` of the section ``name``; ``(0, b"")`` when there is none, no bytes for ``.bss``.

        A compressed section is unpacked at its first use; one that cannot be unpacked, or states more than 256 MB,
        raises ``ArgumentError`` naming the file and the section."""
        addr, body, packed = self._sections.get(name, (0, b"", False))
        if packed:
            body = _unpack(body, name, self.path)
            self._sections[name] = (addr, body, False)
        return addr, body


def _load_sections(data: bytes, headers: List[Tuple[int, ...]],
                   path: Path) -> Tuple[Dict[str, Tuple[int, bytes, bool]], int]:
    """Every section by name (the first of a name wins) as ``(address, bytes in the file, compressed)``, and the index
    of ``.text`` (-1 when missing)."""
    names_index = _EHDR.unpack_from(data)[-1]
    if names_index >= len(headers):
        raise ArgumentError(f"{path}: the section names are in section {names_index}, which does not exist")
    names = b"\0"
    if names_index:
        header = headers[names_index]
        names = _slice(data, header[4], header[5], path, "the section names")
    found: Dict[str, Tuple[int, bytes, bool]] = {}
    text_index = -1
    for index, header in enumerate(headers):
        name_at, kind, flags, addr, offset, size = header[:6]
        name = _cstring(names, name_at if names_index else 0, path)
        body = b"" if kind == SHT_NOBITS or index == 0 else _slice(data, offset, size, path, f"section {index}")
        if name and name not in found:
            found[name] = (addr, body, bool(flags & _SHF_COMPRESSED))
            if name == ".text":
                text_index = index
    return found, text_index


def _unpack(data: bytes, name: str, path: Path) -> bytes:
    """The bytes of a compressed section, never more than the size its header states."""
    where = f"{path}: compressed section {name}"
    if len(data) < _CHDR.size:
        raise ArgumentError(f"{where}: no compression header")
    kind, size, _align = _CHDR.unpack_from(data)
    if kind != 1:
        raise ArgumentError(f"{where}: compression type {kind}, only zlib (1) is read")
    if size > _MAX_UNPACKED:
        raise ArgumentError(f"{where}: states {size} bytes, more than {_MAX_UNPACKED}")
    unpacker = zlib.decompressobj()
    try:
        # One byte more than stated, so that a longer stream shows itself (and a stated 0 does not mean "no limit").
        body = unpacker.decompress(data[_CHDR.size:], size + 1)
    except zlib.error as exc:
        raise ArgumentError(f"{where}: {exc}") from exc
    if len(body) != size or not unpacker.eof:
        raise ArgumentError(f"{where}: does not unpack to the {size} bytes its header states")
    return body


def _load_symbols(data: bytes, headers: List[Tuple[int, ...]], text_index: int,
                  path: Path) -> Tuple[List[Tuple[int, int, int, str, bool]], List[Tuple[int, str]]]:
    """The symbols of ``.text``: functions as ``(start, rank, size, name, thumb)``, marks as ``(addr, kind)``."""
    header, strings = _pick_table(headers, path)
    if header[1] == SHT_NOBITS or strings[1] != SHT_STRTAB:
        raise ArgumentError(f"{path}: the symbol table or its string table has no data in the file")
    if header[9] != _SYM.size and header[9] != 0:
        raise ArgumentError(f"{path}: bad symbol size {header[9]}")
    raw = _slice(data, header[4], header[5], path, "the symbol table")
    names = _slice(data, strings[4], strings[5], path, "the string table")
    functions: List[Tuple[int, int, int, str, bool]] = []
    marks: List[Tuple[int, str]] = []
    for index in range(len(raw) // _SYM.size):
        name_at, value, size, info, _other, shndx = _SYM.unpack_from(raw, index * _SYM.size)
        symbol_type = info & 0xF
        if shndx != text_index or symbol_type not in (STT_FUNC, STT_NOTYPE):
            continue
        name = _cstring(names, name_at, path)
        if symbol_type == STT_FUNC and name:
            rank = 0 if info >> 4 == STB_GLOBAL else 1
            functions.append((value & ~1, rank, size, name, bool(value & 1)))
        elif symbol_type == STT_NOTYPE and name[:2] in _KINDS and name[2:3] in ("", "."):
            marks.append((value, _KINDS[name[:2]]))
    # Stable on the address alone: of two marks at one address the later one in the table counts.
    marks.sort(key=lambda mark: mark[0])
    return functions, marks


def _to_functions(symbols: List[Tuple[int, int, int, str, bool]], text_end: int) -> List[Function]:
    """One ``Function`` per start address, sorted. The name is the global one, then the first by name; the size is the
    largest of the names at that start; with no size the function ends at the next start or at the end of ``.text``."""
    best: Dict[int, Tuple[str, bool]] = {}
    sizes: Dict[int, int] = {}
    for start, _rank, size, name, thumb in sorted(symbols, key=lambda symbol: (symbol[0], symbol[1], symbol[3])):
        best.setdefault(start, (name, thumb))
        sizes[start] = max(size, sizes.get(start, 0))
    starts = list(best)
    ends = starts[1:] + [text_end]
    return [Function(best[start][0], start, start + sizes[start] if sizes[start] else following, best[start][1])
            for start, following in zip(starts, ends)]
