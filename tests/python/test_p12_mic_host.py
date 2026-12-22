"""laz-1114 L2 gate: the host serves the microphone, paced by frame count (docs/plans/phase-12.md D4, L2).

Drives build/mic-gate (tests/mic_gate.c, over libazhost) with the test app's mic hook and a ramp feed (sample i is
i mod 32768, 48 kHz): the guest should hear about 87 samples per frame on lazpy.3 (546.25 on lazpy.4), in order, with in-chunk steps of about 1.47
(the core resamples 48000 to 32730 Hz per chunk and drops about 0.3 of a sample each time, so steps are compared inside
a chunk and mod 32768). Two runs are identical. A file load and a raw-state load restart the feed at sample 0. With no
feed the host refuses the interface and nothing is sampled.
"""
from __future__ import annotations

import re
import struct
import subprocess
import sys
from pathlib import Path
from typing import Dict

import pytest

from conftest import _exports, _missing, _optional_inputs

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]


def _run(host_paths, workdir: Path, scenario: str, feed: Path = None) -> str:
    from conftest import need_source_app
    need_source_app()                       # the mic hook is the source-built app's (phase-14.md D3)
    gate = REPO / "build" / ("mic-gate.exe" if sys.platform == "win32" else "mic-gate")
    if not gate.is_file() and "mic_gate" in _optional_inputs():      # clone_check --no-build: nothing may be compiled there
        _missing(gate, "a test helper that needs a compiler: run make " + gate.relative_to(REPO).as_posix(), "mic_gate")
    if not gate.is_file():                  # `make` builds only the host; a machine that built the app has make and cc
        subprocess.run(["make", gate.relative_to(REPO).as_posix()], cwd=REPO, capture_output=True, timeout=600)
    if not gate.is_file():
        pytest.fail(f"{gate} is missing: run make {gate.relative_to(REPO).as_posix()}")
    lib = gate.with_name("libazhost.dll" if sys.platform == "win32" else "libazhost.dylib")
    if lib.is_file() and gate.stat().st_mtime < lib.stat().st_mtime:     # an old gate calls the new library with old structs
        pytest.fail(f"{gate} is older than {lib.name}: run make {gate.relative_to(REPO).as_posix()}")
    folder = workdir / scenario
    (folder / "sys" / "Azahar" / "sdmc" / "testapp").mkdir(parents=True, exist_ok=True)   # mic_gate writes control.txt there
    argv = [str(gate), str(host_paths.app), str(host_paths.core), str(folder), scenario]
    if feed is not None:
        argv.append(str(feed))
    done = subprocess.run(argv, cwd=REPO, capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, f"mic-gate {scenario} exited {done.returncode}: {done.stderr[-600:]}"
    return done.stdout


def _facts(out: str) -> Dict[str, str]:
    return {line.split(" ", 1)[0]: line.split(" ", 1)[1] for line in out.splitlines() if not line.startswith("frame ")}


@pytest.fixture
def ramp(workdir: Path) -> Path:
    path = workdir / "ramp.raw"
    path.write_bytes(b"".join(struct.pack("<h", i % 32768) for i in range(200000)))
    return path


def _mic_rate_bounds(core: Path):
    """Samples per frame the guest hears: lazpy.4 (it exports lazpy_watch; patch 0018) reads 1024 per call, 546.25 a frame
    (USING 12c accepts 542 to 548); lazpy.3 and older read 128, about 87."""
    return (542.0, 548.0) if _exports(core, "lazpy_watch") else (86.0, 88.0)


def test_ramp_rate_slope_and_repeat(host_paths, workdir, ramp):
    first = _run(host_paths, workdir / "a", "ramp", ramp)
    second = _run(host_paths, workdir / "b", "ramp", ramp)
    assert first == second, "two runs must be identical"
    facts = _facts(first)
    per_frame = int(facts["mean_per_frame_x1000"]) / 1000.0
    low, high = _mic_rate_bounds(host_paths.core)
    assert low <= per_frame <= high, f"samples per frame {per_frame}, wanted {low} to {high}"
    steps = re.search(r"mean_step_x1000 (\d+)", facts["steps"])
    assert steps and 1.40 <= int(steps.group(1)) / 1000.0 <= 1.53, facts["steps"]
    # every step is small (mod 32768) but the one resampled pair that straddles the ramp's own 32767 -> 0 wrap, which
    # lands in the middle of two output samples (seen on lazpy.4 at output index 66963: 32765, 24340, 0): at most 2
    jumps = int(re.search(r"jumps (\d+)", facts["steps"]).group(1))
    assert jumps <= 2, f"steps outside a wrap's pair: {facts['steps']}"
    # the host's own count: 128 samples a frame reach the core once it samples (the pacing stays dormant)
    assert re.search(r"state=1 ", facts["final"]) and int(re.search(r"delivered=(\d+)", facts["final"]).group(1)) > 30000


def test_loads_restart_at_sample_zero(host_paths, workdir, ramp):
    facts = _facts(_run(host_paths, workdir, "loads", ramp))
    for tag in ("after_file_load", "after_raw_load"):
        assert facts[tag].startswith("delivered=0 due=0 state=1"), (tag, facts[tag])
    for tag in ("file_load", "raw_load"):
        assert facts[tag].startswith("restarted_at_zero 1"), (tag, facts[tag])
    assert not facts["before_file_load"].startswith("delivered=0")


def test_no_feed_means_no_interface(host_paths, workdir):
    facts = _facts(_run(host_paths, workdir, "nofeed"))
    assert facts["nofeed"] == "delivered=0 due=0 state=0 bytes=0", "the interface must be refused without a feed"
