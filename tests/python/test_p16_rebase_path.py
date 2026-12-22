"""Patch 0025 (item laz-530): RebaseUserPath, compiled alone from the patch's own added lines.

A state holds the saver's absolute SD and NAND paths; on load the part up to "/Azahar/" becomes this process's user
folder. The marker is the LATER of the last "/Azahar/sdmc/" and the last "/Azahar/nand/". No emulator: the header
needs only <string>, so a C++ compiler builds it with a small main. Fast."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

PATCH = Path(__file__).resolve().parents[2] / "core" / "patches" / "0025-lazpy-state-paths.patch"
MINE = "/w/b/sys/Azahar/"

CASES = [
    # (name, input, expected)
    ("plain", "/w/a/sys/Azahar/sdmc/Nintendo 3DS/x/y/extdata/00000000/4C5A0530/user/ext_1.txt",
     MINE + "sdmc/Nintendo 3DS/x/y/extdata/00000000/4C5A0530/user/ext_1.txt"),
    ("b-inside-a", "/w/saver/sys/Azahar/sdmc/Nintendo 3DS/q/other/sys/Azahar/sdmc/Nintendo 3DS/z",
     MINE + "sdmc/Nintendo 3DS/z"),
    ("a-inside-b", "/w/other/sys/Azahar/nand/rw/saver/sys/Azahar/nand/rw",
     MINE + "nand/rw"),
    ("windows", r"D:\x\sys/Azahar/sdmc/Nintendo 3DS/a", MINE + "sdmc/Nintendo 3DS/a"),
    ("nand", "/w/a/sys/Azahar/nand/rw/nd_2.txt", MINE + "nand/rw/nd_2.txt"),
    ("mods", "/x/Azahar/load/mods/y", "/x/Azahar/load/mods/y"),
    ("already-ours", MINE + "sdmc/Nintendo 3DS/a", MINE + "sdmc/Nintendo 3DS/a"),
    ("nand-after-sdmc", "/w/a/sys/Azahar/sdmc/deep/Azahar/nand/rw/f", MINE + "nand/rw/f"),
]


def _header(patch_text: str) -> str:
    """The added lines of src/common/lazpy_rebase.h in the patch."""
    lines = patch_text.split("\n")
    start = lines.index("+++ b/src/common/lazpy_rebase.h")
    out = []
    for line in lines[start + 2:]:
        if line.startswith("--- "):
            break
        if line.startswith("+"):
            out.append(line[1:])
    return "\n".join(out) + "\n"


def _run(tmp_path: Path, header: str) -> list:
    cxx = shutil.which("c++")
    if cxx is None:
        pytest.skip("no C++ compiler")
    (tmp_path / "common").mkdir()
    (tmp_path / "common" / "lazpy_rebase.h").write_text(header)
    body = ["#include <iostream>", '#include "common/lazpy_rebase.h"', "int main(int, char** argv) {",
            "    std::string in; while (std::getline(std::cin, in)) {",
            "        std::cout << FileUtil::RebaseUserPath(in, argv[1]) << \"\\n\"; }",
            "    return 0; }"]
    (tmp_path / "m.cpp").write_text("\n".join(body) + "\n")
    exe = tmp_path / "m"
    subprocess.run([cxx, "-std=c++17", "-Wall", "-Werror", "-I", str(tmp_path), "-o", str(exe), str(tmp_path / "m.cpp")],
                   check=True)
    text = "\n".join(c[1] for c in CASES) + "\n"
    done = subprocess.run([str(exe), MINE], input=text, capture_output=True, text=True, check=True)
    return done.stdout.split("\n")[:-1]


def test_rebase_user_path(tmp_path):
    got = _run(tmp_path, _header(PATCH.read_text()))
    assert len(got) == len(CASES)
    for (name, _, want), have in zip(CASES, got):
        assert have == want, name


def test_rebase_red_first_marker_fails(tmp_path):
    """The red: the first marker instead of the last must break the nested cases."""
    header = _header(PATCH.read_text())
    assert "in.rfind(sd)" in header and "in.rfind(nand)" in header
    red = header.replace("in.rfind(sd)", "in.find(sd)").replace("in.rfind(nand)", "in.find(nand)")
    got = _run(tmp_path, red)
    wrong = [name for (name, _, want), have in zip(CASES, got) if have != want]
    assert "b-inside-a" in wrong and "a-inside-b" in wrong
