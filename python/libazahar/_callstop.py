"""The call stops of an Emulator: a stop before a chosen system call or service request (core lazpy.16).

Standard library only, no emulator. Python keeps its own copy of the list, as ``debug.Breakpoints`` does, because the
core clears its list on a state load; :meth:`CallStops.reapply` sends it again.
"""
from __future__ import annotations

from typing import Iterator, List, NamedTuple, Optional, Union

from . import _abi
from ._calls import _SVC_NAMES
from .debug import Request, _int_in
from .errors import ArgumentError

__all__ = ["CALL_MAX", "CallFilter", "call_filter", "parse_call", "CallStops"]

CALL_MAX = 8
_SVC, _PORT, _PORT_WORD, _WORD = 1, 2, 3, 4           # CallFilter.kind
_NAME_MAX = 11


class CallFilter(NamedTuple):
    """One filter as the core takes it. ``kind`` 1 system call, 2 port, 3 port and word, 4 word alone; ``number`` is
    the system call (kind 1) or the request's first word (kinds 3 and 4); ``port`` is the name (kinds 2 and 3)."""

    kind: int
    number: int
    port: str

    def __str__(self) -> str:
        if self.kind == _SVC:                          # as the call log shows a system call
            return f"svc 0x{self.number:02X} {_SVC_NAMES.get(self.number, '?')}"
        word = f"/0x{self.number:08X}" if self.kind != _PORT else ""
        return self.port + word


def _number(value: object, high: int, name: str) -> int:
    """``value`` as an int in ``0..high``; ArgumentError with the value in its text (a bool is no number)."""
    if isinstance(value, bool):
        raise ArgumentError(f"{name} must be an integer, got {value!r}")
    return _int_in(value, 0, high, name)


def call_filter(target: Union[int, str, None] = None, word: Optional[int] = None) -> CallFilter:
    """The filter for ``target`` (a system call number 0..255, or a port name of 1..11 printable ASCII characters) and
    ``word`` (the first word of the request, 0..0xFFFFFFFF). A port may come with a word or without; a word may come
    alone; a system call takes no word. ArgumentError for anything else."""
    if word is not None:
        word = _number(word, 0xFFFFFFFF, "call word")
    if target is None:
        if word is None:
            raise ArgumentError(f"a call stop needs a system call, a port or a word, got target={target!r}, word={word!r}")
        return CallFilter(_WORD, word, "")
    if isinstance(target, str):
        if not (1 <= len(target) <= _NAME_MAX and all(" " <= char <= "~" for char in target)):
            raise ArgumentError(f"port name {target!r} must be 1..{_NAME_MAX} printable ASCII characters")
        return CallFilter(_PORT, 0, target) if word is None else CallFilter(_PORT_WORD, word, target)
    number = _number(target, 0xFF, "system call")
    if word is not None:
        raise ArgumentError(f"system call {number:#04x} takes no word, got {word:#010x}")
    return CallFilter(_SVC, number, "")


def _parsed(text: str, what: str) -> int:
    try:
        return int(text, 0)
    except ValueError:
        raise ArgumentError(f"{what} {text!r} is not a number") from None


def parse_call(text: str) -> CallFilter:
    """The filter written as ``NUMBER`` (a system call), ``PORT``, ``PORT/WORD`` or ``/WORD``, as ``0x0A``, ``ptm:u``,
    ``ptm:u/0x00070000`` or ``/0x080200C2``. A part before the ``/`` that starts with a digit or ``-`` is a number.
    ArgumentError as for :func:`call_filter`."""
    head, slash, tail = text.partition("/")
    word = _parsed(tail, "call word") if slash else None
    if not head:
        return call_filter(None, word)
    if head[0] in "-0123456789":
        return call_filter(_parsed(head, "system call"), word)
    return call_filter(head, word)


class CallStops:
    """The call stops of one Emulator: at most 8 filters, iterated in the order they were added. ``add`` and ``remove``
    take what :func:`call_filter` takes. ``request("break_call", (op, kind, number, port))`` reaches the core; the
    list changes only after it went through."""

    def __init__(self, request: Request) -> None:
        self._request = request
        self._filters: List[CallFilter] = []

    def add(self, target: Union[int, str, None] = None, word: Optional[int] = None) -> None:
        """Add a filter (a no-op when it is already set). ArgumentError beyond 8 or for a bad one."""
        wanted = call_filter(target, word)
        if wanted in self._filters:
            return
        if len(self._filters) >= CALL_MAX:
            raise ArgumentError(f"at most {CALL_MAX} call stops, cannot add {wanted}")
        self._send(_abi.AZH_DBG_ADD, wanted)
        self._filters.append(wanted)

    def remove(self, target: Union[int, str, None] = None, word: Optional[int] = None) -> None:
        """Remove a filter; ArgumentError when it is not set."""
        wanted = call_filter(target, word)
        if wanted not in self._filters:
            raise ArgumentError(f"no call stop at {wanted}")
        self._send(_abi.AZH_DBG_DEL, wanted)
        self._filters.remove(wanted)

    def clear(self) -> None:
        """Remove every filter."""
        self._request("break_call", (_abi.AZH_DBG_CLEAR, 0, 0, ""))
        self._filters = []

    def reapply(self) -> None:
        """Put the list back into the core (after a load or reset cleared the core's copy)."""
        for wanted in self._filters:
            self._send(_abi.AZH_DBG_ADD, wanted)

    def _send(self, op: int, wanted: CallFilter) -> None:
        self._request("break_call", (op, *wanted))

    def __len__(self) -> int:
        return len(self._filters)

    def __iter__(self) -> Iterator[CallFilter]:
        return iter(list(self._filters))

    def __repr__(self) -> str:
        return "CallStops([" + ", ".join(map(str, self._filters)) + "])"
