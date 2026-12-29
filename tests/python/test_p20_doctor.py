"""Phase 20, row U12: ``doctor`` names the process that holds a slot (on Windows by the Restart Manager)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import List

import pytest

from libazahar import _cli, _win_locks

PKG = Path(__file__).resolve().parents[2] / "python"
CHILD = ("import os,sys;sys.path.insert(0,sys.argv[1]);from libazahar import _slots\n"
         "slot=_slots.acquire(10.0);print(os.getpid(),slot.index,flush=True);sys.stdin.read()")


class FailingDll:
    """A Restart Manager whose ``failing`` call answers Windows error 5."""

    def __init__(self, failing: str) -> None:
        self.failing, self.calls = failing, []  # type: str, List[str]

    def __getattr__(self, name: str):
        def call(*args) -> int:
            self.calls.append(name)
            return 5 if name == self.failing else 0
        return call


@pytest.mark.parametrize("failing", ["RmStartSession", "RmGetList"])
def test_a_failing_restart_manager_is_unknown(failing: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dll = FailingDll(failing)
    monkeypatch.setattr(_win_locks, "_load", lambda: dll)
    monkeypatch.setattr(sys, "platform", "win32")
    assert _cli._holder_pid(tmp_path / "slot-0.lock") == "unknown"
    assert ("RmEndSession" in dll.calls) is (failing != "RmStartSession")      # a started session is always ended


def test_doctor_names_the_child_that_holds_a_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform != "win32":
        pytest.skip("needs Windows: the Restart Manager")
    monkeypatch.setenv("LAZ_SLOT_DIR", str(tmp_path / "slots"))
    monkeypatch.setenv("LAZ_MAX_INSTANCES", "1")
    child = subprocess.Popen([sys.executable, "-I", "-c", CHILD, str(PKG)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True, env=dict(os.environ))
    try:
        pid, index = child.stdout.readline().split()           # its own pid: a venv's python.exe is only a launcher
        text, ok = _cli.slot_report()
        assert ok and text.splitlines()[1:] == [f"  slot {index}: pid {pid}"], text
    finally:
        child.stdin.close()
        child.wait(30)


def test_doctor_on_linux_names_the_loader_packages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    """Planted: a loader that cannot be opened. Then the real one is taken for good."""
    monkeypatch.setenv("LAZ_SLOT_DIR", str(tmp_path / "slots"))
    monkeypatch.setenv("LAZ_MVK", str(tmp_path / "libvulkan.so.1"))       # no such file: dlopen refuses it
    monkeypatch.setattr(_cli, "_check_host", lambda: ("host", True))
    monkeypatch.setattr(_cli, "_check_core", lambda: ("core", True))
    monkeypatch.setattr(_cli, "_check_boot", lambda: (["booted"], True, False))
    monkeypatch.setattr(sys, "platform", "linux")
    assert _cli.command_doctor(None) == 1
    out = capsys.readouterr().out
    line = next(text for text in out.splitlines() if text.startswith("vulkan loader:"))
    assert "libvulkan1" in line and "vulkan-loader" in line and line.endswith("[FAIL]") and "software Vulkan" in out
    monkeypatch.setattr(_cli.ctypes, "CDLL", lambda name: None)
    assert _cli.command_doctor(None) == 0
    assert "doctor: ok" in capsys.readouterr().out
