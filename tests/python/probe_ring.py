"""Reader of the probe app's log ring (testapp-probe/source/ring.h is the one place that defines the layout).

``parse_ring(blob)`` takes the bytes of ``g_probe_ring`` (header, then the slots) as read through guest memory and
gives a ``Ring``. Little-endian throughout. Pure Python: no core, no emulator.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import List

MAGIC = 0x42505A4C                  # the bytes "LZPB"
VERSION = 1
HEADER_SIZE = 64
SLOT_SIZE = 128
SAMPLE_SIZE = 32
NSAMPLES = 3
TICKS_PER_SEC = 268111856

HEADER = struct.Struct("<IIIIIIIIIIIIi12x")        # 13 fields, 12 reserved bytes: 64 bytes
SLOT_HEAD = struct.Struct("<IIQ")                  # frame, flags, t_vblank at 0
SAMPLE = struct.Struct("<IIIhhHHIhhI")             # 32 bytes
SLOT_TAIL = struct.Struct("<QQ")                   # t_end at 112, reserved
SLOT_TAIL_OFFSET = 112
assert HEADER.size == HEADER_SIZE and SAMPLE.size == SAMPLE_SIZE


class RingError(ValueError):
    """The bytes are not a ring this reader understands."""


@dataclass(frozen=True)
class Sample:
    dt_ticks: int
    target_ms: int
    hid_keys: int
    circle_x: int
    circle_y: int
    touch_x: int
    touch_y: int
    ir_keys: int
    cstick_x: int
    cstick_y: int

    @property
    def dt_ms(self) -> float:
        return self.dt_ticks * 1000.0 / TICKS_PER_SEC


@dataclass(frozen=True)
class Frame:
    frame: int
    flags: int
    t_vblank: int
    samples: tuple
    t_end: int

    @property
    def is_fault_frame(self) -> bool:
        return bool(self.flags & 1)


@dataclass(frozen=True)
class Header:
    magic: int
    version: int
    nslots: int
    slot_size: int
    head: int
    ir_period_ms: int
    ir_init_rc: int
    fault_frame: int
    fault_addr: int
    fault_state: int
    svc11_called: int
    svc11_frame: int
    svc11_value: int


@dataclass(frozen=True)
class Ring:
    header: Header
    frames: List[Frame]          # oldest first; the last nslots frames logged, in frame order


def _sample(blob: bytes, offset: int) -> Sample:
    (dt, target, keys, cpx, cpy, tx, ty, ir, csx, csy, _res) = SAMPLE.unpack_from(blob, offset)
    return Sample(dt, target, keys, cpx, cpy, tx, ty, ir, csx, csy)


def _frame(blob: bytes, offset: int) -> Frame:
    frame, flags, t_vblank = SLOT_HEAD.unpack_from(blob, offset)
    samples = tuple(_sample(blob, offset + 16 + SAMPLE_SIZE * i) for i in range(NSAMPLES))
    t_end, _res = SLOT_TAIL.unpack_from(blob, offset + SLOT_TAIL_OFFSET)
    return Frame(frame, flags, t_vblank, samples, t_end)


def parse_ring(blob: bytes) -> Ring:
    """Parse the whole ring; raise RingError on a wrong magic, version, geometry or size."""
    if len(blob) < HEADER_SIZE:
        raise RingError(f"only {len(blob)} bytes, the header alone is {HEADER_SIZE}")
    fields = HEADER.unpack_from(blob, 0)
    hdr = Header(*fields)
    if hdr.magic != MAGIC:
        raise RingError(f"magic 0x{hdr.magic:08X}, expected 0x{MAGIC:08X}")
    if hdr.version != VERSION:
        raise RingError(f"version {hdr.version}, this reader knows {VERSION}")
    if hdr.slot_size != SLOT_SIZE or hdr.nslots == 0:
        raise RingError(f"slot_size {hdr.slot_size} nslots {hdr.nslots}")
    need = HEADER_SIZE + hdr.nslots * hdr.slot_size
    if len(blob) < need:
        raise RingError(f"{len(blob)} bytes, {need} needed")
    first = max(0, hdr.head - hdr.nslots)
    frames = []
    for n in range(first, hdr.head):
        frame = _frame(blob, HEADER_SIZE + (n % hdr.nslots) * SLOT_SIZE)
        if frame.frame != n:
            raise RingError(f"slot for frame {n} holds frame {frame.frame}")
        frames.append(frame)
    return Ring(hdr, frames)
