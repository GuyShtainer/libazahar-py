"""The probe app's ring reader against synthetic bytes, and the built app's ELF when one exists (item laz-905)."""
from __future__ import annotations

import struct
from pathlib import Path

import pytest

import probe_ring as pr

REPO = Path(__file__).resolve().parents[2]
PROBE = REPO / "build" / "testapp-probe.3dsx"
PROBE_ELF = REPO / "build" / "testapp-probe.elf"
NSLOTS = 4


def _sample(target: int, dt: int, **kw) -> bytes:
    v = dict(keys=0, cpx=0, cpy=0, tx=0, ty=0, ir=0, csx=0, csy=0)
    v.update(kw)
    return struct.pack("<IIIhhHHIhhI", dt, target, v["keys"], v["cpx"], v["cpy"], v["tx"], v["ty"], v["ir"],
                       v["csx"], v["csy"], 0)


def _slot(frame: int, flags: int = 0, t0: int = 1000, **kw) -> bytes:
    body = struct.pack("<IIQ", frame, flags, t0)
    body += _sample(0, 40, **kw) + _sample(8, 2145000, keys=0x8, cpx=-7, cpy=9, tx=200, ty=100, ir=0x4000,
                                           csx=-30, csy=31)
    body += _sample(15, 4021000, ir=0x8000, csx=127, csy=-128)
    body += struct.pack("<QQ", t0 + 4100000, 0)
    assert len(body) == pr.SLOT_SIZE
    return body


def _ring(head: int, **hdr) -> bytes:
    v = dict(ir_period_ms=20, ir_init_rc=0, fault_frame=7, fault_addr=4, fault_state=1, svc11_called=1,
             svc11_frame=1, svc11_value=-2)
    v.update(hdr)
    header = struct.pack("<IIIIIIIIIIIIi12x", pr.MAGIC, 1, NSLOTS, pr.SLOT_SIZE, head, v["ir_period_ms"],
                         v["ir_init_rc"], v["fault_frame"], v["fault_addr"], v["fault_state"], v["svc11_called"],
                         v["svc11_frame"], v["svc11_value"])
    assert len(header) == pr.HEADER_SIZE
    slots = [bytes(pr.SLOT_SIZE)] * NSLOTS
    for n in range(max(0, head - NSLOTS), head):
        slots[n % NSLOTS] = _slot(n, flags=1 if n == 6 else 0)
    return header + b"".join(slots)


def test_header_fields_are_read_at_their_offsets():
    ring = pr.parse_ring(_ring(3))
    h = ring.header
    assert (h.head, h.ir_period_ms, h.fault_frame, h.fault_addr, h.fault_state) == (3, 20, 7, 4, 1)
    assert (h.svc11_called, h.svc11_frame, h.svc11_value) == (1, 1, -2)


def test_samples_are_read_at_their_offsets():
    ring = pr.parse_ring(_ring(3))
    assert [f.frame for f in ring.frames] == [0, 1, 2]
    s = ring.frames[1].samples
    assert [x.target_ms for x in s] == [0, 8, 15]
    assert (s[1].hid_keys, s[1].circle_x, s[1].circle_y, s[1].touch_x, s[1].touch_y) == (8, -7, 9, 200, 100)
    assert (s[1].ir_keys, s[1].cstick_x, s[1].cstick_y) == (0x4000, -30, 31)
    assert (s[2].ir_keys, s[2].cstick_x, s[2].cstick_y) == (0x8000, 127, -128)
    assert ring.frames[1].t_vblank == 1000 and ring.frames[1].t_end == 1000 + 4100000
    assert abs(s[2].dt_ms - 15.0) < 0.1


def test_wrapped_ring_keeps_the_last_nslots_frames_in_order():
    ring = pr.parse_ring(_ring(10))
    assert [f.frame for f in ring.frames] == [6, 7, 8, 9]
    assert [f.is_fault_frame for f in ring.frames] == [True, False, False, False]


@pytest.mark.parametrize("mutate", [
    lambda b: b"\0\0\0\0" + b[4:],                                      # magic
    lambda b: b[:4] + struct.pack("<I", 2) + b[8:],                     # version
    lambda b: b[:12] + struct.pack("<I", 64) + b[16:],                  # slot_size
    lambda b: b[:-1],                                                   # truncated
    lambda b: b[:64],                                                   # header only
])
def test_bad_rings_are_refused(mutate):
    with pytest.raises(pr.RingError):
        pr.parse_ring(mutate(_ring(3)))


def test_a_slot_with_the_wrong_frame_number_is_refused():
    blob = bytearray(_ring(3))
    struct.pack_into("<I", blob, pr.HEADER_SIZE + pr.SLOT_SIZE, 99)
    with pytest.raises(pr.RingError):
        pr.parse_ring(bytes(blob))


def test_built_app_names_the_fault_function():
    if not PROBE_ELF.is_file():
        pytest.skip(f"needs_core: no {PROBE_ELF.name} (run make testapp-probe; needs devkitARM)")
    data = PROBE_ELF.read_bytes()
    assert b"probe_fault_here" in data and b"g_probe_ring" in data
    assert PROBE.is_file()
