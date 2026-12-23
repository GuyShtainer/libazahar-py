"""Shared helpers of the integration tests: boot with a seed, read the test app's log, batch offsets."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Tuple, Union

import pytest

import checks_c as cc
import testapp_log as tl
from libazahar import Emulator, RunResult

REPO = Path(__file__).resolve().parents[2]
LOG = "testapp/log.txt"


def boot(paths, workdir: Path, seed_dir: Optional[Path] = None, **kwargs) -> Emulator:
    """An Emulator on the test app in ``workdir``."""
    return Emulator(paths.app, workdir, sd_seed=seed_dir, **kwargs)


def vmmap_held(summary: str) -> int:
    """Bytes a macOS process holds, from ``vmmap --summary``: allocated malloc bytes plus mapped graphics memory.
    Freed blocks that malloc keeps ("Malloc Large (empty)", about 1 GB here) are not counted."""
    units = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}

    def size(text: str) -> int:
        return round(float(text[:-1]) * units[text[-1]]) if text[-1] in units else int(text)

    # the region rows also say "see MALLOC ZONE table below", so the zone table starts at the line that begins with it
    regions, _, zones = summary.partition("\nMALLOC ZONE ")
    rows = [line.split() for line in zones.splitlines()]
    total = [row for row in rows if row[:1] == ["TOTAL"]] or [row for row in rows if row and row[0].startswith("DefaultMallocZone")]
    if not total:
        raise ValueError(f"no malloc zone table in the vmmap summary: {summary[-400:]!r}")
    graphics = sum(size(line.split()[2]) for line in regions.splitlines() if line.startswith("IOAccelerator (graphics)"))
    return size(total[0][6]) + graphics        # columns: name, virtual, resident, dirty, swapped, count, allocated


def held_memory(emu: Emulator) -> int:
    """Bytes the worker holds, for leak tests. macOS: what it allocated, because its resident memory follows how much
    the system swaps out (peak RSS grew 403 MB with the allocated bytes unchanged, 2026-12-23). Elsewhere: peak RSS."""
    if sys.platform != "darwin":
        return emu.stats().peak_rss
    done = subprocess.run(["/usr/bin/vmmap", "--summary", str(emu.pid)], capture_output=True, text=True, timeout=120, check=True)
    return vmmap_held(done.stdout)


def skip_if_rss_is_noisy() -> None:
    """Peak RSS (every system but macOS, see held_memory) means nothing on a busy machine."""
    load = os.getloadavg()[0] if sys.platform != "darwin" and hasattr(os, "getloadavg") else 0.0
    if load >= 10:
        pytest.skip(f"deferred to deploy: 1-minute load {load:.0f} is not under 10 (RSS gate)")


def log_of(emu: Emulator) -> Tuple[list, list]:
    """(frame lines, event lines) of the test app's log in the emulator's SD folder."""
    path = emu.sd / LOG
    return tl.parse_log(path) if path.exists() else ([], [])


def run_batches(emu: Emulator, sizes: Iterable[int], first_inputs=(), first_shots=(), **first_kwargs) -> Tuple[
        List[RunResult], List[int], int]:
    """Run batches of the given sizes (inputs and shots only in the first); returns (results, c per batch, c_min).
    c = the batch's last absolute frame minus the v of the log's last frame line after it (phase-c.md)."""
    results: List[RunResult] = []
    summaries, last_lines = [], {}
    for index, size in enumerate(sizes, start=1):
        if index == 1:
            result = emu.run(size, inputs=first_inputs, shots=first_shots, **first_kwargs)
        else:
            result = emu.run(size)
        results.append(result)
        frames, _ = log_of(emu)
        summaries.append({"last": result.last_frame})
        if frames:
            last_lines[index] = frames[-1]
    offsets = cc.boot_offsets(summaries, last_lines)
    return results, offsets, (min(offsets) if offsets else 0)


def markers_ok(top: Union[str, Path], bottom: Union[str, Path]) -> str:
    """Run check_testapp's marker check on two PNGs; returns its output line."""
    done = subprocess.run([sys.executable, "-I", str(REPO / "tests" / "check_testapp.py"), "markers", "--top", str(top),
                           "--bottom", str(bottom), "--mode", "2d"], capture_output=True, text=True, check=False)
    return done.stdout.strip() + done.stderr.strip()
