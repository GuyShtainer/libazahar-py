"""Reset on the real core (laz-1103, review F3/F7/F8): the host-side exit claims of phase 11 D4, committed.

A shot right after reset is refused with the host's AZH_E_ORDER ("no frame has been delivered yet": only the ORDER
paths of host/frame.c say it; HostError carries no code field, so the text is the proof); N frames after reset give the
same guest log as a fresh boot; with LAZ_TEST_RESET_MESSAGE set the reload fails (BootError) and every call is refused
(the host is DEAD); a domain probe adds under 20 host.log lines; 10 resets hold under 50 MB more.
Slow: run under the Mac lock (``sh tools/maclock.sh wait <lane> 3600``), ``LAZ_REQUIRE_EMULATOR=1``.
"""
from __future__ import annotations

import re
import sys

import pytest

import d_helpers as dh
import testapp_log as tl
from libazahar import Emulator
from libazahar.errors import BootError, HostError

pytestmark = pytest.mark.slow

FRAMES = 120
NO_FRAME_TEXT = "no frame has been delivered yet"       # host/frame.c, azh_fail(AZH_E_ORDER, ...)
MAX_PROBE_LOG_LINES = 20
MAX_RESET_GROWTH = 50 * 1024 * 1024
RESETS = 10
# Windows reads PEAK memory, which rises once in the first resets and then stays flat (core lazpy.10: flat from the
# 5th to the 40th reset, two runs; core lazpy.12: the rise is within the first 15). The peak can hide a small leak:
# 10 MB a reset was always caught, a planted 6 MB a reset passed once in 6 runs.
WARM_RESETS = 20 if sys.platform == "win32" else 1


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


def test_shot_right_after_a_load_is_refused_and_never_reads_the_old_image(host_paths, workdir):
    """The core may free its last image in a load: reading it killed the worker (signal 11, 2026-12-28)."""
    with booted(host_paths, workdir, "load") as emu:
        emu.run(60)
        emu.save_state(workdir / "st" / "state")
        raw = emu.save_raw_state()
        emu.run(1)
        for name, load in (("file", lambda: emu.load_state(workdir / "st" / "state")),
                           ("raw", lambda: emu.load_raw_state(raw))):
            load()
            with pytest.raises(HostError, match=NO_FRAME_TEXT) as info:
                emu.shot(workdir / name)
            assert type(info.value) is HostError         # a refusal: the worker lives on
            emu.run(1)
            assert all(path.is_file() for path in emu.shot(workdir / f"{name}-later"))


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
    dh.skip_if_rss_is_noisy()
    with booted(host_paths, workdir, "r") as emu:
        emu.run(60)
        for _ in range(WARM_RESETS):                     # warm up the buffers
            emu.reset()
            emu.run(2)
        base = dh.held_memory(emu)
        for _ in range(RESETS):
            emu.reset()
            emu.run(2)
        grown = dh.held_memory(emu) - base
    print(f"memory growth over {RESETS} resets: {grown / 1e6:.1f} MB")
    assert grown < MAX_RESET_GROWTH
