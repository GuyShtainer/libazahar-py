"""Callbacks of a run (docs/plans/phase-20.md sections 1 and 2): the :class:`Hook` that every registration returns, the
cutters behind ``on_frame``, ``on_stop``, ``on_log`` and ``on_save_written``, and ``stop_run``.

Every callback runs in the caller's thread, between two frames. The splitter (_split.py) calls the cutters.
"""
from __future__ import annotations

import os
import stat
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Dict, Optional, Tuple

from . import _split
from .emulator import MAX_EVERY, _index
from .errors import ArgumentError, HostError
from .results import RunResult

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Hook"]

# the host's own lines of host.log (host/run.c, host/audio.c): on_log leaves them out
_HOST_LINES = (b"[info] batch frames=", b"[info] audio capture to ", b"[info] state save k=",
               b"[info] runs not logged: ")


class Hook:
    """One registration (a callback or a freeze): :meth:`remove` takes it away; also a context manager."""

    def __init__(self, remove: Callable[[], None]) -> None:
        self._remove: Optional[Callable[[], None]] = remove

    def remove(self) -> None:
        """Take the registration away. Safe to call twice."""
        remove, self._remove = self._remove, None
        if remove is not None:
            remove()

    def __enter__(self) -> "Hook":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.remove()


def _every(every: object) -> int:
    message = f"every must be an integer 1..{MAX_EVERY}"
    number = _index(every, message)
    if not 1 <= number <= MAX_EVERY:
        raise ArgumentError(message)
    return number


def _callback(fn: object) -> None:
    if not callable(fn):
        raise ArgumentError(f"the callback must be callable, got {fn!r}")


def _hook(emu: "Emulator", cutter: _split.Cutter) -> Hook:
    _split.attach(emu, cutter)
    return Hook(lambda: _split.detach(emu, cutter))


class _EveryCutter(_split.Cutter):
    """Due at every absolute multiple of ``every``."""

    def __init__(self, fn: Callable[..., object], every: int) -> None:
        self._fn = fn
        self._every = every

    def next_cut(self, frame: int) -> int:
        return (frame // self._every + 1) * self._every

    def at_cut(self, frame: int, stopped: bool) -> None:
        if frame % self._every == 0:        # a cut made for another cutter is not ours
            self._due(frame)

    def _due(self, frame: int) -> None:
        raise NotImplementedError


class FrameHook(_EveryCutter):
    """``on_frame``: ``fn(frame_total)``."""

    order = 60

    def _due(self, frame: int) -> None:
        self._fn(frame)


class StopHook(_split.Cutter):
    """``on_stop``: ``fn(result)`` after a run that did not end on its frame count."""

    order = 90

    def __init__(self, fn: Callable[[RunResult], object]) -> None:
        self._fn = fn

    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None:
        if result is not None and result.stopped_by != "frames":
            self._fn(result)


class LogHook(_EveryCutter):
    """``on_log``: ``fn(line)`` for each whole line added to ``host.log`` since the registration."""

    order = 40

    def __init__(self, fn: Callable[[str], object], every: int, log: Path) -> None:
        super().__init__(fn, every)
        self._log = log
        self._half = False              # the next whole line began before a load: not the script's
        try:
            self._offset = log.stat().st_size
        except FileNotFoundError:
            self._offset = 0

    def changed(self, kind: str, args: tuple) -> None:
        """After a load: go on at the end of the file, so that the lines of the load and of its replay stay out."""
        if kind not in ("load", "raw_load"):
            return
        try:
            with self._log.open("rb") as handle:
                self._offset = handle.seek(0, os.SEEK_END)
                handle.seek(max(0, self._offset - 1))
                self._half = handle.read(1) not in (b"", b"\n")
        except FileNotFoundError:
            self._offset, self._half = 0, False
        except OSError as exc:
            raise HostError(f"cannot read {self._log}: {exc.strerror or exc}") from exc

    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None:
        self._check()

    def _due(self, frame: int) -> None:
        self._check()

    def _check(self) -> None:
        try:
            with self._log.open("rb") as handle:
                handle.seek(self._offset)
                data = handle.read()
        except FileNotFoundError:
            return
        except OSError as exc:
            raise HostError(f"cannot read {self._log}: {exc.strerror or exc}") from exc
        whole = data[:data.rfind(b"\n") + 1]        # half a line stays for the next check
        self._offset += len(whole)
        lines = whole.split(b"\n")[:-1]
        if self._half and lines:
            del lines[0]
            self._half = False
        for line in lines:
            if not line.startswith(_HOST_LINES):
                self._fn(line.decode("utf-8", errors="replace"))


def _file_stamp(path: str) -> Optional[Tuple[int, int]]:
    """(size, mtime in ns) of a regular file; None for a link, another kind of thing or a file that is gone (on
    Windows also one that is being deleted)."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    except PermissionError:
        if sys.platform == "win32":     # a file whose delete is pending
            return None
        raise
    if not stat.S_ISREG(info.st_mode):
        return None
    if sys.platform == "win32":
        # lstat is stale while the guest holds the file; an open handle is current (host/match.c azh__file_size_fresh)
        try:
            fd = os.open(path, os.O_RDONLY | os.O_BINARY)
        except FileNotFoundError:
            return None
        except PermissionError:         # held without read sharing: lstat's values are all there is
            return info.st_size, info.st_mtime_ns
        try:
            info = os.fstat(fd)
        finally:
            os.close(fd)
    return info.st_size, info.st_mtime_ns


def _raise_unless_gone(exc: OSError) -> None:
    if not isinstance(exc, FileNotFoundError):
        raise exc


def _scan(root: Path) -> Dict[str, Tuple[int, int]]:
    """Every file under ``root``: name relative to it, with ``/`` -> its stamp. Links are not followed."""
    files: Dict[str, Tuple[int, int]] = {}
    try:
        for folder, _, names in os.walk(root, onerror=_raise_unless_gone):
            for name in names:
                path = os.path.join(folder, name)
                stamp = _file_stamp(path)
                if stamp is not None:
                    files[Path(path).relative_to(root).as_posix()] = stamp
    except OSError as exc:
        raise HostError(f"cannot read the SD folder {root}: {exc.strerror or exc}") from exc
    return files


class SaveHook(_EveryCutter):
    """``on_save_written``: ``fn(name)`` for each SD file that is new or has another size or time since the last check."""

    order = 50

    def __init__(self, fn: Callable[[str], object], every: int, sd: Path) -> None:
        super().__init__(fn, every)
        self._sd = sd
        self._seen = _scan(sd)          # a hook added inside a run gets no run_started

    def run_started(self, first: int, frames: int) -> None:
        self._seen = _scan(self._sd)    # what the script changed between runs is not reported

    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None:
        self._check()

    def _due(self, frame: int) -> None:
        self._check()

    def _check(self) -> None:
        now = _scan(self._sd)
        written = sorted(name for name, stamp in now.items() if self._seen.get(name) != stamp)
        self._seen = now
        for name in written:
            self._fn(name)


def on_frame(emu: "Emulator", fn: Callable[[int], object], *, every: int = 1) -> Hook:
    """``Emulator.on_frame``."""
    emu._live()
    _callback(fn)
    return _hook(emu, FrameHook(fn, _every(every)))


def on_stop(emu: "Emulator", fn: Callable[[RunResult], object]) -> Hook:
    """``Emulator.on_stop``."""
    emu._live()
    _callback(fn)
    return _hook(emu, StopHook(fn))


def on_log(emu: "Emulator", fn: Callable[[str], object], *, every: int = 30) -> Hook:
    """``Emulator.on_log``."""
    emu._live()
    _callback(fn)
    return _hook(emu, LogHook(fn, _every(every), emu.workdir / "host.log"))


def on_save_written(emu: "Emulator", fn: Callable[[str], object], *, every: int = 30) -> Hook:
    """``Emulator.on_save_written``."""
    emu._live()
    _callback(fn)
    return _hook(emu, SaveHook(fn, _every(every), emu.sd))


def stop_run(emu: "Emulator") -> None:
    """``Emulator.stop_run``. StateError outside a callback and in ``on_stop``."""
    if not emu._in_callback:        # after a guest exit on_stop sees a closed emulator: still the StateError
        emu._live()
    _split.request_stop(emu, "callback")
