"""Phase 15 lane combo15, test 7 (emulator tier): one live session on the probe app. The ``combo`` step puts touch, circle
pad, C-stick and keys down on one frame and lets go together, in the batch (7a) and when it ends its ``do`` (7b, the
``trailing`` path). The guest's own log ring (``g_probe_ring``, three reads per frame) is the witness, read with 17 peeks
between two ``do`` calls. Slow: run under the Mac lock or on the PC. The probe app is ``build/testapp-probe.*``."""
from __future__ import annotations

import os
from typing import List, Tuple

import pytest

import probe_ring as pr
from libazahar._live_proto import LIVE_PROTOCOL
from p9_probe import RING_BYTES
from test_live_session_live import cli  # noqa: F401  (the real-core fixture)

pytestmark = pytest.mark.slow

COMBO = "combo touch 160 120 circle 24000 -16000 cstick -20000 9000 keys A+ZR"
ZR_BIT = 0x8000


def active(sample: pr.Sample) -> bool:
    """One read shows every part of the combo."""
    return ((sample.touch_x, sample.touch_y) == (160, 120) and (sample.circle_x, sample.circle_y) == (113, -75)
            and sample.cstick_x < 0 < sample.cstick_y and sample.hid_keys & 0xFFF == 1 and sample.ir_keys & ZR_BIT != 0)


def neutral(sample: pr.Sample) -> bool:
    return (sample.hid_keys & 0xFFF == 0 and sample.ir_keys & 0xC000 == 0 and (sample.circle_x, sample.circle_y) == (0, 0)
            and (sample.touch_x, sample.touch_y) == (0, 0) and (sample.cstick_x, sample.cstick_y) == (0, 0))


def read_ring(cli, name: str) -> pr.Ring:
    """The whole ring through 17 peeks of at most 4096 bytes."""
    blob = b""
    while len(blob) < RING_BYTES:
        take = min(4096, RING_BYTES - len(blob))
        code, reply, _ = cli("live", "peek", name, f"g_probe_ring+{len(blob)}", take)
        assert code == 0, reply
        blob += bytes.fromhex(reply["hex"])
    return pr.parse_ring(blob)


def runs(ring: pr.Ring) -> List[Tuple[int, int]]:
    """(first frame, last frame) of each stretch of frames where all 3 reads show the whole combo."""
    out: List[Tuple[int, int]] = []
    for frame in ring.frames:
        if all(active(s) for s in frame.samples):
            if out and out[-1][1] == frame.frame - 1:
                out[-1] = (out[-1][0], frame.frame)
            else:
                out.append((frame.frame, frame.frame))
    return out


def check_run(ring: pr.Ring, run: Tuple[int, int], length: int) -> None:
    by_frame = {f.frame: f for f in ring.frames}
    assert run[1] - run[0] + 1 == length, run
    sticks = {(s.cstick_x, s.cstick_y) for n in range(run[0], run[1] + 1) for s in by_frame[n].samples}
    assert len(sticks) == 1, sticks                                  # one steady C-stick
    for edge in (run[0] - 1, run[1] + 1):
        assert all(neutral(s) for s in by_frame[edge].samples), (edge, by_frame[edge])


def test_combo_reaches_the_guest_together_and_lets_go_together(cli, probe_app, tmp_path):
    app, elf = probe_app
    seed = tmp_path / "seed"
    (seed / "probe").mkdir(parents=True)
    (seed / "probe" / "control.txt").write_text("", encoding="utf-8")
    code, ready, _ = cli("live", "start", "c15", app, "--elf", elf, "--sd-seed", seed)
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    try:
        code, reply, _ = cli("live", "do", "c15", f"wait 60; {COMBO} 30; wait 5", "--no-shot")        # 7a
        assert code == 0 and reply["frames"] == 95, reply
        ring = read_ring(cli, "c15")
        found = runs(ring)
        assert len(found) == 1, found
        check_run(ring, found[0], 30)
        code, reply, _ = cli("live", "do", "c15", f"{COMBO} 10", "--no-shot")                         # 7b: the combo ends its do
        assert code == 0 and reply["frames"] == 10, reply
        code, reply, _ = cli("live", "do", "c15", "wait 3", "--no-shot")
        assert code == 0 and reply["frames"] == 3, reply
        ring = read_ring(cli, "c15")
        found = runs(ring)
        assert len(found) == 2, found
        check_run(ring, found[1], 10)
    finally:
        assert cli("live", "stop", "c15")[0] == 0
