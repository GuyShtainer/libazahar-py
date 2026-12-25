#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Say whether a new core saves states faster than an old one (docs/plans/roadmap-3.md section 3.4).

    python3 -I tools/state_compare.py --old F [F ...] --new F [F ...]

Each F is a ``state_times.json`` of tools/state_times.py. Per scene and side the rounds of all files are joined, ten
or more, and both sides hold the same two or more scenes. The spread of a quantity is the larger of the two sides'
gaps between the third and the eighth of ten sorted rounds (the same places, in proportion, of more rounds). PASS
(exit 0) only if in every scene the median raw save is faster by more than its spread, the file save, both loads and
the 60 frames that end a round are not slower by more than theirs, and the packed size is at most 1.15 times the old
one. Else exit 1: ``EQUAL`` when nothing is worse and some scene has no gain, ``FAIL`` when something is worse.
Exit 2: the files cannot be compared. Standard library only; no emulator.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

GAIN = "raw save"                       # this one must be faster; the others must not be slower
CALLS = ("raw save", "file save", "raw load", "file load")
AFTER = "run(60)"
SIZE = "packed size"
SIZE_LIMIT = 1.15
MIN_ROUNDS = 10
MIN_SCENES = 2
Scene = Dict[str, Any]                  # {"app": sha256, "values": {quantity: [number, ...]}}


class Unusable(Exception):
    """The files cannot be compared."""


def load_side(paths: List[Path]) -> Dict[str, Scene]:
    """Every scene of one side, the rounds of all its files joined."""
    side: Dict[str, Scene] = {}
    for path in paths:
        try:
            for one in json.loads(path.read_text(encoding="utf-8"))["scenes"]:
                scene = side.setdefault(one["scene"], {"app": one["app_sha256"], "values": {
                    name: [] for name in CALLS + (AFTER, SIZE)}})
                if scene["app"] != one["app_sha256"]:
                    raise Unusable(f"{path}: {one['scene']} ran another app than the file before it")
                values = scene["values"]
                for row in one["rounds"]:
                    for name in CALLS:
                        values[name].append(row["seconds"][name])
                    values[AFTER].append(row["run_after_s"])
                values[SIZE].extend(one["host_log"]["raw bytes"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Unusable(f"{path}: {type(error).__name__}: {error}") from None
    return side


def gap(values: List[float]) -> float:
    """The distance between the third and the eighth of ten sorted values."""
    ordered = sorted(values)
    skip = len(ordered) // 5
    return ordered[-1 - skip] - ordered[skip]


def check(old: Dict[str, Scene], new: Dict[str, Scene]) -> None:
    """Raise Unusable unless the two sides can be compared."""
    if set(old) != set(new):
        raise Unusable(f"the sides hold different scenes: old {sorted(old)}, new {sorted(new)}")
    if len(old) < MIN_SCENES:
        raise Unusable(f"{MIN_SCENES} scenes are needed, the files hold {sorted(old)}")
    for name in sorted(old):
        if old[name]["app"] != new[name]["app"]:
            raise Unusable(f"{name}: the two sides ran different apps")
        for label, side in (("old", old), ("new", new)):
            rounds = len(side[name]["values"][GAIN])
            if rounds < MIN_ROUNDS or not side[name]["values"][SIZE]:
                raise Unusable(f"{name}: the {label} side has {rounds} rounds; {MIN_ROUNDS} with sizes are needed")


def compare(old: Dict[str, Scene], new: Dict[str, Scene]) -> str:
    """Print one line per scene and quantity; return ``PASS``, ``EQUAL`` or ``FAIL``."""
    worse = no_gain = False
    for name in sorted(old):
        before, after = old[name]["values"], new[name]["values"]
        for quantity in CALLS + (AFTER,):
            was, now = statistics.median(before[quantity]), statistics.median(after[quantity])
            spread = max(gap(before[quantity]), gap(after[quantity]))
            if quantity == GAIN:
                gained = was - now > spread
                no_gain = no_gain or not gained
                worse = worse or now - was > spread
                word = "faster" if gained else "SLOWER" if now - was > spread else "NO GAIN"
            else:
                slower = now - was > spread
                worse = worse or slower
                word = "SLOWER" if slower else "ok"
            print(f"{name}  {quantity:<11} old {was:.3f} s  new {now:.3f} s  spread {spread:.3f} s  {word}")
        was, now = statistics.median(before[SIZE]), statistics.median(after[SIZE])
        large = now > SIZE_LIMIT * was
        worse = worse or large
        print(f"{name}  {SIZE:<11} old {was:.0f}  new {now:.0f}  {now / was:.3f} times  "
              f"{'TOO LARGE' if large else 'ok'}")
    return "FAIL" if worse else "EQUAL" if no_gain else "PASS"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--old", nargs="+", required=True, type=Path, metavar="F")
    parser.add_argument("--new", nargs="+", required=True, type=Path, metavar="F")
    args = parser.parse_args(argv)
    try:
        old, new = load_side(args.old), load_side(args.new)
        check(old, new)
    except Unusable as error:
        print(f"state_compare: {error}", file=sys.stderr)
        return 2
    result = compare(old, new)
    print(result)
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
