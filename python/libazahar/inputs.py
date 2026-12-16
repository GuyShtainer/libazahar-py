"""Inputs: buttons (libctru names and bits), touch, circle pad, C-stick, and the movie fold of docs/plans/phase-c.md 3.4."""
from __future__ import annotations

import enum
from array import array
from dataclasses import dataclass, replace
from typing import ClassVar, Iterable, Tuple, Union

from . import _abi
from .errors import ArgumentError

__all__ = ["Buttons", "Touch", "Circle", "CStick", "Motion"]

TOUCH_W = 320
TOUCH_H = 240
ACCEL_MAX = 16000          # |accel| limit in milli-g per axis (host/azhost.h AZH_ACCEL_MAX)
GYRO_MAX = 1000000         # |gyro| limit in milli-degrees per second per axis (host/azhost.h AZH_GYRO_MAX)


class Buttons(enum.IntFlag):
    """libctru KEY_* bits. The whole mask is held state: a Buttons value replaces all held buttons."""

    A = 1 << 0
    B = 1 << 1
    SELECT = 1 << 2
    START = 1 << 3
    DRIGHT = 1 << 4
    DLEFT = 1 << 5
    DUP = 1 << 6
    DDOWN = 1 << 7
    R = 1 << 8
    L = 1 << 9
    X = 1 << 10
    Y = 1 << 11
    HOME = 1 << 12     # accepted only on Emulator(home=True)
    ZL = 1 << 14
    ZR = 1 << 15
    RIGHT = 1 << 4
    LEFT = 1 << 5
    UP = 1 << 6
    DOWN = 1 << 7


@dataclass(frozen=True)
class Touch:
    """Touch the bottom screen at pixel (x, y): x 0..319, y 0..239. ``Touch.up`` lifts the stylus."""

    x: int
    y: int
    up: ClassVar["_TouchUp"]


class _TouchUp:
    """The lift-off marker (``Touch.up``)."""

    def __repr__(self) -> str:
        return "Touch.up"


Touch.up = _TouchUp()


@dataclass(frozen=True)
class Circle:
    """Circle pad position, -32767..32767 each, y positive is up."""

    x: int
    y: int


@dataclass(frozen=True)
class CStick:
    """C-stick position (the New 3DS right stick), -32767..32767 each, y positive is up. Holds until changed."""

    x: int
    y: int


@dataclass(frozen=True)
class Motion:
    """The accelerometer and gyroscope, held until changed. Accel in milli-g (1000 = 1 g, 3DS axes, lying flat is
    ``accel_z=-1000``, the default), gyro in milli-degrees per second. Needs ``Emulator(motion=True)`` to reach the guest.
    The guest's accel is exact; its gyro is scaled by the core from the host's frame time and is not repeatable."""

    accel_x: int = 0
    accel_y: int = 0
    accel_z: int = _abi.AZH_ACCEL_NEUTRAL_Z
    gyro_x: int = 0
    gyro_y: int = 0
    gyro_z: int = 0


@dataclass(frozen=True)
class Held:
    """The whole held input state (what one record carries)."""

    buttons: int = 0
    touch_x: int = 0
    touch_y: int = 0
    touch_down: int = 0
    circle_x: int = 0
    circle_y: int = 0
    cstick_x: int = 0
    cstick_y: int = 0
    accel_x: int = 0
    accel_y: int = 0
    accel_z: int = _abi.AZH_ACCEL_NEUTRAL_Z
    gyro_x: int = 0
    gyro_y: int = 0
    gyro_z: int = 0

    def as_record(self, frame: int) -> Tuple[int, ...]:
        """The 15-int record for ``frame`` (order of AZH_IN_*)."""
        return (frame, self.buttons, self.touch_x, self.touch_y, self.touch_down, self.circle_x, self.circle_y,
                self.cstick_x, self.cstick_y, self.accel_x, self.accel_y, self.accel_z,
                self.gyro_x, self.gyro_y, self.gyro_z)


Item = Union[Buttons, int, Touch, Circle, CStick, Motion, _TouchUp]


def _check_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ArgumentError(f"{name} must be an integer, got {value!r}")
    return int(value)


HOME_BIT = 1 << 12


def check_buttons(value: int, home: bool = False) -> int:
    """Validate a button mask; returns it as a plain int. ``home=True`` (an ``Emulator(home=True)``) also allows the HOME
    bit, which widens the mask from 0xCFFF to 0xDFFF."""
    mask = _check_int(value, "buttons")
    allowed = _abi.AZH_BUTTONS_MASK | (HOME_BIT if home else 0)
    if not home and mask & HOME_BIT and not mask & ~(_abi.AZH_BUTTONS_MASK | HOME_BIT):
        raise ArgumentError("HOME needs Emulator(home=True)")
    if mask < 0 or mask & ~allowed:
        raise ArgumentError(f"buttons {mask:#x} has a bit outside the mask {allowed:#x}")
    return mask


def check_touch(x: int, y: int) -> Tuple[int, int]:
    """Validate a touch point."""
    xi, yi = _check_int(x, "touch x"), _check_int(y, "touch y")
    if not 0 <= xi < TOUCH_W:
        raise ArgumentError(f"touch x {xi} must be 0..{TOUCH_W - 1}")
    if not 0 <= yi < TOUCH_H:
        raise ArgumentError(f"touch y {yi} must be 0..{TOUCH_H - 1}")
    return xi, yi


def check_circle(x: int, y: int) -> Tuple[int, int]:
    """Validate a circle pad position."""
    lim = _abi.AZH_CIRCLE_MAX
    xi, yi = _check_int(x, "circle x"), _check_int(y, "circle y")
    if not -lim <= xi <= lim or not -lim <= yi <= lim:
        raise ArgumentError(f"circle ({xi}, {yi}) must be within -{lim}..{lim}")
    return xi, yi


def check_cstick(x: int, y: int) -> Tuple[int, int]:
    """Validate a C-stick position (the circle pad's range)."""
    lim = _abi.AZH_CIRCLE_MAX
    xi, yi = _check_int(x, "cstick x"), _check_int(y, "cstick y")
    if not -lim <= xi <= lim or not -lim <= yi <= lim:
        raise ArgumentError(f"cstick ({xi}, {yi}) must be within -{lim}..{lim}")
    return xi, yi


def check_motion(item: Motion) -> Motion:
    """Validate a motion item: accel within +-16000 mg, gyro within +-1000000 mdps, all integers."""
    for name, limit in (("accel_x", ACCEL_MAX), ("accel_y", ACCEL_MAX), ("accel_z", ACCEL_MAX),
                        ("gyro_x", GYRO_MAX), ("gyro_y", GYRO_MAX), ("gyro_z", GYRO_MAX)):
        value = _check_int(getattr(item, name), name)
        if not -limit <= value <= limit:
            raise ArgumentError(f"{name} {value} must be within -{limit}..{limit}")
    return item


def apply_item(held: Held, item: Item, home: bool = False) -> Held:
    """The held state after one input item; each kind changes only its own part."""
    if isinstance(item, Touch):
        x, y = check_touch(item.x, item.y)
        return replace(held, touch_x=x, touch_y=y, touch_down=1)
    if isinstance(item, _TouchUp):
        return replace(held, touch_down=0)
    if isinstance(item, Circle):
        x, y = check_circle(item.x, item.y)
        return replace(held, circle_x=x, circle_y=y)
    if isinstance(item, CStick):
        x, y = check_cstick(item.x, item.y)
        return replace(held, cstick_x=x, cstick_y=y)
    if isinstance(item, Motion):
        check_motion(item)
        return replace(held, accel_x=item.accel_x, accel_y=item.accel_y, accel_z=item.accel_z,
                       gyro_x=item.gyro_x, gyro_y=item.gyro_y, gyro_z=item.gyro_z)
    if isinstance(item, (int, Buttons)):
        return replace(held, buttons=check_buttons(int(item), home))
    raise ArgumentError(f"unknown input item {item!r}")


def fold(inputs: Iterable[Tuple[int, Item]], frames: int, held: Held, home: bool = False) -> Tuple["array[int]", Held]:
    """Fold (frame, item) pairs into one full record per frame that has an item.

    Frames are 1-based within the batch and sorted stably; several items on one frame fold into one record.
    Returns the flat ``array('i')`` of 15-int records and the held state after the last one. Raises ArgumentError for a
    frame outside 1..frames or an invalid item.
    """
    pairs = []
    for pair in inputs:
        frame, item = pair
        frame = _check_int(frame, "input frame")
        if not 1 <= frame <= frames:
            raise ArgumentError(f"input frame {frame} is outside 1..{frames}")
        pairs.append((frame, item))
    pairs.sort(key=lambda p: p[0])
    if len(pairs) > _abi.AZH_MAX_INPUTS:
        raise ArgumentError(f"more than {_abi.AZH_MAX_INPUTS} input records")
    out = array("i")
    index = 0
    while index < len(pairs):
        frame = pairs[index][0]
        while index < len(pairs) and pairs[index][0] == frame:
            held = apply_item(held, pairs[index][1], home)
            index += 1
        out.extend(held.as_record(frame))
    return out, held


def held_after(records: "array[int]", frames_run: int, held: Held) -> Held:
    """The held state the host has after a batch that ran ``frames_run`` frames: its last record at or before then,
    else ``held`` (the state before the batch)."""
    step = _abi.AZH_INPUT_INTS
    for start in range(len(records) - step, -1, -step):
        if records[start] <= frames_run:
            return Held(*records[start + 1:start + step])
    return held
