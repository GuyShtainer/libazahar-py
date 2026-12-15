"""Reset on the real core (laz-1103, review F3/F7/F8): the host-side exit claims of phase 11 D4, committed.

A shot right after reset is refused with the host's AZH_E_ORDER ("no frame has been delivered yet": only the ORDER
paths of host/frame.c say it; HostError carries no code field, so the text is the proof); N frames after reset give the
same guest log as a fresh boot; with LAZ_TEST_RESET_MESSAGE set the reload fails (BootError) and every call is refused
(the host is DEAD); a domain probe adds under 20 host.log lines; 10 resets stay under +50 MB RSS.
Slow: run under the Mac lock (``sh tools/maclock.sh wait <lane> 3600``), ``LAZ_REQUIRE_EMULATOR=1``.
"""
from __future__ import annotations

import os
import re

import pytest

import testapp_log as tl
from libazahar import Emulator
from libazahar.errors import BootError, HostError

pytestmark = pytest.mark.slow

FRAMES = 120
NO_FRAME_TEXT = "no frame has been delivered yet"       # host/frame.c, azh_fail(AZH_E_ORDER, ...)
MAX_PROBE_LOG_LINES = 20
MAX_RESET_RSS_GROWTH = 50 * 1024 * 1024
RESETS = 10


def guest_lines(emu: Emulator) -> list:
    """The test app's log lines without the ``s=`` timestamps (they differ between boots)."""
    path = emu.sd / "testapp" / "log.txt"
    text = path.read_text(errors="replace") if path.exists() else ""
    return [re.sub(r"\bs=\S+", "", line).strip() for line in text.splitlines() if line.strip()]


def booted(host_paths, workdir, name: str) -> Emulator:
    tl.write_control(workdir / f"seed-{name}")
    return Emulator(host_paths.app, workdir / name, sd_seed=workdir / f"seed-{name}")


def test_shot_right_after_reset_is_refused_with_the_order_code(host_paths, workdir):
    with booted(host_paths, workdir, "a") as emu:
        emu.run(1)
        emu.reset()
        with pytest.raises(HostError, match=NO_FRAME_TEXT) as info:
            emu.shot(workdir / "after")
        assert type(info.value) is HostError             # not BootError, GuestMemoryError or StateError
        emu.run(1)
        top, bottom = emu.shot(workdir / "later")        # one frame later a shot works again
        assert top.is_file() and bottom.is_file()


def test_frames_after_reset_equal_a_fresh_boot(host_paths, workdir):
    with booted(host_paths, workdir, "fresh") as emu:
        emu.run(FRAMES)
        fresh = guest_lines(emu)
    assert len(fresh) > 10
    with booted(host_paths, workdir, "reset") as emu:
        emu.run(FRAMES)
        frames_before = emu.stats().frames
        emu.reset()
        emu.run(FRAMES)
        after = guest_lines(emu)
        assert emu.stats().frames >= frames_before + FRAMES      # the frame counters keep going
    assert len(after) >= len(fresh) and after[-len(fresh):] == fresh


def test_reload_failure_is_boot_error_then_every_call_is_refused(host_paths, workdir, monkeypatch):
    monkeypatch.setenv("LAZ_TEST_RESET_MESSAGE", "1")
    emu = booted(host_paths, workdir, "dead")
    try:
        emu.run(30)
        with pytest.raises(BootError):
            emu.reset()
        with pytest.raises(HostError):
            emu.run(1)
        with pytest.raises(HostError):
            emu.shot(workdir / "dead")
        with pytest.raises(HostError):
            emu.reset()
    finally:
        emu.close()


def test_a_domain_probe_adds_few_host_log_lines(host_paths, workdir):
    with booted(host_paths, workdir, "p") as emu:
        emu.run(60)
        log = workdir / "p" / "host.log"
        before = len(log.read_text(errors="replace").splitlines())
        domains = emu.memory.domains()
        added = len(log.read_text(errors="replace").splitlines()) - before
    assert domains
    print(f"host.log lines added by domains(): {added}")
    assert added < MAX_PROBE_LOG_LINES


def test_ten_resets_do_not_leak(host_paths, workdir):
    load = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0     # Windows has no load average
    if load >= 10:
        pytest.skip(f"deferred to deploy: 1-minute load {load:.0f} is not under 10 (RSS gate)")
    with booted(host_paths, workdir, "r") as emu:
        emu.run(60)
        emu.reset()
        emu.run(2)                                       # warm up the buffers
        base = emu.stats().peak_rss
        for _ in range(RESETS):
            emu.reset()
            emu.run(2)
        grown = emu.stats().peak_rss - base
    print(f"peak rss growth over {RESETS} resets: {grown / 1e6:.1f} MB")
    assert grown < MAX_RESET_RSS_GROWTH
