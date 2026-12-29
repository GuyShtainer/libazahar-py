"""ELF symbols: read the symbol table of an app's ``.elf`` so a guest address can be named (docs/USING.md section 20).

Standard library only. The reader accepts ELF32, little-endian, ARM (``e_machine`` 40), any ``e_type``, and reads
``.symtab`` (else ``.dynsym``). The file is untrusted input: nothing in it is executed or imported, and every offset
and size is checked against the file before a slice is taken. Every refusal is an ``ArgumentError`` that names the path.
"""
from __future__ import annotations

import bisect
import difflib
import re
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple, Union

from .errors import ArgumentError

__all__ = ["Symbol", "SymbolTable", "symbols", "resolve", "function_at"]

_TOP = 1 << 32
_EHDR = struct.Struct("<16sHHIIIIIHHHHHH")        # the 52-byte ELF32 header
_SHDR = struct.Struct("<10I")                     # a 40-byte section header
_SYM = struct.Struct("<IIIBBH")                   # a 16-byte symbol: name, value, size, info, other, shndx
EM_ARM = 40
SHT_SYMTAB, SHT_STRTAB, SHT_DYNSYM, SHT_NOBITS = 2, 3, 11, 8
STT_NOTYPE, STT_OBJECT, STT_FUNC = 0, 1, 2
STB_LOCAL, STB_GLOBAL, STB_WEAK = 0, 1, 2
_KINDS = {STT_NOTYPE: "other", STT_OBJECT: "object", STT_FUNC: "func"}
_MAPPING = re.compile(r"^\$[atdx](\.|$)")         # ARM mapping symbols: $a, $t, $d and their $x.n forms
MAX_PEEK_BYTES = 4096        # the most bytes one ``live peek`` or one ``live start --watch`` entry reads
_NUMBER = re.compile(r"^(0[xX][0-9a-fA-F]+|[0-9]+)$")
_NAME_PLUS = re.compile(r"^([^+]+)(?:\+(0[xX][0-9a-fA-F]+|[0-9]+))?$")


@dataclass(frozen=True)
class Symbol:
    """One symbol. ``addr`` is ``st_value`` (bit 0 cleared for a Thumb function), ``size`` is ``st_size`` in bytes (0
    when the ELF gives none), ``kind`` is ``"func"``, ``"object"`` or ``"other"``, ``thumb`` is True only for a
    function whose ``st_value`` had bit 0 set."""

    name: str
    addr: int
    size: int
    kind: str
    thumb: bool


class SymbolTable(Dict[str, Symbol]):
    """``{name: Symbol}`` of an ELF, with what the dict leaves out: ``ambiguous`` (name: one Symbol per address, for a
    name that means several places) and ``functions`` (every function by address, for ``function_at``)."""

    def __init__(self, picked: Mapping[str, Symbol], ambiguous: Mapping[str, List[Symbol]],
                 functions: List[Symbol]) -> None:
        super().__init__(picked)
        self.ambiguous = dict(ambiguous)
        self.functions = sorted(functions, key=lambda symbol: (symbol.addr, symbol.size, symbol.name))
        self.starts = [symbol.addr for symbol in self.functions]

    def copy(self) -> "SymbolTable":            # a read-only view (``Emulator.symbols``) reaches the extras this way
        return SymbolTable(self, self.ambiguous, self.functions)


def function_at(table: Mapping[str, Symbol], addr: int) -> Optional[str]:
    """The name of the function that holds ``addr`` (bit 0 ignored); None outside every function or without a table.
    A function with no size in the ELF reaches to the next one."""
    functions = getattr(table, "functions", None)
    if not functions:
        return None
    addr &= ~1
    index = bisect.bisect_right(table.starts, addr) - 1          # type: ignore[attr-defined]
    if index < 0:
        return None
    symbol = functions[index]
    if symbol.size and addr >= symbol.addr + symbol.size:
        return None
    return symbol.name


def _no_symbol(table: Mapping[str, Symbol], name: str) -> str:
    """The text for a name ``resolve`` cannot give one address: it exists several times, or not at all."""
    extra = table if hasattr(table, "ambiguous") else getattr(table, "copy", dict)()
    ambiguous = getattr(extra, "ambiguous", {})
    if name in ambiguous:
        places = ", ".join(f"0x{symbol.addr:08x}" for symbol in ambiguous[name])
        return f"symbol '{name}' exists {len(ambiguous[name])} times: {places}; give the address"
    names = list(table) + list(ambiguous)
    close = difflib.get_close_matches(name, names, n=3, cutoff=0.6)
    close += sorted(n for n in names if n.startswith(name) and n not in close)[:3 - len(close)]
    near = f"; near: {', '.join(sorted(close))}" if close else ""
    return f"no symbol '{name}'{near}"


class NoSymbolTable(ArgumentError):
    """A well-formed ELF with neither ``.symtab`` nor ``.dynsym`` (an ``.elf`` app may be stripped)."""


def _slice(data: bytes, offset: int, size: int, path: object, what: str) -> bytes:
    """``data[offset:offset+size]`` after checking it lies inside the file."""
    if offset > len(data) or size > len(data) - offset:
        raise ArgumentError(f"{path}: truncated at byte {len(data)} ({what} needs bytes {offset}..{offset + size})")
    return data[offset:offset + size]


def _cstring(table: bytes, index: int, path: object) -> str:
    """The NUL-terminated name at ``index`` of a string table (an unterminated or out-of-range name is an error)."""
    if index >= len(table):
        raise ArgumentError(f"{path}: a symbol name points past its string table")
    end = table.find(b"\0", index)
    if end < 0:
        raise ArgumentError(f"{path}: a symbol name is not terminated")
    return table[index:end].decode("utf-8", "replace")


def _sections(data: bytes, path: object) -> List[Tuple[int, ...]]:
    """The section headers of an ELF32 little-endian ARM file, checked."""
    if len(data) < 4 or data[:4] != b"\x7fELF":
        raise ArgumentError(f"{path}: not an ELF file")
    if len(data) < _EHDR.size:
        raise ArgumentError(f"{path}: truncated at byte {len(data)} (the ELF header needs {_EHDR.size})")
    ident, _type, machine, _ver, _entry, _phoff, shoff, _flags, _ehsize, _phes, _phnum, shentsize, shnum, _strx = (
        _EHDR.unpack_from(data))
    if ident[4] != 1 or ident[5] != 1 or machine != EM_ARM:
        raise ArgumentError(f"{path}: not ELF32 little-endian ARM")
    if shoff == 0 or shnum == 0:
        raise NoSymbolTable(f"{path}: no symbol table (no section headers)")
    if shentsize != _SHDR.size:
        raise ArgumentError(f"{path}: bad section header size {shentsize}")
    table = _slice(data, shoff, shnum * shentsize, path, "the section headers")
    return [_SHDR.unpack_from(table, i * shentsize) for i in range(shnum)]


def _pick_table(sections: List[Tuple[int, ...]], path: object) -> Tuple[Tuple[int, ...], Tuple[int, ...]]:
    """The symbol table section (``.symtab`` first, else ``.dynsym``) and its string table section."""
    for wanted in (SHT_SYMTAB, SHT_DYNSYM):
        for header in sections:
            if header[1] == wanted:
                link = header[6]
                if link >= len(sections):
                    raise ArgumentError(f"{path}: the symbol table links to section {link}, which does not exist")
                return header, sections[link]
    raise NoSymbolTable(f"{path}: no symbol table")


def _parse(data: bytes, path: object) -> Dict[str, Symbol]:
    sections = _sections(data, path)
    header, strings = _pick_table(sections, path)
    if header[1] == SHT_NOBITS or strings[1] == SHT_NOBITS:
        raise ArgumentError(f"{path}: the symbol table has no data in the file")
    if header[9] != _SYM.size and header[9] != 0:
        raise ArgumentError(f"{path}: bad symbol size {header[9]}")
    if strings[1] != SHT_STRTAB:
        raise ArgumentError(f"{path}: the symbol table links to a section that is not a string table")
    raw = _slice(data, header[4], header[5], path, "the symbol table")
    names = _slice(data, strings[4], strings[5], path, "the string table")
    found: Dict[str, List[Tuple[int, Symbol]]] = {}
    for index in range(len(raw) // _SYM.size):
        name_at, value, size, info, _other, shndx = _SYM.unpack_from(raw, index * _SYM.size)
        kind = _KINDS.get(info & 0xF)
        if kind is None or shndx == 0:
            continue
        name = _cstring(names, name_at, path)
        if not name or _MAPPING.match(name):
            continue
        thumb = kind == "func" and bool(value & 1)
        symbol = Symbol(name, value & ~1 if thumb else value, size, kind, thumb)
        found.setdefault(name, []).append((info >> 4, symbol))
    picked: Dict[str, Symbol] = {}
    ambiguous: Dict[str, List[Symbol]] = {}
    for name, entries in found.items():
        pick = _pick(entries)
        if pick is not None:
            picked[name] = pick
        else:
            by_addr = {symbol.addr: symbol for _bind, symbol in entries}
            ambiguous[name] = [by_addr[addr] for addr in sorted(by_addr)]
    functions = [symbol for entries in found.values() for _bind, symbol in entries if symbol.kind == "func"]
    return SymbolTable(picked, ambiguous, functions)


def _pick(entries: List[Tuple[int, Symbol]]) -> Union[Symbol, None]:
    """One symbol of a name: GLOBAL, else WEAK, else LOCAL; a binding whose definitions disagree on the address is
    ambiguous, so the name is left out."""
    for binding in (STB_GLOBAL, STB_WEAK, STB_LOCAL):
        same = [symbol for bind, symbol in entries if bind == binding]
        if same:
            return same[0] if len({symbol.addr for symbol in same}) == 1 else None
    # Any other binding (OS or processor specific) counts as local.
    others = [symbol for _bind, symbol in entries]
    return others[0] if len({symbol.addr for symbol in others}) == 1 else None


def symbols(path: Union[str, Path]) -> Dict[str, Symbol]:
    """The defined symbols of the ELF at ``path`` by name.

    Keeps defined FUNC, OBJECT and untyped symbols with a name; drops section, file and ARM mapping symbols. A name
    defined twice resolves to its GLOBAL (else WEAK) definition; a name defined only as several LOCALs at different
    addresses is left out as ambiguous. Raises ``ArgumentError`` naming the path for an unreadable file, a file that is
    not an ELF32 little-endian ARM file, one with no symbol table, or one that is truncated.
    """
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise ArgumentError(f"cannot read {path}: {exc.strerror or exc}") from exc
    return _parse(data, path)


def is_number(spec: str) -> bool:
    """True when ``spec`` is written as a number (decimal or ``0x`` hex), so it is an address and not a name."""
    return _NUMBER.match(spec) is not None


def _number(text: str) -> int:
    return int(text, 16) if text[:2] in ("0x", "0X") else int(text, 10)


def resolve(table: Mapping[str, Symbol], spec: Union[int, str]) -> int:
    """A guest address from ``spec``: an ``int`` as is, or a ``str`` ``0x...``/decimal address, or ``NAME`` or
    ``NAME+OFFSET`` looked up in ``table`` (OFFSET decimal or ``0x`` hex). The result is 0..0xFFFFFFFF; anything else
    raises ``ArgumentError`` ("no symbol 'NAME'; near: ..." or "symbol 'NAME' exists N times: ...")."""
    if isinstance(spec, bool) or not isinstance(spec, (int, str)):
        raise ArgumentError(f"an address is an integer or a string, not {spec!r}")
    if isinstance(spec, str):
        spec = spec.strip()
    if isinstance(spec, int) or is_number(spec):
        value = spec if isinstance(spec, int) else _number(spec)
        if not 0 <= value < _TOP:
            raise ArgumentError(f"address {spec!r} must be 0..0xFFFFFFFF")
        return value
    match = _NAME_PLUS.match(spec)
    if match is None or match.group(1)[0].isdigit():
        raise ArgumentError(f"{spec!r} is not an address or NAME[+OFFSET]")
    name, offset = match.group(1), _number(match.group(2)) if match.group(2) else 0
    symbol = table.get(name)
    if symbol is None:
        raise ArgumentError(_no_symbol(table, name))
    if offset >= _TOP or symbol.addr + offset >= _TOP:
        raise ArgumentError(f"{spec!r} passes the end of the 4 GiB address space")
    return symbol.addr + offset
