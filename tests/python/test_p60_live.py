"""Phase 60, rows A4 and A5, one boot of the test app with ``log_runs=False``: the caller's buffers and the log of a
real run, then 1,800 paced frames at the console's speed. A5 needs a quiet machine."""
from __future__ import annotations

import re
import sys
import time

import pytest

import d_helpers as dh

pytestmark = pytest.mark.slow

FIRST, LONG = 120, 1800
FRAME_S = 4481136 / 268111856
# how late a sleep woke at the 99th percentile (1,000 waits of one frame, plan step V1), plus a fixed margin
# darwin: V1 on an Apple silicon Mac, 2026-12-31
SLEEP_P99_S = {"win32": 0.0159, "linux": 0.0002, "darwin": 0.0083}
MARGIN_S = 0.010


def test_a4_a5_pixels_log_and_speed_of_one_boot(host_paths, workdir):
    wrong = []                      # collected: A4 failing must not hide A5
    top, bottom = bytearray(400 * 240 * 4), bytearray(320 * 240 * 4)
    log = workdir / "a" / "host.log"
    with dh.boot(host_paths, workdir / "a", log_runs=False) as emu:
        first = emu.frame_total
        assert "batch frames=" not in log.read_text(errors="replace")      # else the boot's own batches need a count
        seen = []
        for frame in emu.paced(FIRST):
            emu.screens(out=(top, bottom))
            seen.append(frame)
        if seen != list(range(first + 1, first + FIRST + 1)):
            wrong.append(f"A4 frames given: {seen[:3]}..{seen[-3:]}")
        same = tuple(bytes(screen) for screen in emu.screens())
        if (bytes(top), bytes(bottom)) != same or not any(top):
            wrong.append("A4: the buffers are not the frame's screens")
        stopped = emu.run(600, debug_text=f"f={emu.frame_total + 40} ")
        assert stopped.stopped_by == "debug_text" and 0 < stopped.frames < 600, stopped

        loop = emu.paced(LONG)
        times = []
        for frame in loop:
            emu.screens(out=(top, bottom))
            times.append(time.perf_counter())
        total = emu.frame_total
        assert len(times) == LONG, loop.result
        took, due = times[-1] - times[0], (LONG - 1) * FRAME_S
        allowed = SLEEP_P99_S[sys.platform] + MARGIN_S
        print(f"\nA5 took {took:.4f} s, due {due:.4f} s, off {(took - due) * 1e3:+.2f} ms (allowed "
              f"{allowed * 1e3:.1f}), lost {loop.lost:.3f}, waits_missed {loop.waits_missed}")
        if abs(took - due) > allowed or loop.lost != 0:
            wrong.append(f"A5: off by {(took - due) * 1e3:.2f} ms, lost {loop.lost:.3f}")

    text = log.read_text(errors="replace")
    batches = [line for line in text.splitlines() if "batch frames=" in line]
    sums = [line for line in text.splitlines() if "runs not logged:" in line]
    print(*batches[:3], *sums, sep="\n")
    if len(batches) != 1 or "stop=debug_text" not in batches[0]:
        wrong.append(f"A4: {len(batches)} batch lines, want the stopped one only: {batches[:3]}")
    found = re.fullmatch(r"\[info\] runs not logged: n=(\d+) frames=(\d+) wall_ms=(\d+\.\d{3})", sums[0]) if sums else None
    ran = FIRST + LONG                  # what this test ran, less the stopped batch
    if len(sums) != 1 or found is None or (int(found[1]), int(found[2])) != (ran, ran):
        wrong.append(f"A4: the sum line should count {ran} batches of one frame: {sums}")
    if total != first + ran + stopped.frames:
        wrong.append(f"A4: frame_total {total} is not {first} + {ran} + {stopped.frames}")
    assert not wrong, "\n".join(wrong)
