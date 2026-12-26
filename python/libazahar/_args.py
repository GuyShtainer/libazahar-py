"""``Emulator(args=)``: the argument list a libctru app reads at start-up (docs/plans/roadmap-5.md 4.4).

A libctru app holds a small table at 0x100004, marked ``_prm``. Its word at 0x100018 is the address of the argument
list (a count, then strings ending in zero); the start code copies the list when the address is not zero. The list goes
behind the end of the read-only segment, which the 3dsx loader fills with zeros up to a full page.
"""
from __future__ import annotations

import os
import struct
from pathlib import Path
from typing import Any, Tuple

from .errors import ArgumentError, HostError

__all__ = ["POINTER", "check", "place"]

POINTER = 0x100018                      # the guest word that takes the list's address
_BASE = 0x100000                        # where the loader puts the code segment
_HEADER = struct.Struct("<4sHH8xII8x")  # magic, header size, relocation header size, code size, rodata size


def _page(size: int) -> int:
    return (size + 0xFFF) & ~0xFFF


def check(args: Any) -> Tuple[bytes, ...]:
    """``args=`` as UTF-8 strings. Raises ArgumentError for a single string instead of a list, an item that is not a
    ``str``, or one with a zero byte or a character UTF-8 cannot hold."""
    if isinstance(args, (str, bytes, bytearray)):
        raise ArgumentError(f"args must be a list of strings, got one {type(args).__name__}")
    try:
        items = tuple(args)
    except TypeError:
        raise ArgumentError(f"args must be a list of strings, got {args!r}") from None
    encoded = []
    for index, item in enumerate(items):
        if not isinstance(item, str):
            raise ArgumentError(f"args[{index}] must be a str, got {item!r}")
        if "\0" in item:
            raise ArgumentError(f"args[{index}] holds a zero byte: {item!r}")
        try:
            encoded.append(item.encode("utf-8"))
        except UnicodeEncodeError:
            raise ArgumentError(f"args[{index}] is not valid Unicode: {item!r}") from None
    return tuple(encoded)


def place(app: Path, args: Tuple[bytes, ...]) -> Tuple[int, bytes]:
    """``(address, bytes)`` of the argument list for the ``.3dsx`` at ``app``, the file that boots. The app's first
    argument is ``sdmc:/<file name>``, then ``args``. Raises ArgumentError for a file that is not a plain 3DSX, an app
    without the ``_prm`` mark or a list that does not fit; HostError when the file cannot be read."""
    try:
        with open(app, "rb") as handle:
            head = handle.read(_HEADER.size)
            if len(head) != _HEADER.size or head[:4] != b"3DSX":
                raise ArgumentError(f"args need a .3dsx app: {app} does not begin with 3DSX")
            _, header_size, reloc_size, code, rodata = _HEADER.unpack(head)
            handle.seek(header_size + 3 * reloc_size + 4)        # behind the three relocation headers: the code
            mark = handle.read(4)
    except OSError as exc:
        raise HostError(f"cannot read {app}: {exc.strerror or exc}") from exc
    if mark != b"_prm":
        raise ArgumentError(f"args need an app with libctru's start code: {app} has no _prm mark")
    strings = (b"sdmc:/" + os.fsencode(app.name), *args)
    blob = struct.pack("<I", len(strings)) + b"".join(text + b"\0" for text in strings)
    rodata_start = _BASE + _page(code)
    address = (rodata_start + rodata + 3) & ~3
    room = max(0, rodata_start + _page(rodata) - address)
    if len(blob) > room:
        raise ArgumentError(f"args need {len(blob)} bytes, the app has room for {room}")
    return address, blob
