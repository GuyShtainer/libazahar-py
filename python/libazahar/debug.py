"""The debug lists of an Emulator: ``emu.breakpoints`` and ``emu.watchpoints`` (core lazpy.4).

Python keeps its own copy of each list because the core clears its lists on a state load and on a reset; the Emulator
re-applies these after ``load_state``, ``load_raw_state`` and ``reset`` (:meth:`Emulator._reapply_debug`).
"""
from __future__ import annotations

import operator
import warnings
from typing import Any, Callable, Dict, Iterator, List, Tuple, Union

from . import _abi
from .errors import ArgumentError, LoadWarning

__all__ = ["Breakpoints", "Watchpoints", "BREAK_MAX", "WATCH_MAX", "WATCH_LEN_MAX"]

BREAK_MAX = _abi.AZH_BREAK_MAX          # 64
WATCH_MAX = 16
WATCH_LEN_MAX = 4096
_KINDS = {"r": _abi.AZH_WATCH_READ, "w": _abi.AZH_WATCH_WRITE, "rw": _abi.AZH_WATCH_RW}
_TOP = 1 << 32
Target = Union[int, str]
Request = Callable[[str, Tuple[Any, ...]], Any]
Resolve = Callable[[Target], int]


def _int_in(value: object, low: int, high: int, name: str) -> int:
    """``value`` as an int in ``low..high`` (a bool or a float is refused)."""
    if isinstance(value, bool):
        raise ArgumentError(f"{name} must be an integer")
    try:
        number = operator.index(value)       # type: ignore[arg-type]
    except TypeError:
        raise ArgumentError(f"{name} must be an integer, got {value!r}") from None
    if not low <= number <= high:
        raise ArgumentError(f"{name} {number} must be {low}..{high}")
    return number


class Breakpoints:
    """The code breakpoints of one Emulator: a set of guest addresses, at most 64. ``add`` and ``remove`` take an int or an
    ELF symbol (``NAME`` or ``NAME+OFFSET``, from ``elf=`` or the app); iterating gives the addresses sorted. A hit ends
    ``run()`` or ``step()`` with a ``StopInfo``; the next ``run()`` or ``step()`` continues past it. The JIT is
    required: under the interpreter (``citra_use_cpu_jit=disabled``) ``add`` raises ArgumentError."""

    def __init__(self, request: Request, resolve: Resolve) -> None:
        self._request, self._resolve = request, resolve
        self._addrs: List[int] = []

    def add(self, target: Target) -> None:
        """Add a breakpoint (a no-op when the address is already set). ArgumentError beyond 64 or for a bad address."""
        addr = self._resolve(target)
        if addr in self._addrs:
            return
        if len(self._addrs) >= BREAK_MAX:
            raise ArgumentError(f"at most {BREAK_MAX} breakpoints")
        self._request("break", (_abi.AZH_DBG_ADD, addr))
        self._addrs = sorted(self._addrs + [addr])

    def remove(self, target: Target) -> None:
        """Remove a breakpoint; ArgumentError when it is not set."""
        addr = self._resolve(target)
        if addr not in self._addrs:
            raise ArgumentError(f"no breakpoint at {addr:#x}")
        self._request("break", (_abi.AZH_DBG_DEL, addr))
        self._addrs.remove(addr)

    def clear(self) -> None:
        """Remove every breakpoint."""
        self._request("break", (_abi.AZH_DBG_CLEAR, 0))
        self._addrs = []

    def reapply(self) -> None:
        """Put the list back into the core (after a load or reset cleared the core's copy)."""
        for addr in self._addrs:
            self._request("break", (_abi.AZH_DBG_ADD, addr))

    def __len__(self) -> int:
        return len(self._addrs)

    def __iter__(self) -> Iterator[int]:
        return iter(list(self._addrs))

    def __contains__(self, target: object) -> bool:
        if isinstance(target, bool) or not isinstance(target, int):
            return False
        return target in self._addrs

    def __repr__(self) -> str:
        return "Breakpoints([" + ", ".join(f"{a:#x}" for a in self._addrs) + "])"


class Watchpoints:
    """The data watchpoints of one Emulator: at most 16, each a guest range ``[addr, addr + length)`` with a kind ``"r"``,
    ``"w"`` or ``"rw"``. Not the memory sampling of ``run(watch=...)``. Iterating gives ``(addr, length, kind)`` sorted by
    address. One watchpoint per start address. A stop is a ``StopInfo`` with reason ``"watchpoint"``."""

    def __init__(self, request: Request, resolve: Resolve) -> None:
        self._request, self._resolve = request, resolve
        self._entries: Dict[int, Tuple[int, str]] = {}

    def add(self, target: Target, length: int = 4, kind: str = "w") -> None:
        """Add a watchpoint at ``target`` (int or ELF symbol) covering ``length`` bytes (1..4096) of access ``kind``.
        ArgumentError for a bad length or kind, a 17th entry, a different entry at the same address, or a range that is
        not mapped."""
        addr = self._resolve(target)
        length = _int_in(length, 1, WATCH_LEN_MAX, "watch length")
        if kind not in _KINDS:
            raise ArgumentError(f"watch kind {kind!r} must be one of 'r', 'w', 'rw'")
        if addr + length > _TOP:
            raise ArgumentError(f"watch range {addr:#x}+{length} passes the end of the 4 GiB address space")
        if addr in self._entries:
            if self._entries[addr] == (length, kind):
                return
            raise ArgumentError(f"a watchpoint at {addr:#x} is already set: remove it first")
        if len(self._entries) >= WATCH_MAX:
            raise ArgumentError(f"at most {WATCH_MAX} watchpoints")
        self._request("watch", (_abi.AZH_DBG_ADD, addr, length, _KINDS[kind]))
        self._entries[addr] = (length, kind)

    def remove(self, target: Target) -> None:
        """Remove the watchpoint that starts at ``target``; ArgumentError when there is none."""
        addr = self._resolve(target)
        if addr not in self._entries:
            raise ArgumentError(f"no watchpoint at {addr:#x}")
        length, kind = self._entries[addr]
        self._request("watch", (_abi.AZH_DBG_DEL, addr, length, _KINDS[kind]))
        del self._entries[addr]

    def clear(self) -> None:
        """Remove every watchpoint."""
        self._request("watch", (_abi.AZH_DBG_CLEAR, 0, 0, 0))
        self._entries = {}

    def reapply(self) -> None:
        """Put the list back into the core after a load or reset. A range the guest no longer maps (the core refuses it)
        is dropped from the list with a LoadWarning."""
        for addr, (length, kind) in sorted(self._entries.items()):
            try:
                self._request("watch", (_abi.AZH_DBG_ADD, addr, length, _KINDS[kind]))
            except ArgumentError as exc:
                del self._entries[addr]
                warnings.warn(LoadWarning(f"watchpoint {addr:#x}+{length} dropped: it is not mapped after the load ({exc})"),
                              stacklevel=3)

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[Tuple[int, int, str]]:
        return iter([(addr, length, kind) for addr, (length, kind) in sorted(self._entries.items())])

    def __repr__(self) -> str:
        return "Watchpoints(" + repr(list(self)) + ")"
