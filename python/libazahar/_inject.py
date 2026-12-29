"""Faults on purpose, for testing what a program or a script does with them: a hang, an abort and a break written at a
thread's pc (``emu.inject``), and an SD card that cannot be written (``emu.sd_read_only``)."""
from __future__ import annotations

import os
import stat
import struct
import sys
from pathlib import Path
from typing import TYPE_CHECKING, FrozenSet, Optional, Tuple

from .errors import ArgumentError, HostError, StateError

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Injection", "KINDS"]

_THUMB_BIT = 1 << 5                                     # CPSR
# hang: b .     abort: mov r0,#0; ldr r0,[r0]; b .      break: mov r0,#0; svc 0x3C; b .
_ARM = {"hang": (0xEAFFFFFE,), "abort": (0xE3A00000, 0xE5900000, 0xEAFFFFFE),
        "break": (0xE3A00000, 0xEF00003C, 0xEAFFFFFE)}
_THUMB = {"hang": (0xE7FE,), "abort": (0x2000, 0x6800, 0xE7FE), "break": (0x2000, 0xDF3C, 0xE7FE)}
KINDS = tuple(_ARM)
_LONGEST = 12                                           # bytes
_CODE_TOP = 0x08000000                                  # a program's own code lies below
_MARKER = "sd.read-only"                                # in the workdir while the card is read-only


class Injection:
    """One injected fault. ``undo()`` (or leaving the ``with`` block) puts the code, the pc and r0 back, and sends back
    every other thread that ran into the injected code."""

    def __init__(self, emu: "Emulator", kind: str, tid: int, pc: int, r0: int, saved: bytes,
                 there: "FrozenSet[Tuple[int, int]]" = frozenset()) -> None:
        self.kind, self.tid, self.pc = kind, tid, pc
        self._emu, self._r0, self._saved = emu, r0, saved
        self._there = there                             # (tid, pc) of the threads that waited in these bytes before
        self._done = False

    def undo(self) -> None:
        """Put the bytes, the pc and r0 back; a second call does nothing, as does one after a reset, reboot or state
        load. StateError when the emulator has reported a crash of the program: it cannot go on."""
        if self._done:
            return
        emu = self._emu
        if not emu.closed:
            emu.memory.write(self.pc, self._saved)
            emu.set_reg(15, self.pc, tid=self.tid)
            emu.set_reg(0, self._r0, tid=self.tid)
        crashed = emu._crashed
        if not emu.closed and not crashed:
            self._send_back()
        self.drop()
        emu._injections = tuple(other for other in emu._injections if other is not self)
        if crashed:
            raise StateError("the program has already crashed: use reboot() or load_state()")
        if emu.closed:
            raise HostError("the emulator is closed")
        from . import _split
        _split.changed(emu, "undo", (self.kind,))

    def _send_back(self) -> None:
        """The pc is often in a system-call wrapper that all threads share. A thread that came to it ran the injected
        code and stands part way in what are the old bytes again: it goes back to the first one, with r0 = 0, the result
        of a system call that went well (its own is lost). A thread that waited there before the fault stays."""
        for tid, pc in _within(self._emu, self.pc, len(self._saved)) - self._there:
            if tid != self.tid:
                self._emu.set_reg(15, self.pc, tid=tid)
                self._emu.set_reg(0, 0, tid=tid)

    def drop(self) -> None:
        """Forget it: the memory it was written to is gone."""
        self._done = True

    def __enter__(self) -> "Injection":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.undo()


def inject(emu: "Emulator", kind: str, tid: Optional[int]) -> Injection:
    """``Emulator.inject`` without its refusals: write the code of ``kind`` at the pc of ``tid``."""
    if kind not in KINDS:
        raise ArgumentError(f"inject: kind must be one of {', '.join(KINDS)}, not {kind!r}")
    if tid is None:
        tid = main_thread(emu)
    regs = emu.regs(tid)
    code = _code(kind, bool(regs.cpsr & _THUMB_BIT))
    pc = regs.r[15]
    if any(abs(other.pc - pc) < _LONGEST for other in emu._injections):    # its undo would write the other's code back
        raise StateError(f"inject: another fault is written at {pc:#x} already: undo it first")
    saved = bytes(emu.memory.read(pc, len(code)))
    there = _within(emu, pc, len(code))
    emu.memory.write(pc, code)
    return Injection(emu, kind, tid, pc, regs.r[0], saved, there)


def _within(emu: "Emulator", pc: int, size: int) -> "FrozenSet[Tuple[int, int]]":
    """(tid, pc) of the threads that stand after ``pc`` in the ``size`` bytes there, their end included."""
    return frozenset((t.tid, t.pc) for t in emu.threads() if pc < t.pc <= pc + size)


def _code(kind: str, thumb: bool) -> bytes:
    words = (_THUMB if thumb else _ARM)[kind]
    return struct.pack(f"<{len(words)}{'H' if thumb else 'I'}", *words)


def main_thread(emu: "Emulator") -> int:
    """The lowest tid of the program's process: the one that has a thread in the program's own code."""
    threads = emu.threads()
    in_code = [t for t in threads if t.pc < _CODE_TOP]
    if not in_code:
        raise StateError("inject: no thread of the program to write to (run a frame first, or pass tid=)")
    pid = min(in_code, key=lambda t: t.tid).pid
    return min(t.tid for t in threads if t.pid == pid)


# ---- the card ----
def set_card(workdir: Path, sd: Path, read_only: bool) -> None:
    """``Emulator.sd_read_only``: change the mode of the card folder ``sd``'s files and folders."""
    if sys.platform == "win32":
        raise ArgumentError("sd_read_only is not available on Windows")
    if not read_only:
        restore_card(workdir, sd, always=True)          # its files can come from a state or a point of a read-only card
        return
    try:
        (workdir / _MARKER).touch()                     # before the first chmod: a kill in between is undone later
        _set_modes(sd, folder=0o500, file=0o400, topdown=False)
    except OSError as exc:
        raise HostError(f"cannot make the SD card read-only: {exc.strerror or exc}") from exc


def card_is_read_only(workdir: Path) -> bool:
    """True between ``sd_read_only(True)`` and what undoes it."""
    return (workdir / _MARKER).is_file()


def open_copy(workdir: Path, copy: Path) -> None:
    """Make a state's copy of a read-only card writable: the card it is loaded into later must be."""
    if card_is_read_only(workdir) and copy.is_dir():
        try:
            _set_modes(copy, folder=0o700, file=0o600, topdown=True)
        except OSError as exc:
            raise HostError(f"the state is saved, but its card {copy} is read-only: {exc.strerror or exc}") from exc


def restore_card(workdir: Path, sd: Path, always: bool = False) -> None:
    """Make the card writable again when :func:`set_card` left it read-only (also in an earlier process); ``always``
    does so without its mark."""
    marker = workdir / _MARKER
    if not always and not marker.is_file():
        return
    try:
        if sd.is_dir():
            _set_modes(sd, folder=0o700, file=0o600, topdown=True)
        if marker.is_file():
            marker.unlink()
    except OSError as exc:
        raise HostError(f"cannot make the SD card writable again: {exc.strerror or exc}") from exc


def _set_modes(root: Path, *, folder: int, file: int, topdown: bool) -> None:
    """chmod ``root`` and all below it, links left alone."""
    if topdown:
        os.chmod(root, folder)
    for path, folders, files in os.walk(root, topdown=topdown):
        for names, mode in ((folders, folder), (files, file)):
            for name in names:
                entry = os.path.join(path, name)
                if not stat.S_ISLNK(os.lstat(entry).st_mode):
                    os.chmod(entry, mode)
    if not topdown:
        os.chmod(root, folder)
