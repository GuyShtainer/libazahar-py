"""Phase 11 exit gate 4: a default test-app run must not change (docs/plans/phase-11.md section 1).

One default run: the test app on the host and core under test, init ticks seed 0, the inputs of test_determinism,
600 frames, screenshots at frames 300 and 600. The test app's log lines (minus their time fields) and the sha256 of
each PNG are compared with tests/data/p11-golden.json, which was recorded from the phase 10 build and test app.
LAZ_P11_GOLDEN_RECORD=1 writes the JSON instead of comparing. LAZ_P11_GOLDEN_DIR names the folder of the run
(default: the per-test work folder).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Dict, List

import pytest

import d_helpers as dh
from libazahar import Buttons
from test_threads_live import needs_rev2


@pytest.fixture(autouse=True)
def _source_app() -> None:
    """Every test here needs the source-built test app (phase-14.md D3): the release app has no phase 11 log lines the golden holds."""
    from conftest import need_source_app
    need_source_app()

pytestmark = pytest.mark.slow

GOLDEN = Path(__file__).resolve().parents[1] / "data" / "p11-golden.json"
INPUTS = [(40, Buttons.A), (90, Buttons(0)), (150, Buttons.X | Buttons.L), (200, Buttons(0))]   # as test_determinism
FRAMES = 600
SHOTS = (300, 600)
TICKS = "0"
# Time fields dropped from every log line: t is osGetTime, a wall-clock reading that moves with the host's clock
# (test_determinism pins it only through the tick seed; the golden file must not depend on it).
# The JSON was re-recorded 2026-12-15 (laz-1200 L0) with the phase 11 host (main at 7b491db) and the phase 12 test
# app (hooks off): against the phase 11 record only the start line's new hooks= field and the first frame's guest
# tick field s= differ (tests/golden_diff.py checks this field by field). The guest tick depends on the test app's own
# code (new hook checks shift it by a few ticks), so the baseline pairs the host with the app that is built with it.
# The start line's addr_global, addr_heap and size describe the test app's own build, which phase 11 changes on
# purpose (new opt-in hooks move symbols and grow the record), so they are dropped too; mode and the *_at fields stay.
TIME_FIELDS = re.compile(r"\b(?:t|addr_global|addr_heap|size)=\S+")


def default_run(paths, core, folder: Path) -> Dict[str, object]:
    """Run the one default run in ``folder``: the log lines minus time fields and the sha256 of each PNG."""
    with dh.boot(paths, folder, core=core, options={"citra_init_ticks_override": TICKS}) as emu:
        result = emu.run(FRAMES, inputs=INPUTS, shots=list(SHOTS))
        text = (emu.sd / dh.LOG).read_text(errors="replace")
        complete = text[: text.rfind("\n") + 1]
        lines: List[str] = [" ".join(TIME_FIELDS.sub("", line).split()) for line in complete.splitlines() if line.strip()]
        pngs: Dict[str, str] = {}
        for frame in SHOTS:
            shot = result.shots[frame]
            pngs[f"{frame}-top"] = hashlib.sha256(Path(shot.top).read_bytes()).hexdigest()
            pngs[f"{frame}-bottom"] = hashlib.sha256(Path(shot.bottom).read_bytes()).hexdigest()
    return {"frames": FRAMES, "shots": list(SHOTS), "ticks": TICKS, "log": lines, "png_sha256": pngs}


def test_default_run_matches_golden(host_paths, lazpy_core, workdir):
    needs_rev2(lazpy_core)
    base = Path(os.environ["LAZ_P11_GOLDEN_DIR"]) if os.environ.get("LAZ_P11_GOLDEN_DIR") else workdir
    got = default_run(host_paths, lazpy_core, base / "golden-run")
    assert got["log"], "the test app wrote no log lines"
    if os.environ.get("LAZ_P11_GOLDEN_RECORD") == "1":
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(json.dumps(got, indent=1, sort_keys=True) + "\n")
        return
    want = json.loads(GOLDEN.read_text())
    assert got["png_sha256"] == want["png_sha256"], "a screenshot differs from the golden digests"
    assert got["log"] == want["log"], "the test app log differs from the golden log"
    assert got == want
