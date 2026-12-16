"""Phase 13 lane LV, emulator tier: one real live session with the test app's ``bp=1`` control file: start, break at
``bp_target``, a ``do`` that stops, ``status`` shows ``stopped``, ``do`` is refused, ``regs`` (pc == bp_target), ``step``
(pc + 4), ``continue`` (no stop), stop; and a stopped holder idle for 30 s uses under 5 percent of one core (exit line
10b, the holder's own CPU time from ``ps``). Needs lane P's Emulator methods (regs, step, breakpoints) and a lazpy.4
core. Slow: run under the Mac lock or on the PC. ``LAZ_TESTAPP`` / ``LAZ_TESTAPP_ELF`` name the build when the worktree
has no build/."""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from libazahar import elf as _elf, live
from test_live_session_live import REPO, cli, note  # noqa: F401  (the real-core fixture)

pytestmark = pytest.mark.slow

IDLE_S = 30
MAX_CPU_RATIO = 0.05


def cpu_seconds(pid: int) -> float:
    """The process's CPU time from ``ps -o time=`` (``[H:]M:SS.cc``)."""
    text = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True, check=True).stdout.strip()
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def test_break_stop_refuse_regs_step_continue_and_an_idle_stopped_holder(cli, seed, tmp_path):
    app = Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    elf = Path(os.environ.get("LAZ_TESTAPP_ELF") or REPO / "build" / "testapp.elf")
    for path in (app, elf):
        if not path.is_file():
            from conftest import _missing
            _missing(path, "the test app: make testapp, or set LAZ_TESTAPP and LAZ_TESTAPP_ELF")
    target = _elf.resolve(_elf.symbols(elf), "bp_target")
    code, ready, _ = cli("live", "start", "d1", app, "--elf", elf, "--sd-seed", seed(bp=1), "--log", "testapp/log.txt")
    assert code == 0 and ready["protocol"] == 6, ready
    try:
        code, reply, _ = cli("live", "break", "d1", "add", "bp_target")
        assert code == 0 and reply["breakpoints"] == [target], reply
        code, reply, _ = cli("live", "do", "d1", "wait 200", "--embed", "none")
        assert code == 0 and reply["stopped_by"] == "breakpoint" and reply["stop"]["reason"] == "breakpoint", reply
        assert reply["frames"] < 200 and reply["stop"]["pc"] == target
        status = live.attach("d1").call("status")
        assert status["stopped"]["pc"] == target and status["stopped"]["reason"] == "breakpoint", status
        stopped = cli("live", "do", "d1", "wait 1", "--embed", "none")
        assert stopped[0] == 2 and "continue or step first" in str(stopped[1]), stopped
        code, regs, _ = cli("live", "regs", "d1")
        assert code == 0 and regs["pc"] == target, regs
        code, stepped, _ = cli("live", "step", "d1", "1")
        assert code == 0 and stepped["stop"]["pc"] == target + 4, stepped
        before = cpu_seconds(ready["pid"])
        time.sleep(IDLE_S)
        spent = cpu_seconds(ready["pid"]) - before
        note(f"stopped holder idle {IDLE_S} s: {spent:.2f} s CPU, ratio {spent / IDLE_S:.4f}, loadavg1 {os.getloadavg()[0]:.1f}")
        assert spent / IDLE_S < MAX_CPU_RATIO
        code, cont, _ = cli("live", "continue", "d1", "60", "--embed", "none")
        assert code == 0 and cont["frames"] == 60 and "stop" not in cont, cont
    finally:
        assert cli("live", "stop", "d1")[0] == 0
