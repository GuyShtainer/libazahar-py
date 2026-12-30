#!/usr/bin/env python3
"""measure_compare.py: a real console's numbers beside the emulator's. Stdlib only, no network.

    python3 -I tools/measure_compare.py REAL EMU

REAL and EMU are result files of the 3DS measuring program: lines starting "#" are headers; every other line is
tab-separated ``name  mode  repeats  min  median  max  unit`` with mode start, old268, new268 or new804. The unit "rc" marks a
result code (hex in all three values).

Rows are matched by name and mode and printed worst first: the median of each file and the ratio emulated / real.
A result code that differs, or a ratio with a zero on one side only, is worst of all. Rows found in one file only are
listed after the table. Exit 0; 2 with ``FILE line N: reason`` on a bad file.

    python3 -I tools/measure_compare.py --limit PERCENT --rows LIST REAL EMU

judges only the rows of LIST (lines ``name<TAB>mode``; "#" and blank lines are skipped; tools/measure-rows/ holds the
lists) instead of printing the table. A listed mode that REAL has no row of at all is ignored: a New 3DS file holds
new268 and new804, an Old one old268. It prints the listed rows that are over the limit or missing, then
"N rows judged, K over PERCENT %, worst NAME MODE +x.x %" (the percentage is emulated against real). Exit 1 when K > 0
or a listed row of a present mode is missing in either file, else 0.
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


def read_list(path: Path) -> List[Key]:
    """The (name, mode) pairs of a row list. Raises BadFile (bad line, repeated row, empty or unreadable file)."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BadFile(f"{path}: cannot read: {exc}") from exc
    keys: List[Key] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = tuple(field.strip() for field in line.split("\t"))
        if len(fields) != 2 or not fields[0] or fields[1] not in MODES or fields in keys:
            raise BadFile(f"{path} line {number}: not one new row 'name<TAB>mode'")
        keys.append((fields[0], fields[1]))
    if not keys:
        raise BadFile(f"{path}: no rows")
    return keys


def percent_off(real: Row, emu: Row) -> float:
    """How far emulated is from real, in percent of real, with its sign; infinite where there is no ratio."""
    factor = ratio(real, emu)
    return math.inf if factor is None else 100.0 * (factor - 1.0)


def judge(real: Dict[Key, Row], emu: Dict[Key, Row], emu_name: str, listed: Sequence[Key],
          limit: float) -> Tuple[List[str], bool]:
    """(the printed lines, whether every listed row of a mode in ``real`` is there and within ``limit`` percent)."""
    modes = {mode for _, mode in real}
    lines: List[str] = []
    judged: List[Tuple[float, Key]] = []
    missing = 0
    for key in listed:
        if key[1] not in modes:
            continue
        if key not in real or key not in emu:
            missing += 1
            lines.append(f"missing in {'real' if key not in real else 'emulated'}: {key[0]} {key[1]}")
            continue
        if real[key].unit != emu[key].unit:
            raise BadFile(f"{emu_name} line {emu[key].line}: unit {emu[key].unit!r} of {key[0]} {key[1]} is "
                          f"{real[key].unit!r} in the real file")
        judged.append((percent_off(real[key], emu[key]), key))
    over = [(off, key) for off, key in judged if abs(off) > limit]
    lines.extend(f"over: {name} {mode} {off:+.1f} %" for off, (name, mode) in over)
    summary = f"{len(judged)} rows judged, {len(over)} over {limit:g} %"
    if judged:
        off, (name, mode) = max(judged, key=lambda item: abs(item[0]))
        summary += f", worst {name} {mode} {off:+.1f} %"
    lines.append(summary)
    return lines, bool(judged) and not over and not missing


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="a real console's numbers beside the emulator's, worst first")
    parser.add_argument("real", type=Path, help="result file from the console")
    parser.add_argument("emu", type=Path, help="result file from the emulator")
    parser.add_argument("--limit", type=float, metavar="PERCENT", help="judge: how far a listed row may be off")
    parser.add_argument("--rows", type=Path, metavar="LIST", help="judge: the rows, name<TAB>mode per line")
    args = parser.parse_args(argv)
    if (args.limit is None) != (args.rows is None):
        parser.error("--limit and --rows go together")
    if args.limit is not None and not 0 <= args.limit < math.inf:
        parser.error("--limit is a percentage of at least 0")
    passed = True
    try:
        if args.rows is None:
            lines = report(read(args.real), read(args.emu), str(args.emu))
        else:
            lines, passed = judge(read(args.real), read(args.emu), str(args.emu), read_list(args.rows), args.limit)
    except BadFile as exc:
        print(f"measure_compare: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
