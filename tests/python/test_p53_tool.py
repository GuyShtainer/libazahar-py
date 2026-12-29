"""Phase 53, A10: tools/measure_compare.py on two made-up result files; section 8: the agent guide and its shipped
copy. No emulator."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "measure_compare.py"


def _file(path: Path, rows: List[Tuple[str, str, str, str]]) -> Path:
    """Rows of (name, mode, median, unit)."""
    lines = ["# model made up", *("\t".join((n, m, "15", v, v, v, u)) for n, m, v, u in rows)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _run(real: Path, emu: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(TOOL), str(real), str(emu)], capture_output=True, text=True,
                          timeout=60, check=False)


def test_worst_first_with_ratio(tmp_path: Path) -> None:
    real = _file(tmp_path / "real.txt", [("a_same", "old268", "10", "ms"), ("b_twice_fast", "old268", "10", "ms"),
                                         ("c_four_slow", "new804", "10", "ms"), ("d_code", "old268", "d8e007ed", "rc"),
                                         ("e_zero", "old268", "0", "count"), ("only_real", "old268", "1", "ms")])
    emu = _file(tmp_path / "emu.txt", [("a_same", "old268", "10", "ms"), ("b_twice_fast", "old268", "5", "ms"),
                                       ("c_four_slow", "new804", "40", "ms"), ("d_code", "old268", "0", "rc"),
                                       ("e_zero", "old268", "0", "count"), ("only_emu", "new268", "1", "ms")])
    done = _run(real, emu)
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == [
        "name\tmode\treal\temulated\tratio\tunit",
        "d_code\told268\td8e007ed\t00000000\t-\trc",
        "c_four_slow\tnew804\t10\t40\t4\tms",
        "b_twice_fast\told268\t10\t5\t0.5\tms",
        "a_same\told268\t10\t10\t1\tms",
        "e_zero\told268\t0\t0\t1\tcount",
        "only in real: only_real old268",
        "only in emulated: only_emu new268",
    ]


def test_bad_line_is_named_by_number(tmp_path: Path) -> None:
    good = _file(tmp_path / "real.txt", [("a", "old268", "1", "ms")])
    bad = tmp_path / "emu.txt"
    bad.write_text("# header\na\told268\t15\t1\t1\t1\tms\nb\told268\t15\t1\tms\n", encoding="utf-8")
    done = _run(good, bad)
    assert done.returncode == 2 and done.stdout == ""
    assert f"{bad} line 3: 5 tab-separated fields, not 7" in done.stderr


def test_agent_guide_copy_is_the_guide() -> None:
    guide = (REPO / "docs" / "AGENTS.md").read_bytes()
    assert len(guide) <= 8192
    assert (REPO / "python" / "libazahar" / "data" / "AGENTS.md").read_bytes() == guide, "run tools/mkpins.py"
