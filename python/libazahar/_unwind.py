"""The call stack of one guest thread, from its registers and memory. No emulator and standard library only.

A frame is stepped with the ELF's ``.debug_frame`` rules (``"cfi"``); a function without them is read from its start
to the pc (``"prologue"``, or ``"lr"`` while the return address is still in the register). Without an ELF the stack
is scanned for return addresses (``"scan"``). A confident wrong frame is the worst result: where the reader is not
sure the frame is marked ``guessed``, and where it cannot tell, the walk ends. Where the guest's code at a frame is
not the ELF's, every frame is marked ``guessed``.
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, replace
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
    frame or of one before it, or the guest's code at some frame is not the ELF's."""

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
    initial: _Rule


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
            if shift >= 70:
                raise ValueError("a LEB128 number is too long")


def _parse_cie(body: _Cursor) -> _Cie:
    version = body.fixed(1)
    if version != 1 or body.fixed(1) != 0:
        raise ValueError("a CIE of another version or with an augmentation")
    code_align, data_align = body.uleb(), body.uleb(signed=True)
    if body.fixed(1) != _LR:
        raise ValueError("a CIE whose return address is not lr")
    cie = _Cie(code_align, data_align, _Rule(_SP, 0, {}))
    _addrs, rules, _has_rules = _run_program(cie, body.data[body.at:], 0, 1 << 32)
    if len(rules) != 1:
        raise ValueError("a CIE whose program advances")
    return cie._replace(initial=rules[0])


def _run_program(cie: _Cie, program: bytes, start: int, end: int) -> Tuple[List[int], List[_Rule], bool]:
    """The rows of one program as ``(addresses, rules, has_rules)``, from the CIE's end state. An opcode outside the
    list, or an advance past ``end``, raises ``ValueError``."""
    cfa_reg, cfa_offset = cie.initial.cfa_reg, cie.initial.cfa_offset
    saved = dict(cie.initial.saved)
    stack: List[Tuple[int, int, Dict[int, int]]] = []
    location = start
    addrs: List[int] = []
    rules: List[_Rule] = []
    has_rules = False
    ops = _Cursor(program)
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
            if location > end:
                raise ValueError("a program that advances past its function")
            continue
        has_rules = True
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
            addrs, rules, has_rules = _run_program(cies[pointer], body.data[body.at:], start, start + size)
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


# ---------------------------------------------------------------------------------------------------------------------
# The prologue reader: what one instruction does to sp, lr and the flow


class _Op(NamedTuple):
    """``delta``: bytes sp moves down (None: a write the reader does not know). ``pushed``/``popped``: registers it
    stores below or loads from the old sp, lowest address first. ``flow``: "next", "branch", "end" or "table"."""

    size: int
    delta: Optional[int] = 0
    pushed: Tuple[int, ...] = ()
    popped: Tuple[int, ...] = ()
    lr_lost: bool = False
    flow: str = "next"
    target: int = 0
    conditional: bool = False


def _signed(value: int, bits: int) -> int:
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def _registers(mask: int) -> Tuple[int, ...]:
    return tuple(index for index in range(16) if mask >> index & 1)


def _write_to(register: int, size: int = 4, conditional: bool = False) -> _Op:
    """An instruction that puts a value the reader does not know into ``register``."""
    return _Op(size, delta=None if register == _SP else 0, lr_lost=register == _LR, conditional=conditional)


def _decode_thumb(half: int, following: Optional[int], addr: int) -> _Op:
    if half & 0xF800 == 0xF000 and following is not None and following & 0xF800 in (0xF800, 0xE800):
        return _Op(4, lr_lost=True)
    if half & 0xFE00 == 0xB400:
        pushed = _registers((half & 0xFF) | (0x4000 if half & 0x100 else 0))
        return _Op(2, delta=4 * len(pushed), pushed=pushed)
    if half & 0xFE00 == 0xBC00:
        popped = _registers((half & 0xFF) | (0x8000 if half & 0x100 else 0))
        return _Op(2, delta=-4 * len(popped), popped=popped, flow="end" if half & 0x100 else "next")
    if half & 0xFF00 == 0xB000:
        amount = (half & 0x7F) * 4
        return _Op(2, delta=amount if half & 0x80 else -amount)
    if half & 0xFC00 == 0x4400:
        kind, source = half >> 8 & 3, half >> 3 & 15
        dest = (half & 7) | (half >> 4 & 8)
        if kind == 3:
            return _Op(2, lr_lost=True) if half & 0x80 else _Op(2, flow="end")
        if kind == 1:
            return _Op(2)
        if dest == _PC:
            return _Op(2, flow="end" if source == _LR else "table")
        return _write_to(dest, size=2)
    if half & 0xF000 == 0xD000:
        condition = half >> 8 & 15
        if condition == 15:
            return _Op(2)
        if condition == 14:
            return _Op(2, flow="end")
        return _Op(2, flow="branch", target=addr + 4 + _signed(half & 0xFF, 8) * 2, conditional=True)
    if half & 0xF800 == 0xE000:
        return _Op(2, flow="branch", target=addr + 4 + _signed(half & 0x7FF, 11) * 2)
    return _Op(2)


def _decode_arm(word: int, addr: int) -> _Op:
    condition = word >> 28
    if condition == 15:
        return _Op(4, lr_lost=word & 0xFE000000 == 0xFA000000)
    conditional = condition != 14
    group = word >> 25 & 7
    rn, rd = word >> 16 & 15, word >> 12 & 15
    if word & 0x0FFFFFF0 == 0x012FFF10:
        return _Op(4, flow="end", conditional=conditional)
    if word & 0x0FFFFFF0 == 0x012FFF30:
        return _Op(4, lr_lost=True, conditional=conditional)
    if group == 5:
        if word & 0x01000000:
            return _Op(4, lr_lost=True, conditional=conditional)
        return _Op(4, flow="branch", target=addr + 8 + _signed(word & 0xFFFFFF, 24) * 4, conditional=conditional)
    if group in (0, 1):
        return _decode_arm_data(word, conditional)
    if group in (2, 3):
        return _decode_arm_single(word, conditional)
    if group == 4:
        return _decode_arm_block(word, conditional)
    return _decode_arm_coprocessor(word, conditional)


def _decode_arm_data(word: int, conditional: bool) -> _Op:
    """Data processing, multiplies, the extra loads and stores, and the miscellaneous instructions."""
    immediate = bool(word & 0x02000000)
    rn, rd = word >> 16 & 15, word >> 12 & 15
    if not immediate and word & 0x90 == 0x90:
        if word & 0x60:
            return _decode_arm_extra(word, conditional)
        lost = _LR in (rn, rd)
        return _Op(4, delta=None if _SP in (rn, rd) and not word & 0x01000000 else 0, lr_lost=lost,
                   conditional=conditional)
    opcode, sets_flags = word >> 21 & 15, bool(word & 0x00100000)
    if 8 <= opcode <= 11:
        if sets_flags or rd == _PC:
            return _Op(4)
        return _write_to(rd, conditional=conditional)
    if rd == _PC:
        source = word & 15
        if opcode == 13 and not immediate and source == _LR:
            return _Op(4, flow="end", conditional=conditional)
        return _Op(4, flow="table", conditional=conditional)
    if rd == _SP and rn == _SP and immediate and opcode in (2, 4):
        rotate = (word >> 8 & 15) * 2
        value = word & 0xFF
        value = (value >> rotate | value << (32 - rotate)) & 0xFFFFFFFF
        return _Op(4, delta=value if opcode == 2 else -value, conditional=conditional)
    return _write_to(rd, conditional=conditional)


def _decode_arm_extra(word: int, conditional: bool) -> _Op:
    """``ldrh``, ``strh``, ``ldrsb``, ``ldrsh``, ``ldrd`` and ``strd``."""
    pre, up, immediate = word >> 24 & 1, word >> 23 & 1, word >> 22 & 1
    load, kind = word >> 20 & 1, word >> 5 & 3
    rn, rt = word >> 16 & 15, word >> 12 & 15
    double = not load and kind in (2, 3)
    loaded = (rt, rt + 1) if double and kind == 2 else (rt,) if load else ()
    delta: Optional[int] = 0
    pushed: Tuple[int, ...] = ()
    popped: Tuple[int, ...] = ()
    if rn == _SP and (not pre or word >> 21 & 1):
        amount = (word >> 4 & 0xF0) | (word & 15)
        delta = None if not immediate else -amount if up else amount
        if double and kind == 3 and pre and not up:
            pushed = (rt, rt + 1)
        elif not pre and up:
            popped = loaded
    if _SP in loaded:
        delta = None
    return _Op(4, delta=delta, pushed=pushed, popped=popped, lr_lost=_LR in loaded and _LR not in popped,
               conditional=conditional)


def _decode_arm_single(word: int, conditional: bool) -> _Op:
    """``ldr``, ``str``, their byte forms, and the media instructions that share the group."""
    register_offset, pre, up = word >> 25 & 1, word >> 24 & 1, word >> 23 & 1
    byte, load = word >> 22 & 1, word >> 20 & 1
    rn, rt = word >> 16 & 15, word >> 12 & 15
    if register_offset and word & 0x10:
        return _write_to(rt, conditional=conditional)
    delta: Optional[int] = 0
    pushed: Tuple[int, ...] = ()
    popped: Tuple[int, ...] = ()
    if rn == _SP and (not pre or word >> 21 & 1):
        amount = word & 0xFFF
        delta = None if register_offset else -amount if up else amount
        if not byte and not load and pre and not up:
            pushed = (rt,)
        elif not byte and load and not pre and up:
            popped = (rt,)
    flow = "next"
    if load and rt == _PC:
        flow = "table" if rn == _PC and register_offset else "end"
    if load and rt == _SP:
        delta = None
    return _Op(4, delta=delta, pushed=pushed, popped=popped, flow=flow,
               lr_lost=bool(load) and rt == _LR and not popped, conditional=conditional)


def _decode_arm_block(word: int, conditional: bool) -> _Op:
    """``ldm`` and ``stm``, ``push`` and ``pop``."""
    pre, up, writeback, load = word >> 24 & 1, word >> 23 & 1, word >> 21 & 1, word >> 20 & 1
    rn = word >> 16 & 15
    regs = _registers(word & 0xFFFF)
    flow = "end" if load and _PC in regs else "next"
    delta: Optional[int] = 0
    pushed: Tuple[int, ...] = ()
    popped: Tuple[int, ...] = ()
    if rn == _SP and writeback:
        delta = -4 * len(regs) if up else 4 * len(regs)
        if not load and pre and not up:
            pushed = regs
        elif load and up and not pre:
            popped = regs
    if load and _SP in regs:
        delta = None
    return _Op(4, delta=delta, pushed=pushed, popped=popped, flow=flow,
               lr_lost=bool(load) and _LR in regs and not popped, conditional=conditional)


def _decode_arm_coprocessor(word: int, conditional: bool) -> _Op:
    """``vpush``, ``vpop`` and the other VFP moves; ``svc`` changes neither sp nor the user lr."""
    if word & 0x0F000000 == 0x0F000000:
        return _Op(4)
    rn, rd = word >> 16 & 15, word >> 12 & 15
    if word & 0x0FE00000 == 0x0C400000:
        return _Op(4, lr_lost=bool(word & 0x00100000) and _LR in (rn, rd), conditional=conditional)
    if word & 0x0E000000 == 0x0C000000:
        if rn != _SP or not word >> 21 & 1:
            return _Op(4)
        amount = (word & 0xFF) * 4
        return _Op(4, delta=-amount if word >> 23 & 1 else amount, conditional=conditional)
    if word & 0x0F100010 == 0x0E100010 and rd != _PC:
        return _write_to(rd, conditional=conditional)
    return _Op(4)


# ---------------------------------------------------------------------------------------------------------------------
# The prologue reader: every path from the function's start to the pc

_LOST = -1
_STATES_PER_ADDRESS = 4


class _State(NamedTuple):
    """``depth``: bytes below the entry sp (None: unknown). ``lr``: None while in the register, ``_LOST``, or the
    distance below the entry sp of its saved copy. ``saved``: ``(register, distance)`` of r4-r11."""

    depth: Optional[int]
    lr: Optional[int]
    saved: Tuple[Tuple[int, int], ...]


class _Prologue(NamedTuple):
    depth: int
    lr: Optional[int]
    saved: Tuple[Tuple[int, int], ...]
    sure: bool


def _apply(state: _State, op: _Op) -> _State:
    lr, saved = state.lr, dict(state.saved)
    if op.lr_lost and lr is None:
        lr = _LOST
    if state.depth is None or op.delta is None:
        return _State(None, lr, state.saved)
    depth = state.depth + op.delta
    for index, register in enumerate(op.pushed):
        slot = depth - 4 * index
        if register == _LR and lr is None:
            lr = slot
        elif register in _CALLEE_SAVED:
            saved.setdefault(register, slot)
    for index, register in enumerate(op.popped):
        if register == _LR:
            lr = None if lr == state.depth - 4 * index else _LOST
    # What sp has moved above is gone: a saved lr that was not loaded back cannot be found again.
    if lr is not None and lr > depth:
        lr = _LOST
    return _State(depth, lr, tuple(sorted((reg, slot) for reg, slot in saved.items() if slot <= depth)))


def _fetch(code: Code, text_start: int, text: bytes, addr: int) -> Optional[_Op]:
    """The instruction at ``addr``, None for data or past the section."""
    kind = code.kind_at(addr)
    at = addr - text_start
    size = 2 if kind == "thumb" else 4
    if kind == "data" or at < 0 or at + size > len(text):
        return None
    if kind == "arm":
        return _decode_arm(int.from_bytes(text[at:at + 4], "little"), addr)
    following = int.from_bytes(text[at + 2:at + 4], "little") if at + 4 <= len(text) else None
    return _decode_thumb(int.from_bytes(text[at:at + 2], "little"), following, addr)


def _read_prologue(code: Code, function: Function, pc: int) -> Optional[_Prologue]:
    """The frame of ``function`` at the instruction that holds ``pc``, from every path that reaches it; None when the
    reader cannot tell. ``sure`` is False when the paths differ or only a jump table leads there."""
    text_start, text = code.section(".text")
    at_pc: List[_State] = []
    jumps: List[_State] = []
    seen: Dict[int, List[_State]] = {}
    complete = True
    work: List[Tuple[int, _State]] = [(function.start, _State(0, None, ()))]
    done = 0
    while done < len(work):
        addr, state = work[done]
        done += 1
        if not function.start <= addr < function.end:
            continue
        states = seen.setdefault(addr, [])
        if state in states:
            continue
        if len(states) >= _STATES_PER_ADDRESS:
            complete = False
            continue
        states.append(state)
        op = _fetch(code, text_start, text, addr)
        if op is None:
            continue
        if addr <= pc < addr + op.size:
            at_pc.append(state)
        following = addr + op.size
        if op.flow == "branch":
            work.append((op.target, state))
            if op.conditional:
                work.append((following, state))
            continue
        if op.flow == "table":
            jumps.append(state)
        if op.flow != "next":
            if op.conditional:
                work.append((following, state))
            continue
        after = _apply(state, op)
        work.append((following, after))
        if op.conditional and after != state:
            work.append((following, state))
    return _choose(at_pc, jumps, complete)


def _choose(at_pc: List[_State], jumps: List[_State], complete: bool) -> Optional[_Prologue]:
    if not at_pc:
        if not jumps or len(set(jumps)) != 1:
            return None
        at_pc, complete = jumps[:1], False
    if any(state.depth is None for state in at_pc):
        return None
    usable = [state for state in at_pc if state.lr != _LOST]
    if not usable:
        return None
    first = usable[0]
    return _Prologue(first.depth, first.lr, first.saved, complete and len(set(at_pc)) == 1)


# ---------------------------------------------------------------------------------------------------------------------
# The walk


class _Step(NamedTuple):
    """From one frame to its caller: the return address (bit 0 = Thumb), the caller's sp and registers."""

    ret: int
    sp: int
    registers: List[int]
    how: str
    sure: bool
    last: bool = False


def _word(read: Read, addr: int) -> int:
    return int.from_bytes(read(addr & 0xFFFFFFFF, 4), "little")


def _is_call(ret: int, half: Callable[[int], int]) -> bool:
    """Whether the instruction before the return address ``ret`` (bit 0 = Thumb) calls. ``half`` reads 16 bits."""
    addr = ret & ~1
    if ret & 1:
        last = half(addr - 2)
        if last & 0xFF87 == 0x4780:
            return True
        return last & 0xF800 in (0xF800, 0xE800) and half(addr - 4) & 0xF800 == 0xF000
    word = half(addr - 4) | half(addr - 2) << 16
    if word >> 28 == 15:
        return word & 0xFE000000 == 0xFA000000
    return word & 0x0F000000 == 0x0B000000 or word & 0x0FFFFFF0 == 0x012FFF30


def _follows_call(code: Code, ret: int) -> bool:
    """``_is_call`` over the ELF: also False outside ``.text`` or where the marks give another state."""
    text_start, text = code.section(".text")
    addr = ret & ~1
    before = addr - (2 if ret & 1 else 4)
    if not (ret & 1 or not addr & 3) or not text_start + 4 <= addr < text_start + len(text):
        return False
    if code.kind_at(before) != ("thumb" if ret & 1 else "arm"):
        return False
    return _is_call(ret, lambda at: int.from_bytes(text[at - text_start:at - text_start + 2], "little"))


def _from_lr(registers: List[int], sure: bool, last: bool = False) -> _Step:
    return _Step(registers[_LR], registers[_SP], registers, "lr", sure, last)


def _step(read: Read, code: Code, registers: List[int], pc: int, first: bool) -> Optional[_Step]:
    """The caller of the frame at ``pc``, not yet checked; None ends the walk."""
    text_start, text = code.section(".text")
    lookup = pc if first else pc - 1
    if first and not text_start <= pc < text_start + len(text):
        return _from_lr(registers, sure=False)
    rule = _rule_at(code, lookup)
    if rule is not None:
        return _step_cfi(read, rule, registers, first)
    function = code.function_at(lookup)
    if function is None:
        # No start to read from, so nothing is known about sp: lr alone, and no further.
        return _from_lr(registers, sure=False, last=True) if first else None
    found = _read_prologue(code, function, lookup)
    if found is None or (found.lr is None and not first):
        return None
    entry = registers[_SP] + found.depth
    caller = list(registers)
    for register, distance in found.saved:
        caller[register] = _word(read, entry - distance)
    caller[_SP] = entry
    if found.lr is None:
        return _Step(registers[_LR], entry, caller, "lr", found.sure)
    return _Step(_word(read, entry - found.lr), entry, caller, "prologue", found.sure)


def _step_cfi(read: Read, rule: _Rule, registers: List[int], first: bool) -> Optional[_Step]:
    if rule.cfa_reg != _SP and rule.cfa_reg not in _CALLEE_SAVED:
        return None
    if _LR not in rule.saved and not first:
        return None
    cfa = (registers[rule.cfa_reg] + rule.cfa_offset) & 0xFFFFFFFF
    caller = list(registers)
    for register, offset in rule.saved.items():
        caller[register] = _word(read, cfa + offset)
    caller[_SP] = cfa
    ret = caller[_LR] if _LR in rule.saved else registers[_LR]
    return _Step(ret, cfa, caller, "cfi", True)


def _frame(code: Optional[Code], lines: object, pc: int, lookup: int, how: str, guessed: bool) -> Frame:
    function = code.function_at(lookup) if code is not None else None
    place = lines.at(lookup) if lines is not None else None  # type: ignore[attr-defined]
    file, line = place if place is not None else (None, None)
    return Frame(pc, function.name if function is not None else None, file, line, how, guessed)


def _matches_elf(read: Read, code: Code, addr: int) -> bool:
    """Whether the guest's word at ``addr`` is the ELF's; True outside ``.text``, False where it cannot be read."""
    text_start, text = code.section(".text")
    at = (addr & ~3) - text_start
    if not 0 <= at < len(text):
        return True
    expected = text[at:at + 4]
    try:
        return read(text_start + at, len(expected)) == expected
    except GuestMemoryError:
        return False


def _walk_code(read: Read, regs: Registers, code: Code, lines: object, limit: int) -> List[Frame]:
    registers = list(regs.r)
    pc = registers[_PC] & ~1
    frames = [_frame(code, lines, pc, pc, "pc", False)]
    # The frames are read from the ELF: where the guest runs other code, none of them can be trusted.
    same = _matches_elf(read, code, pc)
    guessed = False
    first = True
    while len(frames) < limit:
        try:
            step = _step(read, code, registers, pc, first)
        except GuestMemoryError:
            break
        if step is None or not _follows_call(code, step.ret):
            break
        if step.sp < registers[_SP] or (step.sp == registers[_SP] and not first):
            break
        guessed = guessed or not step.sure
        pc, registers, first = step.ret & ~1, step.registers, False
        frames.append(_frame(code, lines, pc, pc - 1, step.how, guessed))
        same = same and _matches_elf(read, code, pc - 1)
        if step.last:
            break
    return frames if same else [replace(frame, guessed=True) for frame in frames]


class _PageReader:
    """``half(addr)`` over guest code, one request for each 4 KB page."""

    def __init__(self, read: Read) -> None:
        self._read = read
        self._pages: Dict[int, Optional[bytes]] = {}

    def half(self, addr: int) -> int:
        page = addr & ~(_PAGE - 1)
        if page not in self._pages:
            try:
                self._pages[page] = self._read(page, _PAGE)
            except GuestMemoryError:
                self._pages[page] = None
        data = self._pages[page]
        return 0 if data is None else int.from_bytes(data[addr - page:addr - page + 2], "little")

    def follows_call(self, ret: int) -> bool:
        """The value is checked before any code is read."""
        if not _CODE_LOW <= ret <= _CODE_HIGH or (not ret & 1 and ret & 3):
            return False
        return _is_call(ret, self.half)


def _scan(read: Read, regs: Registers, lines: object, limit: int) -> List[Frame]:
    """Without an ELF: every word above sp that follows a call, all of them guessed."""
    code_pages = _PageReader(read)
    pc = regs.pc & ~1
    frames = [_frame(None, lines, pc, pc, "pc", False)]

    def keep(value: int, how: str) -> None:
        if len(frames) < limit and code_pages.follows_call(value):
            at = value & ~1
            frames.append(_frame(None, lines, at, at - 1, how, True))

    if not _CODE_LOW <= pc <= _CODE_HIGH:
        keep(regs.r[_LR], "lr")
    addr = (regs.r[_SP] + 3) & ~3
    end = min(addr + _SCAN_BYTES, 0x100000000)
    while addr < end and len(frames) < limit:
        size = min(_PAGE - (addr & (_PAGE - 1)), end - addr)
        try:
            data = read(addr, size)
        except GuestMemoryError:
            break
        for at in range(0, size, 4):
            keep(int.from_bytes(data[at:at + 4], "little"), "scan")
        addr += size
    return frames


def walk(read: Read, regs: Registers, code: Optional[Code], lines: object, limit: int) -> Tuple[Frame, ...]:
    """The call stack of a thread with the registers ``regs``, innermost first, at most ``limit`` frames (the first is
    always there). ``read(addr, n)`` gives guest memory and raises ``GuestMemoryError``; ``code`` is None without an
    ELF; ``lines`` is anything with ``at(addr) -> (file, line) or None``, or None. A broken stack never raises: the
    frames found so far are returned."""
    if code is None:
        return tuple(_scan(read, regs, lines, limit))
    return tuple(_walk_code(read, regs, code, lines, limit))
