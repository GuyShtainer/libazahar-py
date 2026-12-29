"""libazahar.elf: the symbol reader, resolve, and the Emulator/Memory/watch hooks. Fast, no emulator.

The ELF files are built here byte by byte, so a wrong offset or size is planted on purpose; one test also reads a real
ARM ELF (build/probe.elf or build/testapp.elf, ignored files) and checks it against ``arm-none-eabi-nm`` when both exist.
"""
from __future__ import annotations

import shutil
import struct
import subprocess
from types import MappingProxyType
from pathlib import Path
from typing import List, Optional, Tuple

import pytest

from libazahar import ArgumentError, _abi, elf
from libazahar.emulator import Emulator
from libazahar.memory import Memory

REPO = Path(__file__).resolve().parents[2]
Sym = Tuple[str, int, int, int, int, int]       # name, value, size, info, other, shndx


def info(bind: int, kind: int) -> int:
    return (bind << 4) | kind


def make_elf(symbols: List[Sym], *, table_type: int = 2, ident_class: int = 1, ident_data: int = 1, machine: int = 40,
             symtab_offset_delta: int = 0, strtab_link: Optional[int] = None, shentsize: int = 40,
             cut: Optional[int] = None) -> bytes:
    """An ELF32 LE ARM file with sections: null, a symbol table (type ``table_type``), its string table."""
    strings, offsets = b"\0", []
    for name, *_ in symbols:
        offsets.append(len(strings))
        strings += name.encode() + b"\0"
    symtab = b"".join(struct.pack("<IIIBBH", at, value, size, inf, other, shndx)
                      for at, (_, value, size, inf, other, shndx) in zip(offsets, symbols))
    symtab = struct.pack("<IIIBBH", 0, 0, 0, 0, 0, 0) + symtab
    sym_off = 52
    str_off = sym_off + len(symtab)
    sh_off = str_off + len(strings)
    sections = [struct.pack("<10I", *[0] * 10),
                struct.pack("<10I", 0, table_type, 0, 0, sym_off + symtab_offset_delta, len(symtab),
                            2 if strtab_link is None else strtab_link, 0, 4, 16),
                struct.pack("<10I", 0, 3, 0, 0, str_off, len(strings), 0, 0, 1, 0)]
    header = struct.pack("<16sHHIIIIIHHHHHH", b"\x7fELF" + bytes([ident_class, ident_data, 1]) + bytes(9), 2, machine,
                         1, 0, 0, sh_off, 0, 52, 0, 0, shentsize, 3, 0)
    blob = header + symtab + strings + b"".join(sections)
    return blob if cut is None else blob[:cut]


GOOD: List[Sym] = [
    ("main", 0x100000, 64, info(1, 2), 0, 1),
    ("thumb_fn", 0x100101, 8, info(1, 2), 0, 1),          # Thumb: bit 0 set
    ("counter", 0x08000000, 4, info(1, 1), 0, 2),
    ("$a", 0x100000, 0, info(0, 0), 0, 1),                # mapping symbols
    ("$t.12", 0x100100, 0, info(0, 0), 0, 1),
    ("$d", 0x100200, 0, info(0, 0), 0, 1),
    ("undef", 0, 0, info(1, 0), 0, 0),                    # shndx 0: not defined here
    ("a_section", 0x100000, 0, info(3, 3) & 0xFF, 0, 1),  # STT_SECTION
    ("file.c", 0, 0, info(0, 4), 0, 0xFFF1),              # STT_FILE
    ("tls_thing", 0x10, 4, info(1, 6), 0, 1),              # STT_TLS
    ("twice", 0x200000, 4, info(0, 1), 0, 2),             # LOCAL
    ("twice", 0x300000, 4, info(1, 1), 0, 2),             # GLOBAL wins
    ("weakly", 0x400000, 4, info(2, 1), 0, 2),
    ("weakly", 0x500000, 4, info(0, 1), 0, 2),            # WEAK wins over LOCAL
    ("amb", 0x600000, 4, info(0, 1), 0, 2),               # two LOCALs at different addresses: left out
    ("amb", 0x700000, 4, info(0, 1), 0, 2),
    ("same", 0x800000, 4, info(0, 1), 0, 2),              # two LOCALs at the same address: kept
    ("same", 0x800000, 4, info(0, 1), 0, 2),
]


def write(tmp_path: Path, data: bytes, name: str = "app.elf") -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


def test_reads_symbols_with_the_rules(tmp_path):
    table = elf.symbols(write(tmp_path, make_elf(GOOD)))
    assert set(table) == {"main", "thumb_fn", "counter", "twice", "weakly", "same"}
    assert table["main"] == elf.Symbol("main", 0x100000, 64, "func", False)
    assert table["thumb_fn"] == elf.Symbol("thumb_fn", 0x100100, 8, "func", True)
    assert table["counter"].kind == "object" and table["counter"].addr == 0x08000000
    assert table["twice"].addr == 0x300000 and table["weakly"].addr == 0x400000
    assert table["same"].addr == 0x800000


def test_dynsym_is_read_when_there_is_no_symtab(tmp_path):
    table = elf.symbols(write(tmp_path, make_elf(GOOD[:3], table_type=11)))
    assert set(table) == {"main", "thumb_fn", "counter"}


def test_a_notype_symbol_is_kind_other(tmp_path):
    table = elf.symbols(write(tmp_path, make_elf([("startup", 0x100020, 0, info(1, 0), 0, 1)])))
    assert table["startup"].kind == "other" and not table["startup"].thumb


@pytest.mark.parametrize("kwargs,match", [
    ({"ident_class": 2}, "not ELF32 little-endian ARM"),
    ({"ident_data": 2}, "not ELF32 little-endian ARM"),
    ({"machine": 3}, "not ELF32 little-endian ARM"),
    ({"table_type": 1}, "no symbol table"),
    ({"symtab_offset_delta": 10000}, "truncated at byte"),
    ({"strtab_link": 9}, "does not exist"),
    ({"strtab_link": 1}, "not a string table"),
    ({"shentsize": 32}, "bad section header size"),
    ({"cut": 40}, "truncated at byte"),
    ({"cut": 200}, "truncated at byte"),
])
def test_refusals_name_the_path_and_the_reason(tmp_path, kwargs, match):
    path = write(tmp_path, make_elf(GOOD, **kwargs))
    with pytest.raises(ArgumentError, match=match) as info_:
        elf.symbols(path)
    assert str(path) in str(info_.value)


def test_not_an_elf_and_unreadable(tmp_path):
    with pytest.raises(ArgumentError, match="not an ELF file"):
        elf.symbols(write(tmp_path, b"MZ\x90\x00 not an elf at all"))
    with pytest.raises(ArgumentError, match="not an ELF file"):
        elf.symbols(write(tmp_path, b"", "empty.elf"))
    with pytest.raises(ArgumentError, match="cannot read"):
        elf.symbols(tmp_path / "missing.elf")


def test_a_name_past_the_string_table_is_refused(tmp_path):
    data = bytearray(make_elf(GOOD[:1]))
    struct.pack_into("<I", data, 52 + 16, 0xFFFF)          # the first real symbol's st_name
    with pytest.raises(ArgumentError, match="past its string table"):
        elf.symbols(write(tmp_path, bytes(data)))


def test_resolve_forms():
    table = {"main": elf.Symbol("main", 0x100000, 64, "func", False)}
    assert elf.resolve(table, 5) == 5
    assert elf.resolve(table, "main") == 0x100000
    assert elf.resolve(table, "main+0x10") == 0x100010
    assert elf.resolve(table, "main+16") == 0x100010
    assert elf.resolve(table, "0x1F000000") == 0x1F000000
    assert elf.resolve(table, "4096") == 4096
    for bad in (-1, 1 << 32, True, 1.5, "nope", "main+", "main+x", "9main", "0x100000000", "main+0xFFFFFFFF", ""):
        with pytest.raises(ArgumentError):
            elf.resolve(table, bad)
    with pytest.raises(ArgumentError, match="no symbol 'nope'"):
        elf.resolve(table, "nope+4")


def test_stats_of_a_real_arm_elf_match_nm():
    path = next((p for p in (REPO / "build" / "testapp.elf", REPO / "build" / "probe.elf") if p.is_file()), None)
    nm = shutil.which("arm-none-eabi-nm") or "/opt/devkitpro/devkitARM/bin/arm-none-eabi-nm"
    if path is None or not Path(nm).exists():
        pytest.skip("needs_core: no build/probe.elf or build/testapp.elf, or no arm-none-eabi-nm")
    table = elf.symbols(path)
    assert len(table) > 100
    listing = subprocess.run([nm, "-g", "--defined-only", str(path)], capture_output=True, text=True, check=True)
    checked = 0
    for line in listing.stdout.splitlines():
        value, kind, name = line.split(None, 2)
        if kind in "TtDdBbRr" and name in table:
            assert table[name].addr == int(value, 16) & ~1, name
            checked += 1
    assert checked > 5


# ---- the Emulator and Memory hooks ----
class Fake:
    def __init__(self):
        self.calls = []

    def __call__(self, op, args):
        self.calls.append((op, args))
        return bytes(args[1]) if op == "read" else None


def test_memory_takes_a_symbol_name():
    table = {"counter": elf.Symbol("counter", 0x08000000, 4, "object", False)}
    fake = Fake()
    memory = Memory(fake, lambda spec: elf.resolve(table, spec))
    memory.read("counter+4", 4)
    memory.write("counter", b"ab")
    memory.u32("counter")
    memory.write_u8("counter+1", 7)
    assert [c[1][0] for c in fake.calls] == [0x08000004, 0x08000000, 0x08000000, 0x08000001]
    with pytest.raises(ArgumentError, match="no symbol 'zip'"):
        memory.read("zip", 4)
    with pytest.raises(ArgumentError):
        Memory(fake).read("counter", 4)         # no resolver: a name is not an address


def make_emu(tmp_path: Path, elf_data: Optional[bytes], *, name: str = "app.elf", elf_arg: bool = False) -> Emulator:
    """An Emulator object without a boot: __init__ stops before the worker (core missing), so build it by hand."""
    emu = Emulator.__new__(Emulator)
    app = write(tmp_path, elf_data if elf_data is not None else b"x", name)
    emu._app = app
    emu._symbols = MappingProxyType(emu._load_symbols(app if elf_arg else None))
    return emu


def test_emulator_symbols_from_an_elf_app_and_stripped_app(tmp_path):
    emu = make_emu(tmp_path, make_elf(GOOD))
    assert emu.symbols["main"].addr == 0x100000
    assert emu._address("main+8") == 0x100008 and emu._address("0x10") == 16
    stripped = make_emu(tmp_path, make_elf(GOOD, table_type=1), name="s.elf")
    assert dict(stripped.symbols) == {}
    with pytest.raises(ArgumentError, match=r"symbol main: no ELF given \(Emulator\(elf=\.\.\.\)\)"):
        stripped._address("main")
    assert stripped._address("0x20") == 32
    plain = make_emu(tmp_path, b"not looked at", name="app.3dsx")
    assert dict(plain.symbols) == {}


def test_emulator_explicit_elf_errors_before_anything_is_made(tmp_path):
    bad = write(tmp_path, b"not an elf", "bad.elf")
    app = write(tmp_path, b"x", "app.3dsx")
    work = tmp_path / "work"
    with pytest.raises(ArgumentError, match="not an ELF file"):
        Emulator(app, work, elf=bad)
    with pytest.raises(ArgumentError, match="cannot read"):
        Emulator(app, work, elf=tmp_path / "gone.elf")
    assert not work.exists()


BAD_IMPLICIT = [make_elf(GOOD, strtab_link=9), make_elf(GOOD, cut=200), b"not an elf", make_elf(GOOD, strtab_link=1)]


@pytest.mark.parametrize("data", BAD_IMPLICIT, ids=["link", "cut", "not-elf", "strtab-type"])
def test_emulator_implicit_elf_that_does_not_parse_warns_and_goes_empty(tmp_path, data):
    """S5: an ``.elf`` app whose symbols do not parse still boots (as in v1.3.0): empty table plus a warning."""
    with pytest.warns(RuntimeWarning, match="the app runs with no symbol names"):
        emu = make_emu(tmp_path, data)
    assert dict(emu.symbols) == {}


@pytest.mark.parametrize("data", BAD_IMPLICIT, ids=["link", "cut", "not-elf", "strtab-type"])
def test_emulator_explicit_elf_that_does_not_parse_keeps_raising(tmp_path, data):
    with pytest.raises(ArgumentError):
        make_emu(tmp_path, data, elf_arg=True)


def test_emulator_implicit_elf_without_a_symbol_table_stays_silent(tmp_path, recwarn):
    assert dict(make_emu(tmp_path, make_elf(GOOD, table_type=1)).symbols) == {}
    assert not [w for w in recwarn if issubclass(w.category, RuntimeWarning)]


def test_watch_entries_take_names(tmp_path):
    emu = make_emu(tmp_path, make_elf(GOOD))
    batch = _abi.Batch()
    words = Emulator._fill_watch(batch, [("counter", 2), (0x10, 1), ("main+4", 3)], 1, emu._address)
    assert words == [2, 1, 3]
    assert [batch.watch[i].addr for i in range(3)] == [0x08000000, 0x10, 0x100004]
    with pytest.raises(ArgumentError, match=r"watch entry \('zip', 1\): no symbol 'zip'"):
        Emulator._fill_watch(_abi.Batch(), [("zip", 1)], 1, emu._address)
    with pytest.raises(ArgumentError, match="symbol 'amb' exists 2 times: 0x00600000, 0x00700000; give the address"):
        Emulator._fill_watch(_abi.Batch(), [("amb", 1)], 1, emu._address)     # through the read-only symbol view
    with pytest.raises(ArgumentError):
        Emulator._fill_watch(_abi.Batch(), [("counter", 1)], 1)
    with pytest.raises(ArgumentError):
        Emulator._fill_watch(_abi.Batch(), [(1.5, 1)], 1, emu._address)
