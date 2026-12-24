"""Simple keys (docs/plans/phase-20.md section 1): the bodies of ``Emulator.press``, ``release`` and ``keys``."""
from __future__ import annotations

from typing import TYPE_CHECKING, Tuple, Union

from ._live_steps import KEY_NAMES
from .errors import ArgumentError
from .inputs import Buttons, check_buttons

if TYPE_CHECKING:
    from .emulator import Emulator

_Key = Union[Buttons, int, str]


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
        for name in key.upper().split("+"):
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
