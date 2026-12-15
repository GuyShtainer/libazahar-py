"""Phase 11 L4 on the real core: ``drag`` reaches the test app's touch reads at both end points, ``until`` stops on a
test app log line. Slow: run under the Mac lock. ``LAZ_TESTAPP`` names the test app when the worktree has no build/."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

import testapp_log
from libazahar import live

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lazpy3_core: Path, seed):
    app = Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    if not app.is_file():
        pytest.skip(f"missing {app}")
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    monkeypatch.setenv("LAZ_CORE", str(lazpy3_core))
    for key in ("LAZ_LIVE_TESTING", "LAZ_LIVE_HOLDER_SNIPPET"):
        monkeypatch.delenv(key, raising=False)
    started = live.start("p11", app, sd_seed=seed(ready_at=100), log="testapp/log.txt")
    yield started, tmp_path
    try:
        started.stop()
    except Exception:                                   # the session may be gone already
        pass


def _rows(session_obj, tmp_path: Path):
    copied = tmp_path / "log.txt"
    session_obj.copy_sd("testapp/log.txt", copied)
    rows, _ = testapp_log.parse_log(copied)
    return rows


def _log_lines(session_obj, tmp_path: Path):
    copied = tmp_path / "log-lines.txt"
    session_obj.copy_sd("testapp/log.txt", copied)
    return copied.read_text().splitlines()


def test_drag_reaches_both_end_points(session) -> None:
    s, tmp_path = session
    s.do("wait 30")
    done = s.do("drag 20 30 220 200 10; wait 5", no_shot=True)
    assert done.frames == 17 and done.exit_code == 0
    touched = [(r["tx"], r["ty"]) for r in _rows(s, tmp_path) if r["td"] == 1]
    assert touched[0] == (20, 30) and touched[-1] == (220, 200), touched
    assert len(touched) == 11 and [t[0] for t in touched] == sorted(t[0] for t in touched)


def test_until_stops_on_a_test_app_log_line(session) -> None:
    s, tmp_path = session
    done = s.do("until testapp/log.txt ready f= 600", no_shot=True)
    assert done.stopped_by == "sd_text" and 100 <= done.frames < 200, done
    assert any(line.startswith("ready f=") for line in _log_lines(s, tmp_path))
