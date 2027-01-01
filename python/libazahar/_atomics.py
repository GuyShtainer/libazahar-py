"""The record of badly aligned 64-bit atomics (``ldrexd``/``strexd`` at an address not divisible by 8; core lazpy.16).

Standard library only, no emulator.
"""
from __future__ import annotations

from typing import NamedTuple, Optional, Sequence

__all__ = ["BadAtomics", "bad_atomics", "line_of"]

_KINDS = {0: None, 1: "load", 2: "store"}


class BadAtomics(NamedTuple):
    """How many bad loads and stores ran since the boot. ``addr``, ``kind`` (``"load"`` or ``"store"``) and ``tid``
    (the guest thread) are the first one's, None when there was none. There is no pc: the core cannot know it."""

    loads: int
    stores: int
    addr: Optional[int]
    kind: Optional[str]
    tid: Optional[int]


def bad_atomics(words: Sequence[int]) -> BadAtomics:
    """The record from the core's five numbers ``loads, stores, addr, kind, tid``, where kind 0 is none, 1 a load and
    2 a store."""
    loads, stores, addr, kind, tid = words
    if not _KINDS[kind]:
        return BadAtomics(loads, stores, None, None, None)
    return BadAtomics(loads, stores, addr, _KINDS[kind], tid)


def line_of(found: BadAtomics, stopping: bool = False) -> Optional[str]:
    """The one line that says what was found, None when no load and no store was bad; ``stopping`` (the run has
    ``align_stop`` on, so the place is already told) leaves out the advice at its end."""
    if not found.loads and not found.stores:
        return None
    return (f"64-bit atomics not divisible by 8: loads {found.loads}, stores {found.stores}; first a {found.kind} at "
            f"0x{found.addr:08X} by thread {found.tid}" + ("" if stopping else "; run again with align_stop=True for the place"))
