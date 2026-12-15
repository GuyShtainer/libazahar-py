#!/usr/bin/env python3
"""Field-by-field compare of two p11-golden.json files (laz-1200 L0 step 5).

Allowed differences: the guest tick field ``s=`` on the per-frame lines (it depends on the test app's own code), and
on the start line the ``hooks=`` token that laz-1200 added. Anything else (a log line's other fields, the line count,
a PNG digest, frames, shots, ticks) is a problem.
    python3 -I tests/golden_diff.py old.json new.json     exit 0 when only allowed fields differ
"""
from __future__ import annotations

import json
import re
import sys

_S = re.compile(r"\bs=\S+")
_HOOKS = re.compile(r"\s+hooks=\S*")


def _norm(line: str) -> str:
    return _HOOKS.sub("", _S.sub("s=_", line)) if line.startswith("start") else _S.sub("s=_", line)


def compare(old: dict, new: dict) -> tuple[list[str], dict]:
    """(problems, stats): problems are differences outside the allowed fields; stats counts the allowed ones."""
    problems: list[str] = []
    stats = {"s_changed": 0, "hooks_added": 0, "lines": len(new.get("log", []))}
    for key in sorted(set(old) | set(new)):
        if key in ("log", "png_sha256"):
            continue
        if old.get(key) != new.get(key):
            problems.append(f"{key}: {old.get(key)!r} -> {new.get(key)!r}")
    for key in sorted(set(old.get("png_sha256", {})) | set(new.get("png_sha256", {}))):
        if old.get("png_sha256", {}).get(key) != new.get("png_sha256", {}).get(key):
            problems.append(f"png_sha256[{key}] differs")
    a, b = old.get("log", []), new.get("log", [])
    if len(a) != len(b):
        problems.append(f"log has {len(a)} lines, now {len(b)}")
    for i, (x, y) in enumerate(zip(a, b)):
        if x == y:
            continue
        if _norm(x) != _norm(y):
            problems.append(f"log[{i}]: {x!r} -> {y!r}")
        elif x.startswith("start"):
            stats["hooks_added"] += 1
        else:
            stats["s_changed"] += 1
    return problems, stats


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[0]) as fh, open(argv[1]) as gh:
        problems, stats = compare(json.load(fh), json.load(gh))
    for line in problems[:20]:
        print("DIFF", line)
    print(f"golden_diff: {len(problems)} forbidden differences; s= changed on {stats['s_changed']} of "
          f"{stats['lines']} lines; start line hooks= added {stats['hooks_added']}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
