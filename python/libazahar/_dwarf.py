"""The variables and types an app's ELF describes: ``.debug_info``, DWARF 4 and 5.

No emulator and standard library only. The file is untrusted input: every read is bounded by its unit and every chain
of references by a length. What is not understood is refused with its reason, never guessed.
"""
from __future__ import annotations

import posixpath
from bisect import bisect_right
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from ._code import Code
from ._lines import _Damaged, _Reader
from .elf import _sections
from .errors import ArgumentError

__all__ = ["Types", "Type", "Member", "Variable"]

# tags
_ARRAY, _CLASS, _ENUM, _MEMBER, _POINTER, _REFERENCE, _CU, _STRUCT = 0x01, 0x02, 0x04, 0x0D, 0x0F, 0x10, 0x11, 0x13
_SUBROUTINE, _TYPEDEF, _UNION, _INHERITANCE, _SUBRANGE, _BASE, _CONST = 0x15, 0x16, 0x17, 0x1C, 0x21, 0x24, 0x26
_ENUMERATOR, _SUBPROGRAM, _VARIABLE, _VOLATILE, _RESTRICT, _NAMESPACE = 0x28, 0x2E, 0x34, 0x35, 0x37, 0x39
_UNSPECIFIED, _PARTIAL, _RVALUE, _ATOMIC = 0x3B, 0x3C, 0x42, 0x47
_QUALIFIERS = (_TYPEDEF, _CONST, _VOLATILE, _RESTRICT, _ATOMIC)
_RECORDS = (_STRUCT, _CLASS, _UNION)
# attributes
_SIBLING, _LOCATION, _NAME, _BYTE_SIZE, _BIT_OFFSET, _BIT_SIZE, _COMP_DIR, _CONST_VALUE = (
    0x01, 0x02, 0x03, 0x0B, 0x0C, 0x0D, 0x1B, 0x1C)
_LOWER, _ORIGIN, _UPPER, _ARTIFICIAL, _COUNT, _MEMBER_AT, _DECLARATION, _ENCODING = (
    0x22, 0x31, 0x2F, 0x34, 0x37, 0x38, 0x3C, 0x3E)
_SPECIFICATION, _TYPE, _SIGNATURE, _DATA_BIT_OFFSET, _DWO_NAME, _GNU_DWO_NAME = 0x47, 0x49, 0x69, 0x6B, 0x76, 0x2130
# forms: how many bytes the fixed-size ones take (an address is 4 here, and so is every offset of 32-bit DWARF)
_FIXED = {0x01: 4, 0x05: 2, 0x06: 4, 0x07: 8, 0x0B: 1, 0x0C: 1, 0x1E: 16, 0x11: 1, 0x12: 2, 0x13: 4, 0x14: 8, 0x10: 4,
          0x17: 4, 0x20: 8, 0x0E: 4, 0x1F: 4}
_BLOCKS = {0x0A: 1, 0x03: 2, 0x04: 4}                     # block1, block2, block4: the size of the length
_REFS = (0x11, 0x12, 0x13, 0x14, 0x15)                    # relative to the unit
_STRP, _LINE_STRP, _STRING, _SDATA, _UDATA, _REF_ADDR, _REF_SIG8 = 0x0E, 0x1F, 0x08, 0x0D, 0x0F, 0x10, 0x20
_IMPLICIT, _FLAG_PRESENT, _EXPRLOC, _BLOCK = 0x21, 0x19, 0x18, 0x09

_ALLOC, _TLS = 0x2, 0x400
# Attributes whose value is used as a number (or, for a name, as a text): another form of them is damage.
_NUMBERS = (_SIBLING, _BYTE_SIZE, _BIT_OFFSET, _BIT_SIZE, _ORIGIN, _SPECIFICATION, _TYPE, _DATA_BIT_OFFSET, _ENCODING)
_CHAIN = 32                                               # the longest chain of typedefs, origins or nested types
_ANONYMOUS = ""


class Variable(NamedTuple):
    """One variable outside functions. ``file`` is the path of the unit it was written in. ``addr`` is None when it
    has no place, and ``why`` then says the reason; ``type_at`` is the entry of its type (None: no type)."""

    name: str
    file: str
    addr: Optional[int]
    why: str
    type_at: Optional[int]


class Member:
    """One member of a struct or union: ``offset`` in bytes (None: not a fixed one), and for a bit field ``bit_size``
    and ``bit_offset`` (0..7, from the low bit of the byte at ``offset``). ``base`` marks a base class."""

    def __init__(self, types: "Types", name: Optional[str], type_at: Optional[int], offset: Optional[int],
                 bit_offset: int = 0, bit_size: int = 0, base: bool = False) -> None:
        self._types, self._type_at = types, type_at
        self.name, self.offset, self.bit_offset, self.bit_size, self.base = name, offset, bit_offset, bit_size, base

    @property
    def type(self) -> "Type":
        return self._types.type_at(self._type_at)


class Type:
    """``kind`` is int, char (a plain ``char``), bool, float, enum, pointer, array, struct, union, void, function or
    other (not read; ``why`` says what). ``size`` is None when it is not known."""

    def __init__(self, types: "Types", kind: str, name: str, size: Optional[int], *, signed: bool = False,
                 target: Optional[int] = None, element: Optional["Type"] = None, count: Optional[int] = None,
                 die: Optional[int] = None, why: str = "") -> None:
        self._types, self._target, self._element, self._die = types, target, element, die
        self.kind, self.name, self.size, self.signed, self.count, self.why = kind, name, size, signed, count, why
        self._members: Optional[List[Member]] = None
        self._names: Optional[Dict[str, int]] = None
        self._fields: Optional[Dict[str, Optional[Tuple[Member, Optional[int]]]]] = None

    @property
    def element(self) -> "Type":
        """What an array holds, or what a pointer points to."""
        return self._element if self._element is not None else self._types.type_at(self._target)

    @property
    def members(self) -> List[Member]:
        """The direct members of a struct or union, base classes included, static ones left out."""
        if self._members is None:
            self._members = self._types._members(self._die)
        return self._members

    @property
    def names(self) -> Dict[str, int]:
        """The names of an enum and their values."""
        if self._names is None:
            self._names = self._types._enumerators(self._die, self.signed, self.size)
        return self._names

    @property
    def fields(self) -> Dict[str, Optional[Tuple[Member, Optional[int]]]]:
        """Every name a ``.`` can reach, with the member and its offset from the start of this type: also those of
        nameless members and base classes. None for a name that two of them share."""
        if self._fields is None:
            self._fields = self._flatten(0)
        return self._fields

    def _flatten(self, depth: int) -> Dict[str, Optional[Tuple[Member, Optional[int]]]]:
        if depth > _CHAIN:
            raise self._types._error(f"{self.name} holds itself")
        own = {member.name for member in self.members if member.name is not None and not member.base}
        out: Dict[str, Optional[Tuple[Member, Optional[int]]]] = {}
        for member in self.members:
            if member.name is not None and not member.base:
                out[member.name] = (member, member.offset)
                continue
            if member.type.kind not in ("struct", "union"):
                continue
            for name, found in member.type._flatten(depth + 1).items():
                if name in own:
                    continue
                if found is not None:
                    at = None if found[1] is None or member.offset is None else found[1] + member.offset
                    found = (found[0], at)
                out[name] = None if name in out else found
        return out


class _Unit:
    def __init__(self, start: int, end: int, first: int, abbrevs: int, version: int) -> None:
        self.start, self.end, self.first, self.abbrevs, self.version = start, end, first, abbrevs, version
        self.path = ""
        self.table: Dict[int, Tuple[int, bool, List[Tuple[int, int, int]]]] = {}


class _Die(NamedTuple):
    at: int
    tag: int
    children: bool
    attrs: Dict[int, Tuple[int, Any]]                    # attribute -> (form, value)
    after: int                                           # where its first child, or the next entry, starts
    unit: _Unit

    def value(self, attr: int) -> Any:
        found = self.attrs.get(attr)
        return None if found is None else found[1]


class Types:
    """The variables and types of one ELF. ``section(name)`` gives ``(address, bytes)``, ``loaded`` is ``(start,
    end)`` of every loaded section, ``name`` is the file for the error texts. The first use reads the entries
    outside functions; a type is read when it is asked for."""

    def __init__(self, section: Callable[[str], Tuple[int, bytes]], loaded: Sequence[Tuple[int, int]],
                 name: str) -> None:
        self._section, self._loaded, self._name = section, list(loaded), name
        self._variables: Optional[Dict[str, List[Variable]]] = None
        self._units: List[_Unit] = []
        self._starts: List[int] = []
        self._dropped: List[str] = []
        self._tables: Dict[int, Dict[int, Tuple[int, bool, List[Tuple[int, int, int]]]]] = {}
        self._types: Dict[int, Type] = {}
        self._records: Dict[Tuple[bool, str], List[int]] = {}           # (is a union, name) -> definitions
        self._children_of: Dict[int, List[Tuple[_Die, int]]] = {}

    @classmethod
    def of(cls, code: Code) -> "Types":
        """The types of ``code``'s ELF."""
        headers = _sections(code.path.read_bytes(), code.path)
        loaded = [(h[3], h[3] + h[5]) for h in headers if h[2] & _ALLOC and not h[2] & _TLS and h[5]]
        return cls(code.section, loaded, str(code.path))

    def _error(self, text: str) -> ArgumentError:
        return ArgumentError(f"{self._name}: {text}")

    # ---- variables ----
    def variables(self) -> Dict[str, List[Variable]]:
        """Every variable outside functions by its full name (``ns::name``): one entry per file and address. A
        name with a placed entry in a file keeps no unplaced one of that file."""
        if self._variables is None:
            self._load()
        return self._variables

    def find(self, name: str, file: str = "") -> Variable:
        """The variable ``name``, of the file whose path ends in ``file`` when given. ArgumentError when there is no
        such variable, it has no address, or the name stands for several, also when only one of them has an address."""
        entries = self.variables().get(name, [])
        if file:
            entries = [v for v in entries if v.file == file or v.file.endswith("/" + file)]
        if not entries:
            raise self._error(self._missing(name, file))
        placed = [v for v in entries if v.addr is not None]
        if not placed:
            raise self._error(f"{name} has no address: {entries[0].why}")
        paths = self._paths(name, entries)
        if name not in paths:
            gone = "".join(f"; the one of {v.file} has no address: {v.why}" for v in entries if v.addr is None)
            raise self._error(f"{name} stands for {len(entries)} variables; say which: {', '.join(paths)}{gone}")
        return paths[name]

    @staticmethod
    def _paths(name: str, entries: List[Variable]) -> Dict[str, Variable]:
        """The ones of ``entries`` that have an address, by what ``find`` takes: the bare name only when no other file
        has a variable of that name, also none that the compiler removed."""
        placed = [v for v in entries if v.addr is not None]
        if len(placed) == len(entries) and len({v.addr for v in placed}) == 1:
            return {name: placed[0]}
        return {f"{end}:{name}": v for end, v in zip(_endings([v.file for v in entries]), entries)
                if v.addr is not None}

    def names(self) -> List[str]:
        """Every variable that has an address; ``file:name`` for the ones whose name stands for several."""
        found: List[str] = []
        for name, entries in self.variables().items():
            found.extend(self._paths(name, entries))
        return sorted(found)

    def _missing(self, name: str, file: str) -> str:
        where = f" in a file {file}" if file else ""
        function = self._in_function(name)
        if function:
            return (f"no variable {name}{where} outside functions; {name} is a static inside {function}(), which "
                    "is not offered")
        left = f"; left out: {'; '.join(self._dropped[:3])}" if self._dropped else ""
        if not self._units and not self._dropped:
            return "no debug information: build the app with -g"
        return f"no variable {name}{where}{left}"

    def _in_function(self, name: str) -> str:
        """The function that has a static called ``name``, else ``""``. Only for an error text."""
        for unit in self._units:
            try:
                reader = self._reader(unit, unit.first)
                stack: List[str] = []
                while reader.pos < unit.end:
                    die = self._parse(reader, unit)
                    if die is None:
                        if stack:
                            stack.pop()
                        continue
                    function = stack[-1] if stack else ""
                    if die.tag == _SUBPROGRAM:
                        function = self._chased(die)[1].value(_NAME) or "?"
                    elif (die.tag == _VARIABLE and function and _LOCATION in die.attrs
                          and self._chased(die)[0].get(_NAME, (0, ""))[1] == name
                          and self._place(die)[0] is not None):
                        return function
                    if die.children:
                        stack.append(function)
            except (_Damaged, ArgumentError):
                continue
        return ""

    # ---- the first pass ----
    def _load(self) -> None:
        found: Dict[str, List[Variable]] = {}
        self._read_units()
        for unit in list(self._units):
            own: List[Tuple[str, Variable]] = []
            records: List[Tuple[Tuple[bool, str], int]] = []
            try:
                self._walk(unit, self._root(unit), "", own, records, 0)
            except _Damaged as exc:
                self._dropped.append(f"{unit.path or 'a unit'} ({exc})")
                continue
            for name, variable in own:
                found.setdefault(name, []).append(variable)
            for key, at in records:
                self._records.setdefault(key, []).append(at)
        for name, entries in found.items():
            placed = {(v.file, v.addr): v for v in entries if v.addr is not None}
            have = {v.file for v in placed.values()}
            unplaced = {v.file: v for v in entries if v.addr is None and v.file not in have}
            found[name] = list(placed.values()) + list(unplaced.values())
        self._variables = found

    def _read_units(self) -> None:
        data = self._section(".debug_info")[1]
        self._info = data
        self._str = self._section(".debug_str")[1]
        self._line_str = self._section(".debug_line_str")[1]
        self._abbrev = self._section(".debug_abbrev")[1]
        if self._section(".debug_types")[1]:
            self._dropped.append("type units (-fdebug-types-section) are not read")
        pos = 0
        while pos < len(data):
            start = pos
            try:
                header = _Reader(data, pos, len(data))
                length = header.number(4)
                if length >= 0xFFFFFFF0:
                    raise _Damaged("64-bit DWARF is not read")
                end = header.pos + length
                if end > len(data):
                    raise _Damaged("a unit is longer than its section")
                pos = end
                header.end = end
                version = header.number(2)
                if version not in (4, 5):
                    raise _Damaged(f"DWARF version {version}, only 4 and 5 are read")
                if version == 5:
                    kind, address, abbrevs = header.number(1), header.number(1), header.number(4)
                else:
                    kind, abbrevs, address = 1, header.number(4), header.number(1)
                if kind in (4, 5, 6):
                    raise _Damaged("split debug files (-gsplit-dwarf) are not read")
                if kind == 2:
                    raise _Damaged("type units are not read")
                if kind not in (1, 3) or address != 4:
                    raise _Damaged(f"unit type {kind} with {address}-byte addresses is not read")
                unit = _Unit(start, end, header.pos, abbrevs, version)
                unit.table = self._table(abbrevs)
                root = self._root(unit)
                if _GNU_DWO_NAME in root.attrs or _DWO_NAME in root.attrs:
                    raise _Damaged("split debug files (-gsplit-dwarf) are not read")
                unit.path = _unit_path(root.value(_NAME) or "", root.value(_COMP_DIR) or "")
                self._units.append(unit)
                self._starts.append(start)
            except _Damaged as exc:
                self._dropped.append(f"the unit at {start:#x} ({exc})")
                if pos == start:                       # no usable length: there is no next unit to find
                    return

    def _walk(self, unit: _Unit, parent: _Die, scope: str, own: list, records: list, depth: int) -> None:
        if depth > _CHAIN:
            raise _Damaged("namespaces are nested too deeply")
        for die, _end in self._iterate(parent):
            if die.tag == _NAMESPACE:
                name = die.value(_NAME)
                self._walk(unit, die, f"{scope}{name}::" if name else scope, own, records, depth + 1)
            elif die.tag in _RECORDS:
                if die.value(_NAME) and _DECLARATION not in die.attrs:
                    records.append(((die.tag == _UNION, scope + die.value(_NAME)), die.at))
            elif die.tag == _VARIABLE:
                self._variable(die, scope, own)

    def _variable(self, die: _Die, scope: str, own: list) -> None:
        if _ARTIFICIAL in die.attrs or (_DECLARATION in die.attrs and _LOCATION not in die.attrs):
            return
        attrs, last = self._chased(die)
        name = attrs.get(_NAME, (0, None))[1]
        if not name:
            return
        if last is not die:
            scope = self._scope(last)
        addr, why = self._place(die)
        type_at = attrs.get(_TYPE, (0, None))[1]
        own.append((scope + name, Variable(scope + name, last.unit.path, addr, why, type_at)))

    def _place(self, die: _Die) -> Tuple[Optional[int], str]:
        found = die.attrs.get(_LOCATION)
        if found is None:
            if _CONST_VALUE in die.attrs:
                return None, "it is only a constant, with no memory of its own"
            return None, "the compiler removed it"
        form, expr = found
        if form not in (_EXPRLOC, _BLOCK) and form not in _BLOCKS:
            return None, "its place changes with the code that runs (a location list)"
        if expr and expr[-1] in (0x9B, 0xE0):
            return None, "it is thread-local: every thread has its own"
        # The whole expression must be one DW_OP_addr: anything after it (DW_OP_stack_value) changes its meaning.
        if len(expr) != 5 or expr[0] != 0x03:
            return None, f"its location is not a plain address (DWARF expression {expr.hex()})"
        addr = int.from_bytes(expr[1:], "little")
        if addr == 0 or not any(start <= addr < end for start, end in self._loaded):
            return None, "the linker removed it"
        return addr, ""

    def _chased(self, die: _Die) -> Tuple[Dict[int, Tuple[int, Any]], _Die]:
        """The attributes of ``die`` with those of the entries it refers to (its origin, its declaration), and the
        last entry of that chain."""
        attrs = dict(die.attrs)
        for _step in range(_CHAIN):
            ref = die.value(_ORIGIN)
            if ref is None:
                ref = die.value(_SPECIFICATION)
            if ref is None:
                return attrs, die
            die = self._die(ref)
            for key, value in die.attrs.items():
                attrs.setdefault(key, value)
        raise _Damaged("a chain of references is too long")

    def _scope(self, die: _Die) -> str:
        """``"ns::Class::"`` for the entry ``die``: found by going down from the top of its unit."""
        unit, parent, scope = die.unit, self._root(die.unit), ""
        for _depth in range(_CHAIN):
            for child, end in self._spans(parent):
                if child.at <= die.at < end:
                    if child.at == die.at:
                        return scope
                    if child.tag == _SUBPROGRAM:
                        return scope
                    name = child.value(_NAME)
                    if name and (child.tag == _NAMESPACE or child.tag in _RECORDS):
                        scope += f"{name}::"
                    parent = child
                    break
            else:
                raise _Damaged(f"a reference points into no entry of {unit.path}")
        raise _Damaged("entries are nested too deeply")

    # ---- entries ----
    def _table(self, offset: int) -> Dict[int, Tuple[int, bool, List[Tuple[int, int, int]]]]:
        table = self._tables.get(offset)
        if table is None:
            if offset >= len(self._abbrev):
                raise _Damaged("its abbreviations lie outside their section")
            reader = _Reader(self._abbrev, offset, len(self._abbrev))
            table = {}
            while True:
                code = reader.uleb()
                if not code:
                    break
                tag, children = reader.uleb(), bool(reader.number(1))
                attrs = []
                while True:
                    attr, form = reader.uleb(), reader.uleb()
                    constant = reader.sleb() if form == _IMPLICIT else 0
                    if not attr and not form:
                        break
                    attrs.append((attr, form, constant))
                table[code] = (tag, children, attrs)
            self._tables[offset] = table
        return table

    def _reader(self, unit: _Unit, at: int) -> _Reader:
        return _Reader(self._info, at, unit.end)

    def _parse(self, reader: _Reader, unit: _Unit) -> Optional[_Die]:
        """The entry at the reader, which ends up behind it; None for the mark that ends a list of children."""
        at = reader.pos
        code = reader.uleb()
        if not code:
            return None
        if code not in unit.table:
            raise _Damaged(f"abbreviation {code} does not exist")
        tag, children, spec = unit.table[code]
        attrs: Dict[int, Tuple[int, Any]] = {}
        for attr, form, constant in spec:
            value = constant if form == _IMPLICIT else self._value(reader, unit, form)
            if (attr in _NUMBERS and not isinstance(value, int)) or (attr in (_NAME, _COMP_DIR)
                                                                    and not isinstance(value, str)):
                raise _Damaged(f"attribute {attr:#x} has the form {form:#x}")
            attrs[attr] = (form, value)
        return _Die(at, tag, children, attrs, reader.pos, unit)

    def _value(self, reader: _Reader, unit: _Unit, form: int) -> Any:
        if form in _FIXED:
            value = reader.number(_FIXED[form])
            if form == _STRP:
                return self._string(self._str, value)
            if form == _LINE_STRP:
                return self._string(self._line_str, value)
            return unit.start + value if form in _REFS else value
        if form == _UDATA:
            return reader.uleb()
        if form == _SDATA:
            return reader.sleb()
        if form == 0x15:                                   # ref_udata
            return unit.start + reader.uleb()
        if form == _FLAG_PRESENT:
            return 1
        if form in (_EXPRLOC, _BLOCK):
            return reader.take(reader.uleb())
        if form in _BLOCKS:
            return reader.take(reader.number(_BLOCKS[form]))
        if form == _STRING:
            return reader.string()
        raise _Damaged(f"form {form:#x} is not read")

    @staticmethod
    def _string(table: bytes, offset: int) -> str:
        end = table.find(b"\0", offset) if offset < len(table) else -1
        if end < 0:
            raise _Damaged("a name lies outside its string section")
        return table[offset:end].decode("utf-8", "replace")

    def _die(self, at: int) -> _Die:
        index = bisect_right(self._starts, at) - 1
        if index < 0 or not self._units[index].first <= at < self._units[index].end:
            raise _Damaged("a reference points outside every unit that is read")
        die = self._parse(self._reader(self._units[index], at), self._units[index])
        if die is None:
            raise _Damaged("a reference points at no entry")
        return die

    def _root(self, unit: _Unit) -> _Die:
        die = self._parse(self._reader(unit, unit.first), unit)
        if die is None or die.tag not in (_CU, _PARTIAL):
            raise _Damaged("a unit does not start with its compile unit entry")
        return die

    def _end(self, die: _Die) -> int:
        """Where the entry after ``die`` and its children starts."""
        if not die.children:
            return die.after
        sibling = die.value(_SIBLING)
        if sibling is not None:
            if not die.after <= sibling <= die.unit.end:
                raise _Damaged("a sibling reference points backwards or out of its unit")
            return sibling
        reader, depth = self._reader(die.unit, die.after), 1
        while depth:
            inner = self._parse(reader, die.unit)
            if inner is None:
                depth -= 1
            elif inner.children:
                if inner.value(_SIBLING) is not None:
                    reader.pos = self._end(inner)
                else:
                    depth += 1
        return reader.pos

    def _iterate(self, parent: _Die):
        """The children of ``parent``, each with the place where it ends."""
        if not parent.children:
            return
        pos = parent.after
        while pos < parent.unit.end:
            child = self._parse(self._reader(parent.unit, pos), parent.unit)
            if child is None:
                return
            pos = self._end(child)
            yield child, pos

    def _spans(self, parent: _Die) -> List[Tuple[_Die, int]]:
        if parent.at not in self._children_of:
            self._children_of[parent.at] = list(self._iterate(parent))
        return self._children_of[parent.at]

    # ---- types ----
    def type_at(self, at: Optional[int]) -> Type:
        """The type whose entry is at ``at`` (None: void), with typedef, const and volatile taken off. ArgumentError
        when the entries are damaged."""
        if at is None:
            return Type(self, "void", "void", None)
        found = self._types.get(at)
        if found is None:
            try:
                found = self._types[at] = self._read_type(at, 0)
            except _Damaged as exc:
                raise self._error(f"damaged debug information: {exc}") from exc
        return found

    def _read_type(self, at: int, depth: int) -> Type:
        if depth > _CHAIN:
            raise _Damaged("a chain of types is too long")
        alias = ""
        die = self._die(at)
        for _step in range(_CHAIN):
            if die.tag not in _QUALIFIERS:
                break
            if die.tag == _TYPEDEF and not alias:
                alias = die.value(_NAME) or ""
            if die.value(_TYPE) is None:
                return Type(self, "void", alias or "void", None)
            die = self._die(die.value(_TYPE))
        else:
            raise _Damaged("a chain of types is too long")
        if _SIGNATURE in die.attrs:
            return Type(self, "other", alias or "?", None, why="a type in a type unit, which is not read")
        name, size = die.value(_NAME) or "", die.value(_BYTE_SIZE)
        if die.tag == _BASE:
            return self._base(alias or name, name, die.value(_ENCODING), size)
        if die.tag == _POINTER:
            target = die.value(_TYPE)
            return Type(self, "pointer", alias or self._pointer_name(target, depth), size or 4, target=target)
        if die.tag in _RECORDS:
            word = "union" if die.tag == _UNION else "class" if die.tag == _CLASS else "struct"
            label = alias or f"{word} {name}".rstrip()
            if _DECLARATION in die.attrs:
                die = self._definition(die, name, label)
                if die is None:
                    return Type(self, "other", label, None,
                                why="declared here but defined in no unit, or in several that differ")
                size = die.value(_BYTE_SIZE)
            return Type(self, "union" if word == "union" else "struct", label, size, die=die.at)
        if die.tag == _ENUM:
            signed = die.value(_ENCODING) in (5, 6)
            if die.value(_ENCODING) is None and die.value(_TYPE) is not None:
                under = self._read_type(die.value(_TYPE), depth + 1)
                signed, size = under.signed, size or under.size
            return Type(self, "enum", alias or f"enum {name}".rstrip(), size, signed=signed, die=die.at)
        if die.tag == _ARRAY:
            return self._array(die, alias, depth)
        if die.tag == _SUBROUTINE:
            return Type(self, "function", alias or "function", None)
        if die.tag == _UNSPECIFIED:
            return Type(self, "other", alias or name, size, why="a type with no layout")
        what = "a C++ reference" if die.tag in (_REFERENCE, _RVALUE) else f"a type of tag {die.tag:#x}"
        return Type(self, "other", alias or name or what, None, why=f"{what}, which is not read")

    def _base(self, label: str, name: str, encoding: Optional[int], size: Optional[int]) -> Type:
        signed = encoding in (5, 6, 0x0D)
        if encoding == 2 and size == 1:
            return Type(self, "bool", label, size)
        if encoding == 4 and size in (4, 8):
            return Type(self, "float", label, size, signed=True)
        if encoding in (5, 6, 7, 8, 0x0D, 0x10) and size in (1, 2, 4, 8):
            return Type(self, "char" if name == "char" else "int", label, size, signed=signed or encoding == 6)
        return Type(self, "other", label, size, why=f"a number of {size} bytes, encoding {encoding}, is not read")

    def _pointer_name(self, target: Optional[int], depth: int) -> str:
        """``"struct node *"``: only names are read, so that a struct that points to itself ends."""
        stars = "*"
        for _step in range(_CHAIN):
            if target is None:
                return f"void {stars}"
            die = self._die(target)
            name = die.value(_NAME)
            if name:
                word = {_STRUCT: "struct ", _UNION: "union ", _CLASS: "class ", _ENUM: "enum "}.get(die.tag, "")
                return f"{word}{name} {stars}"
            if die.tag == _SUBROUTINE:
                return f"function {stars}"
            if die.tag in (_POINTER, _REFERENCE):
                stars += "*"
            target = die.value(_TYPE)
        return f"? {stars}"

    def _array(self, die: _Die, alias: str, depth: int) -> Type:
        counts: List[Optional[int]] = []
        for child, _end in self._iterate(die):
            if child.tag == _SUBRANGE:
                counts.append(self._length(child))
        element = self._read_type(die.value(_TYPE), depth + 1)
        if len(counts) > _CHAIN:
            raise _Damaged("an array has too many dimensions")
        counts = counts or [None]
        base, dims = element.name, ["[]" if n is None else f"[{n}]" for n in counts]
        for index in range(len(counts) - 1, -1, -1):
            count = counts[index]
            size = None if count is None or element.size is None else count * element.size
            element = Type(self, "array", base + "".join(dims[index:]), size, element=element, count=count)
        if alias:
            element.name = alias
        return element

    @staticmethod
    def _length(die: _Die) -> Optional[int]:
        """How many elements a subrange has; None when it does not say (``x[]``, or a length known only at run)."""
        count = die.attrs.get(_COUNT)
        if count is not None:
            return count[1] if isinstance(count[1], int) else None
        upper = die.attrs.get(_UPPER)
        if upper is None or not isinstance(upper[1], int) or upper[0] in _REFS:
            return None
        lower = die.value(_LOWER) or 0
        return max(upper[1] - lower + 1, 0) if isinstance(lower, int) else None

    def _definition(self, die: _Die, name: str, label: str) -> Optional[_Die]:
        """The one definition of a struct a unit only declares, from the other units."""
        if not name:
            return None
        self.variables()
        found = [self._die(at) for at in self._records.get((die.tag == _UNION, self._scope(die) + name), [])]
        shapes = {(d.value(_BYTE_SIZE), tuple((m.name, m.offset, m.bit_offset, m.bit_size)
                                              for m in self._members(d.at))) for d in found}
        return found[0] if len(shapes) == 1 else None

    def _members(self, at: int) -> List[Member]:
        try:
            members: List[Member] = []
            for die, _end in self._iterate(self._die(at)):
                # A static member is a declaration; the hidden table pointer of a class is artificial.
                if die.tag not in (_MEMBER, _INHERITANCE) or _DECLARATION in die.attrs or _ARTIFICIAL in die.attrs:
                    continue
                members.append(self._member(die))
            return members
        except _Damaged as exc:
            raise self._error(f"damaged debug information: {exc}") from exc

    def _member(self, die: _Die) -> Member:
        name, type_at, base = die.value(_NAME), die.value(_TYPE), die.tag == _INHERITANCE
        found = die.attrs.get(_MEMBER_AT)
        offset: Optional[int] = 0                          # a union's members have no location
        if found is not None:
            offset = found[1] if isinstance(found[1], int) else None
            if isinstance(found[1], bytes) and found[1][:1] == b"\x23":            # DW_OP_plus_uconst
                offset = _Reader(found[1], 1, len(found[1])).uleb()
        bit_size = die.value(_BIT_SIZE)
        if not bit_size or offset is None:
            return Member(self, name, type_at, offset, base=base)
        bit = die.value(_DATA_BIT_OFFSET)
        if bit is None:
            # DWARF 4's older form counts from the top of a storage unit; ARM here is little-endian.
            unit = die.value(_BYTE_SIZE) or self._read_type(type_at, 1).size
            from_top = die.value(_BIT_OFFSET)
            if unit is None or from_top is None:
                return Member(self, name, type_at, None, base=base)
            bit = offset * 8 + unit * 8 - from_top - bit_size
        return Member(self, name, type_at, bit // 8, bit % 8, bit_size, base)

    def _enumerators(self, at: int, signed: bool, size: Optional[int]) -> Dict[str, int]:
        try:
            names: Dict[str, int] = {}
            bits = 8 * (size or 4)
            for die, _end in self._iterate(self._die(at)):
                value = die.value(_CONST_VALUE)
                if die.tag != _ENUMERATOR or not isinstance(value, int) or not die.value(_NAME):
                    continue
                value &= (1 << bits) - 1
                names[die.value(_NAME)] = value - (1 << bits) if signed and value >> (bits - 1) else value
            return names
        except _Damaged as exc:
            raise self._error(f"damaged debug information: {exc}") from exc


def _unit_path(name: str, folder: str) -> str:
    """The path of a unit's source, with ``/``. A relative name is joined to an absolute compilation folder only: a
    folder made relative by ``-ffile-prefix-map`` was mapped like the name, not meant to stand in front of it."""
    name, folder = name.replace("\\", "/"), folder.replace("\\", "/")
    absolute = [path.startswith("/") or path[1:2] == ":" for path in (name, folder)]
    if name and not absolute[0] and absolute[1] and not name.startswith("<"):
        name = posixpath.join(folder, name)
    return posixpath.normpath(name) if name else ""


def _endings(paths: List[str]) -> List[str]:
    """For each path the shortest end of it, in whole parts, that no other path of the list ends with."""
    parts = [path.split("/") for path in paths]
    found = []
    for index, own in enumerate(parts):
        length = 1
        while length < len(own) and any(other[-length:] == own[-length:]
                                        for at, other in enumerate(parts) if at != index):
            length += 1
        found.append("/".join(own[-length:]))
    return found
