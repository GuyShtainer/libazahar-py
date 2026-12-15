"""In-memory states on the real core (laz-1104): the raw route equals the file route, refusals, 100 cycles."""
from __future__ import annotations

import hashlib
import os

import pytest

import d_helpers as dh
from libazahar import Emulator, StateError

pytestmark = pytest.mark.slow

FIELDS = ("k", "tx", "ty", "td", "cx", "cy")


def after_load(emu: Emulator, shot_dir) -> dict:
    """60 frames after a load: frame counters, PNG hashes of the last frame, the log lines of those frames."""
    out = {"frame_total_after_load": emu.frame_total}
    result = emu.run(60, shots=[60])
    shot = result.shots[60]
    out["top"] = hashlib.sha256(shot.top.read_bytes()).hexdigest()
    out["bottom"] = hashlib.sha256(shot.bottom.read_bytes()).hexdigest()
    out["frames_run"] = result.frames
    out["frame_total_end"] = emu.frame_total
    lines, _ = dh.log_of(emu)
    last = lines[-1]["v"]
    out["log"] = {row["v"]: tuple(row[k] for k in FIELDS) for row in lines if row["v"] > last - 55}
    return out


def test_raw_route_equals_file_route(host_paths, workdir):
    with Emulator(host_paths.app, workdir / "f") as emu:
        emu.run(100)
        info = emu.save_state(workdir / "st" / "state")
        emu.run(7)                                   # move on, so the load has something to undo
        emu.load_state(workdir / "st" / "state")
        file_route = after_load(emu, workdir)
    with Emulator(host_paths.app, workdir / "r") as emu:
        emu.run(100)
        raw = emu.save_raw_state()
        assert isinstance(raw, bytes) and raw[:4] == b"AZRS" and len(raw) > 1000
        emu.run(7)
        emu.load_raw_state(raw)
        raw_route = after_load(emu, workdir)
    assert file_route["frame_total_after_load"] == info.frame_total
    print(f"raw state {len(raw)} bytes; file route {file_route['frame_total_end']} frames, raw route "
          f"{raw_route['frame_total_end']}")
    assert raw_route == file_route
    assert len(raw_route["log"]) >= 50


def test_raw_refusals_leave_the_guest_running(host_paths, workdir, monkeypatch):
    monkeypatch.delenv("LAZ_STATE_ANY_APP", raising=False)
    with Emulator(host_paths.app, workdir / "a") as emu:
        emu.run(50)
        raw = emu.save_raw_state()
        for bad in (raw[:-1], raw[:20], b"junk" * 50, raw[:104]):
            with pytest.raises(StateError):
                emu.load_raw_state(bad)
        emu.run(5)                                   # still alive after every refusal
        emu.load_raw_state(raw)
        emu.run(5)
    other = workdir / "other.3dsx"
    other.write_bytes(host_paths.app.read_bytes() + b"\x00")
    with Emulator(other, workdir / "b") as emu:
        emu.run(20)
        with pytest.raises(StateError, match="another app"):
            emu.load_raw_state(raw)
        emu.run(5)


def test_raw_cycles_do_not_leak(host_paths, workdir):
    load = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0   # Windows has no load average
    if load >= 10:
        pytest.skip(f"deferred to deploy: 1-minute load {load:.0f} is not under 10 (RSS gate)")
    with Emulator(host_paths.app, workdir / "c") as emu:
        emu.run(60)
        # Warm up until the peak RSS holds still for 3 cycles (at most 30). The core grows its own memory over the
        # first 2 to 10 loads (laz-1100 probe: 531 -> 1476 MB, then flat for 100 cycles), so one warm-up cycle
        # counted that one-time step as a leak. A real per-cycle leak never settles, and the 100 cycles then fail.
        settled, last = 0, 0
        for _ in range(30):
            emu.load_raw_state(emu.save_raw_state())
            peak = emu.stats().peak_rss
            settled = settled + 1 if peak == last else 0
            last = peak
            if settled >= 3:
                break
        base = emu.stats().peak_rss
        for _ in range(100):
            emu.load_raw_state(emu.save_raw_state())
        grown = emu.stats().peak_rss - base
    print(f"peak rss growth over 100 raw cycles: {grown / 1e6:.1f} MB")
    assert grown < 20 * 1024 * 1024
