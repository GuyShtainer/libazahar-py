"""``emu.vars``: an app's variables by their C names, with the types of its ELF's debug information.

A path is ``NAME`` (``ns::NAME`` in C++, ``file.c:NAME`` for one of several statics of a name), then any of
``.field``, ``->field`` and ``[N]``; a leading ``*`` follows a pointer. Values are read and written in guest memory
between two frames. What is not understood is refused, never guessed.
"""
from __future__ import annotations

import re
import struct
from fnmatch import fnmatchcase
from typing import TYPE_CHECKING, Any, List, NamedTuple, Optional, Tuple

from ._dwarf import Member, Type, Types
from .elf import NoSymbolTable
from .errors import ArgumentError, GuestMemoryError

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Vars", "VarPlace", "EnumValue"]

_WHOLE = 64 * 1024                                     # the largest struct or array read in one piece
_DEPTH = 32
_NUMBERS = ("int", "char", "bool", "float", "enum", "pointer")
_BUILD = "build the app with -g and do not strip its .elf"

_NAME = re.compile(r"[A-Za-z_$~][\w$]*")
_STEP = re.compile(r"\s*(?:(\.|->)\s*([A-Za-z_$][\w$]*)|\[\s*(0[xX][0-9a-fA-F]+|\d+)\s*\])")


class VarPlace(NamedTuple):
    """Where a path lies: its address, its size in bytes (for a bit field: the bytes that hold it) and its type."""

    addr: int
    size: int
    type: str


class EnumValue(int):
    """An enum's value: an ``int`` whose text is its name (the number, when no name has it)."""

    name: str

    def __new__(cls, value: int, name: str) -> "EnumValue":
        made = super().__new__(cls, value)
        made.name = name
        return made

    def __getnewargs__(self) -> Tuple[int, str]:
        return int(self), self.name

    def __str__(self) -> str:
        return self.name


class _Spot(NamedTuple):
    addr: int
    type: Type
    field: Optional[Member] = None                      # set for a bit field; ``addr`` is then its first byte


class Vars:
    """``emu.vars``. The ELF's debug information is read at the first use, never at boot."""

    def __init__(self, emu: "Emulator") -> None:
        """Reads nothing yet."""
        self._emu = emu
        self._code: Any = None
        self._types: Optional[Types] = None

    def __getitem__(self, path: str) -> Any:
        """The value at ``path``: a number, ``bool``, ``float``; an ``EnumValue``; a pointer as its address; a
        ``char`` array as ``bytes`` up to the first zero, another array as a list, a struct or union as a dict (the
        last two at most 64 KB). ArgumentError for a path that cannot be read, GuestMemoryError for unmapped memory."""
        spot = self._spot(path)
        if spot.field is not None:
            return self._bits(spot, path)
        size = self._size(spot.type, path)
        if size > _WHOLE:
            raise ArgumentError(f"{path}: {size} bytes, more than {_WHOLE}; read its elements or fields one by one, "
                                "or use emu.memory.read at emu.vars.at(path)")
        data = self._read(spot.addr, size, path) if size else b""
        return self._decode(spot.type, data, path, 0)

    def __setitem__(self, path: str, value: Any) -> None:
        """Write one number, ``bool``, ``float``, enum (its number or name) or pointer with the variable's own size.
        ArgumentError, with nothing written, for a value out of range, a struct, an array or a bit field."""
        spot = self._spot(path)
        if spot.field is not None:
            raise ArgumentError(f"{path} is a bit field, which is not written; write its bytes with emu.memory.write "
                                "at emu.vars.at(path)")
        kind = spot.type
        if kind.kind not in _NUMBERS:
            why = kind.why or f"is a whole {kind.kind}: only one number, bool, float, enum or pointer is written"
            raise ArgumentError(f"{path} {why}")
        self._emu.memory.write(spot.addr, self._encode(kind, value, path))

    def at(self, path: str) -> VarPlace:
        """Where ``path`` lies, for ``watch=``, ``freeze``, watchpoints and ``emu.memory``."""
        spot = self._spot(path)
        if spot.field is not None:
            length = (spot.field.bit_offset + spot.field.bit_size + 7) // 8
            return VarPlace(spot.addr, length, f"{spot.type.name} : {spot.field.bit_size}")
        return VarPlace(spot.addr, self._size(spot.type, path), spot.type.name)

    def names(self, pattern: str = "*") -> List[str]:
        """The variables outside functions that match the shell ``pattern`` (case counts), sorted."""
        found = self._load().names()
        return [name for name in found
                if fnmatchcase(name, pattern) or fnmatchcase(re.split(r"(?<!:):(?!:)", name)[-1], pattern)]

    # ---- the ELF ----
    def _load(self) -> Types:
        try:
            code = self._emu._code_map()
        except NoSymbolTable as exc:
            raise ArgumentError(f"{exc}; for emu.vars {_BUILD}") from exc
        if code is None:
            raise ArgumentError(f"emu.vars needs the app's ELF: pass elf= or start an .elf app, and {_BUILD}")
        if code is not self._code:
            if not code.section(".debug_info")[1]:
                raise ArgumentError(f"{code.path}: no debug information; for emu.vars {_BUILD}")
            self._types, self._code = Types.of(code), code
        assert self._types is not None
        return self._types

    # ---- a path ----
    def _spot(self, path: str) -> _Spot:
        types = self._load()
        stars, file, name, steps = _split(path)
        variable = types.find(name, file)
        spot = _Spot(variable.addr, types.type_at(variable.type_at))
        for mark, field, index in steps:
            if spot.field is not None:
                raise ArgumentError(f"{path}: a bit field has no fields and no elements")
            if index:
                spot = self._element(spot, int(index, 16 if index[:2].lower() == "0x" else 10), path)
                continue
            if mark == "->":
                spot = self._follow(spot, path)
            spot = self._member(spot, field, path)
        for _star in range(stars):
            if spot.field is None and spot.type.kind == "array":
                spot = self._element(spot, 0, path)
            else:
                spot = self._follow(spot, path)
        if spot.type.kind == "other":
            raise ArgumentError(f"{path}: {spot.type.why}")
        return spot

    def _follow(self, spot: _Spot, path: str) -> _Spot:
        kind = spot.type
        if spot.field is not None or kind.kind != "pointer":
            raise ArgumentError(f"{path}: {kind.name} is not a pointer")
        target = kind.element
        if target.kind in ("void", "function", "other"):
            raise ArgumentError(f"{path}: {kind.name} cannot be followed: {target.why or 'it points to no data'}")
        addr = int.from_bytes(self._read(spot.addr, 4, path), "little")
        if not addr:                                    # an index or a field behind it could reach mapped memory
            raise GuestMemoryError(f"{path}: a {kind.name} in it is null")
        return _Spot(addr, target)

    def _read(self, addr: int, length: int, path: str) -> bytes:
        if addr + length > 1 << 32:                     # only a wild pointer leads there: memory that is not there
            raise GuestMemoryError(f"{path}: no memory at {addr:#x}", addr, length)
        return self._emu.memory.read(addr, length)

    def _element(self, spot: _Spot, index: int, path: str) -> _Spot:
        kind = spot.type
        if kind.kind == "pointer":
            spot = self._follow(spot, path)
            element = spot.type
        elif kind.kind == "array":
            element = kind.element
            if kind.count is not None and index >= kind.count:
                raise ArgumentError(f"{path}: index {index} is outside {kind.name}, which has {kind.count} elements")
        else:
            raise ArgumentError(f"{path}: {kind.name} is not an array or a pointer")
        return _Spot(spot.addr + index * self._size(element, path), element)

    @staticmethod
    def _member(spot: _Spot, name: str, path: str) -> _Spot:
        kind = spot.type
        if kind.kind not in ("struct", "union"):
            hint = "; follow a pointer with ->" if kind.kind == "pointer" else ""
            raise ArgumentError(f"{path}: {kind.why or f'{kind.name} has no fields'}{hint}")
        if name not in kind.fields:
            have = ", ".join(list(kind.fields)[:20]) or "none"
            raise ArgumentError(f"{path}: {kind.name} has no field {name}; it has {have}")
        found = kind.fields[name]
        if found is None:
            raise ArgumentError(f"{path}: {kind.name} has two members called {name}")
        member, offset = found
        if offset is None:
            raise ArgumentError(f"{path}: {name} has no fixed place in {kind.name} (a virtual base class)")
        return _Spot(spot.addr + offset, member.type, member if member.bit_size else None)

    @staticmethod
    def _size(kind: Type, path: str) -> int:
        if kind.size is None:
            why = kind.why or ("an array with no length: index it" if kind.kind == "array" else "its size is not known")
            raise ArgumentError(f"{path}: {why}")
        return kind.size

    # ---- values ----
    def _bits(self, spot: _Spot, path: str) -> Any:
        member, kind = spot.field, spot.type
        assert member is not None
        data = self._read(spot.addr, (member.bit_offset + member.bit_size + 7) // 8, path)
        value = (int.from_bytes(data, "little") >> member.bit_offset) & ((1 << member.bit_size) - 1)
        return self._number(kind, value, member.bit_size, path)

    @staticmethod
    def _number(kind: Type, raw: int, bits: int, path: str) -> Any:
        """The value of the ``bits`` bits ``raw`` as a ``kind`` that is not a float."""
        if kind.kind == "bool":
            return bool(raw)
        if kind.kind not in ("int", "char", "enum", "pointer"):
            raise ArgumentError(f"{path}: {kind.why or f'a {kind.name} is not read'}")
        if kind.signed and bits and raw >> (bits - 1):
            raw -= 1 << bits
        if kind.kind != "enum":
            return raw
        return EnumValue(raw, next((name for name, value in kind.names.items() if value == raw), str(raw)))

    def _decode(self, kind: Type, data: bytes, path: str, depth: int) -> Any:
        if depth > _DEPTH or len(data) != self._size(kind, path):
            raise ArgumentError(f"{path}: damaged debug information: {kind.name} does not fit where it lies")
        if kind.kind == "float":
            return struct.unpack("<f" if kind.size == 4 else "<d", data)[0]
        if kind.kind == "array":
            element = kind.element
            if element.kind == "char" and element.size == 1:
                return data.split(b"\0", 1)[0]
            step = self._size(element, path)
            if kind.count is None or kind.count > _WHOLE:
                raise ArgumentError(f"{path}: {kind.name} is not read whole; index it")
            return [self._decode(element, data[i * step:(i + 1) * step], path, depth + 1) for i in range(kind.count)]
        if kind.kind in ("struct", "union"):
            return self._struct(kind, data, path, depth)
        return self._number(kind, int.from_bytes(data, "little"), 8 * len(data), path)

    def _struct(self, kind: Type, data: bytes, path: str, depth: int) -> dict:
        found = {}
        for name, field in kind.fields.items():
            if field is None:                           # two base classes share the name: neither is "the" one
                continue
            member, offset = field
            if offset is None:
                raise ArgumentError(f"{path}.{name}: no fixed place (a virtual base class)")
            inner = member.type
            if member.bit_size:
                length = (member.bit_offset + member.bit_size + 7) // 8
                if offset + length > len(data):
                    raise ArgumentError(f"{path}.{name}: damaged debug information: the field lies outside its struct")
                raw = int.from_bytes(data[offset:offset + length], "little") >> member.bit_offset
                found[name] = self._number(inner, raw & ((1 << member.bit_size) - 1), member.bit_size,
                                           f"{path}.{name}")
                continue
            if inner.kind == "array" and inner.count is None:              # x[] at the end has no length
                continue
            size = self._size(inner, f"{path}.{name}")
            found[name] = self._decode(inner, data[offset:offset + size], f"{path}.{name}", depth + 1)
        return found

    def _stored(self, spot: _Spot, value: Any, path: str) -> Any:
        """``value`` as the variable at ``spot`` can hold it (a ``float`` has 32 bits); ArgumentError when it cannot."""
        data = self._encode(spot.type, value, path, spot.field.bit_size if spot.field is not None else 0)
        if spot.type.kind != "float":
            return value
        value = self._decode(spot.type, data, path, 0)
        if value != value:
            raise ArgumentError(f"{path}: nan is equal to nothing")
        return value

    def _encode(self, kind: Type, value: Any, path: str, bits: int = 0) -> bytes:
        size = self._size(kind, path)
        if kind.kind == "float":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ArgumentError(f"{path} is a {kind.name}: {value!r} is not a number")
            try:
                return struct.pack("<f" if size == 4 else "<d", value)
            except (OverflowError, struct.error) as exc:
                raise ArgumentError(f"{path}: {value!r} is too large for a {kind.name}") from exc
        if kind.kind == "enum" and isinstance(value, str):
            if value not in kind.names:
                raise ArgumentError(f"{path}: {kind.name} has no name {value!r}; it has {', '.join(kind.names)}")
            value = kind.names[value]
        if not isinstance(value, int):
            raise ArgumentError(f"{path} is a {kind.name}: {value!r} is not an integer")
        bits = bits or 8 * size
        low, high = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if kind.signed else (0, (1 << bits) - 1)
        if kind.kind == "bool":
            low, high = 0, 1
        if not low <= value <= high:
            raise ArgumentError(f"{path} is a {kind.name}: {value} is outside {low}..{high}")
        return (int(value) & ((1 << bits) - 1)).to_bytes(size, "little")


def _split(path: str) -> Tuple[int, str, str, List[Tuple[str, str, str]]]:
    """``(stars, file, name, steps)`` of a path; a step is ``(".", field, "")``, ``("->", field, "")`` or
    ``("", "", index)``."""
    if not isinstance(path, str):
        raise ArgumentError(f"a path is a str, not {type(path).__name__}")
    text = path.strip()
    rest = text.lstrip("* ")
    stars = text[:len(text) - len(rest)].count("*")
    # The file is what stands before the last single colon (a colon of "::" is not one).
    file = ""
    colons = [m.start() for m in re.finditer(r"(?<!:):(?!:)", rest)]
    if colons:
        file, rest = rest[:colons[-1]], rest[colons[-1] + 1:]
    pos, parts = 0, []
    while True:
        found = _NAME.match(rest, pos)
        if found is None:
            raise ArgumentError(f"{path!r} is not a path: a name is expected, as in g_ctl.rooms or list->next[2]")
        pos = found.end()
        if rest.startswith("<", pos):                   # a C++ template's arguments belong to its name
            depth = 0
            for end in range(pos, len(rest)):
                depth += {"<": 1, ">": -1}.get(rest[end], 0)
                if not depth:
                    pos = end + 1
                    break
        parts.append(rest[found.start():pos])
        if not rest.startswith("::", pos):
            break
        pos += 2
    steps = []
    while pos < len(rest):
        step = _STEP.match(rest, pos)
        if step is None:
            raise ArgumentError(f"{path!r} is not a path: {rest[pos:]!r} is not .field, ->field or [N]")
        steps.append((step[1] or "", step[2] or "", step[3] or ""))
        pos = step.end()
    return stars, file, "::".join(parts), steps
