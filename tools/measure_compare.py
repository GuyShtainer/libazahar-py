#!/usr/bin/env python3
"""measure_compare.py: a real console's numbers beside the emulator's. Stdlib only, no network.

    python3 -I tools/measure_compare.py REAL EMU

REAL and EMU are result files of the 3DS measuring program: lines starting "#" are headers; every other line is
tab-separated ``name  mode  repeats  min  median  max  unit`` with mode start, old268, new268 or new804. The unit "rc" marks a
result code (hex in all three values).

Rows are matched by name and mode and printed worst first: the median of each file and the ratio emulated / real.
A result code that differs, or a ratio with a zero on one side only, is worst of all. Rows found in one file only are
listed after the table. Exit 0; 2 with ``FILE line N: reason`` on a bad file.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

MODES = ("start", "old268", "new268", "new804")   # start: what the program found when it began
COLUMNS = 7
Key = Tuple[str, str]           # (name, mode)


class Row(NamedTuple):
    median: float
    unit: str
    line: int


class BadFile(ValueError):
    """A result file cannot be read; the text names the file and the line."""


def _value(text: str, unit: str) -> float:
    """One of min, median, max; ValueError when it is not a finite number of at least 0."""
    number = float(int(text, 16)) if unit == "rc" else float(text)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"value {text!r} is not a number of at least 0")
    return number


def _row(fields: Sequence[str], line: int) -> Tuple[Key, Row]:
    if len(fields) != COLUMNS:
        raise ValueError(f"{len(fields)} tab-separated fields, not {COLUMNS}")
    name, mode, repeats, low, median, high, unit = (field.strip() for field in fields)
    if not name or not unit:
        raise ValueError("empty name or unit")
    if mode not in MODES:
        raise ValueError(f"mode {mode!r} is not one of {', '.join(MODES)}")
    int(repeats)
    values = [_value(text, unit) for text in (low, median, high)]
    return (name, mode), Row(values[1], unit, line)


def read(path: Path) -> Dict[Key, Row]:
    """The rows of one result file by (name, mode). A repeated name gets " #2". Raises BadFile (bad line, unreadable file)."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BadFile(f"{path}: cannot read: {exc}") from exc
    rows: Dict[Key, Row] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.startswith("#"):
            continue
        try:
            key, row = _row(line.split("\t"), number)
        except ValueError as exc:
            raise BadFile(f"{path} line {number}: {exc}") from exc
        name, count = key[0], 1
        while key in rows:                  # the program measures some things twice: "name", then "name #2"
            count += 1
            key = (f"{name} #{count}", key[1])
        rows[key] = row
    return rows


def ratio(real: Row, emu: Row) -> Optional[float]:
    """emulated / real; 1.0 when both are equal, None when there is no ratio (a zero, or result codes that differ)."""
    if real.median == emu.median:
        return 1.0
    if real.unit == "rc" or real.median == 0 or emu.median == 0:
        return None
    return emu.median / real.median


def _distance(factor: Optional[float]) -> float:
    """How far from agreement: 0 for equal, the same for twice as fast and twice as slow."""
    return math.inf if factor is None else abs(math.log(factor))


def _shown(row: Row) -> str:
    return f"{int(row.median):08x}" if row.unit == "rc" else f"{row.median:g}"


def report(real: Dict[Key, Row], emu: Dict[Key, Row], emu_name: str) -> List[str]:
    """The printed lines. Raises BadFile when a row's two units differ."""
    both = []
    for key in real.keys() & emu.keys():
        if real[key].unit != emu[key].unit:
            raise BadFile(f"{emu_name} line {emu[key].line}: unit {emu[key].unit!r} of {key[0]} {key[1]} is "
                          f"{real[key].unit!r} in the real file")
        both.append((key, ratio(real[key], emu[key])))
    both.sort(key=lambda item: (-_distance(item[1]), item[0]))
    lines = ["name\tmode\treal\temulated\tratio\tunit"]
    for key, factor in both:
        lines.append("\t".join((*key, _shown(real[key]), _shown(emu[key]),
                                "-" if factor is None else f"{factor:.3g}", real[key].unit)))
    for label, one, other in (("real", real, emu), ("emulated", emu, real)):
        lines.extend(f"only in {label}: {name} {mode}" for name, mode in sorted(one.keys() - other.keys()))
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="a real console's numbers beside the emulator's, worst first")
    parser.add_argument("real", type=Path, help="result file from the console")
    parser.add_argument("emu", type=Path, help="result file from the emulator")
    args = parser.parse_args(argv)
    try:
        lines = report(read(args.real), read(args.emu), str(args.emu))
    except BadFile as exc:
        print(f"measure_compare: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
