"""Lane p22-S0 (laz-2200), no emulator: the code map of ``_code.Code``, judged by devkitARM's own tools.

The function half of row U1 of docs/plans/phase-22.md, on the source-built ``build/testapp.elf``.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from libazahar._code import Code
from libazahar.errors import ArgumentError

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
DEVKITARM = Path("/opt/devkitpro/devkitARM/bin")

# A call line of `objdump -d`: address, the instruction's hex, then bl or blx with or without a condition.
# "bls", "blt" and "ble" are conditional jumps, not calls: s, t and e are no conditions.
_CALL = re.compile(r"^\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\tblx?(?:eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?"
                   r"(?:\.[nw])?\s")
# The compiler's suffixes on a copy of a function, which the debug information's names lack.
_SUFFIX = re.compile(r"\.(isra|part|constprop)\.\d+")


def _tool(name: str) -> str:
    full = f"arm-none-eabi-{name}"
    path = shutil.which(full) or shutil.which(full, path=str(DEVKITARM))
    if path is None:
        pytest.skip(f"no {full}")
    return path


def _run(name: str, *args: str, stdin: str = "") -> str:
    return subprocess.run([_tool(name), *args], input=stdin, capture_output=True, text=True, check=True).stdout


def app_chain(listing: str) -> List[Tuple[str, int]]:
    """The test app's functions from ``hooks_frame`` out to ``main``, each with the size of its frame, as they are in
    this build: the compiler may put ``run_hooks`` into its caller, and frame sizes follow the sources."""
    calls: Dict[str, str] = {}                          # function -> the first that calls it
    sizes: Dict[str, int] = {}
    name, prologue = "", False
    for line in listing.splitlines():
        head = re.match(r"^[0-9a-f]+ <([^>]+)>:$", line)
        if head:
            name, prologue = head[1], True
            sizes[name] = 0
            continue
        call = re.search(r"\tbl\t[0-9a-f]+ <([^>+]+)>", line)
        if call:
            calls.setdefault(call[1], name)
            prologue = False
        pushed, taken = re.search(r"\tpush\t\{([^}]+)\}", line), re.search(r"\tsub\tsp, sp, #(\d+)", line)
        if prologue and pushed:
            sizes[name] += 4 * len(pushed[1].split(","))
        elif prologue and taken:
            sizes[name] += int(taken[1])
    chain = ["hooks_frame"]
    while chain[-1] != "main":
        chain.append(calls[chain[-1]])
        assert len(chain) < 8, chain
    return [(one, sizes[one]) for one in chain]


@pytest.fixture(scope="module")
def elf_path() -> Path:
    if not ELF.is_file():
        pytest.skip("build/testapp.elf missing: run make testapp")
    return ELF


def _function_symbols(path: Path) -> dict:
    """``start -> (names at that start, thumb)`` of the FUNC symbols of .text, as readelf lists them."""
    listing = _run("readelf", "-SsW", str(path))
    text = re.search(r"\[\s*(\d+)\] \.text\s", listing).group(1)
    found: dict = defaultdict(lambda: (set(), set()))
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) == 8 and fields[3] == "FUNC" and fields[6] == text:
            value = int(fields[1], 16)
            names, states = found[value & ~1]
            names.add(_SUFFIX.sub("", fields[7]))
            states.add(bool(value & 1))
    return found


def _return_addresses(path: Path) -> list:
    """The address after every bl and blx that ``objdump -d`` shows."""
    calls = (_CALL.match(line) for line in _run("objdump", "-d", str(path)).splitlines())
    return [int(call.group(1), 16) + len(call.group(2).replace(" ", "")) // 2 for call in calls if call]


def _addr2line(path: Path, addresses: list) -> list:
    """For each address the list of function names of one ``addr2line -f -i`` call (more than one: inlined code)."""
    output = _run("addr2line", "-a", "-f", "-i", "-e", str(path), stdin="".join(f"{a:#x}\n" for a in addresses))
    blocks: list = []
    lines = iter(output.splitlines())
    for line in lines:
        if line.startswith("0x"):
            blocks.append([])
        else:
            blocks[-1].append(line)
            next(lines)          # the file:line of this entry
    assert len(blocks) == len(addresses)
    return blocks


def test_u1_functions_agree_with_addr2line(elf_path):
    code = Code(elf_path)
    symbols = _function_symbols(elf_path)
    returns = _return_addresses(elf_path)
    assert len(symbols) > 300 and len(returns) > 1000
    assert {thumb for _names, states in symbols.values() for thumb in states} == {False, True}

    wrong = []
    for start, (_names, states) in symbols.items():
        found = code.function_at(start)
        if found is None or found.start != start or found.thumb not in states:
            wrong.append(f"start {start:#x}: {found}")
    addresses = sorted(symbols) + [address - 1 for address in returns]
    functions = {name for names, _states in symbols.values() for name in names}
    inlined = unmarked = 0
    for address, names in zip(addresses, _addr2line(elf_path, addresses)):
        if len(names) != 1:
            inlined += 1
            continue
        found = code.function_at(address)
        accepted = {_SUFFIX.sub("", names[0])}
        # Assembly code whose label is not typed FUNC: addr2line names the label, and no function holds the address.
        if found is None and not accepted & functions:
            unmarked += 1
            continue
        if found is not None and _SUFFIX.sub("", found.name) not in accepted:
            # Any name of a symbol at that same start counts as equal.
            aliases = symbols.get(found.start, (set(), set()))[0]
            accepted = aliases if accepted & aliases else accepted
        if found is None or _SUFFIX.sub("", found.name) not in accepted:
            wrong.append(f"{address:#x}: {found and found.name}, addr2line says {names[0]}")
    print(f"U1 functions: {len(addresses)} addresses, {inlined} with more than one entry (not compared), "
          f"{unmarked} in code with no FUNC symbol")
    assert unmarked < 10
    assert not wrong, f"{len(wrong)} wrong, first: {wrong[:8]}"


def test_a_cut_file_is_refused(elf_path, tmp_path):
    cut = tmp_path / "cut.elf"
    data = elf_path.read_bytes()
    cut.write_bytes(data[:len(data) // 2])
    with pytest.raises(ArgumentError, match=re.escape(str(cut))):
        Code(cut)
