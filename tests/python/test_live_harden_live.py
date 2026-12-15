"""Live-session hardening on the real core (lazpy.3): idle end, a killed worker, ``--fault off`` (lane L4).

Slow: run under the Mac lock (tools/maclock.sh). Facts worth keeping go to stderr and to the file named by
``LAZ_P10_NOTES``. Uses the probe app (``build/testapp-probe.*``)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, List, Tuple

import pytest

import liveproc

from test_live_session import PKG
from test_live_session_live import MAIN, alive, b64, cli, gone_within, note  # noqa: F401  (cli is a fixture)

pytestmark = pytest.mark.slow

SECTION_3_CODES = {0, 2, 3, 10, 11, 12, 13, 14}


def _probe_seed(tmp_path: Path, fault_frame: int = 0) -> Path:
    seed = tmp_path / "pseed"
    (seed / "probe").mkdir(parents=True)
    text = f"fault_frame={fault_frame}\n" if fault_frame else ""
    (seed / "probe" / "control.txt").write_text(text, encoding="utf-8")
    return seed


def _start(cli, probe_app: Tuple[Path, Path], tmp_path: Path, name: str, *extra: Any, fault_frame: int = 0):
    app, elf = probe_app
    return cli("live", "start", name, app, "--elf", elf, "--sd-seed", _probe_seed(tmp_path, fault_frame), *extra)


def _state_of(cli, name: str) -> str:
    _, listing, _ = cli("live", "list")
    return {row["name"]: row["state"] for row in listing["sessions"]}.get(name, "?")


def test_idle_ends_a_real_session_and_leaves_no_process(cli, tmp_path: Path, probe_app: Tuple[Path, Path],
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")           # m8: the idle seam reaches the holder only while testing
    monkeypatch.setenv("LAZ_LIVE_IDLE_S", "5")
    code, ready, _ = _start(cli, probe_app, tmp_path, "idl")
    assert code == 0, ready
    pids = [ready["pid"], ready["worker_pid"]]
    assert cli("live", "do", "idl", "wait 5", "--embed", "none")[0] == 0
    stop, state = time.monotonic() + 20, ""
    while time.monotonic() < stop:
        state = _state_of(cli, "idl")
        if state == "ended:idle":
            break
        time.sleep(1)
    assert state == "ended:idle", state
    assert gone_within(pids, 10), f"pids left: {pids}"


def test_a_worker_killed_mid_do_ends_the_session_crashed(cli, tmp_path: Path, probe_app: Tuple[Path, Path]) -> None:
    code, ready, _ = _start(cli, probe_app, tmp_path, "wk")
    assert code == 0, ready
    pids = [ready["pid"], ready["worker_pid"]]
    do = subprocess.Popen([sys.executable, "-I", "-c", MAIN, "live", "do", "wk", "--b64", b64("wait 30000"),
                           "--embed", "none"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          env=dict(os.environ))
    time.sleep(2)
    assert do.poll() is None, "the do ended before the worker was killed"
    liveproc.kill(ready["worker_pid"])
    out, err = do.communicate(timeout=60)
    assert do.returncode == 13, (do.returncode, out[-600:], err[-600:])
    end = json.loads((Path(ready["session"]) / "end.json").read_text())
    assert end["reason"] == "crashed" and end["exit_code"] == 13, end
    assert gone_within(pids, 10), f"pids left: {pids}"


def test_fault_off_lets_a_fault_pass(cli, tmp_path: Path, probe_app: Tuple[Path, Path]) -> None:
    code, ready, _ = _start(cli, probe_app, tmp_path, "fo", "--fault", "off", fault_frame=80)
    assert code == 0 and ready["fault"] is False, ready
    code, did, wall = cli("live", "do", "fo", "--b64", b64("wait 200"), "--embed", "none")
    state = _state_of(cli, "fo")
    note(f"fault-off: exit={code} stopped_by={did.get('stopped_by')} frames={did.get('frames')} "
         f"frame_total={did.get('frame_total')} fault={did.get('fault')} end={(did.get('end') or {}).get('reason')} "
         f"state_after={state} wall={wall:.1f}s")
    assert isinstance(did, dict) and did["exit_code"] == code and code in SECTION_3_CODES, did
    pids = [ready["pid"], ready["worker_pid"]]
    cli("live", "stop", "fo")
    assert gone_within(pids, 10), f"pids left: {pids}"
