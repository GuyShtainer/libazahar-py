# SPDX-License-Identifier: GPL-3.0-or-later
"""devkitARM's GDB as the judge of ``libazahar._dwarf``: the addresses and sizes of an ELF's variables.

No emulator and no running program: GDB answers from the ELF alone. Used by ``test_p63_vars.py``, and run by itself for
the counts and the cost: ``python3 tests/python/gdbtypes.py OUT.txt ELF...``.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

DEPTH = 3
_BATCH = 2000                                     # questions in one GDB start: the command line has a limit


class Item(NamedTuple):
    """One path of a variable: our answer, and GDB's expression for the same thing."""

    path: str                                     # as ``emu.vars`` takes it
    expr: str                                     # as GDB takes it
    addr: int
    size: Optional[int]                           # None: ``emu.vars`` refuses to give one
    parent: str = ""                              # a bit field: the GDB expression of the struct that holds it
    bit: Optional[Tuple[str, int, int]] = None    # a bit field: its name, first bit in the struct, width


class Refused(NamedTuple):
    path: str
    why: str


class Result(NamedTuple):
    variables: int                                # variables whose own address and size GDB confirmed
    equal: int
    different: List[str]
    no_answer: List[str]
    refused: List[str]                            # what we do not offer, with the reason


def items(types) -> Tuple[List[Item], List[Refused]]:
    """Every variable outside functions with its fields ``DEPTH`` levels deep and the ends of its arrays."""
    from libazahar._dwarf import _endings
    from libazahar.errors import ArgumentError
    found: List[Item] = []
    refused: List[Refused] = []
    for name, entries in sorted(types.variables().items()):
        placed = [v for v in entries if v.addr is not None]
        if not placed:
            refused.append(Refused(name, entries[0].why))
            continue
        ends = _endings([v.file for v in placed])
        for variable, end in zip(placed, ends):
            path = f"{end}:{name}" if len({v.addr for v in placed}) > 1 else name
            expr = f"'{variable.file}'::{name}"
            try:
                _walk(found, refused, path, expr, variable.addr, types.type_at(variable.type_at), 0)
            except ArgumentError as exc:
                refused.append(Refused(path, str(exc)))
    return found, refused


def _walk(found, refused, path, expr, addr, kind, depth) -> None:
    if kind.kind == "other":
        refused.append(Refused(path, kind.why))
        return
    found.append(Item(path, expr, addr, kind.size))
    if depth >= DEPTH:
        return
    if kind.kind == "array":
        element = kind.element
        ends = [0] if not kind.count else sorted({0, kind.count - 1})
        if element.size is None or kind.count == 0:
            return
        for index in ends:
            _walk(found, refused, f"{path}[{index}]", f"{expr}[{index}]", addr + index * element.size, element,
                  depth + 1)
    elif kind.kind in ("struct", "union"):
        for name, field in kind.fields.items():
            if field is None or field[1] is None:
                refused.append(Refused(f"{path}.{name}", "two members share the name, or no fixed offset"))
                continue
            member, offset = field
            if member.bit_size:
                found.append(Item(f"{path}.{name}", f"{expr}.{name}", addr + offset, member.type.size, expr,
                                  (name, offset * 8 + member.bit_offset, member.bit_size)))
            else:
                _walk(found, refused, f"{path}.{name}", f"{expr}.{name}", addr + offset, member.type, depth + 1)


def ask(gdb: str, elf: Path, questions: List[str]) -> List[str]:
    """GDB's answer to each question, errors included, many questions in one start."""
    answers: List[str] = []
    for first in range(0, len(questions), _BATCH):
        command = [gdb, "--batch", "-nx", "-q", "-ex", "set print symbol off", "-ex", "set print address on",
                   "-ex", "set print elements 4"]
        for number, question in enumerate(questions[first:first + _BATCH]):
            command += ["-ex", f"echo \\n@@{number}@@\\n", "-ex", question]
        done = subprocess.run(command + [str(elf)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              errors="replace", timeout=600)
        parts = re.split(r"\n@@\d+@@\n", done.stdout)[1:]
        assert len(parts) == len(questions[first:first + _BATCH]), done.stdout[-2000:]
        answers += [part.strip() for part in parts]
    return answers


def _bit_field(layout: str, name: str, width: int) -> List[int]:
    """The first bit of each field ``name : width`` of a ``ptype /o`` answer."""
    found = re.findall(rf"^/\*\s*(\d+)\s*:\s*(\d+)\s*\|\s*\d+\s*\*/.*?\b{re.escape(name)} : {width};", layout,
                       re.MULTILINE)
    return [int(byte) * 8 + int(bit) for byte, bit in found]


def compare(gdb: str, elf: Path, types) -> Result:
    found, refused = items(types)
    questions: List[str] = []
    for item in found:
        if item.bit is None:
            questions += [f"print &{item.expr}", f"print sizeof({item.expr})"]
    parents = sorted({item.parent for item in found if item.bit is not None})
    questions += [f"ptype /o {parent}" for parent in parents]
    answers = ask(gdb, elf, questions)
    layouts: Dict[str, str] = dict(zip(parents, answers[len(answers) - len(parents):]))
    different: List[str] = []
    no_answer: List[str] = []
    refusals = [f"{r.path}: {r.why}" for r in refused]
    equal = variables = at = 0
    for item in found:
        if item.bit is not None:
            name, bit, width = item.bit
            theirs = _bit_field(layouts[item.parent], name, width)
            if not theirs:
                no_answer.append(f"{item.path}: ptype /o shows no bit field {name} : {width}")
            elif bit in theirs:
                equal += 1
            else:
                different.append(f"{item.path}: bit {bit}, GDB {theirs}")
            continue
        address, size = answers[at], answers[at + 1]
        at += 2
        where = re.match(r"\$\d+ = (?:\(.*?\) )?(0x[0-9a-f]+)\b", address)
        width_of = re.fullmatch(r"\$\d+ = (\d+)", size)
        if where is None or (width_of is None and item.size is not None):
            no_answer.append(f"{item.path} ({item.expr}): {address} / {size}")
        elif int(where[1], 16) != item.addr or (item.size is not None and int(width_of[1]) != item.size):
            different.append(f"{item.path} ({item.expr}): {item.addr:#x}+{item.size}, GDB {address} / {size}")
        else:
            equal += 1
            variables += "." not in item.expr.rsplit("::", 1)[-1] and not item.expr.endswith("]")
            if item.size is None:
                refusals.append(f"{item.path}: no size here (no length); GDB says {size}")
    return Result(variables, equal, different, no_answer, refusals)


def _main() -> None:
    import shutil
    import sys
    import time
    import tracemalloc

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
    from libazahar._code import Code
    from libazahar._dwarf import Types

    gdb = shutil.which("arm-none-eabi-gdb", path="/opt/devkitpro/devkitARM/bin") or shutil.which("arm-none-eabi-gdb")
    report: List[str] = []
    for elf in [Path(arg) for arg in sys.argv[2:]]:
        code = Code(elf)
        start = time.perf_counter()
        types = Types.of(code)
        count = len(types.variables())
        first = time.perf_counter() - start
        tracemalloc.start()
        traced = Types.of(code)
        traced.variables()
        _now, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        # One path on a reader that has read no type yet: the slowest of every path found.
        fresh = Types.of(code)
        fresh.variables()
        slowest, worst = 0.0, ""
        for name, entries in fresh.variables().items():
            for variable in (v for v in entries if v.addr is not None):
                start = time.perf_counter()
                try:
                    kind = fresh.type_at(variable.type_at)
                    while kind.kind in ("struct", "union", "array"):
                        if kind.kind == "array":
                            kind = kind.element
                            continue
                        inner = [f for f in kind.fields.values() if f is not None]
                        if not inner:
                            break
                        kind = inner[-1][0].type
                except Exception as exc:              # a refused type: counted by compare() below
                    assert "ArgumentError" in type(exc).__name__, exc
                took = time.perf_counter() - start
                if took > slowest:
                    slowest, worst = took, name
        result = compare(gdb, elf, types)
        report.append(f"== {elf.name}\nnames {count}; variables confirmed {result.variables}; paths equal "
                      f"{result.equal}, different {len(result.different)}, GDB has no answer {len(result.no_answer)}, "
                      f"refused by us {len(result.refused)}\nfirst pass {first:.3f} s, peak {peak / 1e6:.1f} MB; "
                      f"slowest one path {slowest * 1000:.2f} ms ({worst}); left out: {types._dropped}")
        report += ["-- different"] + result.different + ["-- GDB has no answer"] + result.no_answer
        report += ["-- refused by us"] + result.refused
    Path(sys.argv[1]).write_text("\n".join(report) + "\n")
    print("\n".join(line for line in report if line.startswith(("==", "names", "first"))))


if __name__ == "__main__":
    _main()
