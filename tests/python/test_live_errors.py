"""Crash, stall and long-batch behaviour against a live worker (signals go only to our own worker's pid)."""
from __future__ import annotations

import os
import sys
import threading
import time

import pytest

import d_helpers as dh
from libazahar import HostCrashed, HostTimeout
from proc_helpers import CRASH_SIGNAL, WIN, hard_kill, pid_alive, suspend

pytestmark = pytest.mark.slow


def test_sigsegv_raises_host_crashed_fast(host_paths, workdir):
    with dh.boot(host_paths, workdir) as emu:
        killed = []

        def hit() -> None:
            killed.append(time.monotonic())
            if WIN:                     # no signals: the hard kill (exit code 1) is the crash twin
                hard_kill(emu.pid)
            else:
                os.kill(emu.pid, CRASH_SIGNAL)   # not SIGSEGV: no crash report

        timer = threading.Timer(3.0, hit)
        timer.start()
        try:
            with pytest.raises(HostCrashed) as caught:
                emu.run(10_000_000)
        finally:
            timer.cancel()
        delay = time.monotonic() - killed[0]
        print(f"SIGSEGV: kill to raise {delay:.3f} s", file=sys.stderr)
        if WIN:
            assert caught.value.signal is None and caught.value.returncode == 1
        else:
            assert caught.value.signal == CRASH_SIGNAL
        assert delay < 1.0 and emu.closed


def test_crash_error_names_the_log_and_the_newest_shot(host_paths, workdir):
    with dh.boot(host_paths, workdir) as emu:
        emu.run(120)
        taken = emu.shot(emu.workdir / "shots" / "evidence")
        killer = threading.Timer(1.5, lambda: hard_kill(emu.pid))
        killer.start()
        try:
            with pytest.raises(HostCrashed) as caught:
                emu.run(10_000_000)
        finally:
            killer.cancel()
        error = caught.value
        assert error.workdir == emu.workdir and error.log_path == emu.workdir / "host.log"
        assert "host.log" in str(error) and any(p.name in str(error) for p in taken)    # the pair; any file system


def test_sigstop_raises_host_timeout(host_paths, workdir):
    with dh.boot(host_paths, workdir) as emu:
        emu.run(300)
        pid = emu.pid
        stopped = []

        def hit() -> None:
            stopped.append(time.monotonic())
            suspend(pid)

        timer = threading.Timer(2.0, hit)
        timer.start()
        try:
            with pytest.raises(HostTimeout):
                emu.run(10_000_000, timeout=3)
        finally:
            timer.cancel()
        delay = time.monotonic() - stopped[0]
        print(f"SIGSTOP: stop to raise {delay:.2f} s", file=sys.stderr)
        assert 2.8 <= delay <= 6.0
        assert not pid_alive(pid)


def test_long_batch(host_paths, workdir):
    with dh.boot(host_paths, workdir) as emu:
        result = emu.run(200_000)
        print(f"long batch: {result.frames} frames in {result.wall_s:.1f} s", file=sys.stderr)
        assert result.stopped_by == "frames" and result.frames == 200_000
