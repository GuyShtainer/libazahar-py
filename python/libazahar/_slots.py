"""The machine-wide instance cap: a fixed set of lock files, one ``flock`` each (docs/plans/phase-e.md 3.1).

A slot is the exclusive ``flock`` on ``slot-<k>.lock`` for ``k`` below the cap. The lock belongs to the open file
description, so the worker process that inherits the fd keeps the slot and the kernel frees it the moment that
process dies, however it dies; a parent that was SIGKILLed leaks nothing. Nothing is ever written into a lock file.
The process id of the last taker is noted in ``slot-<k>.holder`` beside it, only for the line a long wait prints.

The cap is machine-wide only if every user reads the same ``LAZ_MAX_INSTANCES``: a process with cap 5 takes slots
3 and 4 beside three cap-3 users. The folder, the cap and the timeout are read from the environment on every
call, never at import, so a test or a tool may change them between acquisitions.

On Windows the lock is a handle on ``slot-<k>.lock`` opened with share mode 0 (``CreateFile``): a second open of the
file fails with a sharing violation while any process holds a handle. The parent makes the handle inheritable only just
before its ``Popen`` (which passes it through ``PROC_THREAD_ATTRIBUTE_HANDLE_LIST`` alone) and closes its own copy right
after; the worker keeps it, and Windows closes it the moment the worker dies, however it dies (TerminateProcess
included). There ``Slot.fd`` is that handle number, not a C fd.
"""
from __future__ import annotations

import contextlib
import math
import os
import random
import sys
import time
import warnings
from pathlib import Path
from typing import List, Optional

from . import _paths
from .errors import ArgumentError, LoadWarning, SlotTimeout

_WIN = sys.platform == "win32"
if _WIN:
    import _winapi
else:
    import fcntl

__all__ = ["DEFAULT_CAP", "Slot", "SlotTimeout", "LoadWarning", "slot_dir", "cap", "acquire", "acquire_many", "warn_if_loaded", "waited_in",
           "probe_free", "try_lock"]

DEFAULT_CAP = 4                 # tools/speed_table.py cap_rule on a real 3D scene, docs/research/real-scene-v3.md
MAX_CAP = 64
DEFAULT_TIMEOUT_S = 3600.0
ROUND_SLEEP_S = 0.1
NOTE_AFTER_S = 5.0              # a wait this long is told on stderr, then again every NOTE_EVERY_S
NOTE_EVERY_S = 60.0
GROUP_SLEEP_S = (0.2, 1.0)      # a group's random wait between rounds, so two groups do not keep colliding


def slot_dir() -> Path:
    """The lock folder: ``LAZ_SLOT_DIR``, else ``~/Library/Caches/libazahar-py/slots`` (Linux:
    ``$XDG_CACHE_HOME`` or ``~/.cache``, then ``libazahar-py/slots``; Windows:
    ``%LOCALAPPDATA%\\libazahar-py\\slots``); created mode 0700."""
    text = os.environ.get("LAZ_SLOT_DIR")
    if text:
        folder = Path(text)
    elif _WIN:
        folder = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "libazahar-py" / "slots"
    else:
        folder = _paths.cache_dir("slots")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def cap() -> int:
    """The number of slots: ``LAZ_MAX_INSTANCES`` (an int 1..64), else DEFAULT_CAP. ArgumentError names the variable."""
    text = os.environ.get("LAZ_MAX_INSTANCES")
    if text is None:
        return DEFAULT_CAP
    try:
        value = int(text)
    except ValueError:
        raise ArgumentError(f"LAZ_MAX_INSTANCES={text!r} is not an integer from 1 to {MAX_CAP}") from None
    if not 1 <= value <= MAX_CAP:
        raise ArgumentError(f"LAZ_MAX_INSTANCES={value} is outside 1 to {MAX_CAP}")
    return value


def _timeout_default() -> float:
    text = os.environ.get("LAZ_SLOT_TIMEOUT")
    if text is None:
        return DEFAULT_TIMEOUT_S
    try:
        return float(text)
    except ValueError:
        raise ArgumentError(f"LAZ_SLOT_TIMEOUT={text!r} is not a number of seconds") from None


class Slot:
    """One held slot: ``index``, the lock file's ``fd`` (inheritable by a child on request; a HANDLE number on
    Windows), ``path`` and ``waited_s``. ``release()`` closes the fd (idempotent); a context manager."""

    def __init__(self, index: int, fd: int, path: Path, waited_s: float) -> None:
        self.index = index
        self.fd = fd
        self.path = path
        self.waited_s = waited_s
        self.acquired = time.time()

    def release(self) -> None:
        """Close the fd. The lock stays alive in any process that inherited the fd."""
        if self.fd >= 0:
            if _WIN:
                _winapi.CloseHandle(self.fd)
            else:
                os.close(self.fd)
            self.fd = -1

    def __enter__(self) -> "Slot":
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()


def waited_in(workdir: Path) -> float:
    """The seconds an Emulator waited for its slot, from ``<workdir>/slot.txt`` (0.0 when the file is missing)."""
    try:
        text = (Path(workdir) / "slot.txt").read_text(encoding="utf-8")
    except FileNotFoundError:
        return 0.0
    return float(dict(part.split("=", 1) for part in text.split())["waited_s"])


def warn_if_loaded(stacklevel: int = 3) -> None:
    """Warn (LoadWarning) when the 1-minute load average is above twice the core count."""
    if _WIN:
        return                          # no load average on Windows
    load = os.getloadavg()[0]
    cores = os.cpu_count() or 1
    if load > 2 * cores:
        warnings.warn(LoadWarning(f"load {load:.1f} is above 2 x {cores} cores; other sessions' emulators share "
                                  "this Mac"), stacklevel=stacklevel)


ERROR_SHARING_VIOLATION = 32
ERROR_LOCK_VIOLATION = 33
OPEN_ALWAYS = 4                 # _winapi (3.10) has OPEN_EXISTING only
FILE_ATTRIBUTE_NORMAL = 0x80


def _try_round_win(folder: Path, slots: int) -> Optional[tuple]:
    """Windows round: ``CreateFile`` share mode 0 (OPEN_ALWAYS); a sharing violation means the slot is held."""
    for index in range(slots):
        path = folder / f"slot-{index}.lock"
        try:
            handle = _winapi.CreateFile(str(path), _winapi.GENERIC_READ | _winapi.GENERIC_WRITE, 0, 0,
                                        OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0)
        except OSError as exc:
            if getattr(exc, "winerror", None) in (ERROR_SHARING_VIOLATION, ERROR_LOCK_VIOLATION):
                continue
            raise
        return index, int(handle), path
    return None


def _try_round(folder: Path, slots: int) -> Optional[tuple]:
    """One pass over the lock files; ``(index, fd, path)`` of the first free one, else None."""
    if _WIN:
        return _try_round_win(folder, slots)
    for index in range(slots):
        path = folder / f"slot-{index}.lock"
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            continue
        except BaseException:
            os.close(fd)
            raise
        return index, fd, path
    return None


def _win_try(path: Path) -> Optional[int]:
    """Windows: open ``path`` with share mode 0 (OPEN_ALWAYS); the handle, or None on a sharing violation."""
    try:
        return int(_winapi.CreateFile(str(path), _winapi.GENERIC_READ | _winapi.GENERIC_WRITE, 0, 0,
                                      OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0))
    except OSError as exc:
        if getattr(exc, "winerror", None) in (ERROR_SHARING_VIOLATION, ERROR_LOCK_VIOLATION):
            return None
        raise


def try_lock(path: Path) -> Optional[Slot]:
    """One non-blocking take of the lock file ``path`` (flock on POSIX, share mode 0 on Windows).

    Returns a Slot (``index`` -1) that holds it until ``release()``, or None when another holder has it. The file is
    made when missing.
    """
    path = Path(path)
    if _WIN:
        handle = _win_try(path)
        return None if handle is None else Slot(-1, handle, path, 0.0)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    return Slot(-1, fd, path, 0.0)


def probe_free(path: Path) -> bool:
    """True when nobody holds the lock file ``path``. Takes it for a moment and lets go at once."""
    lock = try_lock(path)
    if lock is None:
        return False
    lock.release()
    return True


def _holder_file(folder: Path, index: int) -> Path:
    return folder / f"slot-{index}.holder"


def _note_holder(folder: Path, index: int) -> None:
    """Write this process's id beside the lock it just took. It only serves the waiting line, so a failure is ignored."""
    with contextlib.suppress(OSError):
        _holder_file(folder, index).write_text(f"{os.getpid()}\n", encoding="ascii")


def _holders(folder: Path, slots: int) -> List[Optional[int]]:
    """The process id noted beside each lock, None where there is no readable note."""
    pids: List[Optional[int]] = []
    for index in range(slots):
        try:
            pids.append(int(_holder_file(folder, index).read_text(encoding="ascii")))
        except (OSError, ValueError):
            pids.append(None)
    return pids


class _WaitNote:
    """Says on stderr that an Emulator waits for a slot: after NOTE_AFTER_S, then every NOTE_EVERY_S."""

    def __init__(self, folder: Path, slots: int, limit: float, wanted: int = 1) -> None:
        self.folder, self.slots, self.limit, self.wanted = folder, slots, limit, wanted
        self.next_s = NOTE_AFTER_S

    def tell(self, waited: float) -> None:
        if waited < self.next_s:
            return
        self.next_s = waited + NOTE_EVERY_S
        pids = _holders(self.folder, self.slots)
        me = os.getpid()
        names = ", ".join("unknown" if pid is None else f"{pid} (this process)" if pid == me else str(pid) for pid in pids)
        what = "a free copy" if self.wanted == 1 else f"{self.wanted} free copies"
        line = (f"libazahar: waiting for {what}, {waited:.0f} s of at most {self.limit:.0f} s (LAZ_SLOT_TIMEOUT); "
                f"at most {self.slots} at once (LAZ_MAX_INSTANCES), last taken by process {names}")
        if all(pid == me for pid in pids):
            line += ". This process holds them all: close an Emulator first, or use `with Emulator(...)`"
        with contextlib.suppress(OSError, ValueError, AttributeError):      # no stderr, or a closed one
            print(line, file=sys.stderr, flush=True)


def acquire(timeout: Optional[float] = None) -> Slot:
    """Take a free slot, waiting up to ``timeout`` seconds (None: ``LAZ_SLOT_TIMEOUT``, default 3600).

    Raises SlotTimeout (a HostTimeout) when all are held, ArgumentError for a bad ``LAZ_MAX_INSTANCES``. Warns
    LoadWarning once when the machine is loaded.
    """
    limit = _timeout_default() if timeout is None else float(timeout)
    slots = cap()
    folder = slot_dir()
    warn_if_loaded()
    begin = time.monotonic()
    max_rounds = max(1, math.ceil(limit / ROUND_SLEEP_S) + 2)
    note = _WaitNote(folder, slots, limit)
    for _ in range(max_rounds):
        found = _try_round(folder, slots)
        waited = time.monotonic() - begin
        if found is not None:
            _note_holder(folder, found[0])
            return Slot(found[0], found[1], found[2], waited)
        if waited >= limit:
            break
        note.tell(waited)
        time.sleep(min(ROUND_SLEEP_S, max(limit - waited, 0.0)))
    raise SlotTimeout(limit, slots, folder)


def acquire_many(n: int, timeout: Optional[float] = None) -> List[Slot]:
    """Take ``n`` free slots at once, waiting up to ``timeout`` seconds (None: as :func:`acquire`).

    All or nothing: a round that finds fewer than ``n`` lets them all go before it waits, so a waiting group never keeps a
    slot from anyone and two groups cannot block each other. Raises ArgumentError at once when ``n`` is below 1 or above
    the cap, SlotTimeout when no round found ``n``. Warns LoadWarning once when the machine is loaded.
    """
    slots = cap()
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ArgumentError(f"the number of slots must be an integer, 1 or more, not {n!r}")
    if n > slots:
        raise ArgumentError(f"{n} emulators at once need {n} slots, and the cap is {slots}: raise LAZ_MAX_INSTANCES")
    limit = _timeout_default() if timeout is None else float(timeout)
    folder = slot_dir()
    warn_if_loaded()
    begin = time.monotonic()
    max_rounds = max(1, math.ceil(limit / GROUP_SLEEP_S[0]) + 2)
    note = _WaitNote(folder, slots, limit, wanted=n)
    for _ in range(max_rounds):
        held = _group_round(folder, slots, n, begin)
        if held:
            for slot in held:
                _note_holder(folder, slot.index)
            return held
        waited = time.monotonic() - begin
        if waited >= limit:
            break
        note.tell(waited)
        time.sleep(min(random.uniform(*GROUP_SLEEP_S), limit - waited))
    raise SlotTimeout(limit, slots, folder, wanted=n)


def _group_round(folder: Path, slots: int, n: int, begin: float) -> List[Slot]:
    """One try for ``n`` slots: all of them, or none held and an empty list."""
    held: List[Slot] = []
    try:
        while len(held) < n:
            found = _try_round(folder, slots)       # a lock this process holds counts as taken, so each find is a new one
            if found is None:
                break
            held.append(Slot(found[0], found[1], found[2], time.monotonic() - begin))
    except BaseException:
        _release_all(held)
        raise
    if len(held) < n:
        _release_all(held)
        return []
    return held


def _release_all(held: List[Slot]) -> None:
    for slot in held:
        slot.release()
