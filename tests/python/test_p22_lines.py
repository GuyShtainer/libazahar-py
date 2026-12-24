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


def test_u1_lines_agree_with_addr2line(elf_path):  # noqa: F811
    lines = Lines(Code(elf_path))
    addresses = sorted(_function_symbols(elf_path)) + [address - 1 for address in _return_addresses(elf_path)]
    assert len(addresses) > 1300
    wrong = []
    known = 0
    for address, expected in zip(addresses, _addr2line(elf_path, addresses)):
        place = lines.at(address)
        found = place and (posixpath.basename(place[0]), place[1])
        known += expected is not None
        if found != expected:
            wrong.append(f"{address:#x}: {found}, addr2line says {expected}")
    print(f"U1 lines: {len(addresses)} addresses, {known} with a line")
    assert known > 1000
    assert not wrong, f"{len(wrong)} wrong, first: {wrong[:8]}"
