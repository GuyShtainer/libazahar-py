"""Frozen memory values and simple keys (docs/plans/phase-20.md section 1): the bodies of ``Emulator.freeze``,
``unfreeze``, ``press``, ``release`` and ``keys``.

A frozen word is written when it is frozen and again before every frame, so it is per frame and not per instruction:
the app can change it and read its own change inside a frame. Nothing is written while a frame is open.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple, Union

from . import _split
from ._hooks import Hook
from ._live_steps import KEY_NAMES
from .errors import ArgumentError, GuestMemoryError
from .inputs import Buttons, check_buttons

if TYPE_CHECKING:
    from .emulator import Emulator

_Key = Union[Buttons, int, str]


class Freezer(_split.Cutter):
    """All frozen words of one Emulator. It is attached only while there is at least one."""

    order = 30

    def __init__(self, emu: "Emulator") -> None:
        self._emu = emu
        self.words: Dict[int, List[bytes]] = {}       # address -> a one-item list, so each freeze is its own object

    def next_cut(self, frame: int) -> int:
        return frame + 1

    def before_part(self, frame: int, is_open: bool) -> None:
        if is_open:
            return
        for addr, (data,) in list(self.words.items()):
            try:
                self._emu.memory.write(addr, data)
            except GuestMemoryError:
                pass                                  # not mapped now: try again before the next frame

    def add(self, addr: int, data: bytes) -> Hook:
        """Keep ``data`` at ``addr``, in place of what was frozen there; returns the handle that takes it away."""
        word = [data]
        self.words[addr] = word
        return Hook(lambda: self.discard(addr, word))

    def discard(self, addr: int, word: Optional[List[bytes]] = None) -> None:
        """Stop writing ``addr``; with ``word``, only if it was not replaced since."""
        if word is None or self.words.get(addr) is word:
            self.words.pop(addr, None)
        self.detach_if_empty()

    def detach_if_empty(self) -> None:
        if not self.words:
            _split.detach(self._emu, self)


def _freezer(emu: "Emulator") -> Optional[Freezer]:
    return next((cutter for cutter in emu._cutters if isinstance(cutter, Freezer)), None)


def _frozen_bytes(value: Union[int, bytes], size: int) -> bytes:
    """``bytes`` as they are; an int as ``size`` little-endian bytes (signed or unsigned, as ``Memory.search``)."""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ArgumentError(f"freeze: value {value!r} must be an int or bytes")
    if size not in (1, 2, 4, 8):
        raise ArgumentError(f"freeze: size {size!r} must be 1, 2, 4 or 8")
    if not -(1 << (8 * size - 1)) <= value < (1 << (8 * size)):
        raise ArgumentError(f"freeze: value {value} does not fit in {size} bytes")
    return (value & ((1 << (8 * size)) - 1)).to_bytes(size, "little")


def freeze(emu: "Emulator", target: Union[int, str], value: Union[int, bytes], *, size: int = 4) -> Hook:
    """Keep ``value`` at ``target``. Returns a Hook. Raises ArgumentError, GuestMemoryError, NeedsLazpyCore."""
    emu._live()
    data = _frozen_bytes(value, size)
    addr = emu._address(target)
    freezer = _freezer(emu)
    if freezer is None:
        freezer = Freezer(emu)
        _split.attach(emu, freezer)                   # refuses a copy in a Wireless link before anything is written
    try:
        if emu._frame_is_open():
            emu.memory.read(addr, len(data))          # only to find a bad address
        else:
            emu.memory.write(addr, data)
    except BaseException:
        freezer.detach_if_empty()
        raise
    return freezer.add(addr, data)


def unfreeze(emu: "Emulator", target: Union[int, str, None] = None) -> None:
    """Stop freezing ``target`` (ArgumentError when it is not frozen), or everything."""
    emu._live()
    freezer = _freezer(emu)
    if target is None:
        if freezer is not None:
            freezer.words.clear()
            freezer.detach_if_empty()
        return
    addr = emu._address(target)
    if freezer is None or addr not in freezer.words:
        raise ArgumentError(f"unfreeze: nothing is frozen at 0x{addr:08x}")
    freezer.discard(addr)


def _key_names(home: bool) -> Tuple[str, ...]:
    return (*KEY_NAMES, "HOME") if home else KEY_NAMES


def _mask(emu: "Emulator", keys: Tuple[_Key, ...]) -> int:
    """The button mask of ``keys``: ``Buttons`` values and names such as ``"A+B"``, any case."""
    listed = " ".join(_key_names(emu._home))
    mask = 0
    for key in keys:
        if not isinstance(key, str):
            mask |= check_buttons(key, emu._home)
            continue
        for name in map(str.strip, key.upper().split("+")):
            if not name:
                raise ArgumentError(f"empty key name in {key!r} (keys: {listed})")
            if name not in _key_names(True):
                raise ArgumentError(f"unknown key {name!r} (keys: {listed})")
            mask |= int(Buttons[name])
    return check_buttons(mask, emu._home)             # HOME by name needs home=True too


def press(emu: "Emulator", *keys: _Key) -> None:
    """Hold ``keys`` as well as what is held."""
    emu._live()
    if not keys:
        raise ArgumentError(f"press() needs a key (keys: {' '.join(_key_names(emu._home))})")
    emu.set_input(buttons=emu._held.buttons | _mask(emu, keys))


def release(emu: "Emulator", *keys: _Key) -> None:
    """Let go of ``keys``, or of all buttons when none is named; touch, pads and motion stay."""
    emu._live()
    emu.set_input(buttons=emu._held.buttons & ~_mask(emu, keys) if keys else 0)


def keys(emu: "Emulator") -> Buttons:
    """The buttons held now."""
    emu._live()
    return Buttons(emu._held.buttons)
