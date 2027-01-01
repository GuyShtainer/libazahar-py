# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 63, lane V (laz-6300), no emulator: ``_dwarf.Types`` and ``_vars.Vars``.

T1 reads a DWARF 5 section built here byte by byte, with memory as a dict. T2 has devkitARM's GDB judge the addresses
and sizes of the test app and of a C++ sample (``gdbtypes.py``).
"""
from __future__ import annotations

import shutil
import struct
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

import pytest

import gdbtypes
from libazahar._code import Code
from libazahar._dwarf import Types
from libazahar._vars import VarPlace, Vars
from libazahar._wait import var_condition
from libazahar.errors import ArgumentError, GuestMemoryError

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
DEVKITARM = Path("/opt/devkitpro/devkitARM/bin")


# ---- a hand-built .debug_info ----

def _uleb(value: int) -> bytes:
    out = bytearray()
    while True:
        byte, value = value & 0x7F, value >> 7
        out.append(byte | (0x80 if value else 0))
        if not value:
            return bytes(out)


class _Unit:
    """One DWARF 5 compile unit. ``die`` takes ``(attribute, form, value)``; a ref4 value is the label of an entry."""

    def __init__(self, abbrevs: List[bytes], name: str) -> None:
        self.abbrevs, self.body, self.labels, self.refs = abbrevs, bytearray(), {}, []
        self.die(0x11, [(0x03, 0x08, name)], children=True)

    def die(self, tag: int, attrs: list, children: bool = False, label: str = "") -> None:
        if label:
            self.labels[label] = 12 + len(self.body)
        spec = b"".join(_uleb(attr) + _uleb(form) for attr, form, _value in attrs)
        code = len(self.abbrevs) + 1
        self.abbrevs.append(_uleb(code) + _uleb(tag) + bytes([children]) + spec + b"\0\0")
        self.body += _uleb(code)
        for _attr, form, value in attrs:
            if form == 0x08:
                self.body += value.encode() + b"\0"
            elif form == 0x13:
                self.refs.append((len(self.body), value))
                self.body += bytes(4)
            elif form == 0x18:
                self.body += _uleb(len(value)) + value
            elif form == 0x0D:
                byte = value & 0x7F
                assert -64 <= value < 64
                self.body.append(byte)
            else:
                self.body += value.to_bytes({0x0B: 1, 0x06: 4}[form], "little")

    def end(self) -> None:
        self.body += b"\0"

    def bytes(self) -> bytes:
        for at, label in self.refs:
            self.body[at:at + 4] = self.labels[label].to_bytes(4, "little")
        body = bytes(self.body) + b"\0"
        head = struct.pack("<HBBI", 5, 1, 4, 0)
        return struct.pack("<I", len(head) + len(body)) + head + body


def _name(text: str) -> tuple:
    return (0x03, 0x08, text)


def _type(label: str) -> tuple:
    return (0x49, 0x13, label)


def _at(addr: int, extra: bytes = b"") -> tuple:
    return (0x02, 0x18, b"\x03" + addr.to_bytes(4, "little") + extra)


def _byte(attr: int, value: int) -> tuple:
    return (attr, 0x0B, value)


def _debug_sections() -> Dict[str, bytes]:
    abbrevs: List[bytes] = []
    a = _Unit(abbrevs, "app/source/a.c")
    for label, name, encoding, size in (("int", "int", 5, 4), ("short", "short int", 5, 2), ("char", "char", 8, 1),
                                        ("uint", "unsigned int", 7, 4), ("float", "float", 4, 4)):
        a.die(0x24, [_name(name), _byte(0x3E, encoding), _byte(0x0B, size)], label=label)
    a.die(0x04, [_name("color"), _byte(0x0B, 4), _byte(0x3E, 5)], children=True, label="color")
    for name, value in (("RED", 0), ("GREEN", 1), ("NONE", -1)):
        a.die(0x28, [_name(name), (0x1C, 0x0D, value)])
    a.end()
    a.die(0x0F, [_byte(0x0B, 4), _type("node")], label="pnode")
    # struct node { int id; struct node *next; enum color color; short temp;
    #               union { struct { unsigned kind:3; int level:5; }; char raw; }; char tag[6]; };   32 bytes
    a.die(0x13, [_name("node"), _byte(0x0B, 24)], children=True, label="node")
    for name, type_label, offset in (("id", "int", 0), ("next", "pnode", 4), ("color", "color", 8),
                                     ("temp", "short", 12)):
        a.die(0x0D, [_name(name), _type(type_label), _byte(0x38, offset)])
    a.die(0x0D, [_type("u"), _byte(0x38, 14)])
    a.die(0x0D, [_name("tag"), _type("tag"), _byte(0x38, 16)])
    a.end()
    a.die(0x17, [_byte(0x0B, 2)], children=True, label="u")
    a.die(0x0D, [_type("bits")])
    a.die(0x0D, [_name("raw"), _type("char")])
    a.end()
    a.die(0x13, [_byte(0x0B, 2)], children=True, label="bits")
    a.die(0x0D, [_name("kind"), _type("uint"), _byte(0x0D, 3), _byte(0x6B, 0)])
    a.die(0x0D, [_name("level"), _type("int"), _byte(0x0D, 5), _byte(0x6B, 3)])
    a.end()
    for label, element, upper in (("tag", "char", 5), ("ints", "int", 3), ("shorts", "short", 3),
                                  ("nodes", "node", 1), ("flex", "int", None)):
        a.die(0x01, [_type(element)], children=True, label=label)
        a.die(0x21, [] if upper is None else [_byte(0x2F, upper)])
        a.end()
    for name, type_label, addr in (("g_node", "node", 0x1000), ("g_head", "pnode", 0x1100), ("g_ints", "ints", 0x1200),
                                   ("g_shorts", "shorts", 0x1300), ("g_nodes", "nodes", 0x1400),
                                   ("g_temp", "short", 0x1500), ("g_speed", "float", 0x1504), ("g_flex", "flex", 0x1600),
                                   ("dup", "int", 0x1700)):
        a.die(0x34, [_name(name), _type(type_label), _at(addr)])
    a.die(0x34, [_name("g_value"), _type("int"), _at(0x1800, b"\x9f")])          # ... DW_OP_stack_value
    a.die(0x34, [_name("g_gone"), _type("int"), _at(0)])
    a.die(0x34, [_name("limit"), _type("int")])                                  # the compiler removed this one
    a.die(0x2E, [_name("step")], children=True)
    a.die(0x34, [_name("s_count"), _type("int"), _at(0x1900)])
    a.end()
    b = _Unit(abbrevs, "app/source/b.c")
    b.die(0x24, [_name("int"), _byte(0x3E, 5), _byte(0x0B, 4)], label="int")
    b.die(0x34, [_name("dup"), _type("int"), _at(0x1704)])
    b.die(0x34, [_name("limit"), _type("int"), _at(0x1708)])
    broken = _Unit(abbrevs, "app/source/broken.c")
    broken.die(0x24, [_name("int"), _byte(0x3E, 5), _byte(0x0B, 4)], label="int")
    broken.die(0x34, [_name("g_lost"), _type("int"), _at(0x1A00)])
    broken.body += _uleb(5000)                                                    # no such abbreviation
    last = _Unit(abbrevs, "app/source/last.c")
    last.die(0x24, [_name("int"), _byte(0x3E, 5), _byte(0x0B, 4)], label="int")
    last.die(0x34, [_name("g_last"), _type("int"), _at(0x1B00)])
    info = b"".join(unit.bytes() for unit in (a, b, broken, last))
    return {".debug_info": info, ".debug_abbrev": b"".join(abbrevs) + b"\0"}


class _Memory:
    """0x1000..0x2000 is mapped; every byte is zero until written. A range past 4 GiB is an error of its own."""

    def __init__(self) -> None:
        self.data: Dict[int, int] = {}
        self.writes: List[tuple] = []

    def read(self, addr: int, length: int) -> bytes:
        if addr + length > 1 << 32:
            raise ArgumentError(f"{addr:#x} passes the end of the 4 GiB address space")
        if not (0x1000 <= addr and addr + length <= 0x2000):
            raise GuestMemoryError(f"unmapped {addr:#x}")
        return bytes(self.data.get(addr + i, 0) for i in range(length))

    def write(self, addr: int, data: bytes) -> None:
        self.writes.append((addr, bytes(data)))
        self.put(addr, data)

    def put(self, addr: int, data: bytes) -> None:
        self.data.update({addr + i: byte for i, byte in enumerate(data)})


class _Code:
    path = Path("app.elf")

    def __init__(self, sections: Dict[str, bytes]) -> None:
        self.sections = sections

    def section(self, name: str):
        return 0, self.sections.get(name, b"")


class _Emu:
    def __init__(self, code) -> None:
        self.memory, self.code = _Memory(), code

    def _code_map(self):
        return self.code


def _node(ident: int, link: int, color: int, temp: int, bits: int, tag: bytes) -> bytes:
    return struct.pack("<iIihB1x6s2x", ident, link, color, temp, bits, tag)


def _refused(call, *parts: str) -> None:
    with pytest.raises(ArgumentError) as caught:
        call()
    for part in parts:
        assert part in str(caught.value), str(caught.value)


def test_paths_of_a_built_unit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Types, "of", classmethod(lambda cls, code: cls(code.section, [(0x1000, 0x2000)], "app.elf")))
    emu = _Emu(_Code(_debug_sections()))
    emu.memory.put(0x1000, _node(7, 0x1400 + 24, 1, -3, 0b11110_101, b"ab\0cd"))
    emu.memory.put(0x1100, (0x1000).to_bytes(4, "little"))
    emu.memory.put(0x1200, struct.pack("<4i", 10, -11, 12, 13))
    emu.memory.put(0x1300, struct.pack("<4h", 1, 2, -3, 4))
    emu.memory.put(0x1400 + 24, _node(9, 0, -1, 5, 0, b"z"))
    emu.memory.put(0x1600 + 8, (44).to_bytes(4, "little"))
    emu.memory.put(0x1700, struct.pack("<ii", 100, 200))
    emu.memory.put(0x1B00, (3).to_bytes(4, "little"))
    names = Vars(emu)

    # fields, pointers, arrays, enums, signed numbers, bit fields, the nameless union and struct
    assert names["g_node.id"] == 7 and names["g_head->id"] == 7 and names["g_head->next->id"] == 9
    assert names["g_head"] == 0x1000 and names["*g_head"]["id"] == 7 and names["g_head[0].temp"] == -3
    assert names["g_temp"] == 0 and names["g_ints[1]"] == -11 and names["g_shorts[2]"] == -3
    assert names["g_shorts"] == [1, 2, -3, 4] and names.at("g_shorts[2]") == VarPlace(0x1304, 2, "short int")
    assert names["g_nodes[1].id"] == 9 and names.at("g_nodes[1].id").addr == 0x1418
    color = names["g_node.color"]
    assert color == 1 and str(color) == "GREEN" and f"{color}" == "GREEN" and str(names["g_nodes[1].color"]) == "NONE"
    assert names["g_node.kind"] == 5 and names["g_node.level"] == -2 and names["g_node.raw"] == 0b11110101
    assert names.at("g_node.level") == VarPlace(0x100E, 1, "int : 5")
    assert names["g_node.tag"] == b"ab" and names["g_node.tag[3]"] == ord("c")
    assert names["g_node"] == {"id": 7, "next": 0x1418, "color": 1, "temp": -3, "kind": 5, "level": -2,
                               "raw": 0xF5, "tag": b"ab"}
    assert names["g_flex[2]"] == 44 and names["g_last"] == 3

    # writing: the variable's own size
    names["g_node.temp"] = -2
    names["g_node.color"] = "NONE"
    assert emu.memory.writes == [(0x100C, b"\xfe\xff"), (0x1008, b"\xff\xff\xff\xff")]
    del emu.memory.writes[:]
    _refused(lambda: names.__setitem__("g_node", 1), "a whole struct")
    _refused(lambda: names.__setitem__("g_ints", [1]), "a whole array")
    _refused(lambda: names.__setitem__("g_node.kind", 1), "bit field")
    _refused(lambda: names.__setitem__("g_temp", 0x8000), "outside -32768..32767")
    _refused(lambda: names.__setitem__("g_temp", 1.5), "not an integer")
    assert emu.memory.writes == []

    # two statics of one name, places that are none, a static of a function, an array with no length
    _refused(lambda: names["dup"], "a.c:dup", "b.c:dup")
    assert names["a.c:dup"] == 100 and names["source/b.c:dup"] == 200
    _refused(lambda: names["g_value"], "not a plain address")
    _refused(lambda: names["g_gone"], "the linker removed it")
    _refused(lambda: names["s_count"], "static inside step()")
    _refused(lambda: names["g_flex"], "no length")
    _refused(lambda: names.at("g_flex"), "no length")
    _refused(lambda: names["g_ints[4]"], "outside int[4]")
    _refused(lambda: names["g_node.none"], "no field none")
    _refused(lambda: names["g_head.id"], "->")

    # a damaged unit loses only itself
    _refused(lambda: names["g_lost"], "no variable g_lost", "broken.c", "abbreviation 5000")
    assert names.names("g_n*") == ["g_node", "g_nodes"] and "a.c:dup" in names.names("dup")


def _built(monkeypatch: pytest.MonkeyPatch) -> _Emu:
    monkeypatch.setattr(Types, "of", classmethod(lambda cls, code: cls(code.section, [(0x1000, 0x2000)], "app.elf")))
    emu = _Emu(_Code(_debug_sections()))
    emu.vars = Vars(emu)
    return emu


def test_a_static_whose_namesake_was_removed_is_not_taken_for_it(monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _built(monkeypatch)
    emu.memory.put(0x1708, (77).to_bytes(4, "little"))
    _refused(lambda: emu.vars["limit"], "say which: b.c:limit", "a.c has no address: the compiler removed it")
    assert emu.vars["b.c:limit"] == 77 and emu.vars.names("limit") == ["b.c:limit"]
    _refused(lambda: emu.vars["a.c:limit"], "no address: the compiler removed it")


def test_a_pointer_that_is_not_good_yet_gives_no_value(monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _built(monkeypatch)                       # g_head is null; 200 nodes behind address 0 memory is mapped
    for pointer, path in ((0, "g_head[200].id"), (0, "g_head->id"), (0xFFFFFFFF, "g_head->id"),
                          (0xFFFFFFF0, "*g_head")):
        emu.memory.put(0x1100, pointer.to_bytes(4, "little"))
        with pytest.raises(GuestMemoryError):
            emu.vars[path]
    with pytest.raises(GuestMemoryError):
        emu.memory.put(0x1100, bytes(4))
        emu.vars["g_head[200].id"] = 1
    assert emu.memory.writes == []


def test_a_condition_compares_with_what_the_variable_can_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _built(monkeypatch)
    emu.memory.put(0x1504, struct.pack("<f", 0.2))
    emu.memory.put(0x1000, _node(7, 0, 1, -3, 0b11110_101, b"ab"))
    for text, holds in (("g_speed==0.2", True), ("g_speed>0.2", False), ("g_speed>=-1", True),
                        ("g_node.temp==-3", True),
                        ("g_node.level==-2", True), ("g_node.color==GREEN", True), ("g_head==0x0", True),
                        ("g_head[200].id!=5", None)):           # null now: the path is taken, its value comes later
        check = var_condition(emu, text)[0]
        if holds is not None:
            assert check(emu) is holds, text
    for text in ("g_temp==40000", "g_temp==2.5", "g_node.kind==8", "g_node.level==16", "g_head==-1", "g_speed==nan",
                 "g_speed==1e39", "g_speed==true"):
        _refused(lambda: var_condition(emu, text), text.split("=")[0])


# ---- devkitARM's GDB as the judge ----

def _tool(name: str) -> str:
    full = f"arm-none-eabi-{name}"
    # devkitARM's first: another arm-none-eabi compiler on the PATH may lack the C library the sample needs.
    path = shutil.which(full, path=str(DEVKITARM)) or shutil.which(full)
    if path is None:
        pytest.skip(f"no {full}")
    return path


_SAMPLE = r"""
#include <map>
#include <string>
namespace game {
namespace inner { volatile int depth = 3; }
struct Base { int id; short tag; };
struct Actor : Base {
    float x, y;
    union { unsigned int raw; struct { unsigned short lo, hi; }; };
    struct { char kind; int hp; };
    unsigned int alive : 1;
    unsigned int team : 3;
    int speed : 12;
    static int count;
    virtual int poke() { return id; }
};
int Actor::count = 5;
template <typename T, int N> struct Ring { T item[N]; int head; static T last; };
template <typename T, int N> T Ring<T, N>::last = T(7);
Actor actor;
Actor actors[3];
Ring<short, 5> ring;
Actor *target = &actor;
static int hidden = 11;
const char *label = "x";
char title[12] = "hello";
enum class Mode : unsigned char { Off, On = 200 };
Mode mode = Mode::On;
bool ready = true;
double ratio = 0.5;
long long big = -1;
}
namespace { int secret = 4; }
std::string text = "abc";
std::map<int, int> table;
int matrix[3][4];
int other();
int main() {
    game::actors[1].poke(); game::actor.poke(); table[1] = (int)text.size(); game::ring.item[game::ring.head] = 1;
    game::Ring<short, 5>::last = game::hidden++; secret += game::inner::depth + other();
    matrix[secret & 1][0] = game::Actor::count + game::ready + (int)game::ratio + (int)game::big + (int)game::mode;
    return matrix[0][0] + game::title[secret] + game::label[0] + game::target->id;
}
"""
_OTHER = """
static int hidden = 12;
int other() { return hidden++; }
"""


def _sample(folder: Path, version: int) -> Path:
    (folder / "sample.cpp").write_text(_SAMPLE)
    (folder / "other.cpp").write_text(_OTHER)
    elf = folder / "sample.elf"
    subprocess.run([_tool("g++"), "-march=armv6k", "-mtune=mpcore", "-mfloat-abi=hard", "-g", f"-gdwarf-{version}",
                    "-O1", "--specs=nosys.specs", "sample.cpp", "other.cpp", "-o", str(elf)],
                   cwd=folder, capture_output=True, text=True, check=True)
    return elf


@pytest.mark.parametrize("version", [None, 4, 5], ids=["testapp", "cpp-dwarf4", "cpp-dwarf5"])
def test_addresses_and_sizes_are_gdbs(tmp_path: Path, version: Optional[int]) -> None:
    gdb = _tool("gdb")
    if version is None:
        if not ELF.is_file():
            pytest.skip("build/testapp.elf missing: run make testapp")
        elf, least = ELF, 250
    else:
        elf, least = _sample(tmp_path, version), 19
    code = Code(elf)
    types = Types.of(code)
    result = gdbtypes.compare(gdb, elf, types)
    assert result.different == []
    assert result.no_answer == []
    assert result.variables >= least and types._dropped == []
    # The path reader gives the same places.
    names = Vars(_Emu(code))
    for item in gdbtypes.items(types)[0]:
        if item.size is not None:
            place = names.at(item.path)
            assert (place.addr, item.bit or place.size) == (item.addr, item.bit or item.size), item.path
