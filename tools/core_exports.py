#!/usr/bin/env python3
"""core/EXPORTS, the one list of the lazpy_ symbols our core exports: read it, check it, write it into patch 0026.

    python3 -I tools/core_exports.py --names     print the names, one per line
    python3 -I tools/core_exports.py --compare   names on stdin (with or without a leading `_`): print the difference
    python3 -I tools/core_exports.py --check     the .def that the patch series makes must export exactly this list
    python3 -I tools/core_exports.py --patch     rewrite the appending hunk of the .def in patch 0026

Every comparison is one of sets, and names what is missing or extra. Standard library only.
"""
import re
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parent.parent / "core"
DEF_PATH = "src/citra_libretro/libretro.osx.def"
BASE = "0026-lazpy-base.patch"
DEF_HEAD = 3        # lines above the retro_ names in the stock .def plus our first "Modified by" line
RETRO_NAMES = 25    # retro_ names in the stock .def
BASE_LINES = 1      # lines the first .def hunk of 0026 adds above them
CONTEXT = 3         # unchanged lines above the appended names
_NAME = re.compile(r"lazpy_[a-z0-9_]+\Z")


def entries(path: Path = CORE / "EXPORTS") -> list:
    """The (part, name) pairs of the list, in file order. Raise ValueError on a bad or repeated line."""
    found, seen = [], set()
    for number, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
        words = line.split("#", 1)[0].split()
        if not words:
            continue
        if len(words) != 2 or not _NAME.match(words[1]) or words[1] in seen:
            raise ValueError(f"{path.name} line {number}: not a new `part lazpy_name` line: {line!r}")
        seen.add(words[1])
        found.append((words[0], words[1]))
    if not found:
        raise ValueError(f"{path.name}: no names")
    return found


def names(path: Path = CORE / "EXPORTS") -> list:
    """The exported names, in file order."""
    return [name for _, name in entries(path)]


def difference(got, want) -> str:
    """"" when the two sets of names are equal, else what `got` lacks and what it has on top."""
    missing, extra = sorted(set(want) - set(got)), sorted(set(got) - set(want))
    parts = []
    if missing:
        parts.append("missing: " + " ".join(missing))
    if extra:
        parts.append("extra: " + " ".join(extra))
    return "; ".join(parts)


def def_changes(patch_text: str) -> list:
    """The changed lines (with their + or -) that one patch makes to the .def."""
    lines, inside = [], False
    for line in patch_text.splitlines():
        if line.startswith("+++ "):
            inside = line.split()[1].endswith(DEF_PATH)
        elif inside and line.startswith("--- "):
            inside = False
        elif inside and line[:1] in ("+", "-"):
            lines.append(line)
    return lines


def apply_names(have: list, changes: list) -> list:
    """`have`, after one patch's changed lines: removed names leave, added ones are appended."""
    for line in changes:
        name = line[1:].strip().lstrip("_")
        if not _NAME.match(name):
            continue
        if line[0] == "-" and name in have:
            have.remove(name)
        elif line[0] == "+":
            have.append(name)
    return have


def prior_names(patches: Path) -> list:
    """The lazpy_ names the patches before 0026 put into the .def, in file order."""
    have = []
    for patch in sorted(patches.glob("*.patch")):
        if patch.name < BASE:
            apply_names(have, def_changes(patch.read_text(encoding="utf-8", errors="surrogateescape")))
    return have


def append_hunk(prior: list, new: list) -> str:
    """The hunk that appends `new` at the end of the .def, after the last names of `prior`; "" for no new name."""
    if not new:
        return ""
    old_start = DEF_HEAD + RETRO_NAMES + len(prior) - CONTEXT + 1
    context = "".join(f" _{name}\n" for name in prior[-CONTEXT:])
    added = "".join(f"+_{name}\n" for name in new)
    return f"@@ -{old_start},{CONTEXT} +{old_start + BASE_LINES},{CONTEXT + len(new)} @@\n{context}{added}"


def rendered(base_text: str, prior: list, want: list) -> str:
    """Patch 0026 with its appending hunk made from the list. The .def must be the patch's last file."""
    head, mark, tail = base_text.partition(f"+++ b/{DEF_PATH}\n")
    if not mark or "\n--- " in tail:
        raise ValueError(f"{BASE}: the .def must be its last file")
    hunks = re.split(r"(?m)^(?=@@ )", tail)
    if len(hunks) < 2:
        raise ValueError(f"{BASE}: no hunk for the .def")
    new = [name for name in want if name not in prior]
    return head + mark + hunks[0] + hunks[1] + append_hunk(prior, new)


def check(core: Path = CORE) -> list:
    """What differs between core/EXPORTS and the .def that the patch series makes; [] is a pass."""
    want = names(core / "EXPORTS")
    prior = prior_names(core / "patches")
    base = (core / "patches" / BASE).read_text(encoding="utf-8")
    have = apply_names(list(prior), def_changes(base))
    findings = []
    delta = difference(have, want)
    if delta:
        findings.append(f"the .def of the patch series against core/EXPORTS: {delta}")
    elif len(have) != len(set(have)):
        findings.append("the .def of the patch series names an export twice")
    if rendered(base, prior, want) != base:
        findings.append(f"{BASE} is not what --patch writes")
    return findings


def main(argv: list) -> int:
    mode = argv[0] if len(argv) == 1 else ""
    if mode == "--names":
        print("\n".join(names()))
    elif mode == "--compare":
        got = [word.lstrip("_") for word in sys.stdin.read().split()]
        delta = difference(got, names())
        if delta:
            print(delta)
            return 1
    elif mode == "--check":
        findings = check()
        for finding in findings:
            print(f"FAIL exports: {finding}")
        if findings:
            return 1
        print(f"PASS exports: the .def of the patch series exports the {len(names())} names of core/EXPORTS")
    elif mode == "--patch":
        base = CORE / "patches" / BASE
        text = base.read_text(encoding="utf-8")
        new_text = rendered(text, prior_names(CORE / "patches"), names())
        if new_text != text:
            base.write_text(new_text, encoding="utf-8")
        print(f"{BASE}: {'rewritten' if new_text != text else 'unchanged'}")
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
