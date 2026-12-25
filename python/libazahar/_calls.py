"""The call log: ``calls.ring``, which core lazpy.7 writes (host/azhost.h, "ABI 13"), read here.

Only the file is read, so :func:`last` and :func:`waiting` work when the worker has died. :func:`watch` is the one
function that talks to the worker; it takes ``request(op, *args)`` as ``_controls`` does. Nothing is hidden or
filtered: the log holds what the app sent and got.
"""
from __future__ import annotations

import mmap
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Tuple, Union

from .errors import ArgumentError, HostError

__all__ = ["Call", "CallList", "ThreadWait", "WaitList", "WARNING", "watch", "last", "waiting", "write_text", "forget"]

WARNING = ("Unhidden log: it can hold a user name, friend key, console number and file paths. "
           "Read it before you post it.")
RING_NAME = "calls.ring"
TEXT_NAME = "calls.txt"
TEXT_ROWS = 50

_MAGIC = 0x4C43414C
_ROWS = 4096
_THREADS = 64
_WORDS = 8
_HEAD = struct.Struct("<IIQQI9I")
_ROW = struct.Struct("<QQIIIIIIII8I8I16s48s80s")
_THREAD = struct.Struct("<QIIII2I")
_ENTRY_BYTES = _THREAD.size + _ROW.size
_ROWS_AT = _HEAD.size
_THREADS_AT = _ROWS_AT + _ROWS * _ROW.size
RING_BYTES = _THREADS_AT + _THREADS * _ENTRY_BYTES

_KINDS = {1: "service", 2: "svc", 3: "mark"}
_STATUSES = {1: "done", 2: "waiting", 3: "unseen", 4: "before_log", 5: "not_implemented"}
_ENTRY_LIVE = 1
_WAITING_THREAD = range(2, 8)
_THREAD_NAMES = ("running", "ready", "wait_arbiter", "wait_sleep", "wait_ipc", "wait_synch_any", "wait_synch_all",
                 "wait_hle_event", "dormant", "dead")
_SUMMARIES = {0: "success", 1: "nothing happened", 2: "would block", 3: "out of resource", 4: "not found",
              5: "invalid state", 6: "not supported", 7: "invalid argument", 8: "wrong argument", 9: "canceled",
              10: "status changed", 11: "internal"}
_SVC_NAMES = dict((int(number, 16), name) for number, name in (item.split(":") for item in (
    "01:ControlMemory 02:QueryMemory 03:ExitProcess 08:CreateThread 09:ExitThread 0A:SleepThread 0B:GetThreadPriority "
    "0C:SetThreadPriority 11:GetCurrentProcessorNumber 12:Run 13:CreateMutex 14:ReleaseMutex 15:CreateSemaphore "
    "16:ReleaseSemaphore 17:CreateEvent 18:SignalEvent 19:ClearEvent 1A:CreateTimer 1B:SetTimer 1C:CancelTimer "
    "1D:ClearTimer 1E:CreateMemoryBlock 1F:MapMemoryBlock 20:UnmapMemoryBlock 21:CreateAddressArbiter "
    "22:ArbitrateAddress 23:CloseHandle 24:WaitSynchronization1 25:WaitSynchronizationN 27:DuplicateHandle "
    "28:GetSystemTick 29:GetHandleInfo 2A:GetSystemInfo 2B:GetProcessInfo 2C:GetThreadInfo 2D:ConnectToPort "
    "32:SendSyncRequest 34:OpenThread 35:GetProcessId 36:GetProcessIdOfThread 37:GetThreadId 38:GetResourceLimit "
    "39:GetResourceLimitLimitValues 3A:GetResourceLimitCurrentValues 3B:GetThreadContext 3C:Break "
    "3D:OutputDebugString 47:CreatePort 48:CreateSessionToPort 49:CreateSession 4A:AcceptSession "
    "4F:ReplyAndReceive 50:BindInterrupt 51:UnbindInterrupt 52:InvalidateProcessDataCache "
    "53:StoreProcessDataCache 54:FlushProcessDataCache 55:StartInterProcessDma 56:StopDma 57:GetDmaState "
    "70:ControlProcessMemory 75:CreateProcess 76:TerminateProcess 7D:QueryProcessMemory 90:ConvertVaToPa").split()))
# The system calls that return no Result (Azahar's svc.cpp declares them so): ExitProcess, ExitThread, SleepThread,
# GetCurrentProcessorNumber, GetSystemTick, Break, OutputDebugString, ConvertVaToPa. r0 is no result code there.
_NO_RESULT = frozenset((0x03, 0x09, 0x0A, 0x11, 0x28, 0x3C, 0x3D, 0x90))

Request = Callable[..., Any]


def _text(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("utf-8", "replace")


@dataclass(frozen=True)
class Call:
    """One row: a service request, a system call or a mark. ``status`` is ``done``, ``waiting``, ``unseen`` (it came
    back after a wait, its result was not seen), ``before_log`` (the thread waited before the log began, which call
    is not known) or ``not_implemented`` (Azahar has no handler for it: nothing was done, and ``result`` means
    nothing). Some system calls return no result (SleepThread, GetSystemTick): ``result`` means nothing there either.
    ``request`` and ``answer`` hold the first 8 words; the ``_count``s are the true numbers."""

    number: int
    frame: int
    now: int                      # the frame the ring was at when read
    kind: str
    process: int
    thread: int
    status: str
    svc: int
    result: int
    request: Tuple[int, ...]
    request_count: int
    answer: Tuple[int, ...]
    answer_count: int
    port: str
    function: str
    path: str

    def __str__(self) -> str:
        if self.kind == "mark":
            return f"frame {self.frame}  -- {self.path} --"
        head = f"frame {self.frame}  thread {self.thread}  "
        if self.status == "before_log":
            return head + "waiting since before the log, call not known"
        tail = ""
        if self.kind == "service":
            name = self.port or "(session)"
            what = self.function or (f"0x{self.request[0]:08X}" if self.request else "?")
            if not self.port and self.path:
                tail = f"  {self.path}"
        else:
            name, what = f"svc 0x{self.svc:02X}", _SVC_NAMES.get(self.svc, "?")
        if self.status == "waiting":
            end = f"waiting, {max(self.now - self.frame, 0)} frames"
        elif self.kind == "svc" and self.svc in _NO_RESULT and self.status in ("done", "unseen"):
            end = "returned, no result"
        elif self.status == "unseen":
            end = "returned, result not seen"
        elif self.status == "not_implemented":
            end = "not implemented"
        else:
            end = f"-> 0x{self.result:08X}"
            if self.result & 0x8000_0000:
                summary = (self.result >> 21) & 0x3F
                end += f"  ({_SUMMARIES.get(summary, f'summary {summary}')})"
        return f"{head}{name:<10} {what:<20} {end}{tail}"


class CallList(List[Call]):
    """:func:`last`'s rows, oldest first. ``lost`` counts the rows the ring has written over, ``skipped`` the rows
    that were being written when read."""

    lost = 0
    skipped = 0

    def __str__(self) -> str:
        lines = [str(call) for call in self]
        if self.lost:
            lines.insert(0, f"({self.lost} older rows lost: the ring holds {_ROWS})")
        if self.skipped:
            lines.append(f"({self.skipped} rows skipped: they were being written)")
        return "\n".join(lines)


@dataclass(frozen=True)
class ThreadWait:
    """A thread that waits: ``state`` is the kernel's wait kind, ``call`` its last row (None: it made none)."""

    process: int
    thread: int
    state: str
    call: Optional[Call]

    def __str__(self) -> str:
        said = str(self.call) if self.call is not None else f"thread {self.thread}  no call seen"
        return f"{said}  [{self.state}]"


class WaitList(List[ThreadWait]):
    """:func:`waiting`'s threads. ``threads_over`` counts threads the table had no room for, ``skipped`` entries that
    were being written when read."""

    threads_over = 0
    skipped = 0

    def __str__(self) -> str:
        lines = [str(wait) for wait in self]
        if self.threads_over:
            lines.append(f"({self.threads_over} threads did not fit: the table holds {_THREADS})")
        if self.skipped:
            lines.append(f"({self.skipped} threads skipped: they were being written)")
        return "\n".join(lines)


def _call(raw: bytes, number: int, now: int) -> Call:
    values = _ROW.unpack(raw)
    frame, kind, process, thread, status, svc, result, request_count, answer_count = values[1:10]
    return Call(number, frame, now, _KINDS.get(kind, str(kind)), process, thread, _STATUSES.get(status, str(status)),
                svc, result, tuple(values[10:10 + min(request_count, _WORDS)]), request_count,
                tuple(values[18:18 + min(answer_count, _WORDS)]), answer_count, _text(values[26]), _text(values[27]),
                _text(values[28]))


def _seq(data: mmap.mmap, at: int) -> int:
    return struct.unpack_from("<Q", data, at)[0]


def _open(workdir: Union[str, Path]) -> Tuple[mmap.mmap, Tuple[Any, ...]]:
    """The ring mapped read-only, and its head. HostError when there is no log."""
    path = Path(workdir) / RING_NAME
    try:
        with open(path, "rb") as file:
            data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
    except (OSError, ValueError) as exc:
        raise HostError(f"no call log at {path}: ask for it with calls=True or calls.watch()") from exc
    if len(data) < RING_BYTES or _HEAD.unpack_from(data, 0)[0] != _MAGIC:
        data.close()
        raise HostError(f"{path} is not a call log")
    return data, _HEAD.unpack_from(data, 0)


def last(workdir: Union[str, Path], n: int = 20) -> CallList:
    """The newest ``n`` rows (at most the 4096 the ring holds), oldest first. ArgumentError when ``n`` < 1."""
    if not isinstance(n, int) or n < 1:
        raise ArgumentError("calls.last(n): n must be an integer of 1 or more")
    data, head = _open(workdir)
    with data:
        now, written = head[2], head[3]
        out = CallList()
        out.lost = max(written - _ROWS, 0)
        for number in range(max(written - n, out.lost), written):
            at = _ROWS_AT + (number % _ROWS) * _ROW.size
            seq = _seq(data, at)
            raw = data[at:at + _ROW.size]
            if seq != 2 * number + 2 or _seq(data, at) != seq:
                out.skipped += 1
                continue
            out.append(_call(raw, number, now))
    return out


def waiting(workdir: Union[str, Path]) -> WaitList:
    """The threads that waited when the table was last written (after each frame, load and reset)."""
    data, head = _open(workdir)
    with data:
        now = head[2]
        out = WaitList()
        out.threads_over = head[4]
        for index in range(_THREADS):
            at = _THREADS_AT + index * _ENTRY_BYTES
            seq = _seq(data, at)
            raw = data[at:at + _ENTRY_BYTES]
            if seq % 2 or _seq(data, at) != seq:
                out.skipped += 1
                continue
            _, state, process, thread, status = _THREAD.unpack_from(raw, 0)[:5]
            if state != _ENTRY_LIVE or status not in _WAITING_THREAD:
                continue
            row = raw[_THREAD.size:]
            row_seq = struct.unpack_from("<Q", row, 0)[0]
            call = _call(row, row_seq // 2 - 1, now) if row_seq else None
            out.append(ThreadWait(process, thread, _THREAD_NAMES[status], call))
    return out


def write_text(workdir: Union[str, Path]) -> Optional[Path]:
    """``calls.txt``: the warning, the last 50 rows and the waiting threads. Returns its path, or None when there is no
    log or the file cannot be written (the caller is already raising an error of its own)."""
    try:
        rows, waits = last(workdir, TEXT_ROWS), waiting(workdir)
        parts: Sequence[str] = (WARNING, "", f"The last {TEXT_ROWS} calls:", str(rows), "", "Waiting threads:",
                                str(waits) or "(none)")
        path = Path(workdir) / TEXT_NAME
        path.write_text("\n".join(parts) + "\n", encoding="utf-8")
    except (HostError, OSError):
        return None
    return path


def forget(workdir: Union[str, Path]) -> None:
    """Delete an earlier boot's ``calls.ring`` and ``calls.txt``."""
    for name in (RING_NAME, TEXT_NAME):
        path = Path(workdir) / name
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except PermissionError as exc:      # Windows: a mapped or open file cannot be deleted
            raise HostError(f"cannot delete {path}: another program holds it open") from exc


def mode_of(calls: Union[bool, str, None]) -> int:
    """The host's mode for ``calls=``: False or None off, True every system call and service request,
    ``"services"`` service requests only (and refused ones). ArgumentError for anything else."""
    if calls is None or calls is False:
        return 0
    if calls is True:
        return 2
    if calls == "services":
        return 1
    raise ArgumentError('calls must be True, False, None or "services"')


def watch(request: Request, workdir: Union[str, Path], calls: Union[bool, str, None] = True) -> None:
    """Switch the log on (see :func:`mode_of`) or off. The host switches it on again after a load or a reset; a second
    call keeps the rows. NeedsLazpyCore on a core before lazpy.7."""
    mode = mode_of(calls)
    request("calls_watch", str(Path(workdir) / RING_NAME), mode)


class Calls:
    """``emu.calls``: the log of one emulator."""

    def __init__(self, request: Request, workdir: Union[str, Path]) -> None:
        self._request = request
        self._workdir = Path(workdir)

    def watch(self, calls: Union[bool, str, None] = True) -> None:
        """See :func:`watch`."""
        watch(self._request, self._workdir, calls)

    def last(self, n: int = 20) -> CallList:
        """See :func:`last`."""
        return last(self._workdir, n)

    def waiting(self) -> WaitList:
        """See :func:`waiting`."""
        return waiting(self._workdir)
