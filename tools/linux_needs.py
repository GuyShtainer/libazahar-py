#!/usr/bin/env python3
"""linux_needs.py FILE...: what the released Linux binaries need of the system, read from the files themselves.

    python3 -I tools/linux_needs.py build/libazhost.so build/azhost

Prints, per file, the needed libraries (``readelf -d``) and the newest GLIBC and GLIBCXX symbol versions (``objdump -T``).
Exit 1 when one is newer than the guide says (docs/USING.md section 1; the limits below), or when nothing could be read.
``READELF`` and ``OBJDUMP`` name other programs (tests).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from typing import Dict, List, Sequence, Tuple

# The guide's words: "glibc 2.39 or newer" (Ubuntu 24.04, Debian 13) and "libstdc++ of GCC 12 or newer" (the core only).
LIMITS: Dict[str, Tuple[int, ...]] = {"GLIBC": (2, 39), "GLIBCXX": (3, 4, 30)}


def dotted(version: Sequence[int]) -> str:
    """``(2, 39)`` as ``2.39``."""
    return ".".join(str(part) for part in version)


def newest(symbols: str, family: str) -> Tuple[int, ...]:
    """The newest ``<family>_x.y[.z]`` in the text of ``objdump -T``; ``()`` when the family is not there."""
    found = re.findall(rf"\b{family}_(\d+(?:\.\d+)+)\b", symbols)
    return max((tuple(int(part) for part in version.split(".")) for version in found), default=())


def run(tool: str, flag: str, path: str) -> str:
    """The output of one binutils program; CalledProcessError or OSError when it fails."""
    program = os.environ.get(tool.upper(), tool)
    return subprocess.run([program, flag, path], capture_output=True, text=True, check=True).stdout


def report(path: str) -> Tuple[List[str], List[str]]:
    """The lines to print for ``path`` and the problems found in it."""
    needed = re.findall(r"\(NEEDED\).*\[(.+?)\]", run("readelf", "-d", path))
    symbols = run("objdump", "-T", path)
    lines = [f"{path}: needs {' '.join(needed) or '(nothing)'}"]
    problems = [] if needed else [f"{path}: readelf lists no needed library (output not understood)"]
    for family, limit in LIMITS.items():
        found = newest(symbols, family)
        if not found:
            if family == "GLIBC":
                problems.append(f"{path}: no GLIBC symbol version found (nothing was checked)")
            continue
        lines.append(f"{path}: newest {family}_{dotted(found)} (the guide says {dotted(limit)} or newer)")
        if found > limit:
            problems.append(f"{path}: needs {family}_{dotted(found)}, newer than the guide's {dotted(limit)}")
    return lines, problems


def main(argv: Sequence[str]) -> int:
    """Report every file; 0 when all of them fit the guide, 1 otherwise."""
    if not argv:
        print("usage: linux_needs.py FILE...", file=sys.stderr)
        return 2
    bad: List[str] = []
    for path in argv:
        try:
            lines, problems = report(path)
        except (OSError, subprocess.CalledProcessError) as exc:
            lines, problems = [], [f"{path}: {type(exc).__name__}: {exc}"]
        print("\n".join(lines))
        bad += problems
    for problem in bad:
        print(f"linux_needs: {problem}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
