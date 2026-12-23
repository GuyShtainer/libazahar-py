"""In-memory states on the real core (laz-1104): the raw route equals the file route, refusals, 100 cycles."""
from __future__ import annotations

import hashlib
import statistics
import sys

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
    dh.skip_if_rss_is_noisy()
    with Emulator(host_paths.app, workdir / "c") as emu:
        emu.run(60)
        # Warm up until the held memory holds still for 3 cycles (at most 30). The core grows its own memory over the
        # first 2 to 10 loads (laz-1100 probe: 531 -> 1476 MB, then flat for 100 cycles), so one warm-up cycle
        # counted that one-time step as a leak. A real per-cycle leak never settles, and the 100 cycles then fail.
        settled, last = 0, 0
        for _ in range(30):
            emu.load_raw_state(emu.save_raw_state())
            peak = dh.held_memory(emu)
            settled = settled + 1 if peak == last else 0
            last = peak
            if settled >= 3:
                break
        # Five blocks of 20 cycles, and the median block counts: a leak grows in every block, while a buffer the system
        # takes or gives back once (49 MB given back, 2026-12-23) moves one block only. Off macOS the number is a peak,
        # which never falls and may start to rise late, so there the whole growth counts.
        marks = [dh.held_memory(emu)]
        for _ in range(5):
            for _ in range(20):
                emu.load_raw_state(emu.save_raw_state())
            marks.append(dh.held_memory(emu))
    blocks = [after - before for before, after in zip(marks, marks[1:])]
    grown = 5 * statistics.median(blocks) if sys.platform == "darwin" else marks[-1] - marks[0]
    print(f"memory growth over 100 raw cycles: {grown / 1e6:.1f} MB (blocks of 20: {[round(b / 1e6, 1) for b in blocks]})")
    assert grown < 20 * 1024 * 1024
