"""Live sessions on the real core (lazpy.3), driven only through ``python -m libazahar live`` subprocesses.

Slow: run under the Mac lock (tools/maclock.sh). Numbers (the log-to-session-frame offset and the wall times) go to
stderr and to runs/p10/ when LAZ_P10_NOTES names a file."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

import liveproc

import testapp_log
from libazahar import images
from test_live_session import PKG

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
MAIN = f"import sys;sys.path.insert(0,{str(PKG)!r});from libazahar._cli import main;sys.exit(main(sys.argv[1:]))"
# The testapp's log line f=N is the guest's frame counter. Session frame S (the S-th frame run after start) is the
# log line with f = S + LOG_OFFSET. Measured once on lazpy.3 (see the report); a change here is a real change in what
# "frame 31" means and must be explained, not tuned.
LOG_OFFSET = 0
A_BIT = 0x1


def note(text: str) -> None:
    print(text, file=sys.stderr)
    target = os.environ.get("LAZ_P10_NOTES")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")


@pytest.fixture
def cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lazpy3_core: Path):
    """``cli(*args) -> (exit code, JSON, wall seconds)`` on a private live root and the lazpy.3 core."""
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    monkeypatch.setenv("LAZ_CORE", str(lazpy3_core))
    monkeypatch.delenv("LAZ_LIVE_TESTING", raising=False)
    monkeypatch.delenv("LAZ_LIVE_HOLDER_SNIPPET", raising=False)

    def run(*args: Any) -> Tuple[int, Any, float]:
        began = time.monotonic()
        done = subprocess.run([sys.executable, "-I", "-c", MAIN, *map(str, args)], capture_output=True, text=True,
                              timeout=600, env=dict(os.environ))
        wall = time.monotonic() - began
        try:
            return done.returncode, json.loads(done.stdout), wall
        except ValueError:
            pytest.fail(f"not JSON (exit {done.returncode}): {done.stdout[-500:]} {done.stderr[-1500:]}")

    yield run
    _, listing, _ = run("live", "list")
    for row in listing["sessions"]:
        if row["state"] in ("alive", "booting") and row["pid"]:
            try:
                liveproc.kill(row["pid"])
            except OSError:
                pass


def alive(pid: int) -> bool:
    return liveproc.alive(pid)


def gone_within(pids: List[int], seconds: float = 5.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if not any(alive(p) for p in pids):
            return True
        time.sleep(0.1)
    return not any(alive(p) for p in pids)


def b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def frame_rows(path: Path) -> Dict[int, Dict[str, int]]:
    rows, _ = testapp_log.parse_log(path)
    return {row["f"]: row for row in rows}


def test_testapp_session(cli, seed, tmp_path: Path) -> None:
    app = REPO / "build" / "testapp.3dsx"
    if not app.is_file():
        pytest.skip(f"missing {app}")
    folder = seed(marker=1)
    override = tmp_path / "control-override.txt"
    override.write_text("# override\nmarker=2\n")
    code, ready, wall_start = cli("live", "start", "t1", app, "--sd-seed", folder, "--sd-file",
                                  f"{override}=testapp/control.txt", "--log", "testapp/log.txt")
    assert code == 0 and ready["exact"] is True, ready
    note(f"p10 start wall_s={wall_start:.2f} core={ready['core']}")
    pids = [ready["pid"], ready["worker_pid"]]

    # 2: one do, exact frame of the press
    code, first, wall_do = cli("live", "do", "t1", "--b64", b64("wait 30; press A 6; wait 10"))
    assert code == 0 and first["frames"] == 47, first
    note(f"p10 do(47 frames) wall_s={wall_do:.2f} reported_wall_s={first['wall_s']}")
    sizes = []
    for shot in first["shots"]:
        sizes.append((testapp_log.read_png(Path(shot["top"]))[:2], testapp_log.read_png(Path(shot["bottom"]))[:2]))
    assert sizes and all(s == ((400, 240), (320, 240)) for s in sizes), sizes
    copied = tmp_path / "log.txt"
    code, _, _ = cli("live", "copy-sd", "t1", "testapp/log.txt", copied)
    assert code == 0 and copied.stat().st_size > 0
    rows = frame_rows(copied)
    first_a = min(f for f, r in rows.items() if r["k"] & A_BIT)
    note(f"p10 offset: first log frame with A is f={first_a}, session frame 31, so LOG_OFFSET={first_a - 31}")
    assert rows[31 + LOG_OFFSET]["k"] & A_BIT, f"A is not on session frame 31 (f={31 + LOG_OFFSET}); first A at f={first_a}"
    assert not rows[30 + LOG_OFFSET]["k"] & A_BIT
    assert not rows[31 + 6 + LOG_OFFSET]["k"] & A_BIT and rows[30 + 6 + LOG_OFFSET]["k"] & A_BIT
    assert first["log"] or first["log_more"], "the testapp log gave no sd: lines"

    # 3: touch on the frames D7 predicts (48..51)
    code, second, _ = cli("live", "do", "t1", "--b64", b64("touch 160 120 4; wait 6"), "--embed", "none")
    assert code == 0 and second["frames"] == 11, second
    cli("live", "copy-sd", "t1", "testapp/log.txt", copied)
    rows = frame_rows(copied)
    for session_frame in range(48, 52):
        r = rows[session_frame + LOG_OFFSET]
        assert (r["td"], r["tx"], r["ty"]) == (1, 160, 120), (session_frame, r)
    for session_frame in (47, 52):
        assert rows[session_frame + LOG_OFFSET]["td"] == 0, session_frame

    # 4: save, run, load, run: the same picture
    path = tmp_path / "st1"
    code, refused, _ = cli("live", "save-state", "t1", Path(__file__) / "st1", "--embed", "none")      # the step fails, the session lives
    assert code == 13 and refused["error"]["class"] == "StateError", refused
    code, saved, _ = cli("live", "save-state", "t1", path, "--embed", "none")
    assert code == 0, saved
    code, run_x, _ = cli("live", "do", "t1", "--b64", b64("wait 5"), "--embed", "none")
    code2, loaded, _ = cli("live", "load-state", "t1", path, "--embed", "none")
    code3, run_y, _ = cli("live", "do", "t1", "--b64", b64("wait 4"), "--embed", "none")   # load-state shows frame 1
    assert (code, code2, code3) == (0, 0, 0), (run_x, loaded, run_y)
    for side in ("top", "bottom"):
        diff = images.compare(run_x["shots"][-1][side], run_y["shots"][-1][side], max_delta=0)
        assert diff.within and diff.pixels == 0, f"{side} differs after load-state: {diff}"

    # 5, 6: the log copy, then stop
    code, copy, _ = cli("live", "copy-sd", "t1", "testapp/log.txt", tmp_path / "again.txt")
    assert code == 0 and copy["bytes"] > 0
    code, stopped, _ = cli("live", "stop", "t1")
    assert code == 0 and stopped["end"]["reason"] == "stopped"
    assert gone_within(pids), f"holder or worker still running: {pids}"
    _, listing, _ = cli("live", "list")
    assert all(r["state"] not in ("alive", "booting") for r in listing["sessions"])


def test_probe_fault_ends_session(cli, tmp_path: Path, probe_app: Tuple[Path, Path]) -> None:
    app, elf = probe_app
    seed = tmp_path / "pseed"
    (seed / "probe").mkdir(parents=True)
    (seed / "probe" / "control.txt").write_text("fault_frame=80\n", encoding="utf-8")
    code, ready, _ = cli("live", "start", "f1", app, "--elf", elf, "--sd-seed", seed)
    assert code == 0, ready
    pids = [ready["pid"], ready["worker_pid"]]
    code, did, _ = cli("live", "do", "f1", "--b64", b64("wait 200"))
    assert code == 11 and did["exit_code"] == 11, did
    assert did["fault"]["addr"] == 4 and did["fault"]["kind"] == "store", did["fault"]
    end = json.loads((Path(ready["session"]) / "end.json").read_text())
    assert end["reason"] == "fault" and end["fault"]["addr"] == 4 and end["shots"], end
    code, again, _ = cli("live", "do", "f1", "wait 1")
    assert code == 14 and again["end"]["reason"] == "fault", again
    assert gone_within(pids), f"pids left: {pids}"
