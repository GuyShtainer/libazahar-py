"""Lane p11-motion part 2 (laz-1105) on the emulator: ``Emulator(motion=True)`` with a held ``Motion``.

The test app's opt-in ``motion`` hook logs the guest's raw accel and gyro every 10 frames (libctru order: the app's
gx, gy, gz follow the input's x, z, y). Accel is gated exactly (milli-g * 512 / 1000). Gyro is gated by sign and
non-zero only: the core scales it by wall-clock frame time, so an unpaced run sees 0.01 to 0.09 of the nominal value
(L5a finding 2). The band is measured once with a 16 ms per-frame pace and written to ``motion-band.txt`` in the run
folder, not gated (the scale pin is item 1115).
"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path
from typing import Dict, List

import pytest

import testapp_log
from libazahar import Emulator, Motion, _cli
from libazahar.inputs import Buttons


@pytest.fixture(autouse=True)
def _source_app() -> None:
    """Every test here needs the source-built test app (phase-14.md D3): the release app has no motion rows."""
    from conftest import need_source_app
    need_source_app()

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
TILT = Motion(500, -250, -750, 20000, -30000, 40000)     # mg, mg, mg, mdps, mdps, mdps
ACCEL = (256, -128, -384)                                # TILT's accel * 512 / 1000
NEUTRAL_ACCEL = (0, 0, -512)
FRAMES = 70
SETTLED = 20                                             # the hook rows from this frame on are steady
ROW = re.compile(r"^motion f=(\d+) ax=(-?\d+) ay=(-?\d+) az=(-?\d+) gx=(-?\d+) gy=(-?\d+) gz=(-?\d+)$")


@pytest.fixture
def folder(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A fresh folder under ``$LAZ_P11_RUN_DIR`` (the lane's run folder), else a pytest temp folder."""
    env = os.environ.get("LAZ_P11_RUN_DIR")
    base = Path(env) if env else tmp_path_factory.mktemp("p11-motion")
    path = base / re.sub(r"[^A-Za-z0-9_.-]", "_", request.node.name)
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)


def motion_rows(host_paths, folder: Path, frames: int = FRAMES, inputs=(), paced_ms: float = 0.0, **kwargs) -> List[Dict[str, int]]:
    """Boot the test app with its motion hook, run, return the hook's rows as dicts (f, ax..gz)."""
    seed = folder / "seed"
    testapp_log.write_control(seed, motion=1)
    with Emulator(host_paths.app, folder / "work", sd_seed=seed, core=host_paths.core, **kwargs) as emu:
        if paced_ms:
            for frame in range(1, frames + 1):
                began = time.monotonic()
                emu.run(1, inputs=list(inputs) if frame == 1 else ())
                time.sleep(max(0.0, paced_ms / 1000.0 - (time.monotonic() - began)))
        else:
            emu.run(frames, inputs=list(inputs))
        lines = (emu.sd / "testapp" / "log.txt").read_text(errors="replace").splitlines()
    rows = []
    for line in lines:
        match = ROW.match(line)
        if match:
            rows.append(dict(zip(("f", "ax", "ay", "az", "gx", "gy", "gz"), map(int, match.groups()))))
    return rows


def settled(rows: List[Dict[str, int]]) -> List[Dict[str, int]]:
    steady = [row for row in rows if row["f"] >= SETTLED]
    assert len(steady) >= 4, f"only {len(steady)} steady motion rows in {rows}"
    return steady


def test_held_motion_accel_exact_gyro_by_sign(host_paths, folder):
    rows = settled(motion_rows(host_paths, folder, inputs=[(1, TILT)], motion=True))
    assert {(row["ax"], row["ay"], row["az"]) for row in rows} == {ACCEL}
    # input gyro (20, -30, 40) dps: the app's gx follows x (+), gy follows z (+), gz follows y (-)
    assert all(row["gx"] > 0 and row["gy"] > 0 and row["gz"] < 0 for row in rows), rows


def test_opposite_gyro_gives_opposite_signs(host_paths, folder):
    rows = settled(motion_rows(host_paths, folder, inputs=[(1, Motion(0, 0, -1000, -20000, 30000, -40000))], motion=True))
    assert all(row["gx"] < 0 and row["gy"] < 0 and row["gz"] > 0 for row in rows), rows


def test_without_the_motion_argument_the_core_keeps_its_own_motion(host_paths, folder):
    rows = settled(motion_rows(host_paths, folder, inputs=[(1, TILT)]))
    assert {(row["ax"], row["ay"], row["az"]) for row in rows} != {ACCEL}


def test_a_nine_field_script_still_runs_and_motion_stays_neutral(host_paths, folder):
    script = folder / "in.txt"
    script.write_text("5 0x1 0 0 0 0 0 100 -200\n30 0 0 0 0 0 0 0 0\n")
    pairs = _cli.parse_script(script)
    assert (5, Buttons.A) in pairs
    rows = settled(motion_rows(host_paths, folder, inputs=pairs, motion=True))
    assert {(row["ax"], row["ay"], row["az"]) for row in rows} == {NEUTRAL_ACCEL}
    assert all(row["gx"] == row["gy"] == row["gz"] == 0 for row in rows)


def test_a_fifteen_field_script_reaches_the_guest(host_paths, folder):
    script = folder / "in.txt"
    script.write_text("1 0 0 0 0 0 0 0 0 500 -250 -750 20000 -30000 40000\n")
    rows = settled(motion_rows(host_paths, folder, inputs=_cli.parse_script(script), motion=True))
    assert {(row["ax"], row["ay"], row["az"]) for row in rows} == {ACCEL}


def test_paced_gyro_band_is_measured(host_paths, folder):
    """16 ms per frame: record the ratio of the guest's gyro to the 60 Hz nominal (dps * 14.375). Not a gate."""
    rows = settled(motion_rows(host_paths, folder, inputs=[(1, TILT)], paced_ms=16.0, motion=True))
    nominal = {"gx": 20 * 14.375, "gy": 40 * 14.375, "gz": 30 * 14.375}
    ratios = {key: [round(abs(row[key]) / want, 2) for row in rows] for key, want in nominal.items()}
    report = folder.parent / "motion-band.txt"           # the run folder, or the temp folder when it is unset
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(f"paced 16 ms per frame, ratios of guest gyro to nominal (dps*14.375) per steady row\n{ratios}\n"
                      f"rows={rows}\n")
    assert all(row["gx"] > 0 and row["gy"] > 0 and row["gz"] < 0 for row in rows)
