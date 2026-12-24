"""Disassemble guest memory with capstone, told apart into ARM, Thumb and data by the ELF's marks.

capstone is an optional extra: it is imported inside ``disassemble`` and nowhere else.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, List, Optional, Tuple

from ._code import Code
from .errors import ArgumentError, GuestMemoryError

__all__ = ["Instruction", "disassemble"]

MAX_COUNT = 4096
_TOP = 1 << 32
_CONDITIONS = "eq|ne|hs|lo|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al"
_BRANCH = re.compile(rf"^(?:b|bl|blx)(?:{_CONDITIONS})?(?:\.[nw])?$")
_TARGET = re.compile(r"^#(0x[0-9a-f]+|[0-9]+)$")
_PC_LOAD = re.compile(r"\[pc(?:, #(-?(?:0x[0-9a-f]+|[0-9]+)))?\](?!!)$")


@dataclass(frozen=True)
class Instruction:
    """One instruction or data item: ``size`` bytes (``raw``) at ``addr``; ``symbol`` is ``"name+0x4"`` or None."""

    addr: int
    size: int
    raw: bytes
    text: str
    symbol: Optional[str]


def disassemble(read: Callable[[int, int], bytes], addr: int, count: int, code: Optional[Code],
                thumb: Optional[bool]) -> Tuple[Instruction, ...]:
    """Up to ``count`` (1..4096) instructions from ``addr`` (bit 0 ignored) of the memory ``read(addr, n)``.

    In the ``.text`` of ``code`` its marks choose ARM, Thumb or data and ``thumb`` is not looked at; elsewhere, or
    without ``code``, ``thumb`` true means Thumb, else ARM. The list is shorter than ``count`` where it reaches an unmapped page.
    Raises ``ArgumentError`` for a bad ``count`` or without capstone, ``GuestMemoryError`` when ``addr`` is unmapped.
    """
    try:
        import capstone
    except ImportError as exc:
        raise ArgumentError("disasm needs capstone: pip install libazahar-py[disasm]") from exc
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= MAX_COUNT:
        raise ArgumentError(f"count must be 1..{MAX_COUNT}, not {count!r}")
    addr &= ~1
    decoders = {kind: capstone.Cs(capstone.CS_ARCH_ARM, mode)
                for kind, mode in (("arm", capstone.CS_MODE_ARM), ("thumb", capstone.CS_MODE_THUMB))}
    try:
        block: Optional[bytes] = read(addr, min(4 * count, _TOP - addr))
    except GuestMemoryError:
        block = None                             # an unmapped page somewhere: one instruction at a time

    found: List[Instruction] = []
    at = addr
    while len(found) < count and at < _TOP:
        if block is None:
            try:
                chunk = _read_up_to_4(read, at)
            except GuestMemoryError:
                if not found:
                    raise
                break
        else:
            chunk = block[at - addr:at - addr + 4]
        if not chunk:
            break
        if code is not None and code.covers(at):
            kind = code.kind_at(at)
        else:
            kind = "thumb" if thumb else "arm"
        if kind == "data":
            size, text = _data(code, at, chunk)
        else:
            size, text = _decode(decoders[kind], code, at, chunk, kind == "thumb")
        found.append(Instruction(at, size, bytes(chunk[:size]), text, code.label(at) if code else None))
        at += size
    return tuple(found)


def _read_up_to_4(read: Callable[[int, int], bytes], addr: int) -> bytes:
    """4 bytes at ``addr``, else the 2 or 1 that are still mapped."""
    for size in (4, 2):
        try:
            return read(addr, min(size, _TOP - addr))
        except GuestMemoryError:
            pass
    return read(addr, 1)


def _value(prefix: str, chunk: bytes, size: int) -> Tuple[int, str]:
    return size, f"{prefix} {int.from_bytes(chunk[:size], 'little'):#0{2 + 2 * size}x}"


def _data(code: Code, addr: int, chunk: bytes) -> Tuple[int, str]:
    """The largest of ``.word``, ``.short`` and ``.byte`` that is aligned and holds data only."""
    for size, name in ((4, ".word"), (2, ".short")):
        if addr % size == 0 and len(chunk) >= size and all(code.kind_at(addr + i) == "data" for i in range(1, size)):
            return _value(name, chunk, size)
    return _value(".byte", chunk, 1)


def _decode(decoder: Any, code: Optional[Code], addr: int, chunk: bytes, thumb: bool) -> Tuple[int, str]:
    """Size and text of the one instruction at the start of ``chunk``."""
    one = next(decoder.disasm_lite(chunk, addr, 1), None)
    if one is None:
        width, name = (2, ".short") if thumb else (4, ".word")
        return _value(name, chunk, width) if len(chunk) >= width else _value(".byte", chunk, 1)
    _at, size, mnemonic, operands = one
    target = _TARGET.match(operands) if _BRANCH.match(mnemonic) else None
    if target and code is not None:
        value = int(target.group(1), 0)
        label = code.label(value)
        if label:
            operands = f"{value:#x} <{label}>"
    text = f"{mnemonic} {operands}".rstrip()
    load = _PC_LOAD.search(operands) if mnemonic.startswith(("ldr", "vldr")) else None
    if load:
        base = (addr + 4) & ~3 if thumb else addr + 8
        literal = (base + int(load.group(1) or "0", 0)) % _TOP
        label = code.label(literal) if code is not None else None
        text += f"  ; {literal:#x}" + (f" <{label}>" if label else "")
    return size, text
