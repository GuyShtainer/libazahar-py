"""The call stack of one guest thread, from its registers and memory. No emulator and standard library only.

A frame is stepped with the ELF's ``.debug_frame`` rules (``"cfi"``); a function without them is read from its start
to the pc (``"prologue"``, or ``"lr"`` while the return address is still in the register). Without an ELF the stack
is scanned for return addresses (``"scan"``). A confident wrong frame is the worst result: where the reader is not
sure the frame is marked ``guessed``, and where it cannot tell, the walk ends.
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple

from ._code import Code, Function
from .errors import GuestMemoryError
from .results import Registers

__all__ = ["Frame", "walk"]

Read = Callable[[int, int], bytes]

_SP, _LR, _PC = 13, 14, 15
_CALLEE_SAVED = range(4, 12)
_CODE_LOW, _CODE_HIGH = 0x00100000, 0x07FFFFFF
_PAGE = 0x1000
_SCAN_BYTES = 0x4000


@dataclass(frozen=True)
class Frame:
    """One call of the stack. ``pc`` (bit 0 clear) is the thread's pc in the first frame and the return address in the
    others, whose ``function``, ``file`` and ``line`` are those of the call before it. ``how`` says how this frame was
    found: ``"pc"``, ``"cfi"``, ``"prologue"``, ``"lr"`` or ``"scan"``. ``guessed``: the reader is not sure of this
    frame or of one before it."""

    pc: int
    function: Optional[str]
    file: Optional[str]
    line: Optional[int]
    how: str
    guessed: bool


# ---------------------------------------------------------------------------------------------------------------------
# .debug_frame


class _Rule(NamedTuple):
    """One row: the CFA is ``r[cfa_reg] + cfa_offset``; ``saved`` maps r4-r11 and lr to their offset from the CFA."""

    cfa_reg: int
    cfa_offset: int
    saved: Dict[int, int]


class _Fde(NamedTuple):
    start: int
    end: int
    addrs: List[int]
    rules: List[_Rule]


class _Cie(NamedTuple):
    code_align: int
    data_align: int
    program: bytes


class _Cursor:
    def __init__(self, data: bytes) -> None:
        self.data, self.at = data, 0

    def left(self) -> bool:
        return self.at < len(self.data)

    def fixed(self, size: int) -> int:
        piece = self.data[self.at:self.at + size]
        if len(piece) != size:
            raise ValueError("cut .debug_frame entry")
        self.at += size
        return int.from_bytes(piece, "little")

    def uleb(self, signed: bool = False) -> int:
        value = shift = 0
        while True:
            byte = self.fixed(1)
            value |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                return value - (1 << shift) if signed and byte & 0x40 else value


def _parse_cie(body: _Cursor) -> _Cie:
    version = body.fixed(1)
    if version != 1 or body.fixed(1) != 0:
        raise ValueError("a CIE of another version or with an augmentation")
    code_align, data_align = body.uleb(), body.uleb(signed=True)
    if body.fixed(1) != _LR:
        raise ValueError("a CIE whose return address is not lr")
    return _Cie(code_align, data_align, body.data[body.at:])


def _run_program(cie: _Cie, program: bytes, start: int) -> Tuple[List[int], List[_Rule], bool]:
    """The rows of one FDE as ``(addresses, rules, has_rules)``. An opcode outside the list raises ``ValueError``."""
    cfa_reg, cfa_offset = _SP, 0
    saved: Dict[int, int] = {}
    stack: List[Tuple[int, int, Dict[int, int]]] = []
    location = start
    addrs: List[int] = []
    rules: List[_Rule] = []
    has_rules = False
    for part, own in ((cie.program, False), (program, True)):
        ops = _Cursor(part)
        while ops.left():
            opcode = ops.fixed(1)
            high, low = opcode >> 6, opcode & 0x3F
            advance = None
            if high == 1:
                advance = low
            elif opcode in (0x02, 0x03, 0x04):
                advance = ops.fixed(1 << (opcode - 2))
            elif opcode == 0x00:
                continue
            if advance is not None:
                addrs.append(location)
                rules.append(_Rule(cfa_reg, cfa_offset, dict(saved)))
                location += advance * cie.code_align
                continue
            has_rules = has_rules or own
            if high == 2 or opcode == 0x05:
                register = low if high == 2 else ops.uleb()
                offset = ops.uleb() * cie.data_align
                if register in _CALLEE_SAVED or register == _LR:
                    saved[register] = offset
            elif high == 3 or opcode == 0x06:
                saved.pop(low if high == 3 else ops.uleb(), None)
            elif opcode == 0x0A:
                stack.append((cfa_reg, cfa_offset, dict(saved)))
            elif opcode == 0x0B:
                if not stack:
                    raise ValueError("restore_state with nothing remembered")
                cfa_reg, cfa_offset, saved = stack.pop()
            elif opcode == 0x0C:
                cfa_reg, cfa_offset = ops.uleb(), ops.uleb()
            elif opcode == 0x0D:
                cfa_reg = ops.uleb()
            elif opcode == 0x0E:
                cfa_offset = ops.uleb()
            else:
                raise ValueError(f"unknown CFA opcode {opcode:#x}")
    addrs.append(location)
    rules.append(_Rule(cfa_reg, cfa_offset, dict(saved)))
    return addrs, rules, has_rules


@lru_cache(maxsize=4)
def _cfi_table(code: Code) -> Tuple[List[int], List[_Fde]]:
    """The FDEs of ``.text`` that have rules, sorted by start, with their starts. A damaged or unknown entry is left
    out, so its function is read by its prologue."""
    text_start, text = code.section(".text")
    data = code.section(".debug_frame")[1]
    cies: Dict[int, _Cie] = {}
    found: List[_Fde] = []
    at = 0
    while at + 8 <= len(data):
        length = int.from_bytes(data[at:at + 4], "little")
        if length < 4 or length > len(data) - at - 4:
            break
        entry, at = at, at + 4 + length
        body = _Cursor(data[entry + 4:at])
        try:
            pointer = body.fixed(4)
            if pointer == 0xFFFFFFFF:
                cies[entry] = _parse_cie(body)
                continue
            start, size = body.fixed(4), body.fixed(4)
            if not text_start <= start < text_start + len(text) or pointer not in cies:
                continue
            addrs, rules, has_rules = _run_program(cies[pointer], body.data[body.at:], start)
        except ValueError:
            continue
        if has_rules:
            found.append(_Fde(start, start + size, addrs, rules))
    found.sort(key=lambda fde: fde.start)
    return [fde.start for fde in found], found


def _rule_at(code: Code, addr: int) -> Optional[_Rule]:
    starts, fdes = _cfi_table(code)
    index = bisect_right(starts, addr) - 1
    if index < 0 or addr >= fdes[index].end:
        return None
    fde = fdes[index]
    return fde.rules[bisect_right(fde.addrs, addr) - 1]
