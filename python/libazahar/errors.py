"""Typed errors of libazahar (docs/plans/phase-d.md 4.5). Every error carries the host's text."""
from __future__ import annotations

import re
import signal as _signal
from pathlib import Path
from typing import Any, List, Optional

from . import _abi

__all__ = ["LibAzaharError", "ArgumentError", "BootError", "GuestError", "HostTimeout", "HostCrashed", "StateError",
           "NeedsLazpyCore", "GuestMemoryError", "HostError", "SlotTimeout", "LoadWarning", "SessionNotFound",
           "SessionEnded", "KeyboardError"]


class LibAzaharError(Exception):
    """Base class of every error this package raises on purpose.

    An error raised by a live instance (BootError, GuestError, HostTimeout, HostCrashed, StateError, HostError,
    GuestMemoryError) also carries ``workdir`` and ``log_path`` (both None on the others); its text then names
    ``host.log`` and the newest shot under ``shots/`` (both PNGs of a top and bottom pair), if any. The shot folder
    is read the first time the text is asked for, not when the error is made. With the call log on (``calls=``), a
    GuestError, HostTimeout or HostCrashed also carries ``calls_path``: the last calls, in ``<workdir>/calls.txt``."""

    workdir: Optional[Path] = None
    log_path: Optional[Path] = None
    calls_path: Optional[Path] = None
    _shot_name: Optional[str] = None
    _shot_looked: bool = False

    def __str__(self) -> str:
        text = super().__str__()
        if self.log_path is not None:
            if not self._shot_looked and self.workdir is not None:
                shots = newest_shots(self.workdir)
                self._shot_name = ", ".join(str(p.relative_to(self.workdir)) for p in shots) if shots else None
                self._shot_looked = True
            text += f"\n(evidence: {self.log_path}"
            text += f"; newest shot taken: {self._shot_name})" if self._shot_name else "; no shot taken)"
        if self.calls_path is not None:
            text += f"\n(calls: {self.calls_path})"
        return text


EVIDENCE_FIELDS = ("workdir", "log_path", "calls_path", "_shot_name", "_shot_looked")


def _state(exc: LibAzaharError) -> dict:
    """The evidence fields, so a pickled error keeps them (a custom ``__reduce__`` would drop ``__dict__``)."""
    return {k: v for k, v in exc.__dict__.items() if k in EVIDENCE_FIELDS}


def _shot_key(path: Path) -> tuple:
    """(folder, the shot's prefix): ``<prefix>_top.png`` and ``<prefix>_bottom.png`` share one."""
    stem = path.stem
    for tail in ("_top", "_bottom", "_right"):
        if stem.endswith(tail):
            stem = stem[:-len(tail)]
    return (path.parent, stem)


def newest_shots(workdir: Path) -> List[Path]:
    """The files of the newest shot under ``<workdir>/shots/``: the PNGs sharing one prefix (a top and a bottom file,
    which the host writes one after the other), sorted by name; empty when there is none. The newest is the prefix with
    the latest file time, so it does not matter which of the pair a file system stamps later."""
    try:
        groups: dict = {}
        for path in (Path(workdir) / "shots").rglob("*.png"):
            if path.is_file():
                groups.setdefault(_shot_key(path), []).append((path.stat().st_mtime_ns, path))
        if not groups:
            return []
        best = max(groups, key=lambda key: (max(t for t, _ in groups[key]), str(key[0]), key[1]))
        return sorted(p for _, p in groups[best])
    except OSError:
        return []


def attach_evidence(exc: BaseException, workdir: Path, log_path: Path) -> BaseException:
    """Give a live-instance error its ``workdir`` and ``log_path``. Other errors (and ``SlotTimeout``, raised before any
    worker exists), and an error already marked, pass through unchanged. Returns ``exc``."""
    if isinstance(exc, EVIDENCE_TYPES) and not isinstance(exc, SlotTimeout) and exc.log_path is None:
        exc.workdir = Path(workdir)
        exc.log_path = Path(log_path)
    return exc


class ArgumentError(LibAzaharError, ValueError):
    """A bad argument (a frame outside 1..N, a bad address, a bad option). It is also a ValueError."""


class BootError(LibAzaharError):
    """The core, Vulkan or the app failed to start (also the first frame's boot check)."""


class KeyboardError(LibAzaharError):
    """The app refused the answer a keyboard script gave it: the keyboard is still open and the batch ended at that
    frame. ``result`` holds the RunResult. Another ``emu.keyboard.answer()`` goes into the same keyboard."""

    def __init__(self, message: str, result: object = None) -> None:
        super().__init__(message)
        self.result = result


CRASH_FIELDS = ("exception", "pc", "lr", "thread", "fault", "where")


class GuestError(LibAzaharError):
    """The guest stopped with a fatal error; ``result`` holds the RunResult when there is one.

    When the program's crash report named them: ``exception`` (its type), ``pc`` and ``lr``, ``thread`` (the guest
    thread's id) and ``where`` (function and offset of ``pc``, when symbols are known). ``fault`` is the first unmapped
    load or store of the batch (a MemoryFault), else None. Each is None when unknown."""

    exception: Optional[str] = None
    pc: Optional[int] = None
    lr: Optional[int] = None
    thread: Optional[int] = None
    fault: Any = None
    where: Optional[str] = None

    def __init__(self, message: str, result: object = None) -> None:
        super().__init__(message)
        self.result = result
        self.fault = getattr(result, "fault", None)

    def set_crash(self, exception: str, pc: int, lr: int, thread: int) -> None:
        """The details as the host gives them: without a type nothing is known (with one, pc 0 is a jump to address 0), and
        a -1 thread is unknown."""
        self.exception = exception or None
        self.pc = pc if exception else None
        self.lr = lr if exception else None
        self.thread = thread if thread >= 0 else None

    def first_line(self) -> Optional[str]:
        """``the program crashed: <type> at <pc> (<where>), thread N; first fault: ...``, or None without a type."""
        if self.exception is None:
            return None
        line = f"the program crashed: {self.exception}"
        if self.pc is not None:
            line += f" at 0x{self.pc:08x}"
        if self.where is not None:
            line += f" ({self.where})"
        if self.pc == 0 and self.lr:        # a call through a null pointer: only lr tells who called
            line += f", called from 0x{self.lr:08x}"
        if self.thread is not None:
            line += f", thread {self.thread}"
        if self.fault is not None:          # its pc is the start of the block that made the access, so "near"
            what = {"load": "read", "store": "write"}.get(self.fault.kind, "access")
            line += f"; first fault: {what} of 0x{self.fault.addr:08x} near 0x{self.fault.pc:08x}"
        return line

    def __str__(self) -> str:
        first = self.first_line()
        return super().__str__() if first is None else f"{first}\n{super().__str__()}"

    def __reduce__(self):  # type: ignore[no-untyped-def]
        state = _state(self)
        state.update((key, value) for key, value in self.__dict__.items() if key in CRASH_FIELDS)
        return (GuestError, (self.args[0] if self.args else "", self.result), state)


class HostTimeout(LibAzaharError):
    """A call did not finish in time; the worker was killed and reaped."""

    def __init__(self, op: str, seconds: float, message: Optional[str] = None) -> None:
        text = f"{op} timed out after {seconds:.1f} s"
        if message:
            text += f" (last guest message: {message})"
        super().__init__(text)
        self.op = op
        self.seconds = seconds
        self.message = message

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (HostTimeout, (self.op, self.seconds, self.message), _state(self))


class HostCrashed(LibAzaharError):
    """The worker process died (a signal gives a negative return code)."""

    def __init__(self, returncode: int, signal_number: Optional[int], message: Optional[str] = None,
                 log_tail: str = "", err_tail: str = "", hint: str = "", detail: str = "") -> None:
        how = f"signal {signal_number}" if signal_number else f"exit code {returncode}"
        text = f"the worker died ({how})"
        if message:
            text += f"; last guest message: {message}"
        if hint:
            text += f"\n{hint}"
        if detail:                  # the core's version line and, for a crash, where it was
            text += f"\n{detail}"
        if log_tail:
            text += f"\n--- host.log tail ---\n{log_tail}"
        if err_tail:
            text += f"\n--- worker.err tail ---\n{err_tail}"
        super().__init__(text)
        self.returncode = returncode
        self.signal = signal_number
        self.message = message
        self.log_tail = log_tail
        self.err_tail = err_tail
        self.hint = hint
        self.detail = detail

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (HostCrashed, (self.returncode, self.signal, self.message, self.log_tail, self.err_tail, self.hint,
                              self.detail),
                _state(self))

    @staticmethod
    def signal_name(number: Optional[int]) -> str:
        """Name of a signal number, or its digits when unknown."""
        if number is None:
            return "none"
        try:
            return _signal.Signals(number).name
        except ValueError:
            return str(number)


class StateError(LibAzaharError):
    """A savestate could not be saved, read or restored (AZH_E_SAVESTATE), or a camera, NFC or system control call came at a
    moment the guest's state does not allow (a tag already on the reader, none on it, a frame left open, the lid closed
    at a POWER press)."""


class NeedsLazpyCore(LibAzaharError):
    """The call needs our patched core (AZH_E_NEEDS_LAZPY_CORE)."""


class GuestMemoryError(LibAzaharError):
    """A guest address range has an unmapped page (AZH_E_UNMAPPED). A read or write is all-or-nothing, so a failed write
    changed nothing. ``addr`` and ``length`` are the request (None when unknown)."""

    def __init__(self, message: str, addr: Optional[int] = None, length: Optional[int] = None) -> None:
        super().__init__(message)
        self.addr = addr
        self.length = length

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (GuestMemoryError, (self.args[0] if self.args else "", self.addr, self.length), _state(self))


class HostError(LibAzaharError):
    """Wrong call order, I/O, memory, an unsupported call, an ABI mismatch or a missing host."""


class SlotTimeout(HostTimeout):
    """No slot became free in time (a HostTimeout, so ``except HostTimeout`` still catches it). ``op`` is ``"slot"``;
    ``slots`` is the cap, ``folder`` the lock folder and ``wanted`` how many slots were asked for at once."""

    def __init__(self, seconds: float, slots: int, folder: Path, wanted: int = 1) -> None:
        super().__init__("slot", seconds)          # HostTimeout needs (op, seconds); there is no guest message here
        self.slots = slots
        self.folder = Path(folder)
        self.wanted = wanted
        self.args = (str(self),)

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (SlotTimeout, (self.seconds, self.slots, self.folder, self.wanted))

    def __str__(self) -> str:
        if self.wanted > 1:
            return (f"no {self.wanted} libazahar slots free at once after {self.seconds:g} s (there are {self.slots}); "
                    f"see {self.folder}")
        return f"no libazahar slot free after {self.seconds:g} s: all {self.slots} are held; see {self.folder}"


class SessionNotFound(LibAzaharError):
    """A live session name that does not exist (exit 14 on the command line)."""


class SessionEnded(LibAzaharError):
    """A live session that is no longer running (exit 14). ``end`` is its end record (``end.json``) as a dict."""

    def __init__(self, name: str, end: Optional[dict] = None) -> None:
        end = dict(end or {})
        super().__init__(f"live session {name} is not running (ended: {end.get('reason', 'unknown')})")
        self.name = name
        self.end = end

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (SessionEnded, (self.name, self.end))


EVIDENCE_TYPES = (BootError, GuestError, HostTimeout, HostCrashed, StateError, HostError, GuestMemoryError)


class LoadWarning(UserWarning):
    """The machine's 1-minute load average is above twice its core count."""


class HostCallError(Exception):
    """Internal: a negative return of an azh_* call with the host's error text."""

    def __init__(self, code: int, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code
        self.text = text


STOPPED_SAVE_TEXT = ("cannot save while the guest is stopped at a breakpoint, watchpoint, call stop or step: "
                     "continue it first with run() or step(); the stop must be read first (run() and step() return it)")
WIRELESS_SAVE_TEXT = "this copy is in a Wireless group and a state cannot hold the link: link.close() first"
INTERPRETER_TEXT = ("breakpoints are refused under the interpreter (citra_use_cpu_jit=disabled): run on the JIT; "
                    "registers and step() still work")


GUEST_DEVICE_OPS = ("camera", "nfc_place", "nfc_remove", "nfc_read", "nfc_state")
WIRELESS_OPS = ("net_enable", "net_run", "net_state")
CONTROL_OPS = ("lid_set", "lid_get", "battery_set", "battery_get", "power_press", "voice_mask", "voice_table",
               "tex_watch", "tex_list", "read_phys", "slider", "steps", "cycles", "cheat_count", "cheat_get", "cheat_set",
               "calls_watch", "draw_watch", "draw_list", "gpu_load", "app_events", "running", "home_resume", "home_close", "net_mode",
               "keyboard_answer", "keyboard_clear", "keyboard_rows", "keyboard_marks", "keyboard_waiting", "sd_fault", "sd_fault_state",
               "hot", "hot_read", "hot_own",
               "align", "cover_ran_watch", "cover_ran_read")
KEYBOARD_SAVE_MARK = "software keyboard is waiting"            # part of the host's text when it refuses a state
_REFUSED_AT = re.compile(r"frame (\d+): ")


def refused_frame(text: str) -> Optional[int]:
    """The batch frame whose camera or NFC event the core refused (the host's text then starts ``frame N: ``), else None."""
    match = _REFUSED_AT.match(text)
    return int(match.group(1)) if match else None


def _is_guest_device_order(text: str, op: str) -> bool:
    """True for an AZH_E_ORDER about the camera or the NFC reader: from one of their ops, or from an event of a batch."""
    return op in GUEST_DEVICE_OPS or (op == "run" and (refused_frame(text) is not None or "run on first" in text))


def from_code(code: int, text: str, during_start: bool = False, op: str = "") -> Exception:
    """Map an AZH_E_* code and the host's text to the exception to raise (ArgumentError for AZH_E_ARG). ``op`` is the
    worker op that failed: a save that is refused while the guest is stopped or in a wireless link (AZH_E_ORDER) is a
    StateError, and so is a wireless, camera, NFC or system control call at the wrong moment, or such an event; a break
    under the interpreter (AZH_E_UNSUPPORTED) and a watch range that is not mapped are ArgumentErrors."""
    if code == _abi.AZH_E_ORDER and op in ("save_state", "raw_save"):
        if text.startswith("wireless:"):
            return StateError(WIRELESS_SAVE_TEXT)
        if KEYBOARD_SAVE_MARK in text:
            return StateError(text)
        return StateError(f"{STOPPED_SAVE_TEXT} ({text})")
    if code == _abi.AZH_E_ORDER and (op in WIRELESS_OPS or op in CONTROL_OPS or _is_guest_device_order(text, op)):
        return StateError(text)
    if code == _abi.AZH_E_UNSUPPORTED and op in ("break", "break_call"):
        return ArgumentError(f"{INTERPRETER_TEXT} ({text})")
    if code == _abi.AZH_E_UNSUPPORTED and op == "watch":
        return ArgumentError(f"the watch range is not mapped in the guest ({text})")
    if code == _abi.AZH_E_ARG:
        return ArgumentError(text)
    if code == _abi.AZH_E_BOOT or (during_start and code in (_abi.AZH_E_CORE, _abi.AZH_E_VULKAN)):
        return BootError(text)
    if code == _abi.AZH_E_SAVESTATE:
        return StateError(text)
    if code == _abi.AZH_E_NEEDS_LAZPY_CORE:
        return NeedsLazpyCore(text)
    if code == _abi.AZH_E_UNMAPPED:
        return GuestMemoryError(text)
    return HostError(text)
