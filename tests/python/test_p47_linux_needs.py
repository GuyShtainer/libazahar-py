"""Phase 47: tools/linux_needs.py refuses a Linux binary that needs a newer system than the guide says (stand-in binutils)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "linux_needs.py"
NEEDED = " 0x0000000000000001 (NEEDED)             Shared library: [libc.so.6]"


@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in binutils are shell scripts")
@pytest.mark.parametrize("symbols,code,words", [
    ("GLIBC_2.2.5 memcpy\nGLIBC_2.38 __isoc23_strtol\nGLIBCXX_3.4.30 x", 0, "newest GLIBC_2.38"),
    ("GLIBC_2.40 too_new", 1, "needs GLIBC_2.40"),
    ("GLIBC_2.34 a\nGLIBCXX_3.4.32 b", 1, "needs GLIBCXX_3.4.32"),
    ("nothing readable", 1, "nothing was checked"),
])
def test_the_newest_symbol_version_is_held_against_the_guide(tmp_path, symbols, code, words):
    env = dict(os.environ)
    for name, text in (("READELF", NEEDED), ("OBJDUMP", symbols)):
        tool = tmp_path / name
        tool.write_text(f"#!/bin/sh\ncat <<'END'\n{text}\nEND\n")
        tool.chmod(0o755)
        env[name] = str(tool)
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), "core.so"], capture_output=True, text=True, env=env, check=False)
    assert done.returncode == code and words in done.stdout + done.stderr, done.stdout + done.stderr
