"""Lane p13-app (laz-1300 L0), live: each phase 13 test app hook writes its log line on the current core.

Every case writes its own control.txt into a fresh seed folder (tests/testapp_log.write_control), boots the test app and
reads sdmc:/testapp/log.txt. HOME lines (home_rejected, suspend, restore) never fire on lazpy.3 (no HOME press, no
suspend); the bp, core-1 and watch lines do.
"""
from __future__ import annotations

from pathlib import Path
from typing import List

import pytest

import d_helpers as dh
import testapp_log as tl
from test_threads_live import needs_rev2


@pytest.fixture(autouse=True)
def _source_app() -> None:
    """Every test here needs the source-built test app (phase-14.md D3): the release app has no phase 13 hooks."""
    from conftest import need_source_app
    need_source_app()

pytestmark = pytest.mark.slow


def run_case(host_paths, core, folder: Path, frames: int, **keys: object) -> List[str]:
    """Boot with the given control keys, run ``frames`` frames, return the complete log lines."""
    seed = folder / "seed"
    tl.write_control(seed, **keys)
    with dh.boot(host_paths, folder / "run", seed_dir=seed, core=core) as emu:
        emu.run(frames)
        text = (emu.sd / dh.LOG).read_text(errors="replace")
    return text[: text.rfind("\n") + 1].splitlines()


def hooks_of(lines: List[str]) -> List[str]:
    start = [line for line in lines if line.startswith("start")]
    assert start, "no start line in the log"
    return tl.parse_start(start[0])["hooks"]


def test_no_keys_has_no_hook_lines(host_paths, lazpy_core, workdir):
    needs_rev2(lazpy_core)
    lines = run_case(host_paths, lazpy_core, workdir, 150)
    assert hooks_of(lines) == []
    assert not [l for l in lines if l.startswith(("bp", "watch", "home_rejected", "suspend", "restore"))]


def test_watch_alone_logs_the_store_and_the_read_back(host_paths, lazpy_core, workdir):
    needs_rev2(lazpy_core)
    lines = run_case(host_paths, lazpy_core, workdir, 200, watch=1)
    assert hooks_of(lines) == ["watch"]
    assert "watch f=150 word=c0ffee96" in lines and "watch f=160 word=c0ffee96" in lines
    assert not [l for l in lines if l.startswith("bp")]


def test_bp_alone_logs_the_targets_and_no_core1_lines(host_paths, lazpy_core, workdir):
    needs_rev2(lazpy_core)
    lines = run_case(host_paths, lazpy_core, workdir, 200, bp=1)
    assert hooks_of(lines) == ["bp"]
    assert len([l for l in lines if l.startswith("bp f=120 target=")]) == 1
    assert not [l for l in lines if l.startswith(("bp_core1", "watch"))]


@pytest.mark.parametrize("home", [1, 2])
def test_all_hooks_together(host_paths, lazpy_core, workdir, home):
    needs_rev2(lazpy_core)
    lines = run_case(host_paths, lazpy_core, workdir, 300, home=home, bp=2, watch=1)
    assert hooks_of(lines) == ["home", "bp", "watch"]
    assert len([l for l in lines if l.startswith("bp f=120 target=")]) == 1
    assert [l for l in lines if l.startswith("bp_core1 f=")], "the core-1 thread never logged"
    assert "watch f=150 word=c0ffee96" in lines and "watch f=160 word=c0ffee96" in lines
    assert not [l for l in lines if l.startswith(("home_rejected", "suspend", "restore"))]
