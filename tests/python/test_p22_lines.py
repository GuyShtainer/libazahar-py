"""Lane p22-D (laz-2200), no emulator: the line table of ``_lines.Lines``, judged by devkitARM's own addr2line.

The line half of row U1 of docs/plans/phase-22.md, on the source-built ``build/testapp.elf``.
"""
from __future__ import annotations

import posixpath
import re

from libazahar._code import Code
from libazahar._lines import Lines
from test_p22_code import _function_symbols, _return_addresses, _run, elf_path  # noqa: F401  (a fixture)


def _addr2line(path, addresses: list) -> list:
    """For each address ``(base name, line)`` of one ``addr2line`` call, None where it prints ``?``."""
    output = _run("addr2line", "-a", "-e", str(path), stdin="".join(f"{a:#x}\n" for a in addresses))
    places = []
    for text in output.splitlines():
        if not text.startswith("0x"):
            name, line = re.sub(r" \(discriminator \d+\)$", "", text).rsplit(":", 1)
            places.append(None if "?" in (name, line) or name == "??" else (posixpath.basename(name), int(line)))
    assert len(places) == len(addresses)
    return places


# The app's own DWARF 5 tables are all assembly and name one file twice (as file 0 and as file 1), so they cannot tell
# which of the two an index means. Here every entry differs.
_THREE_FILES = """
    .file 0 "/src" "zero.s"
    .file 1 "one.s"
    .file 2 "two.s"
    .global _start
_start:
    .loc 1 10
    nop
    .loc 2 20
    nop
    .loc 0 30
    nop
"""


def _compare(path, addresses: list) -> int:
    """Assert that ``Lines`` and addr2line say the same at every address; how many of them have a line."""
    lines = Lines(Code(path))
    wrong = []
    known = 0
    for address, expected in zip(addresses, _addr2line(path, addresses)):
        place = lines.at(address)
        found = place and (posixpath.basename(place[0]), place[1])
        known += expected is not None
        if found != expected:
            wrong.append(f"{address:#x}: {found}, addr2line says {expected}")
    assert not wrong, f"{len(wrong)} wrong, first: {wrong[:8]}"
    return known


def test_u1_lines_agree_with_addr2line(elf_path, tmp_path):  # noqa: F811
    addresses = sorted(_function_symbols(elf_path)) + [address - 1 for address in _return_addresses(elf_path)]
    assert len(addresses) > 1300
    known = _compare(elf_path, addresses)
    print(f"U1 lines: {len(addresses)} addresses, {known} with a line")
    assert known > 1000

    _run("as", "-gdwarf-5", "-o", str(tmp_path / "three.o"), stdin=_THREE_FILES)
    _run("ld", "-Ttext=0x100000", "-o", str(tmp_path / "three.elf"), str(tmp_path / "three.o"))
    assert _compare(tmp_path / "three.elf", [0x100000, 0x100004, 0x100008]) == 3


def test_a_damaged_unit_loses_only_its_own_lines(elf_path, tmp_path):  # noqa: F811
    for name, line in (("first", 10), ("second", 20)):
        source = f'.file 1 "{name}.s"\n.global {name}\n{name}:\n.loc 1 {line}\nnop\n'
        _run("as", "-gdwarf-5", "-o", str(tmp_path / f"{name}.o"), stdin=source)
    linked = tmp_path / "two.elf"
    _run("ld", "-e", "first", "-Ttext=0x100000", "-o", str(linked), str(tmp_path / "first.o"),
         str(tmp_path / "second.o"))
    whole = Lines(Code(linked))
    second = whole.at(0x100004)
    assert [posixpath.basename(whole.at(0x100000)[0]), posixpath.basename(second[0])] == ["first.s", "second.s"]

    data = bytearray(linked.read_bytes())
    table = Code(linked).section(".debug_line")[1]
    assert data.count(table) == 1
    data[data.index(table) + 4] = 0xFF                 # the version of the first unit
    linked.write_bytes(bytes(data))
    lines = Lines(Code(linked))
    assert [lines.at(0x100000), lines.at(0x100004)] == [None, second]
