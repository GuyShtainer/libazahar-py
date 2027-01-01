"""The Emulator: one headless Azahar instance in its own worker process (docs/plans/phase-d.md 4.6)."""
from __future__ import annotations

import functools
import operator
import os
import shutil
import stat
import struct
import sys
import warnings
import weakref
from dataclasses import dataclass, replace
from types import MappingProxyType
from array import array
from pathlib import Path, PureWindowsPath
from typing import TYPE_CHECKING, Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

from . import (_abi, _appfile, _args, _calls, _card, _cfg, _cheats, _controls, _cover, _hot, _inject, _keyboard, _install, _links, _memuse, _model, _net_router, _pace, _paths, _past,
               _rewind, _sdfault, _shown, _slots, _split, _starved, _wav, elf as _elf, images)
from ._client import FREE_STATE_BUFFERS, Wait, WorkerClient, reap_process
from ._live_sd import check_rel
from ._live_steps import compile_steps
from ._stick import expand_paths
from ._atomics import BadAtomics, bad_atomics
from ._callstop import CallStops
from .debug import Breakpoints, Watchpoints
from ._ncch import encrypted_error, is_refusal
from ._picture_in import WHICH, camera_ids, load_picture
from .errors import (ArgumentError, BootError, GuestError, HostError, KeyboardError, LibAzaharError, NeedsLazpyCore,
                     StateError, refused_frame)
from .inputs import Buttons, Circle, CStick, Held, Motion, Item, Touch, _TouchUp, apply_item, check_buttons, fold, held_after
from ._thumb import Thumb, bend
from .memory import Memory
from .nfc import STATE_NAMES, NfcState, check_tag
from .results import (AppEvent, Crash, MemoryFault, MicInfo, Picture, Registers, Running, RunResult, SaveInfo, Shot, Stats,
                      StopInfo, ThreadInfo, WatchRow)
from .title import TitleInfo, title_info

if TYPE_CHECKING:
    from ._code import Code
    from ._disasm import Instruction
    from ._gdb import GdbServer
    from ._hooks import Hook
    from ._lines import Lines
    from ._record import Recording
    from ._smooth import Smoothing
    from ._unwind import Frame
    from ._vars import Vars
    from ._wait import Check, Waited

__all__ = ["Emulator"]

MAX_FRAMES = 100_000_000
MAX_EVERY = 100_000
DEFAULT_EVERY = 1        # record(every=): a picture of each frame keeps over 60 frames a second (phase 19, row M3)
STATE_EXTRA_S = 10.0
STATE_COPY_BPS = 20 * 1024 * 1024    # a slow-disk floor for the SD copy a state save or load makes (bytes per second)
RECORD_FRAME_IGNORED = 1
MOTION_OPTION = ("citra_enable_motion", "enabled")
STEREO_OPTIONS = (("citra_render_3d", "side-by-side-full"), ("citra_resolution_factor", "2"))
MIC_OPTION = ("citra_input_type", "frontend")      # the core asks for the microphone only with this input type
HOME_OPTION = ("citra_lazpy_home", "on")            # core lazpy.4, boot only
HOLD_OPTION = ("citra_lazpy_home", "hold")          # core lazpy.10, as the three below
STAY_OPTION = ("citra_lazpy_stay", "on")
NET_OPTION = "citra_lazpy_net"
MEMORY_OPTION = "citra_lazpy_3dsx_memory"
APP_MEMORY = (32, 64, 72, 80, 96)                   # MB
NET_MODES = {"on": 0, "off": 1, "loopback": 2}      # azh_net_mode
APP_KINDS = {_abi.AZH_APP_START: "start", _abi.AZH_APP_END: "end", _abi.AZH_APP_JUMP: "jump",
             _abi.AZH_APP_SUSPEND: "suspend", _abi.AZH_APP_RESUME: "resume", _abi.AZH_APP_CRASH: "crash"}
APP_STATES = {1: "running", 2: "suspended", 3: "ended", 4: "crashed"}       # 0 is "none"
EXACT_WATCH_OPTION = ("citra_lazpy_exact_watch", "on")      # core lazpy.4, boot only
SPEEDUP_OPTION = ("citra_lazpy_speedup", "on")              # core lazpy.9, boot only
STRICT_OPTION = ("citra_lazpy_strict", "on")                # core lazpy.11, boot only
TIMES_OPTIONS = {name: (_model.times_key(name), "on") for name in _model.TIMES}     # boot only
CPSR_THUMB = 1 << 5
ALIGN_OPTION = ("citra_lazpy_align_stop", "on")             # core lazpy.16, boot only
DEBUG_STOPS = (_abi.AZH_STOP_BREAKPOINT, _abi.AZH_STOP_WATCHPOINT, _abi.AZH_STOP_THREAD_SWITCH, _abi.AZH_STOP_CALL)
EVENT_CAMERA, EVENT_NFC_PLACE, EVENT_NFC_REMOVE = 1, 2, 3       # AZH_EV_* of host/azhost.h
Options = Union[Mapping[str, str], Sequence[Tuple[str, str]], None]
Tag = Union[bytes, bytearray, memoryview, str, Path]
CameraPicture = Tuple[int, int, Optional[bytes]]                          # (width, height, rgb); (0, 0, None) is black
# What a boot says for an encrypted app: the core's own two sentences (citra_libretro.cpp of Azahar 2126.2,
# retro_load_game), which an older host passes on, and the host's one in their place (azh__boot_text).
CORE_ENCRYPTED = ("must be decrypted before being used with Azahar",
                  "This ROM is encrypted and must be decrypted before use with Azahar",
                  "is encrypted. libazahar runs unencrypted homebrew only")
BOOT_FOLDER = "libazahar-boot"          # in the workdir: the copy that boots for a .cia, patch= or mods=
REWIND_LINKS = "rewind= does not go with linked files here: every rewind point would hold a full copy of them"
IN_GROUP_TEXT = "this copy is in a Wireless group: use link.run, or link.close() first"
DeviceEvent = Tuple[int, int, int, int, int, Optional[bytes]]       # (frame, kind, cam, w, h, data): the worker's form


@dataclass(frozen=True)
class _Group:
    """What ``Wireless`` gives each copy it opens: the copy's index in the link (0-7) and the slot held for it, which
    ``Wireless`` releases itself."""

    index: int
    slot: _slots.Slot


MAX_PROFILE_LINE = 511
MAX_PROFILE_LINES = 4096


def _profile_line(path: Path, number: int, raw: bytes) -> Optional[Tuple[str, str]]:
    """One profile line (without its ``\\n``) as ``(key, value)``, or None for a blank or comment line."""
    if raw.endswith(b"\r"):
        raw = raw[:-1]
    if len(raw) > MAX_PROFILE_LINE:
        raise ArgumentError(f"{path}:{number}: line is {len(raw)} bytes, over the {MAX_PROFILE_LINE} byte limit")
    if not raw:
        return None
    if b"\0" in raw:
        raise ArgumentError(f"{path}:{number}: NUL byte in the line")
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ArgumentError(f"{path}:{number}: the line starts with a UTF-8 byte order mark")
    try:
        line = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ArgumentError(f"{path}:{number}: not valid UTF-8") from None
    if line.startswith("#"):
        return None
    if line[0] in " \t" or line[-1] in " \t":
        raise ArgumentError(f"{path}:{number}: line starts or ends with a space or tab")
    key, sep, value = line.partition("=")
    if not sep:
        raise ArgumentError(f"{path}:{number}: no '=' in the line")
    if not key or " " in key or "\t" in key:
        raise ArgumentError(f"{path}:{number}: the key is empty or holds a space or tab")
    return key, value


def _read_profile(path: Path) -> List[Tuple[str, str]]:
    """The ``key=value`` pairs of an option profile, in file order (the format is in docs/USING.md section 14).

    Lines split on ``\\n`` only (one trailing ``\\r`` is dropped); a line is at most 511 bytes and a file at most 4096
    lines; a line whose first byte is ``#`` is a comment; nothing is trimmed, so padding is an error. Every line
    (comments too) must be valid UTF-8 with no NUL byte, and no line may start with a byte order mark. The lines are
    read in file order and the first error wins; a 4097th line is the error ``<path>:4097: more than 4096 lines``.
    Raises ArgumentError ``<path>:<line>: <reason>`` for a bad line and HostError when the file cannot be read.
    """
    pairs: List[Tuple[str, str]] = []
    try:
        with open(path, "rb") as handle:
            for number, raw in enumerate(handle, 1):
                if number > MAX_PROFILE_LINES:
                    raise ArgumentError(f"{path}:{number}: more than {MAX_PROFILE_LINES} lines")
                pair = _profile_line(path, number, raw[:-1] if raw.endswith(b"\n") else raw)
                if pair is not None:
                    pairs.append(pair)
    except OSError as exc:
        raise HostError(f"cannot read the option profile {path}: {exc.strerror or exc}") from exc
    return pairs


def _pairs(options: Options) -> List[Tuple[str, str]]:
    """The ``options=`` pairs as strings; each must pass the one-line profile rule when written as ``key=value``."""
    if options is None:
        return []
    items = options.items() if isinstance(options, Mapping) else options
    out: List[Tuple[str, str]] = []
    for key, value in items:
        key, value = str(key), str(value)
        try:
            if "\n" in key or "\n" in value or value.endswith("\r"):
                raise ArgumentError("a newline or a trailing CR cannot be written on one line")
            pair = _profile_line(Path("options"), 1, f"{key}={value}".encode("utf-8", "surrogateescape"))
            if pair != (key, value):
                raise ArgumentError("not a valid key=value pair")
        except (ArgumentError, UnicodeEncodeError) as exc:
            raise ArgumentError(f"options: bad pair for key {key!r}: {str(exc).split(': ', 2)[-1]}") from None
        out.append((key, value))
    return out


def _flag(value: object, name: str) -> bool:
    """A batch switch: True or False only (like ``audio``)."""
    if not isinstance(value, bool):
        raise ArgumentError(f"{name} must be True or False, got {value!r}")
    return value


def _index(value: object, message: str) -> int:
    """``value`` as an int through ``operator.index`` (numpy integers pass; floats and bools do not)."""
    if isinstance(value, bool):
        raise ArgumentError(message)
    try:
        return operator.index(value)       # type: ignore[arg-type]
    except TypeError:
        raise ArgumentError(message) from None


def _seconds(value: object, name: str) -> float:
    """``value`` as a finite number of seconds (a bool, a string or NaN is an ArgumentError)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) and not hasattr(value, "__float__"):
        raise ArgumentError(f"{name} must be a number of seconds")
    try:
        number = float(value)       # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ArgumentError(f"{name} must be a number of seconds") from None
    if number != number:
        raise ArgumentError(f"{name} must be a number of seconds")
    return number


def _picture(source: Any) -> CameraPicture:
    """A picture argument as ``(width, height, rgb)``; None (black) is ``(0, 0, None)``."""
    return (0, 0, None) if source is None else load_picture(source)


def _own_copy(screen: Any) -> Any:
    """A screen that the next frame does not write into: an array is copied, bytes are one already."""
    return screen if isinstance(screen, bytes) else screen.copy()


def _same_picture(before: Any, now: Any) -> bool:
    return before == now if isinstance(now, bytes) else bool((before == now).all())


def _boot_pictures(camera: Any) -> Dict[int, CameraPicture]:
    """``camera=`` of the constructor as ``{lens id: picture}``: one picture for every lens, or ``{which: picture}``.
    A lens named twice is an ArgumentError."""
    if camera is None:
        return {}
    named = camera if isinstance(camera, Mapping) else {"all": camera}
    ids = {which: camera_ids(which) for which in named}         # every name first: a bad one costs no picture read
    lenses = [cam for cams in ids.values() for cam in cams]
    if len(lenses) != len(set(lenses)):
        raise ArgumentError(f"camera= names a lens twice ({', '.join(named)}): \"all\" is every lens and \"outer\" both "
                            f"outer ones; use names of {', '.join(WHICH)} that do not overlap")
    pictures: Dict[int, CameraPicture] = {}
    for which, source in named.items():
        picture = _picture(source)
        pictures.update((cam, picture) for cam in ids[which])
    return pictures


def _tag_bytes(tag: Any) -> bytes:
    """An NFC tag argument (bytes, or the path of a tag file, which is only ever read) as its checked 540 bytes."""
    if isinstance(tag, (bytes, bytearray, memoryview)):
        return check_tag(tag)
    if not isinstance(tag, (str, Path)):
        raise ArgumentError(f"an NFC tag must be bytes or the path of a tag file, not {type(tag).__name__}")
    try:
        data = Path(tag).read_bytes()
    except (OSError, ValueError) as exc:        # ValueError: a NUL in the path
        raise ArgumentError(f"cannot read the tag file {tag}: {getattr(exc, 'strerror', None) or exc}") from exc
    try:
        return check_tag(data)
    except ArgumentError as exc:
        raise ArgumentError(f"{tag}: {exc}") from None


def _event_items(name: str, items: Any, frames: int, sizes: Tuple[int, ...], form: str) -> List[Tuple[int, tuple]]:
    """A ``run`` event list as ``(frame, the item's other parts)``: every frame within 1..frames, never falling."""
    try:
        entries = list(items)
    except TypeError:
        raise ArgumentError(f"{name} must be a list of {form} items") from None
    out: List[Tuple[int, tuple]] = []
    last = 1
    for entry in entries:
        if not isinstance(entry, (tuple, list)) or len(entry) not in sizes:
            raise ArgumentError(f"{name}: each item must be {form}")
        frame = _index(entry[0], f"{name}: the frame of an item must be an integer")
        if not 1 <= frame <= frames:
            raise ArgumentError(f"{name}: frame {frame} is outside 1..{frames}")
        if frame < last:
            raise ArgumentError(f"{name}: frame {frame} comes after frame {last}: list the items in frame order")
        last = frame
        out.append((frame, tuple(entry[1:])))
    return out


def _device_events(camera: Any, nfc: Any, frames: int) -> Tuple[DeviceEvent, ...]:
    """The ``camera=`` and ``nfc=`` lists of :meth:`Emulator.run` as one list in frame order, the camera first on a
    shared frame; one event per lens, all with the same bytes object (so a picture crosses the pipe once)."""
    events: List[DeviceEvent] = []
    for frame, (source, *which) in _event_items("camera", camera, frames, (2, 3), "(frame, picture[, which])"):
        cams = camera_ids(which[0] if which else "all")
        width, height, rgb = _picture(source)
        events.extend((frame, EVENT_CAMERA, cam, width, height, rgb) for cam in cams)
    for frame, (tag,) in _event_items("nfc", nfc, frames, (2,), "(frame, tag or None)"):
        kind, data = (EVENT_NFC_REMOVE, None) if tag is None else (EVENT_NFC_PLACE, _tag_bytes(tag))
        events.append((frame, kind, 0, 0, 0, data))
    return tuple(sorted(events, key=operator.itemgetter(0)))        # a stable sort keeps the camera first


def _check_sd_file(name: str) -> str:
    # a leading slash too: Windows Python 3.13+ no longer calls "/a.txt" absolute
    if (not name or name[:1] in ("/", "\\") or PureWindowsPath(name).drive or os.path.isabs(name)
            or ".." in Path(name).parts):
        raise ArgumentError(f"stop_file {name!r} must be a relative path inside the SD folder, without '..'")
    return name


def _path_or_none(value: Any, name: str) -> Optional[Path]:
    """A ``patch=`` or ``mods=`` argument as a resolved path."""
    if value is None:
        return None
    if not isinstance(value, (str, os.PathLike)):
        raise ArgumentError(f"{name} must be a path or None, not {type(value).__name__}")
    return Path(value).resolve()


def _check_sd_seed(sd_seed: Union[str, Path, None]) -> None:
    if sd_seed is None:
        return
    folder = Path(sd_seed)
    if folder.name == "sdmc":
        raise ArgumentError("sd_seed must not be named 'sdmc' (pass the folder whose contents become the SD card)")
    if not folder.is_dir():
        raise ArgumentError(f"sd_seed {folder} is not a folder")


def _clear_sd(sd: Path) -> None:
    """Delete the SD folder of a reused workdir (never through a symlink), so seed files land on an empty card."""
    if sd.is_symlink():
        raise ArgumentError(f"fresh_sd: {sd} is a symlink; refusing to clear it")
    if sd.is_dir():
        shutil.rmtree(sd)


def _is_empty_folder(folder: Path) -> bool:
    """True for a real folder with nothing in it. A symlink is somebody else's folder: False."""
    return not folder.is_symlink() and not any(folder.iterdir())


def _take(path: Path, frames: int) -> Any:
    """The captured audio file as samples (see :func:`_samples`) and the file removed; ``frames`` is the host's count of
    stereo frames, and a file of any other size is a HostError."""
    try:
        size = path.stat().st_size
        if size != 4 * frames:
            raise HostError(f"the audio file holds {size} bytes, the host counted {frames} stereo frames")
        try:
            import numpy
        except ImportError:
            return _samples(path.read_bytes())
        # numpy reads the file straight into the array: no second copy of a long capture
        return numpy.fromfile(str(path), dtype="<i2").reshape(-1, 2).astype("=i2", copy=False)
    except OSError as exc:
        raise HostError(f"cannot read the audio file {path}: {exc.strerror or exc}") from exc
    finally:
        _drop(path)


def _drop(path: Optional[Path]) -> None:
    """Remove a scratch file if it is there."""
    if path is not None:
        try:
            path.unlink()
        except OSError:
            pass


def _samples(data: bytes) -> Any:
    """Raw little-endian int16 stereo bytes as a numpy ``(n, 2)`` array, or an ``array('h')`` without numpy."""
    try:
        import numpy
    except ImportError:
        out = array("h")
        out.frombytes(data)
        if sys.byteorder == "big":
            out.byteswap()
        return out
    return numpy.frombuffer(data, dtype="<i2").reshape(-1, 2).astype("=i2")


def copy_bytes(folder: Path) -> int:
    """The bytes a state copy of ``folder`` moves: its regular files with one link (a file of more links is linked or
    cloned by the host, so it costs nothing; best effort, 0 for a missing folder)."""
    total = 0
    for base, _, files in os.walk(folder):
        for name in files:
            try:
                st = os.lstat(os.path.join(base, name))
            except OSError:
                continue
            if stat.S_ISREG(st.st_mode) and st.st_nlink <= 1:
                total += st.st_size
    return total


def sd_folder(workdir: Union[str, Path]) -> Path:
    """The emulated SD card's folder inside a working folder: ``<workdir>/sys/Azahar/sdmc``."""
    return Path(workdir) / "sys" / "Azahar" / "sdmc"


def _input_kwargs(item: Item) -> Dict[str, Item]:
    """The :meth:`Emulator.set_input` keyword of one input item."""
    for kinds, name in (((Touch, _TouchUp), "touch"), (Circle, "circle"), (CStick, "cstick"), (Motion, "motion")):
        if isinstance(item, kinds):
            return {name: item}
    return {"buttons": item}


def _rename_in(exc: BaseException, private: Path, path: Path) -> None:
    """Name the user's own state in an error text, not the private copy that the host was given."""
    exc.args = tuple(arg.replace(str(private), str(path)) if isinstance(arg, str) else arg for arg in exc.args)


def _title_file(state: Path) -> Path:
    """``<state>.title``: 16 hex digits, only beside a state saved in another title than the booted one."""
    return Path(f"{state}.title")


def _saved_title(state: Path) -> Optional[int]:
    """The title id in ``<state>.title``, None without the file; StateError for a damaged one."""
    path = _title_file(state)
    try:
        text = path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        raise StateError(f"cannot read {path}: {exc}") from exc
    if len(text) != 16 or any(c not in "0123456789abcdefABCDEF" for c in text):
        raise StateError(f"{path} is damaged: 16 hex digits are expected")
    return int(text, 16)


def check_state_target(target: Path) -> None:
    """Refuse a save path that cannot be written before the guest is touched: a save runs guest frames, so a write that
    fails after them leaves the instance at an unknown frame. Makes the parent folder; tries the ``<path>.tmp`` the host
    writes first. Raises StateError."""
    if target.is_dir():
        raise StateError(f"cannot write {target}: it is a folder")
    probe = Path(f"{target}.tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with probe.open("ab"):
            pass
        probe.unlink()
    except OSError as exc:
        raise StateError(f"cannot write {target}: {exc.strerror or exc}") from exc


def _screen_targets(out: object) -> Tuple[memoryview, memoryview]:
    """Byte views of the caller's two buffers of ``screens(out=)``; ArgumentError when one cannot take its screen."""
    if not isinstance(out, (tuple, list)) or len(out) != 2:
        raise ArgumentError("screens(out=) takes a pair of buffers, (top, bottom)")
    views = []
    for name, size, buffer in zip(("top", "bottom"), (400 * 240 * 4, 320 * 240 * 4), out):
        wanted = f"screens(out=): the {name} buffer must be writable, C-contiguous and exactly {size} bytes"
        try:
            view = memoryview(buffer)
            byte_view = view.cast("B") if view.c_contiguous else None
        except (TypeError, ValueError, BufferError) as exc:
            raise ArgumentError(f"{wanted}: {exc}") from None
        if view.readonly or byte_view is None or view.nbytes != size:
            raise ArgumentError(f"{wanted} (read-only: {view.readonly}, contiguous: {view.c_contiguous}, "
                                f"bytes: {view.nbytes})")
        views.append(byte_view)
    return views[0], views[1]


class Emulator:
    """One emulator instance. Use as a context manager, or call :meth:`close`.

    ``workdir`` holds ``sys/`` (the SD folder is ``sys/Azahar/sdmc/``), ``shots/``, ``host.log``, ``host.map`` and
    ``worker.err``. ``sd_seed`` (a folder, never named ``sdmc``) is copied into the SD folder before a normal boot,
    and after a state boot (so seed files land on top of the state's snapshot). ``elf`` is the app's ELF (default: the app itself when it is an ``.elf``): its symbols are ``emu.symbols`` and
    may be used as addresses in ``watch`` and ``memory``. ``fresh_sd=True`` empties
    the SD folder first and keeps the rest of ``sys/`` (the warm shader cache). ``timeout`` is how long the heartbeat
    may stand still during a ``run`` (no new frame), not a bound on the batch; ``boot_timeout`` covers ``start`` and
    the first frames (shader compiles). ``app`` and ``workdir`` are read-only; ``timeout`` and
    ``boot_timeout`` (seconds) may be set at any time. ``rewind`` (a
    :class:`Rewind`, not with ``mic=``) saves a point in ``<workdir>/rewind`` every so many frames so that :meth:`back`
    can return to an earlier frame; the points are deleted at :meth:`close` (USING 12n). ``motion=True`` adds ``citra_enable_motion=enabled`` so the guest
    reads the held :class:`Motion` (accel exact; gyro scaled by the core from the host's frame time, not repeatable);
    without it the core keeps its own emulated motion. ``stereo=True`` adds ``citra_render_3d=side-by-side-full`` and
    ``citra_resolution_factor=2`` (a clash with the same keys in ``options=`` is an ArgumentError): :meth:`shot` and
    batch shots then also save the right eye (``<prefix>_right.png``, ``Shot.right``), :meth:`right_eye` returns it as
    an array; touch works as without it (``Touch(x, y)`` is in the left eye's 320x240 coordinates).

    ``sd_links`` is a list of ``(source file, SD place)`` pairs, for a big game file. The guest never gets your file: on
    macOS it gets an APFS clone, on Windows a hard link to a private copy in ``<workdir>/libazahar-links`` (``close`` deletes
    that folder; the file on the SD card stays),
    on Linux a copy. They land after ``sd_seed`` and ``state``. See :meth:`save_state` for states without them.
    ``fixed_ids=True`` gives the console the same ids and wireless address in every working folder (not with ``state=``).
    ``model="old"`` or ``"new"`` makes the console an Old or a New 3DS (:attr:`model` says which); without it the one in
    ``options=``, else the one that made ``state=``, else the profile's (New). A state of the other console is a
    StateError.
    ``home=True`` (core lazpy.4, boot only) lets the guest see the HOME button: ``Buttons.HOME`` is then accepted and
    the mask is 0xDFFF; without it ``Buttons.HOME`` is an ArgumentError. ``exact_watch=True`` (lazpy.4, boot only) makes a
    watchpoint stop report the accessing instruction's pc (``StopInfo.pc_exact``); without it the stop lands after the
    access. Either flag on an older core raises NeedsLazpyCore. Debugging: :meth:`regs`, :meth:`set_reg`, :meth:`step`,
    ``breakpoints`` and ``watchpoints`` (USING 12d).
    ``mic`` is a WAV file the guest hears as the microphone (8 or
    16 bit PCM, mono or stereo, 8000-192000 Hz; converted to 48 kHz mono in ``<workdir>/mic.raw``, at most 87 s after
    the conversion); it adds ``citra_input_type=frontend``. The guest hears the file about 6.3 times slower than real
    time, in order and the same on every run; swap it later with :meth:`set_mic` (USING 12c).
    ``camera`` (core lazpy.5) is the picture the guest's cameras show: a PNG path, a numpy ``(H, W, 3 or 4)`` uint8 array or
    ``(width, height, rgb_bytes)`` for all three lenses, or ``{which: picture}`` with ``which`` one of ``"all"``,
    ``"outer"``, ``"outer_right"``, ``"outer_left"``, ``"inner"``; change it with :meth:`set_camera` or ``run(camera=)``.
    ``nfc`` (core lazpy.5) is a plain NFC tag (540 bytes, or the path of a tag file) on the reader from the start; see
    :meth:`nfc_place`. A tag file is only read, never written. Both are checked before anything boots. With ``state=`` the
    state's own tag comes back, so ``Emulator(state=S, nfc=T)`` is refused (StateError) when S holds a tag; the pictures are
    not in a state: pass ``camera=`` again.
    ``calls`` (core lazpy.7) switches the call log on before the first frame: ``True`` for every system call and service
    request, ``"services"`` for the service requests only. Read it through :attr:`calls`. It hides nothing: the log can hold
    a user name, a friend key and file paths.
    ``installed`` (with ``home=True``) is a list of unencrypted ``.cia`` files that are put on the emulated SD card as
    installed titles before the boot, so that the program can jump to one. After a jump the guest clock starts again,
    and breakpoints, cheats, the call log and symbols still belong to the first program: do not load a state from
    before a jump after it.
    ``home="hold"`` (core lazpy.10) is ``home=True`` in which HOME suspends the program and it stays suspended
    (:attr:`suspended`) until :meth:`resume_app` or :meth:`close_app`; the program's other threads go on while it is
    held, unless it stops them itself.
    ``after_end="stay"`` (core lazpy.10, default ``"close"``): when the program ends or crashes, :meth:`run` returns at
    that frame with ``stopped_by`` ``"app_ended"`` or ``"app_crashed"`` instead of closing or raising GuestError. Later
    runs keep the last picture; memory, threads and registers stay readable; then :meth:`reboot` or :meth:`load_state`.
    It wins over ``stop_on_fault``.
    ``net`` (core lazpy.10) is the program's network: ``"on"`` (default), ``"off"`` (the console says it has no
    connection, every lookup and connection fails) or ``"loopback"`` (only 127.0.0.0/8, ``::1`` and ``localhost``;
    other names are refused without asking a name server). :meth:`set_net` changes it while the program runs.
    ``app_memory`` (core lazpy.10, ``.3dsx`` only) is the memory the program gets, in MB: 32, 64, 72, 80 or 96.
    ``strict=True`` (core lazpy.11, default False) refuses what a console of this model refuses, as far as USING 10d
    lists. ``times`` makes work take about a console's time:
    ``"sd"`` (core lazpy.11) SD card work, ``"draw"`` (core lazpy.14) drawing, ``"calls"`` (core lazpy.12) four system
    calls, ``"cpu"`` (core lazpy.12) the processor's waits for a result; several are joined by commas, as in
    ``"sd,cpu"``. All of these are fixed at the boot
    and no state records them.
    ``align_stop=True`` (core lazpy.16, default False, not part of ``strict``) ends the app with a data abort at a 64-bit
    atomic whose address does not divide by 8 (USING 10f); fixed at the boot too. :meth:`atomics` counts them either
    way, and ``call_stops`` stops before a chosen system call (USING 12d).
    ``free_state_buffers=True`` (macOS) makes the worker give the memory of a saved or loaded state back to the system
    instead of keeping it; other systems accept it and do nothing. It is off by default because states then take longer:
    measured on one Mac, a worker with a loaded state holds 514 MB with it and 865 MB without (775 MB and about 1735 MB
    after three saves), while the median of a save went from 0.145 to 0.167 s and of a load from 0.136 to 0.182 s (save
    plus load 23 % slower).
    ``args`` (a list of strings, core lazpy) reaches a libctru ``.3dsx`` app as its ``argv``, behind
    ``sdmc:/<app file name>``; it is written at the boot and again after :meth:`reset`. None (the default) writes nothing.
    Not with ``state=`` (the app has started already); refused before the first frame for another kind of file, an app
    without libctru's ``_prm`` mark or a list that does not fit.
    ``app`` may be an unencrypted homebrew ``.cia``: its first program boots from a copy in ``<workdir>/libazahar-boot/``.
    ``patch`` (an IPS or BPS file) is applied to such a copy: use it on an app you built or are allowed to change.
    ``mods`` is a folder of replaced files for a ``.cxi`` or ``.cia``: ``romfs/<path>`` and one of ``code.bin``,
    ``code.ips``, ``code.bps`` (USING 12m). ``app`` and ``title`` stay those of the file you named, which is never
    changed; :attr:`save_dir` is where the app's save data lies. Raises ArgumentError (also a ValueError; includes a missing
    ``sd_seed`` folder), BootError, HostError (includes an unreadable profile), SlotTimeout, HostTimeout, HostCrashed.
    """

    _boot_app: Optional[Path] = None        # the file that boots; None (test doubles): the app itself
    _stereo = False         # the class default: test doubles built without __init__ read it
    _model: Optional[str] = None            # the console: "old", "new", or None for an option value that is neither
    _option_pairs: Sequence[Tuple[str, str]] = ()       # every core option of this boot, the last one of a name wins
    _mic = False                # True when booted with mic= (the host then answers the core's microphone request)
    _mic_boot: Optional[Path] = None
    _home = False               # True when booted with home=True (Buttons.HOME accepted)
    _exact_watch = False
    _speedup = False
    _strict = False
    _align_stop = False
    _times: Tuple[str, ...] = ()
    _calls_mode: Union[bool, str, None] = None      # calls=: switched on after every boot
    _camera_boot: Mapping[int, CameraPicture] = MappingProxyType({})      # lens id -> picture, sent after every boot
    _nfc_boot: Optional[bytes] = None       # the tag put on the reader after every boot
    _group: Optional[_Group] = None         # set for a copy that Wireless opens
    _in_group = False                       # True while the copy is in a link: only the link runs its frames
    _slider: Optional[float] = None         # what set_slider set: the host has no call that reads it
    _voices: Optional[_controls.Voices] = None      # one object for the instance: it holds the mask
    _free_state_buffers = FREE_STATE_BUFFERS
    _starts = 1                             # see the starts property
    _installed: Tuple["_install.Title", ...] = ()      # installed=: put on the card before every boot
    _last_picture: Optional[Tuple[Any, Any]] = None    # (top, bottom) of the last picture() call
    _injections: Tuple["_inject.Injection", ...] = ()  # inject() not yet undone
    _crashed = False                        # the emulator has reported a crash of this guest
    _apps = False                           # the core tells what runs (lazpy.10)
    _hold = False                           # home="hold"
    _stay = False                           # after_end="stay"
    _net = _net_boot = "on"                 # net= now, and as booted
    _app_memory: Optional[int] = None
    _title_boot: Optional[int] = None       # the title id of the booted app, and of the one that runs now
    _title_now: Optional[int] = None
    _user_closed = False                    # close() was called: reboot() is over
    _sent_frame = 0                         # the frame number ``_sent`` was made for
    _stop: Optional[StopInfo] = None        # the last debug stop; cleared by the next run, a load or a reset
    _open_frame = 0                         # 1 when that stop left a frame open (says nothing while _stop is None)
    _cutters: Tuple[_split.Cutter, ...] = ()        # the batch splitter's state: see _split.py
    _in_callback = False
    _stop_request: Optional[str] = None
    _capture = False
    _elf_file: Optional[Tuple[Path, int, int]] = None      # the ELF with the symbols: (path, size, mtime_ns) at the boot
    _code: Optional["Code"] = None          # that file's code map and line table, read when first needed
    _lines: Optional["Lines"] = None
    _close_wanted: Optional[bool] = None      # not None while a split run can still close after its callbacks
    _rewind: Optional["_rewind.Rewinder"] = None     # set by rewind=
    _gdb_servers: Optional["weakref.WeakSet[GdbServer]"] = None     # filled by GdbServer
    _kept: Tuple[Item, ...] = ()        # do(exact_inputs=True): releases due at frame 1 of the next run
    _thumb: Optional[Thumb] = None      # ``thumb``; ``_held`` stays the WANTED state
    _vars: Optional["Vars"] = None      # ``vars``, made at its first use
    _sent: Optional[Held] = None        # what the core holds where a thumb bent it; None: it holds ``_held``
    _sent_log: Optional[List[Tuple[int, Held]]] = None      # (frame, state) of what a thumb made us send; the holder's
    _unfolded: Optional[Tuple[Any, int]] = None             # (bent records, frame_total) of a batch not folded yet
    _links: Tuple[_links.Link, ...] = ()       # the files linked onto the SD card now
    _store: Optional[_links.Store] = None
    _overrides: Mapping[str, Path] = MappingProxyType({})     # sd_links= by case folded place
    _fixed_ids = False
    _args_place: Optional[Tuple[int, bytes]] = None     # args=: (guest address, bytes), written at every boot and reset

    # what this worker was told: a keyboard script, an SD fault, counting by function (:meth:`_forget_switches`)
    _used_keyboard = _used_sd = _used_hot = _hot_on = _hot_held = False
    _hot_frames = 0
    _counting: Optional[_shown.PictureCount] = None      # the running count_pictures()

    def __init__(self, app: Union[str, Path], workdir: Union[str, Path], *, sd_seed: Union[str, Path, None] = None,
                 state: Union[str, Path, None] = None, core: Union[str, Path, None] = None, options: Options = None,
                 timeout: float = 30.0, boot_timeout: float = 300.0, fresh_sd: bool = False,
                 elf: Union[str, Path, None] = None, cheats: _cheats.Cheats = None,
                 keyboard_text: Optional[str] = None, motion: bool = False, stereo: bool = False,
                 mic: Union[str, Path, None] = None, home: Union[bool, str] = False, exact_watch: bool = False,
                 camera: Any = None, nfc: Optional[Tag] = None, username: Optional[str] = None,
                 birthday: Optional[Tuple[int, int]] = None, patch: Union[str, Path, None] = None,
                 mods: Union[str, Path, None] = None, rewind: Optional[_rewind.Rewind] = None,
                 installed: Iterable[Union[str, Path]] = (), calls: Union[bool, str, None] = None, sd_links: Iterable[Tuple[Union[str, Path], str]] = (),
                 fixed_ids: bool = False, args: Optional[Sequence[str]] = None, model: Optional[str] = None,
                 speedup: bool = False, strict: bool = False, times: Optional[str] = None,
                 align_stop: bool = False,
                 free_state_buffers: bool = FREE_STATE_BUFFERS, after_end: str = "close",
                 net: str = "on", app_memory: Optional[int] = None, log_runs: Optional[bool] = None,
                 _group: Optional[_Group] = None) -> None:
        self.timeout = _seconds(timeout, "timeout")
        self.boot_timeout = _seconds(boot_timeout, "boot_timeout")
        self._app = Path(app).resolve()
        self._workdir = Path(workdir).resolve()
        if not self._app.is_file():
            raise ArgumentError(f"app {self._app} is not a file")
        self._symbols: Mapping[str, _elf.Symbol] = MappingProxyType(self._load_symbols(elf))
        _check_sd_seed(sd_seed)
        name_argument = "keyboard_text"
        if username is not None:
            if keyboard_text is not None:
                raise ArgumentError("username and keyboard_text are the same console name: pass one of them")
            keyboard_text, name_argument = username, "username"
        if keyboard_text is not None:
            if state is not None:
                raise ArgumentError(f"{name_argument} cannot be combined with state=: the state carries its own console "
                                    "name")
            _cfg.encode(keyboard_text, name_argument)
        if birthday is not None:
            if state is not None:
                raise ArgumentError("birthday cannot be combined with state=: the state carries its own console birthday")
            _cfg.encode_birthday(birthday)
        if isinstance(cheats, os.PathLike):
            cheats = Path(cheats)
        self._motion = bool(motion)
        if options is not None and not isinstance(options, Mapping):
            options = list(options)             # it is read more than once
        if model is not None:
            if model not in _model.MODELS:
                raise ArgumentError(f"model must be 'old', 'new' or None, not {model!r}")
            if any(key == _model.OPTION for key, _ in _pairs(options)):
                raise ArgumentError(f"model= sets {_model.OPTION}: remove it from options=")
        self._stereo = _flag(stereo, "stereo")
        if self._stereo:
            clash = {key for key, _ in _pairs(options)} & {key for key, _ in STEREO_OPTIONS}
            if clash:
                raise ArgumentError(f"stereo=True sets {', '.join(sorted(clash))}: remove it from options=")
        self._mic = mic is not None
        self._hold = isinstance(home, str) and home == "hold"
        if isinstance(home, str) and not self._hold:
            raise ArgumentError(f"home must be True, False or 'hold', not {home!r}")
        self._home = self._hold or _flag(home, "home")
        if after_end not in ("close", "stay"):
            raise ArgumentError(f"after_end must be 'close' or 'stay', not {after_end!r}")
        self._stay = after_end == "stay"
        if net not in tuple(NET_MODES):
            raise ArgumentError(f"net must be 'on', 'off' or 'loopback', not {net!r}")
        self._net = self._net_boot = net
        self._forget_switches()
        if app_memory is not None:
            if isinstance(app_memory, bool) or app_memory not in APP_MEMORY:
                raise ArgumentError(f"app_memory must be one of {', '.join(map(str, APP_MEMORY))} (MB) or None, "
                                    f"not {app_memory!r}")
            if self._app.suffix.lower() != ".3dsx":
                raise ArgumentError("app_memory is for a .3dsx: other apps say themselves how much memory they get")
        self._app_memory = None if app_memory is None else int(app_memory)
        if state is not None:
            title = _saved_title(Path(state).resolve())
            if title is not None:
                raise StateError(f"this state was saved in title {title:016x}, and state= boots the app's own: boot "
                                 "without state=, let the program reach that title, then load_state()")
        self._exact_watch = _flag(exact_watch, "exact_watch")
        self._speedup = _flag(speedup, "speedup")
        self._strict = _flag(strict, "strict")
        self._align_stop = _flag(align_stop, "align_stop")
        self._times = _model.times_of(times)
        self._free_state_buffers = _flag(free_state_buffers, "free_state_buffers")
        if log_runs is not None:
            _flag(log_runs, "log_runs")
        _calls.mode_of(calls)           # refuses a bad value before anything boots
        self._calls_mode = calls
        self._installed = _install.check(installed, self._home, state)     # read before fresh_sd empties anything
        self._mic_check(mic)
        if rewind is not None:
            if not isinstance(rewind, _rewind.Rewind):
                raise ArgumentError(f"rewind= must be a Rewind(), got {rewind!r}")
            if mic is not None:
                raise ArgumentError("rewind= does not go with mic=: a replay would hear other sound")
            if rewind.debug:
                self._exact_watch, self._stay = True, True      # whatever exact_watch= and after_end= say
                _past.check_boot(options, sd_links)
            if _group is not None:          # here: joining would refuse it only once every copy has booted
                raise ArgumentError("rewind= does not go with Wireless: a link cannot go back")
        patch, mods = _path_or_none(patch, "patch"), _path_or_none(mods, "mods")
        if patch is not None and not patch.is_file():       # before fresh_sd empties anything
            raise ArgumentError(f"patch: {patch} is not a file")
        if mods is not None and not mods.is_dir():
            raise ArgumentError(f"mods: {mods} is not a folder")
        arg_list = None if args is None else _args.check(args)
        if arg_list is not None and state is not None:
            raise ArgumentError("args cannot be combined with state=: the app has started already")
        extra_links, saved = self._links_check(sd_links, state, fixed_ids, rewind, _group)
        self._model = self._choose_model(model, options, state)        # refused before fresh_sd empties anything
        if self._speedup and self._model == "old":
            raise ArgumentError("speedup=True is the fast mode of a New 3DS: an Old 3DS has none")
        self._camera_boot = _boot_pictures(camera)
        self._nfc_boot = _tag_bytes(nfc) if nfc is not None else None
        self._group = _group
        self._held = Held()
        self._is_lazpy = False
        self.breakpoints = Breakpoints(self._debug_request, self._address)
        self.call_stops = CallStops(self._debug_request)
        self.watchpoints = Watchpoints(self._debug_request, self._address)
        self._title: Optional[TitleInfo] = None
        self._memory: Optional[Memory] = None
        self._shots_dir = self._workdir / "shots"
        self._sd = sd_folder(self._workdir)
        folder = self._workdir
        try:
            _inject.restore_card(self._workdir, self._sd)         # a killed driver leaves the card read-only
            if fresh_sd:
                _clear_sd(self._sd)
            for folder in (self._sd, self._shots_dir):
                folder.mkdir(parents=True, exist_ok=True)
            sd_was_empty = _is_empty_folder(self._sd)       # also after fresh_sd
        except OSError as exc:
            raise HostError(f"cannot make the working folder {folder}: {exc.strerror or exc}") from exc
        self._link_store().trim()       # what an emulator that was not closed left behind
        self._prepare_app(patch, mods, sd_seed)
        if patch is not None and elf is None:
            self._symbols = MappingProxyType(self._load_symbols(None))      # those of the patched copy
        if arg_list is not None:
            self._args_place = _args.place(self._booted, arg_list)
        self._mic_raw = self._workdir / "mic.raw"
        mic_feed = self._mic_make(mic) if mic is not None else None
        fresh_config = not _cfg.config_file(self._workdir).is_file()     # a first boot must make it (see _second_boot)
        self._prepare_files(cheats, keyboard_text, birthday)
        if _group is not None and state is None:
            self._write_address(_group.index)
        if self._fixed_ids:
            self._write_address(0)
            if not fresh_config:
                _cfg.set_console_ids(_cfg.config_file(self._workdir), 0)
        host = _paths.host_path()
        env = dict(os.environ)
        # The core measures its fixed start time against 2000-01-01 in the host's local zone (std::mktime), so the
        # guest clock would differ between machines in different zones: the worker always runs in UTC (USING 10a).
        env["TZ"] = "UTC0"
        env["LAZ_HOST"] = str(host)
        env["LAZ_MVK"] = str(_paths.mvk_path())
        if log_runs is not None:      # None: what the caller's environment says
            env["LAZ_LOG_RUNS"] = "1" if log_runs else "0"
        self._env = env
        self._client = self._new_client()
        self._finalizer: Optional[weakref.finalize] = None
        try:
            self._mic_boot = mic_feed
            self._core, self._options = core, options          # reboot() boots them again
            self._boot(core, options, sd_seed, state, extra_links, saved)
            alone = _group is not None or self._fixed_ids      # its console ids are ours, not random
            patched = keyboard_text is not None or birthday is not None or alone
            if fresh_config and state is None and patched:
                self._second_boot(core, options, sd_seed, keyboard_text, birthday,
                                  empty_sd=alone and sd_was_empty, links=extra_links)
            if rewind is not None:
                _rewind.attach(self, rewind)         # last: both boots are over
        except BaseException as exc:
            self.close()
            if fresh_config and state is None and (_group is not None or self._fixed_ids):
                _cfg.config_file(self._workdir).unlink(missing_ok=True)     # its ids may be random: the next open is a first one
            if not is_refusal(exc):         # that text stands alone: no "(evidence: ...)" behind it
                self._client.annotate(exc)
            raise

    def _prepare_app(self, patch: Optional[Path], mods: Optional[Path], sd_seed: Union[str, Path, None]) -> None:
        """Set ``_boot_app``: the user's own file, or the copy in the workdir that boots in its place."""
        changed = patch is not None or mods is not None
        if changed:
            self._check_overrides(self._app, sd_seed)
        self._boot_app = _appfile.prepare(self._app, self._workdir / BOOT_FOLDER, patch, mods)
        if changed:             # a patch may change the title id, and the core goes by the copy's
            self._check_overrides(self._boot_app, sd_seed)

    def _check_overrides(self, app: Path, sd_seed: Union[str, Path, None]) -> None:
        """Refuse the core's own replaced files for the title id of ``app``."""
        try:
            title_id = title_info(app).title_id
        except ArgumentError:
            title_id = None             # an .elf has no program id
        _appfile.check_other_overrides(title_id, self._workdir, self._sd, None if sd_seed is None else Path(sd_seed))

    @property
    def _booted(self) -> Path:
        """The file the core gets: the prepared copy when there is one."""
        return self._app if self._boot_app is None else self._boot_app

    def _new_client(self) -> WorkerClient:
        return WorkerClient(self._workdir, self._workdir / "host.map", self._workdir / "host.log", self._env,
                            slot=self._group.slot if self._group is not None else None,
                            free_state_buffers=self._free_state_buffers)

    def _write_address(self, index: int) -> None:
        """The wireless address of copy ``index`` as the console's own, before a boot: the core reads this file and, when
        it is not there, draws a random one."""
        path = self._workdir / "sys" / "Azahar" / "sysdata" / "mac.txt"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(":".join(f"{byte:02X}" for byte in _net_router.address(index)).encode("ascii"))
        except OSError as exc:
            raise HostError(f"cannot write {path}: {exc.strerror or exc}") from exc

    def _prepare_files(self, cheats: _cheats.Cheats, keyboard_text: Optional[str],
                       birthday: Optional[Tuple[int, int]]) -> None:
        """Before boot: our cheat file placed (or removed when ``cheats`` is None); the console name and birthday
        patched, or the originals restored for the one that is None. A fresh workdir has no config file yet: see
        _second_boot."""
        try:
            title_id = title_info(self._booted).title_id or 0
        except ArgumentError:
            title_id = 0            # a .3dsx or .elf has no program id: the core uses 0
        _cheats.place(self._workdir, title_id, cheats)
        config = _cfg.config_file(self._workdir)
        if keyboard_text is None:
            _cfg.restore(config)
        elif config.is_file():
            _cfg.patch(config, keyboard_text)
        if birthday is None:
            _cfg.restore_birthday(config)
        elif config.is_file():
            _cfg.patch_birthday(config, birthday)

    def _second_boot(self, core: Union[str, Path, None], options: Options, sd_seed: Union[str, Path, None],
                     keyboard_text: Optional[str], birthday: Optional[Tuple[int, int]], empty_sd: bool,
                     links: Sequence[Tuple[Path, str]] = ()) -> None:
        """A fresh workdir: the first boot made the config file; stop it, patch the name, the birthday and (for a copy of
        a link, and for ``fixed_ids``) the console ids, boot again. ``empty_sd`` first drops what the first boot put on an SD card that was empty before it, so
        the seed lands on an empty card again."""
        self._close(self.timeout)
        config = _cfg.config_file(self._workdir)
        if not config.is_file():
            raise HostError(f"the first boot left no config file at {config}; cannot set the console's name, birthday "
                            "and ids")
        if keyboard_text is not None:
            _cfg.patch(config, keyboard_text)
        if birthday is not None:
            _cfg.patch_birthday(config, birthday)
        if self._group is not None:
            _cfg.set_console_ids(config, self._group.index)
        if self._fixed_ids:
            _cfg.set_console_ids(config, 0)
        if empty_sd:
            try:
                _clear_sd(self._sd)
                self._sd.mkdir()
            except OSError as exc:
                raise HostError(f"cannot empty the SD folder {self._sd}: {exc.strerror or exc}") from exc
        self._client = self._new_client()
        self._finalizer = None
        self._boot(core, options, sd_seed, None, links)

    def _load_symbols(self, elf: Union[str, Path, None]) -> Dict[str, _elf.Symbol]:
        """The ELF symbol table: from ``elf=``, else from the app when it is an ``.elf`` (a stripped one gives an
        empty table; one whose symbols do not parse also gives an empty table, with a warning: v1.3.0 ran such an app).
        An explicit ``elf=`` that cannot be read or parsed raises before anything is made."""
        if elf is not None:
            return self._read_symbols(Path(elf))
        if self._app.suffix.lower() == ".elf":
            try:
                return self._read_symbols(self._booted)
            except _elf.NoSymbolTable:
                return {}
            except ArgumentError as exc:
                warnings.warn(f"{exc}; the app runs with no symbol names (pass elf= to see this as an error)",
                              RuntimeWarning, stacklevel=3)
                return {}
        return {}

    def _read_symbols(self, path: Path) -> Dict[str, _elf.Symbol]:
        """The symbols of the ELF at ``path``, which is from then on the file ``_code_map`` reads."""
        path = path.absolute()                  # the script may change its folder before the first disasm()
        symbols = _elf.symbols(path)
        info = os.stat(path)
        self._elf_file = (path, info.st_size, info.st_mtime_ns)
        return symbols

    def _code_map(self) -> Optional["Code"]:
        """What the ELF says about its code, read once; None without an ELF. ArgumentError when the file is gone or is
        not the one of the boot: its addresses would then name other code."""
        if self._code is None and self._elf_file is not None:
            from ._code import Code
            from ._lines import Lines
            path, size, changed = self._elf_file
            try:
                info = os.stat(path)
            except OSError as exc:
                raise ArgumentError(f"cannot read {path}: {exc.strerror or exc}") from exc
            if (info.st_size, info.st_mtime_ns) != (size, changed):
                raise ArgumentError(f"{path} changed since the boot; start the app again to use the new file")
            self._code = Code(path)
            self._lines = Lines(self._code)
        return self._code

    @staticmethod
    def _mic_check(source: Any) -> None:
        """A ``mic=`` or ``set_mic`` argument must be a path (ArgumentError otherwise), before anything is read."""
        if source is not None and not isinstance(source, (str, os.PathLike)):
            raise ArgumentError(f"mic must be a path to a WAV file or None, not {type(source).__name__}")

    def _mic_make(self, source: Union[str, Path]) -> Path:
        """Convert the WAV ``source`` into ``<workdir>/mic.raw`` (48 kHz mono s16le) and return that path."""
        raw = _wav.read_wav_48k_mono(Path(source))
        try:
            self._mic_raw.write_bytes(raw)
        except OSError as exc:
            raise HostError(f"cannot write {self._mic_raw}: {exc.strerror or exc}") from exc
        return self._mic_raw

    def _address(self, spec: Union[int, str]) -> int:
        """An address or an ELF symbol ``NAME[+OFFSET]`` as an int; a name with no ELF is an ArgumentError."""
        if isinstance(spec, str) and not self._symbols and not _elf.is_number(spec.strip()):
            raise ArgumentError(f"symbol {spec}: no ELF given (Emulator(elf=...))")
        return _elf.resolve(self._symbols, spec)

    def _links_check(self, sd_links: Iterable[Tuple[Union[str, Path], str]], state: Union[str, Path, None],
                     fixed_ids: bool, rewind: Optional[_rewind.Rewind], group: Optional[_Group]
                     ) -> Tuple[List[Tuple[Path, str]], Optional[_links.Saved]]:
        """The refusals of ``sd_links=``, of a state with files left out and of ``fixed_ids=``, before anything is made.
        Returns the pairs that the state does not name, and what the state left out."""
        self._fixed_ids = _flag(fixed_ids, "fixed_ids")
        if self._fixed_ids and state is not None:
            raise ArgumentError("fixed_ids cannot be combined with state=: the state carries its own console ids")
        if self._fixed_ids and group is not None:
            raise ArgumentError("fixed_ids does not go with Wireless: each copy of a link already has its own fixed ids")
        pairs = _links.check_pairs(sd_links)
        saved = _links.read_links(Path(state).resolve()) if state is not None else None
        if rewind is not None and (pairs or saved is not None) and _links.way() == "link":
            raise ArgumentError(REWIND_LINKS)
        _links.check_outside(pairs, sd_folder(self._workdir))
        self._overrides = {place.casefold(): source for source, place in pairs}
        if saved is None:
            return pairs, None
        named = {link.place.casefold() for link in saved.files}
        extra = [(source, place) for source, place in pairs if place.casefold() not in named]
        _links.check_places([link.place for link in saved.files] + [place for _, place in extra])
        self._link_store().check_sources(saved, self._overrides, sd_folder(self._workdir))     # refused before anything is made
        return extra, saved

    def _choose_model(self, model: Optional[str], options: Options,
                      state: Union[str, Path, None]) -> Optional[str]:
        """The console of this emulator: ``model=``, else ``options=``, else the one that made ``state``, else the
        profile's. StateError when ``state`` is from the other console. None when there is nothing to decide: a value
        that is neither text, or a profile or ``options=`` that :meth:`_boot` will refuse with its own error."""
        try:
            own = _pairs(options)
            given = _read_profile(_paths.profile_path()) + own
        except LibAzaharError:
            return None
        if model is None and any(key == _model.OPTION for key, _ in own):
            model = _model.of_pairs(own)
            if model is None:
                return None
        if model is None and _model.of_pairs(given) is None:
            return None
        found = None if state is None else _model.state_model(state)
        _model.check(found, model)
        return model or found or _model.of_pairs(given)

    def _place_links(self, pairs: Iterable[Tuple[Union[str, Path], str]]) -> None:
        """Place each ``(source, place)`` on the SD card and remember it."""
        for source, place in pairs:
            dest = self._sd / check_rel(place, self._sd)
            if dest.is_dir():
                raise ArgumentError(f"sd_links: {place} is a folder on the SD card")
            try:
                link = self._link_store().place(Path(source), dest, place)
            except OSError as exc:
                raise HostError(f"cannot place {source} at {dest}: {exc.strerror or exc}") from exc
            self._links = (*(old for old in self._links if old.place.casefold() != place.casefold()), link)

    def _replace_shadowed(self, seed: Union[str, Path, None], skip: Iterable[str] = ()) -> None:
        """A seed copied after a state boot lands on top of the linked files: put those back (not the places in
        ``skip``, which the caller filled on purpose)."""
        if seed is None:
            return
        left = {place.casefold() for place in skip}
        self._place_links([(link.source, link.place) for link in self._links
                           if link.place.casefold() not in left and (Path(seed) / link.place).is_file()])
        self._link_store().trim(self._links)

    def _link_store(self) -> _links.Store:
        if self._store is None:
            self._store = _links.Store(self._workdir)
        return self._store

    def _boot(self, core: Union[str, Path, None], options: Options, sd_seed: Union[str, Path, None],
              state: Union[str, Path, None], links: Sequence[Tuple[Path, str]] = (),
              saved: Optional[_links.Saved] = None) -> None:
        core_file = _paths.core_path(None if core is None else str(core))
        if not core_file.is_file():
            raise BootError(f"core {core_file} is missing: {_paths.fix_hint('run tools/fetch.sh --lazpy-core')}, or set "
                            "LAZ_CORE (or core=) to a core file")
        self._links = ()
        if state is None:
            for _, place in links:      # the name goes before the seed: a copy onto a hard link writes into its file
                dest = self._sd / check_rel(place, self._sd)
                if dest.is_file():
                    dest.unlink()
            if sd_seed is not None:
                shutil.copytree(sd_seed, self._sd, symlinks=False, dirs_exist_ok=True)
            _install.place(self._installed, self._sd)
            self._place_links(links)
        pairs = _read_profile(_paths.profile_path()) + _pairs(options)
        if self._model is not None and _model.of_pairs(pairs) != self._model:
            pairs.append((_model.OPTION, _model.VALUES[self._model]))
        self._client.crash_hint = _model.CRASH_HINT if self._model == "old" else ""
        if self._motion:
            pairs.append(MOTION_OPTION)         # the profile has it disabled: the core then keeps its own motion
        if self._stereo:
            pairs.extend(STEREO_OPTIONS)        # after the profile, so a profile's render mode or factor loses
        if self._mic:
            pairs.append(MIC_OPTION)            # the profile has "none": the core would never ask for a microphone
        lazpy_file = _paths.lazpy_profile()
        lazpy_pairs = _read_profile(lazpy_file) if lazpy_file is not None else []
        self._option_pairs = [*lazpy_pairs, *pairs]     # record() reads it: _record.check_resolution
        self._client.spawn(self.boot_timeout)
        self._finalizer = weakref.finalize(self, reap_process, self._client.proc)
        state_file = None if state is None else Path(state).resolve()
        placed: List[_links.Link] = []
        if state_file is not None and saved is not None:
            sources = self._link_store().check_sources(saved, self._overrides, self._sd)
            state_file, placed = self._link_store().build_copy(state_file, saved, sources)
        args = (str(core_file), str(self._workdir / "sys"),
                str(self._workdir / "host.log"), str(self._workdir / "host.map"), pairs, str(self._booted),
                None if state_file is None else str(state_file), lazpy_pairs,
                str(self._mic_boot) if self._mic_boot is not None else None, self._debug_boot_options())
        try:
            _, stats = self._client.request("start", args, Wait(total=self.boot_timeout))
        except BootError as exc:
            if any(sentence in str(exc) for sentence in CORE_ENCRYPTED):
                raise encrypted_error(self._app) from None      # also the kinds only the core can look into
            if saved is not None:
                _rename_in(exc, state_file, Path(state).resolve())
            raise
        except LibAzaharError as exc:
            if saved is not None:
                _rename_in(exc, state_file, Path(state).resolve())
            raise
        finally:
            if saved is not None:
                self._link_store().trim(placed)
        if saved is not None:                      # else the files placed above are the list
            self._links = tuple(placed)
        self._is_lazpy = bool(stats["is_lazpy_core"])
        self._apps = self._is_lazpy
        self._title_now = None
        self._ask_title()
        self._title_boot = self._title_now
        wanted = [name for name, on in (("home='hold'", self._hold), ("after_end='stay'", self._stay),
                                        ("net=", self._net != "on"), ("app_memory=", self._app_memory)) if on]
        if wanted and not self._apps:
            raise NeedsLazpyCore(f"{', '.join(wanted)} needs core lazpy.10 or newer")
        self._place_boot_devices()
        if state is not None:
            if sd_seed is not None:
                shutil.copytree(sd_seed, self._sd, symlinks=False, dirs_exist_ok=True)
                self._replace_shadowed(sd_seed)
            self._place_links(links)

    def _place_boot_devices(self) -> None:
        """Right after a boot, before its first frame: the list of ``args=``, the log of ``calls=``, the pictures of
        ``camera=`` and the tag of ``nfc=``."""
        self._write_args()
        if self._calls_mode:
            _calls.watch(self._control, self._workdir, self._calls_mode)
        for cam, picture in self._camera_boot.items():
            self._send_picture(cam, picture)
        if self._nfc_boot is not None:
            self._client.request("nfc_place", (self._nfc_boot,), Wait(total=self.timeout))

    def _write_args(self) -> None:
        """Put the list of ``args=`` into the guest and point the app's table at it."""
        if self._args_place is not None:
            address, blob = self._args_place
            self.memory.write(address, blob)
            self.memory.write_u32(_args.POINTER, address)

    def _debug_boot_options(self) -> List[Tuple[str, str]]:
        """The boot options only our core knows, for the flags that were asked for."""
        home = [HOLD_OPTION if self._hold else HOME_OPTION] if self._home else []
        return home + ([EXACT_WATCH_OPTION] if self._exact_watch else []) + ([SPEEDUP_OPTION] if self._speedup else []) \
            + ([STRICT_OPTION] if self._strict else []) + ([ALIGN_OPTION] if self._align_stop else []) \
            + [TIMES_OPTIONS[name] for name in self._times] \
            + ([STAY_OPTION] if self._stay else []) + ([(NET_OPTION, self._net)] if self._net != "on" else []) \
            + ([(MEMORY_OPTION, str(self._app_memory))] if self._app_memory else [])

    # ---- what runs (core lazpy.10) ----
    def _ask_title(self) -> None:
        """Note which title runs now; a core without the question turns the whole feature off."""
        if not self._apps:
            return
        try:
            row = self._control("running")
        except NeedsLazpyCore:
            self._apps = False
            return
        self._title_now = row["title_id"] if row and row["state"] else None

    def _take_events(self) -> Tuple[AppEvent, ...]:
        """The events that wait in the host; the running title is asked anew, one of them may be a jump."""
        rows, dropped = self._control("app_events")
        if dropped:
            warnings.warn(f"{dropped} app events were lost: run() in shorter batches", RuntimeWarning, stacklevel=2)
        self._ask_title()
        return tuple(AppEvent(row["frame"], APP_KINDS.get(row["kind"], str(row["kind"])), row["title_id"],
                              row["name"].decode("utf-8", "replace"), row["detail"].decode("utf-8", "replace"),
                              row["pc"], row["lr"], row["tid"]) for row in rows)

    @property
    def running(self) -> Optional[Running]:
        """What runs now, or None when the core says nothing does. NeedsLazpyCore before core lazpy.10. After a state
        load a program that had ended and one that had crashed both read ``"ended"``."""
        self._live()
        if not self._apps:
            raise NeedsLazpyCore("running needs core lazpy.10 or newer")
        row = self._control("running")
        if not row or not row["state"]:
            return None
        title_id = row["title_id"]
        file = self._app if title_id == self._title_boot else next(
            (title.source for title in self._installed if title.title_id == title_id), None)
        return Running(title_id, row["name"].decode("utf-8", "replace"), file,
                       APP_STATES.get(row["state"], str(row["state"])))

    @property
    def suspended(self) -> bool:
        """True while HOME holds the program (``home="hold"``). NeedsLazpyCore before core lazpy.10."""
        running = self.running
        return running is not None and running.state == "suspended"

    def resume_app(self) -> None:
        """Let the program that HOME holds go on. StateError when none is held ("press HOME first") or when a HOME Menu
        runs, in a Wireless link and inside a callback."""
        changed = self._controlling("resume_app")
        _controls._send(self._control, changed, "home_resume")

    def close_app(self, frames: int = 600) -> RunResult:
        """Ask the program that HOME holds to end, as closing it from the HOME Menu does, and run until its ``end`` event;
        returns the RunResult of those frames. StateError as :meth:`resume_app`, and when the program has not ended
        within ``frames`` frames (the emulator stays usable). Without ``after_end="stay"`` the booted program's end closes
        the emulator, as any exit does."""
        limit = _index(frames, f"close_app: frames must be an integer, not {frames!r}")
        if limit < 1:
            raise ArgumentError(f"close_app: frames must be 1 or more, not {limit}")
        changed = self._controlling("close_app")
        _controls._send(self._control, changed, "home_close")
        parts: List[RunResult] = []
        while len(parts) < limit:
            parts.append(self.run(1))
            last = parts[-1]
            if last.stopped_by in ("app_ended", "guest_exited") or any(e.kind == "end" for e in last.events):
                return _split.merge(parts)
            if last.stopped_by != "frames":
                raise StateError(f"the program did not end: the run stopped with {last.stopped_by!r}")
        raise StateError(f"the program did not end within {limit} frames after it was asked to")

    def set_net(self, mode: str) -> None:
        """Change the program's network while it runs: ``"on"``, ``"off"`` or ``"loopback"`` (see ``net=``); ``"off"``
        also refuses the data of connections that are open. What is under way is not cut: an HTTP request runs to its end,
        and a port the program opened before the change still takes connections, without data. It stays over :meth:`reset`; :meth:`reboot` starts with ``net=`` again. StateError in a
        Wireless link and inside a callback, NeedsLazpyCore before core lazpy.10."""
        if mode not in tuple(NET_MODES):
            raise ArgumentError(f"set_net: the mode is 'on', 'off' or 'loopback', not {mode!r}")
        changed = self._controlling("set_net")
        _controls._send(self._control, changed, "net_mode", NET_MODES[mode])
        self._net = mode

    def _check_title(self, saved: Optional[int]) -> None:
        """StateError, before the load is asked for, when a state of title ``saved`` meets another running title."""
        if saved is not None and self._title_now is not None and saved != self._title_now:
            raise StateError(f"this state was saved in title {saved:016x}, this emulator runs {self._title_now:016x}")

    # ---- properties ----
    @property
    def symbols(self) -> Mapping[str, _elf.Symbol]:
        """The ELF symbols by name (read-only); empty when no ELF was given."""
        return self._symbols

    @property
    def title(self) -> TitleInfo:
        """The app's :class:`~libazahar.title.TitleInfo` (read from the file on first use). An ``.elf`` or any file that
        is not a 3DSX, CIA, CXI or 3DS file gives ``kind="unknown"`` with empty names."""
        if self._title is None:
            try:
                self._title = title_info(self._app)
            except ArgumentError:
                self._title = TitleInfo(self._app, "unknown")
        return self._title

    @property
    def model(self) -> Optional[str]:
        """The console: ``"old"`` or ``"new"`` (3DS). Read-only."""
        return self._model

    @property
    def app(self) -> Path:
        """The app file, resolved. Read-only."""
        return self._app

    @property
    def workdir(self) -> Path:
        """The working folder, resolved. Read-only."""
        return self._workdir

    @property
    def sd(self) -> Path:
        """The emulated SD card's folder."""
        return self._sd

    @property
    def save_dir(self) -> Optional[Path]:
        """Where the running app's save data lies on the emulated SD card. It may not exist before the app makes its
        save. None for an app without a title id (``.3dsx``, ``.elf``): its files are on :attr:`sd`."""
        try:
            title_id = title_info(self._booted).title_id
        except ArgumentError:
            title_id = None
        if title_id is None:
            return None
        zeros = "0" * 32
        return (self._sd / "Nintendo 3DS" / zeros / zeros / "title" / f"{title_id >> 32:08x}"
                / f"{title_id & 0xFFFFFFFF:08x}" / "data" / "00000001")

    @property
    def pid(self) -> int:
        """The worker's pid."""
        return self._client.pid

    @property
    def closed(self) -> bool:
        """True after close(), or after the worker died or the guest exited."""
        return self._client.closed

    @property
    def frame_total(self) -> int:
        """Frames run since boot (a state's frame count plus its k after a load), read from the map."""
        hostmap = self._client.host_map()
        return hostmap.frame_total() if hostmap is not None else self._client.final_frame_total

    @property
    def memory(self) -> Memory:
        """Guest memory by virtual address (our core only): ``read``, ``write``, ``u32(addr)``, ``raw_read``."""
        if self._memory is None:
            self._memory = Memory(self._memory_request, self._address, self._probe)
        return self._memory

    def _memory_request(self, op: str, args: tuple) -> object:
        self._live()
        _, payload = self._client.request(op, args, Wait(total=self.timeout))
        if op == "write":
            _split.changed(self, "write", args)
        return payload

    def _drop_domains(self) -> None:
        """The guest is about to change its map (run, load, reset): forget the cached domain list."""
        memory = getattr(self, "_memory", None)      # test doubles built without __init__ have none
        if memory is not None:
            memory.invalidate()

    def _live(self) -> None:
        if self._client.closed:
            raise self._client.annotate(HostError("the emulator is closed"))

    # ---- the pad ----
    @property
    def thumb(self) -> Optional[Thumb]:
        """A :class:`Thumb`, or None (the default). With one, the stick positions you ask for are sent to the guest as a
        real pad and thumb would give them (USING section 12za); ``keys``, ``do`` and ``set_input`` still speak of what you
        asked for, ``recorded_inputs()`` of what was sent. Taking it off sends the asked state again. ArgumentError for
        another type, StateError in a Wireless link."""
        return self._thumb

    @thumb.setter
    def thumb(self, value: Optional[Thumb]) -> None:
        if value is not None and not isinstance(value, Thumb):
            raise ArgumentError(f"thumb must be a Thumb or None, got {value!r}")
        self._live()
        if value is not None and self._in_group:
            raise self._client.annotate(StateError("a thumb does not go with Wireless: a link sends the asked input; "
                                                   "take the copy out of the link first (link.close())"))
        self._thumb = value
        if value is None and self._sent is not None:
            self.set_input()

    def _core_held(self) -> Held:
        """The input state the core holds."""
        return self._held if self._sent is None else self._sent

    def _bend(self, records: Any, prev: Held, frames: int, exact_inputs: Any) -> Optional[Tuple[Any, Held, int]]:
        """With a thumb: (the records to send for ``records``, the core's state before them, ``frame_total``)."""
        if self._thumb is None:
            return None
        before = self.frame_total
        sent, _ = bend(self._thumb, records, prev, self._sent, before, frames, bool(exact_inputs),
                       self._sent is not None and self._sent_frame == before + 1)
        self._unfolded = (sent, before)
        return sent, prev if self._sent is None else self._sent, before

    def _ran_input(self, records: Any, prev: Held, bent: Optional[Tuple[Any, Held, int]], frames: int) -> None:
        """Fold both values over the ``frames`` frames of a batch that reached the guest."""
        self._held = held_after(records, frames, prev)
        if bent is None:
            return
        sent, core, before = bent
        self._sent, self._unfolded, self._sent_frame = held_after(sent, frames, core), None, before + frames
        self._log_sent(sent, before, frames)

    def _log_sent(self, sent: Any, before: int, frames: int) -> None:
        """Add to ``_sent_log`` the records of a bent batch that started after frame ``before``, up to ``frames``."""
        if self._sent_log is not None:
            for at in range(0, len(sent), _abi.AZH_INPUT_INTS):
                if sent[at] <= frames:
                    self._sent_log.append((before + sent[at], Held(*sent[at + 1:at + _abi.AZH_INPUT_INTS])))

    def _send_record(self, held: Held) -> None:
        kind, _ = self._client.request("set_input", (held.as_record(RECORD_FRAME_IGNORED),), Wait(total=self.timeout))
        assert kind == "ok"

    def _take_input(self, wanted: Optional[Held]) -> None:
        """After a replay, which left the core's state in ``_held``: put back the ``wanted`` state of that frame (None:
        the core's). Without a thumb the core is given the wanted state."""
        core = self._held
        wanted = core if wanted is None else wanted
        self._sent_frame = self.frame_total + (1 if self._frame_is_open() else 0)
        if self._thumb is not None:
            self._held, self._sent = wanted, core
            return
        if wanted != core:
            self._send_record(wanted)
        self._held, self._sent = wanted, None

    def _unbend(self) -> None:
        """After a state load the core still holds what was last sent: give it the asked state, so that the first frame
        after the load is not averaged with a position of another past."""
        if self._sent is not None:
            self._send_record(self._held)
            self._sent = None

    def _set_group_member(self, on: bool) -> None:
        """``Wireless`` says that this copy joined (True) or left (False) its link."""
        if on:
            self._send_kept()           # a link runs its copies without run()
            self._unbend()              # a link sends the asked input, so the core must hold it (a thumb is not bent there)
        self._in_group = on

    def _refuse_in_group(self) -> None:
        """In a link only ``Wireless`` runs, loads or resets a copy: anything else would leave the others behind."""
        if self._in_group:
            raise self._client.annotate(StateError(IN_GROUP_TEXT))

    # ---- running ----
    @property
    def vars(self) -> "Vars":
        """The app's variables by their C names: ``emu.vars["g_ctl.rooms"]``, and ``= value`` to write one number.

        A path is ``NAME`` (``ns::NAME``, ``file.c:NAME``), then ``.field``, ``->field``, ``[N]``; a leading ``*``
        follows a pointer. ``at(path)`` gives its address, size and type, ``names(pattern)`` what there is. It needs the
        app's ELF with debug information, which is read at the first use. ArgumentError for what cannot be read or
        written, GuestMemoryError for unmapped memory."""
        if self._vars is None:
            from ._vars import Vars
            self._vars = Vars(self)
        return self._vars

    def wait_until(self, check: "Check", frames: int, *, every: int = 1, **run_options: Any) -> "Waited":
        """Run at most ``frames`` frames and stop where ``check`` is met.

        ``check`` is a function that gets this emulator and returns something true, or a :class:`~libazahar.ScreenIs`.
        It is looked at before the first frame, then every ``every`` frames counted from here, and after the last one,
        all in one :meth:`run` (``run_options`` are its options). A ``GuestMemoryError`` in the check means "not yet";
        any other exception goes through. Returns ``Waited(met, frames, result, last)``, true when met: never met is no
        error. Refused inside a callback and in a Wireless link."""
        from ._wait import wait_until
        return wait_until(self, check, frames, every=every, **run_options)

    def run(self, frames: int, *, inputs: Iterable[Tuple[int, Item]] = (), shots: Iterable[int] = (),
            stop_file: Optional[str] = None, stop_text: Optional[str] = None, stop_every: int = 30,
            stop_new: bool = False, debug_text: Optional[str] = None, wall_limit: Optional[float] = None,
            timeout: Optional[float] = None, watch: Optional[Sequence[Tuple[Union[int, str], int]]] = None,
            watch_every: int = 1, audio: bool = False, exact_inputs: bool = False,
            stop_on_fault: bool = False, camera: Iterable[tuple] = (), nfc: Iterable[tuple] = ()) -> RunResult:
        """Run ``frames`` guest frames (one frame = one guest VBlank, 1-based within the batch).

        ``inputs`` are ``(frame, item)`` pairs; an item is Buttons/int (the whole button mask), ``Touch(x, y)``,
        ``Touch.up`` or ``Circle(x, y)``, and changes only its part of the held state; the state reached by the last
        frame run stays after the batch.
        ``shots`` are batch frames to save as PNG (``result.shots[f]``). ``stop_file`` (relative to the SD folder) with
        ``stop_text`` stops the batch when the file holds the text, checked every ``stop_every`` frames and after the
        last; ``stop_new`` looks only at text written after the batch starts. ``inputs``, ``shots`` and the rest are keyword-only. ``debug_text`` needs our core.
        ``wall_limit`` is in seconds. ``watch`` (our core only) is a list of ``(addr, words)`` pairs (``addr`` may be an ELF symbol name, ``NAME`` or
        ``NAME+OFFSET``, with ``elf=``): after every
        ``watch_every``-th frame (and after the last frame run) the host reads each entry (``words`` u32 words at guest
        address ``addr``) into ``result.watch``, a tuple of ``WatchRow``; the host refuses a batch whose rows do not
        fit and says the largest frame count that does. The guest may be part-way into a frame at each read.
        ``audio=True`` keeps the batch's audio in ``result.audio`` (int16 stereo; a numpy array of shape ``(n, 2)`` when
        numpy is present, else an ``array.array('h')`` of interleaved left, right values) and its rate in
        ``result.audio_rate``; without it nothing is captured and nothing is paid. After a guest exit the audio may be empty with
        ``audio_rate`` 0 (always on the stock core).
        ``exact_inputs=True`` (our core lazpy.3 or later) makes every guest read of HID or IR_RST (buttons, ZL/ZR, circle
        pad, C-stick, touch) between VBlank N and VBlank N+1 see input record N, whatever the read time; it is on for
        this batch only, and it is not stock timing (USING section 4). ``stop_on_fault=True`` (lazpy.3 or later) ends the
        batch at the end of the frame of the first unmapped CPU load or store: ``stopped_by == "fault"`` and
        ``result.fault`` is that first access (a ``MemoryFault``; its ``pc`` is approximate); the Emulator stays open.
        Either flag on another core raises NeedsLazpyCore before the batch runs; a non-bool is an ArgumentError.
        ``camera`` and ``nfc`` (core lazpy.5) change the picture or the tag inside the batch: ``(frame, picture[, which])``
        and ``(frame, tag or None)``, pictures and tags as in :meth:`set_camera` and :meth:`nfc_place`, a ``None`` picture is
        black, a ``None`` tag takes the tag off. An item takes effect at the start of its batch frame, after that frame's
        inputs, the camera before the tag; frames are 1..``frames`` and never fall within a list. The items after an early
        stop (breakpoint, exit, text, time limit) are dropped, not kept: pass them again with new frame numbers. While a
        frame is open (``result.frame_open``) an item at frame 1 is refused with a StateError and nothing runs: use
        frame 2. An item the core refuses at frame N (a second tag, no tag to take off) raises an error that starts
        ``frame N:``; the frames before it are done and stay done, but the batch's result, shots and sound are lost.
        ``timeout`` replaces the heartbeat timeout for this call: seconds with no new frame, not the batch's wall
        time, so a long batch needs no big value (``wall_limit`` bounds the wall time). Returns a RunResult;
        a guest exit gives ``stopped_by == "guest_exited"`` and a closed Emulator on both cores (on our core the
        worker is shut down cleanly after the result is built). On the stock core the exit result has ``wall_s`` 0.0 and
        no ``shots`` even if PNGs were written before the exit. A guest crash raises GuestError (with
        ``.result`` when the batch ended with ``guest_error``; the Emulator stays open then; the third error in one
        frame ends the worker and the Emulator is closed). Raises ArgumentError for bad arguments, GuestError,
        HostTimeout, HostCrashed.
        """
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, "run")
        run_args: Dict[str, Any] = dict(
            inputs=inputs, shots=shots, stop_file=stop_file, stop_text=stop_text, stop_every=stop_every,
            stop_new=stop_new, debug_text=debug_text, wall_limit=wall_limit, timeout=timeout, watch=watch,
            watch_every=watch_every, audio=audio, exact_inputs=exact_inputs, stop_on_fault=stop_on_fault,
            camera=camera, nfc=nfc)
        kept, self._kept = self._kept, ()       # taken out first: a cutter can save a state in the middle of the run
        if not kept:
            return self._run_split(frames, run_args)
        before = self.frame_total
        try:
            # first at frame 1: fold() sorts stably, so the caller's own item on that frame wins
            run_args["inputs"] = [*((1, item) for item in kept), *inputs]
            return self._run_split(frames, run_args)
        except BaseException:
            if not self.closed and self.frame_total == before:      # refused: the release was not delivered
                self._kept = kept
            raise

    def _run_split(self, frames: int, run_args: Dict[str, Any]) -> RunResult:
        if self._cutters:
            return _split.run(self, frames, **run_args)
        return self._run_plain(frames, **run_args)

    def paced(self, frames: Optional[int] = None) -> _pace.PacedLoop:
        """An iterator that runs one frame at a time at the console's 59.83 frames a second and gives ``frame_total``::

            loop = emu.paced(600)          # None: without end
            for frame in loop:
                emu.screens(out=(top, bottom))

        A step runs one frame, then sleeps until it is due; your own work between two steps counts. A slow loop never
        leaves a frame out. It ends after ``frames`` steps or when a frame ends for another reason (``loop.result``;
        that frame ran but is not given). ``loop.waits_missed`` and ``loop.lost``: USING section 3. Refused as
        :meth:`run` is, in a Wireless link too; ``frames`` is None or an integer from 1."""
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, "paced")
        if frames is not None:
            message = f"frames must be None or an integer 1..{MAX_FRAMES}"
            frames = _index(frames, message)
            if not 1 <= frames <= MAX_FRAMES:
                raise ArgumentError(message)
        return _pace.PacedLoop(self, frames)

    # ---- the step language ----
    def do(self, text: str, *, audio: bool = False, exact_inputs: bool = False,
           stop_on_fault: bool = False) -> RunResult:
        """Run ``text`` in the step language of ``live do`` (USING section 2b) and return the RunResult of
        :meth:`run`; ``audio``, ``exact_inputs`` and ``stop_on_fault`` are those of ``run``. Example::

            emu.do("press A 5; wait 25; touch 202 215; until app/log.txt READY 600; shot")

        ``path @FILE`` is read here, a relative FILE from the current folder.

        Only ``shot`` steps make shots, keyed by frame within this call. A ``shot`` before the first step that runs
        frames shows the last frame of an earlier run and is ``result.shots[0]``. Steps that run no frame (``down A``)
        give a result with 0 frames.

        The release after the last frame (``press``, ``hold``, ``touch`` ... let go one frame later) is sent at once
        with :meth:`set_input`. With ``exact_inputs=True`` it is kept and goes in at frame 1 of the next run, so that
        the guest sees whole frames; ``set_input``, a state save or load, ``reset``, ``back`` and ``record`` send it
        first. After an early stop (``until`` found its text before the last frame, a breakpoint or watchpoint, a
        fault, a guest exit) the steps' tail is not applied: the input of the last frame run stays held.

        Raises ArgumentError before anything runs for a bad step, ``home`` without ``Emulator(home=True)``, ``motion``
        without ``Emulator(motion=True)`` and a ``shot`` before the first frame; otherwise as ``run``.
        """
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, "do")
        audio, exact = _flag(audio, "audio"), _flag(exact_inputs, "exact_inputs")
        stop_on_fault = _flag(stop_on_fault, "stop_on_fault")
        if not isinstance(text, str):
            raise ArgumentError(f"do: the steps must be a str, got {text!r}")
        compiled = compile_steps(expand_paths(text, Path(".")), held=self._held_with_kept(), auto_shot=False)
        items = [item for _, item in compiled.items] + list(compiled.trailing)
        if not self._home and any(isinstance(item, Buttons) and int(item) & int(Buttons.HOME) for item in items):
            raise ArgumentError("the home step needs Emulator(home=True)")
        if not self._motion and any(isinstance(item, Motion) for item in items):
            raise ArgumentError("the motion step needs Emulator(motion=True): the guest ignores it otherwise")
        first: Dict[int, Shot] = {}
        if compiled.shot_at_start:
            total = self.frame_total
            if total == 0:
                raise ArgumentError("shot: no frame yet: run first")
            top, bottom, *right = self.shot(self._shots_dir / f"do_{total:06d}")
            first[0] = Shot(0, top, bottom, total, right[0] if right else None)
        if compiled.frames:
            stop = {} if compiled.until is None else {"stop_file": compiled.until.file,
                                                      "stop_text": compiled.until.text}
            result = self.run(compiled.frames, inputs=compiled.items, shots=compiled.shots, audio=audio,
                              exact_inputs=exact, stop_on_fault=stop_on_fault, **stop)
        else:
            total = self.frame_total
            result = RunResult(frames=0, stopped_by="frames", first_frame=total + 1, last_frame=total,
                               frame_total=total, vblanks=0, wall_s=0.0)
        whole = (result.frames == compiled.frames and result.stop is None and not self.closed
                 and result.stopped_by not in ("fault", "guest_exited"))
        if whole and compiled.trailing:
            if exact:
                self._kept += compiled.trailing         # after 0 frames an earlier release is still waiting
            else:
                for item in compiled.trailing:
                    self.set_input(**_input_kwargs(item))
        return replace(result, shots={**first, **result.shots}) if first else result

    def _held_with_kept(self) -> Held:
        """The held input with the releases that are still to be sent."""
        held = self._held
        for item in self._kept:
            held = apply_item(held, item, self._home)
        return held

    def _send_kept(self) -> None:
        """Send the kept releases now: called before anything but :meth:`run` changes, saves or replaces input."""
        if self._kept:
            self.set_input()

    def _run_plain(self, frames: int, *, inputs: Iterable[Tuple[int, Item]] = (), shots: Iterable[int] = (),
                   stop_file: Optional[str] = None, stop_text: Optional[str] = None, stop_every: int = 30,
                   stop_new: bool = False, debug_text: Optional[str] = None, wall_limit: Optional[float] = None,
                   timeout: Optional[float] = None, watch: Optional[Sequence[Tuple[Union[int, str], int]]] = None,
                   watch_every: int = 1, audio: bool = False, exact_inputs: bool = False,
                   stop_on_fault: bool = False, camera: Iterable[tuple] = (), nfc: Iterable[tuple] = ()) -> RunResult:
        """One batch for the whole run, as 1.6.0 sends it: no cutter is called. Arguments as :meth:`run`."""
        self._live()
        self._refuse_in_group()
        inputs = list(inputs)
        self._drop_domains()
        batch, shot_frames = self._build_batch(frames, shots, stop_file, stop_text, stop_every, stop_new,
                                               debug_text, wall_limit)
        batch.exact_inputs = 1 if _flag(exact_inputs, "exact_inputs") else 0
        batch.stop_on_fault = 1 if _flag(stop_on_fault, "stop_on_fault") else 0
        watch_sizes = self._fill_watch(batch, watch, watch_every, self._address)
        events = _device_events(camera, nfc, batch.frames)
        audio_file = self._workdir / "audio.raw" if audio else None
        prev = self._held
        records, _ = fold(inputs, frames, prev, self._home)
        bent = self._bend(records, prev, batch.frames, batch.exact_inputs)
        before = self.frame_total
        wait = Wait(heartbeat=self.timeout if timeout is None else _seconds(timeout, "timeout"), first_heartbeat=self.boot_timeout)
        request: Tuple[Any, ...] = ((records if bent is None else bent[0]).tobytes(), bytes(batch))
        if audio_file is not None or events:
            request += (str(audio_file) if audio_file is not None else None,)
        if events:
            request += (events,)
        stopped, self._stop = self._stop, None
        try:
            return self._run_reply(request, wait, before, audio_file, records, prev, shot_frames, watch_sizes, bent)
        except BaseException as exc:
            _drop(audio_file)       # a refused or lost batch must not leave its capture in the workdir
            if isinstance(exc, (StateError, ArgumentError, NeedsLazpyCore)):
                self._after_refusal(str(exc), records, prev, stopped, bent)
            raise

    def _after_refusal(self, text: str, records: Any, prev: Held, stopped: Optional[StopInfo],
                       bent: Optional[Tuple[Any, Held, int]] = None) -> None:
        """The held state and the debug stop after a batch the host refused. An event refused at frame N: the frames before
        it ran and the guest has frame N's inputs. Any other refusal: nothing ran, so a stopped guest is still stopped."""
        frame = refused_frame(text)
        if frame is None:
            self._stop = stopped
        else:
            self._ran_input(records, prev, bent, frame)

    def _run_reply(self, request: Tuple[Any, ...], wait: Wait, before: int, audio_file: Optional[Path], records: Any,
                   prev: Any, shot_frames: List[int], watch_sizes: List[int],
                   bent: Optional[Tuple[Any, Held, int]] = None) -> RunResult:
        """Send one batch and build its RunResult (the second half of :meth:`run`), then act on how it ended."""
        return self._end_run(self._send_run(request, wait, before, audio_file, records, prev, shot_frames, watch_sizes,
                                            bent))

    def _send_run(self, request: Tuple[Any, ...], wait: Wait, before: int, audio_file: Optional[Path], records: Any,
                  prev: Any, shot_frames: List[int], watch_sizes: List[int],
                  bent: Optional[Tuple[Any, Held, int]] = None) -> RunResult:
        """Send one batch and build its RunResult; nothing is raised or closed for how the guest ended it."""
        kind, payload = self._client.request("run", request, wait, frame_before=before)
        if kind == "exited":
            self._count_frames(payload["frames"])
            self._ran_input(records, prev, bent, payload["frames"])
            result = RunResult(frames=payload["frames"], stopped_by="guest_exited", first_frame=before + 1,
                               last_frame=payload["frame_total"], frame_total=payload["frame_total"],
                               vblanks=payload["vblanks"], wall_s=0.0, message=payload["message"],
                               audio=_samples(b"") if audio_file is not None else None)
            _drop(audio_file)
            return result
        if audio_file is not None:
            payload, count, rate = payload
            samples = _take(audio_file, count)
        else:
            samples, rate = None, 0
        raw = _abi.Result.from_buffer_copy(payload)
        result = self._result(raw, shot_frames, before, watch_sizes, samples, rate)
        self._count_frames(result.frames)
        self._ran_input(records, prev, bent, result.frames + result.frame_open)
        if raw.app_events > 0:
            result = replace(result, events=self._take_events())
        if result.stopped_by == "app_crashed":      # after_end="stay": reported, not raised; no inject undo after it
            self._crashed = True
            _calls.write_text(self._workdir)
        return result

    def _guest_error(self, result: RunResult) -> GuestError:
        """The GuestError of a batch that ended with ``guest_error``."""
        error = GuestError(result.message or "the guest stopped with a fatal error", result)
        self._client.annotate(error)            # it fills pc, the function's name comes after
        self._name_crash(error)
        return error

    def _keyboard_error(self, result: RunResult) -> KeyboardError:
        """The KeyboardError of a batch that ended with ``keyboard``; the core's text says why."""
        return KeyboardError(result.message or "the app refused the keyboard answer", result)

    def _name_crash(self, error: GuestError) -> None:
        """Fill ``error.where`` with the function at its ``pc``, when both are there."""
        pc = getattr(error, "pc", None)
        if pc is None or self._elf_file is None:
            return
        try:
            code = self._code_map()
        except ArgumentError:                   # the ELF changed on disk: the crash is still reported
            return
        error.where = code.label(pc)

    def _end_run(self, result: RunResult) -> RunResult:
        """Act on how a run ended: raise GuestError, or close after a guest exit; else return ``result``."""
        if result.stopped_by == "guest_error":
            self._crashed = True
            raise self._guest_error(result)
        if result.stopped_by == "keyboard":
            raise self._keyboard_error(result)
        if result.stopped_by == "fault":
            _calls.write_text(self._workdir)
        if result.stopped_by == "guest_exited":      # one rule on both cores: after a guest exit the Emulator is closed
            # a worker that already died costs nothing to close; a stalled retro_unload_game costs 5 s, not 30
            self._close(self.timeout if self._client.closed else min(self.timeout, 5.0))
        return result

    def _build_batch(self, frames: int, shots: Iterable[int], stop_file: Optional[str], stop_text: Optional[str],
                     stop_every: int, stop_new: bool, debug_text: Optional[str],
                     wall_limit: Optional[float]) -> Tuple[_abi.Batch, List[int]]:
        frames = _index(frames, f"frames must be an integer 1..{MAX_FRAMES}")
        if not 1 <= frames <= MAX_FRAMES:
            raise ArgumentError(f"frames must be an integer 1..{MAX_FRAMES}")
        shot_frames = sorted({_index(f, "shots must be integers") for f in shots})
        if len(shot_frames) > _abi.AZH_MAX_SHOTS or any(not 1 <= f <= frames for f in shot_frames):
            raise ArgumentError(f"shots: at most {_abi.AZH_MAX_SHOTS} frames, each within 1..{frames}")
        if (stop_file is None) != (stop_text is None):
            raise ArgumentError("stop_file and stop_text go together")
        batch = _abi.Batch()
        batch.frames = frames
        batch.n_shots = len(shot_frames)
        for index, frame in enumerate(shot_frames):
            batch.shots[index].frame = frame
            batch.shots[index].screens = self._shot_screens()
            batch.shots[index].format = _abi.AZH_FMT_PNG
        batch.shot_dir = str(self._shots_dir).encode()
        self._fill_stops(batch, stop_file, stop_text, stop_every, stop_new, debug_text, wall_limit)
        return batch, shot_frames

    @staticmethod
    def _fill_stops(batch: _abi.Batch, stop_file: Optional[str], stop_text: Optional[str], stop_every: int,
                    stop_new: bool, debug_text: Optional[str], wall_limit: Optional[float]) -> None:
        if stop_file is not None and stop_text is not None:
            data = stop_text.encode()
            if not data or len(data) > 255:
                raise ArgumentError("stop_text must be 1..255 bytes")
            stop_every = _index(stop_every, f"stop_every must be an integer 1..{MAX_EVERY}")
            if not 1 <= stop_every <= MAX_EVERY:
                raise ArgumentError(f"stop_every must be an integer 1..{MAX_EVERY}")
            batch.sd_file = _check_sd_file(stop_file).encode()
            batch.sd_text = data
            batch.sd_every = stop_every
            batch.sd_from_end = 1 if stop_new else 0
        if debug_text:
            data = debug_text.encode()
            if len(data) > 255:
                raise ArgumentError("debug_text must be under 256 bytes")
            batch.debug_text = data
        if wall_limit is not None:
            wall_limit = _seconds(wall_limit, "wall_limit")
            if wall_limit <= 0:
                raise ArgumentError("wall_limit must be positive seconds")
            batch.wall_limit_ms = max(1, int(wall_limit * 1000))

    @staticmethod
    def _fill_watch(batch: _abi.Batch, watch: Optional[Sequence[Tuple[Union[int, str], int]]], every: int,
                    resolve: Optional[Callable[[str], int]] = None) -> List[int]:
        """Shape checks only (the host's plan checks the rest); returns the words of each entry."""
        entries = [] if watch is None else list(watch)
        if len(entries) > _abi.AZH_MAX_WATCH:
            raise ArgumentError(f"watch: at most {_abi.AZH_MAX_WATCH} entries")
        every = _index(every, f"watch_every must be an integer 1..{MAX_EVERY}")
        if not 1 <= every <= MAX_EVERY:
            raise ArgumentError(f"watch_every must be an integer 1..{MAX_EVERY}")
        words: List[int] = []
        resolved: List[Tuple[int, int]] = []
        for entry in entries:
            if (not isinstance(entry, (tuple, list)) or len(entry) != 2 or isinstance(entry[1], bool)
                    or not isinstance(entry[1], int) or isinstance(entry[0], bool)
                    or not isinstance(entry[0], (int, str))):
                raise ArgumentError(f"watch entry {entry!r} must be an (addr or symbol name, words) pair")
            addr, count = entry
            if isinstance(addr, str):
                try:
                    if resolve is None:
                        raise ArgumentError("a symbol name needs an Emulator")
                    addr = resolve(addr)
                except ArgumentError as exc:
                    raise ArgumentError(f"watch entry {entry!r}: {exc}") from None
            resolved.append((addr, count))
            if not 0 <= addr < (1 << 32) or not 0 <= count < (1 << 32):
                raise ArgumentError(f"watch entry {entry!r}: addr and words must fit an unsigned 32-bit integer")
            words.append(count)
        batch.n_watch = len(entries)
        batch.watch_every = min(every, 0x7FFFFFFF)
        for index, (addr, count) in enumerate(resolved):
            batch.watch[index].addr = addr
            batch.watch[index].words = count
        return words

    def _watch_rows(self, count: int, words: List[int]) -> Tuple[WatchRow, ...]:
        """The rows of the batch just run, copied out of the map and split per entry."""
        if count <= 0:
            return ()
        hostmap = self._client.host_map()
        if hostmap is None:
            raise self._client.annotate(HostError("the map is gone: the watch rows cannot be read"))
        rows: List[WatchRow] = []
        for frame, status, blob in hostmap.watch_copy(count):
            parts, at = [], 0
            for n in words:
                parts.append(blob[at:at + 4 * n])
                at += 4 * n
            rows.append(WatchRow(frame, status, tuple(parts)))
        return tuple(rows)

    def _result(self, raw: _abi.Result, shot_frames: List[int], before: int,
                watch_sizes: Optional[List[int]] = None, audio: Any = None, audio_rate: int = 0) -> RunResult:
        done: Dict[int, Shot] = {}
        for frame in shot_frames[:raw.shots_done]:
            stem = self._shots_dir / f"shot_{before + frame:06d}"
            done[frame] = Shot(frame, Path(f"{stem}_top.png"), Path(f"{stem}_bottom.png"), before + frame,
                               Path(f"{stem}_right.png") if self._stereo else None)
        return RunResult(frames=raw.frames_run, stopped_by=_abi.STOP_NAMES.get(raw.stop_reason, str(raw.stop_reason)),
                         first_frame=raw.first_frame, last_frame=raw.last_frame, frame_total=self.frame_total,
                         vblanks=raw.vblanks, wall_s=raw.wall_s, message=raw.message.decode("utf-8", "replace"),
                         shots=done, watch=self._watch_rows(raw.watch_rows, watch_sizes or []), audio=audio,
                         audio_rate=audio_rate, fault=self._fault(raw), stop=self._stop_of(raw),
                         frame_open=raw.frame_open, crash=self._crash_of(raw))

    def _crash_of(self, raw: _abi.Result) -> Optional[Crash]:
        """The crash report of a batch, or None."""
        if not raw.err_type:
            return None
        name, said = raw.err_type.decode("utf-8", "replace"), raw.message.decode("utf-8", "replace")
        if len(raw.err_type) == _abi.Result.err_type.size - 1 and name in said:
            name = said[said.index(name):].split("\n")[0]       # the field is full: the message has the whole text
        return Crash(name, raw.err_pc, raw.err_lr, raw.err_tid if raw.err_tid >= 0 else None, self._place(raw.err_pc))

    def _place(self, pc: Optional[int]) -> Optional[str]:
        """The function at ``pc``, when both are there."""
        if pc is None or self._elf_file is None:
            return None
        try:
            return self._code_map().label(pc)
        except ArgumentError:                   # the ELF changed on disk: the crash is still reported
            return None

    def _stop_of(self, raw: _abi.Result) -> Optional[StopInfo]:
        """The debug stop of a batch (breakpoint, watchpoint, thread switch), or None; remembered for ``regs()``."""
        self._stop = self._stop_info(raw) if raw.stop_reason in DEBUG_STOPS else None
        self._open_frame = raw.frame_open
        return self._stop

    def _frame_is_open(self) -> bool:
        """True while the guest stands inside a frame that a debug stop or a step left open."""
        return self._stop is not None and self._open_frame != 0

    @staticmethod
    def _stop_info(raw: _abi.Result) -> StopInfo:
        """The StopInfo fields of a result (also for a ``step()`` that ran all its steps: reason ``"frames"``)."""
        return StopInfo(reason=_abi.STOP_NAMES.get(raw.stop_reason, str(raw.stop_reason)), addr=raw.stop_addr,
                        value=raw.stop_value, size=raw.stop_size, pc=raw.stop_pc, pc_exact=bool(raw.stop_pc_exact),
                        tid=raw.stop_tid)

    @staticmethod
    def _fault(raw: _abi.Result) -> Optional[MemoryFault]:
        """The batch's first fault, or None."""
        if raw.fault_count <= 0:
            return None
        kinds = {_abi.AZH_FAULT_LOAD: "load", _abi.AZH_FAULT_STORE: "store"}
        kind = kinds.get(raw.fault_kind, "unknown")        # a kind this package does not know is said so, not mislabelled
        return MemoryFault(addr=raw.fault_addr, pc=raw.fault_pc, kind=kind, size=raw.fault_size,
                           frame=raw.fault_frame, count=raw.fault_count)

    def run_until(self, file: str, text: str, max_frames: int, *, stop_every: int = 30, stop_new: bool = False,
                  inputs: Iterable[Tuple[int, Item]] = (), shots: Iterable[int] = (),
                  wall_limit: Optional[float] = None, debug_text: Optional[str] = None,
                  timeout: Optional[float] = None, watch: Optional[Sequence[Tuple[Union[int, str], int]]] = None,
                  watch_every: int = 1, audio: bool = False, exact_inputs: bool = False,
                  stop_on_fault: bool = False, camera: Iterable[tuple] = (),
                  nfc: Iterable[tuple] = ()) -> RunResult:
        """Run until ``text`` appears in the SD file ``file`` (checked every ``stop_every`` frames) or ``max_frames``.

        Takes the same options as :meth:`run` under the same names. The caller checks ``result.stopped_by == "sd_text"``.
        """
        return self.run(max_frames, inputs=inputs, shots=shots, stop_file=file, stop_text=text, stop_every=stop_every,
                        stop_new=stop_new, debug_text=debug_text, wall_limit=wall_limit, timeout=timeout,
                        watch=watch, watch_every=watch_every, audio=audio, exact_inputs=exact_inputs,
                        stop_on_fault=stop_on_fault, camera=camera, nfc=nfc)

    def run_frame(self) -> RunResult:
        """Run exactly one frame."""
        return self.run(1)

    # ---- callbacks, freeze, keys, recording (docs/plans/phase-20.md section 1) ----
    def on_frame(self, fn: Callable[[int], object], *, every: int = 1) -> "Hook":
        """Call ``fn(frame_total)`` after each frame whose absolute number is a multiple of ``every``."""
        from ._hooks import on_frame
        return on_frame(self, fn, every=every)

    def on_stop(self, fn: Callable[[RunResult], object]) -> "Hook":
        """Call ``fn(result)`` once after a run that did not end on its frame count."""
        from ._hooks import on_stop
        return on_stop(self, fn)

    def on_log(self, fn: Callable[[str], object], *, every: int = 30) -> "Hook":
        """Call ``fn(line)`` for each new whole line of ``host.log``, looked for every ``every`` frames.

        The app's own debug prints are in ``host.log`` only when ``LAZ_LOG_LEVEL=debug`` was set before the boot."""
        from ._hooks import on_log
        return on_log(self, fn, every=every)

    def on_save_written(self, fn: Callable[[str], object], *, every: int = 30) -> "Hook":
        """Call ``fn(name)`` for each new or changed SD file, looked for every ``every`` frames."""
        from ._hooks import on_save_written
        return on_save_written(self, fn, every=every)

    def stop_run(self) -> None:
        """Inside a callback: end the run here, with ``stopped_by == "callback"``."""
        from ._hooks import stop_run
        stop_run(self)

    def freeze(self, target: Union[int, str], value: Union[int, bytes], *, size: int = 4) -> "Hook":
        """Keep ``value`` at ``target`` (an address or ``NAME+OFFSET``): written now and before every frame.

        The app can still change it within a frame, and on code a freeze may do nothing. Runs are sent one frame at a
        time meanwhile, so they are slower. A second freeze of one address replaces the first."""
        from ._freeze import freeze
        return freeze(self, target, value, size=size)

    def unfreeze(self, target: Union[int, str, None] = None) -> None:
        """Stop freezing ``target``, or everything."""
        from ._freeze import unfreeze
        unfreeze(self, target)

    def press(self, *keys: Union[Buttons, int, str]) -> None:
        """Hold these keys too (``Buttons`` values or names such as ``"A+B"``), from the next frame until
        :meth:`release`. What was held before stays held."""
        self._send_kept()
        from ._freeze import press
        press(self, *keys)

    def release(self, *keys: Union[Buttons, int, str]) -> None:
        """Let go of these keys; with none, of all buttons."""
        self._send_kept()
        from ._freeze import release
        release(self, *keys)

    @property
    def keys(self) -> Buttons:
        """The buttons held now."""
        self._live()
        return Buttons(self._held_with_kept().buttons)

    def record(self, path: Union[str, Path], *, screens: str = "both", every: int = DEFAULT_EVERY, audio: bool = True,
               ffmpeg: Union[str, Path, None] = None, timeout: float = 30.0) -> "Recording":
        """Record the screens (and sound) to ``path`` from now until ``stop()``, which gives the file its name.

        ``.mp4``, ``.mkv``, ``.mov`` and ``.webm`` need your own ffmpeg; ``.png`` (animated, with a ``.wav``) needs none.
        No frame is dropped: a slow encoder makes the run wait. The sound of one ``run()`` is held in memory until it
        ends (about 470 MB for an hour of guest time). A script killed before ``stop()`` or ``close()`` leaves
        ``<name>.lazpy-*`` files beside ``path``."""
        self._live()
        self._send_kept()
        from ._record import record
        return record(self, path, screens=screens, every=every, audio=audio, ffmpeg=ffmpeg, timeout=timeout)

    def smooth(self, box: Tuple[int, int, int, int], small: Optional[Tuple[int, int, int, int]] = None,
               max_shift: int = 16) -> "Smoothing":
        """**It judges the pictures the emulator made: how even the steps are. It does not say that a console draws them
        in time.** From now until ``stop()`` (or the end of the ``with`` block) every frame's top screen is looked at::

            emu.set_input(circle=Circle(32767, 0))
            emu.run(30)                     # up to speed first: a ramp at whole pixels has uneven holds
            with emu.smooth(box=(0, 40, 400, 160), small=(184, 100, 32, 40)) as s:
                emu.run(120)
            print(s.result.jump, s.result.mean)
            print(s.result.check(limit=1.0, holds=0))

        ``box`` and ``small`` are (x, y, width, height) on the top screen: ``box`` the part that scrolls, ``small`` a
        thing inside it (the character) that gets a shift of its own and is left out of the box. A shift is searched up
        to ``max_shift`` pixels (1..32) and told up to one pixel less than ``max_shift``; more is a ``cut``. Only frames
        that ``run`` and ``run_until`` run are seen. USING section 12z says what the numbers mean. ArgumentError for a
        bad rectangle or a picture factor ``record`` refuses, StateError inside a callback or in a Wireless link."""
        from ._smooth import start
        return start(self, box, small, max_shift)

    # ---- input now ----
    def set_input(self, buttons: Union[Buttons, int, None] = None, touch: Union[Touch, _TouchUp, None] = None,
                  circle: Optional[Circle] = None, cstick: Optional[CStick] = None,
                  motion: Optional[Motion] = None) -> None:
        """Change the held input now; an argument left as None keeps its part of the held state.

        ``motion`` reaches the guest only when the Emulator was made with ``motion=True``. With a :attr:`thumb` the
        guest gets the bent position of the next frame's number without a mean, so that the frame after does not jump
        back; what is held stays what you asked for."""
        self._live()
        held = self._held_with_kept()
        for item in (buttons, touch, circle, cstick, motion):
            if item is not None:
                held = apply_item(held, item, self._home)
        sent = None
        if self._thumb is not None:
            _, sent = bend(self._thumb, array("i"), held, None, self.frame_total, 1, False)
        self._send_record(held if sent is None else sent)
        self._held, self._sent, self._kept = held, sent, ()
        if sent is not None and self._sent_log is not None:
            self._sent_log.append((self.frame_total + 1, sent))
        _split.changed(self, "input", (held,))

    def set_keys(self, raw: int) -> None:
        """Hold exactly the buttons in ``raw`` (libmgba-py's name for the whole mask)."""
        self.set_input(buttons=check_buttons(int(raw), self._home))

    # ---- pictures ----
    def screens(self, out: Optional[Sequence[Any]] = None) -> Tuple[Any, Any]:
        """The current top (400x240) and bottom (320x240) screens as RGBA ``(240, w, 4)`` uint8 arrays.

        One raw shot is taken; the returned numpy arrays (``bytes`` when numpy is absent) are read-only views of the
        instance's map, so they change at the next raw shot (the next ``screens()`` or a batch RAW shot). Call
        ``.copy()`` to keep a frame. Raises HostError if the map does not show this frame.

        ``out=(top, bottom)``: two writable C-contiguous buffers of exactly 384,000 and 307,200 bytes (numpy arrays,
        ``bytearray``, ``memoryview``). The pixels are copied into them and the same two objects are returned; they
        change only when you pass them again. A wrong pair is an ArgumentError before any shot is taken.
        """
        self._live()
        targets = None if out is None else _screen_targets(out)
        self._client.request("shot", (_abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_RAW, None), Wait(total=self.timeout))
        hostmap = self._client.host_map()
        if hostmap is None or hostmap.px_frame() != hostmap.frame_total():
            raise self._client.annotate(HostError("the map's pixel frame does not match frame_total after a raw shot"))
        top, bottom = hostmap.pixels(_abi.AZH_SCREEN_TOP), hostmap.pixels(_abi.AZH_SCREEN_BOTTOM)
        if targets is not None:
            targets[0][:] = top
            targets[1][:] = bottom
            return out[0], out[1]
        try:
            import numpy
        except ImportError:
            return bytes(top), bytes(bottom)
        return (numpy.frombuffer(top, dtype=numpy.uint8).reshape(240, 400, 4),
                numpy.frombuffer(bottom, dtype=numpy.uint8).reshape(240, 320, 4))

    def right_eye(self) -> Any:
        """The current right eye (400x240) as an RGBA ``(240, 400, 4)`` uint8 array (``bytes`` when numpy is absent).

        Needs ``stereo=True`` (else ArgumentError). Unlike :meth:`screens` the result is a copy, so it stays valid
        after later shots. It reuses the map's top slot, so arrays from an earlier :meth:`screens` call then show the
        right eye (``.copy()`` them first). Raises HostError if the map does not show this frame."""
        self._live()
        if not self._stereo:
            raise ArgumentError("right_eye() needs Emulator(stereo=True)")
        self._client.request("shot", (_abi.AZH_SCREEN_RIGHT, _abi.AZH_FMT_RAW, None), Wait(total=self.timeout))
        hostmap = self._client.host_map()
        if hostmap is None or hostmap.px_frame() != hostmap.frame_total():
            raise self._client.annotate(HostError("the map's pixel frame does not match frame_total after a raw shot"))
        raw = bytes(hostmap.pixels(_abi.AZH_SCREEN_TOP))        # the right eye sits in the map's top slot
        try:
            import numpy
        except ImportError:
            return raw
        return numpy.frombuffer(raw, dtype=numpy.uint8).reshape(240, 400, 4)

    def _shot_screens(self) -> int:
        """The screen mask of a PNG shot: both screens, plus the right eye under stereo."""
        return _abi.AZH_SCREEN_ALL if self._stereo else _abi.AZH_SCREEN_BOTH

    def shot(self, path_prefix: Union[str, Path]) -> Tuple[Path, ...]:
        """Save the current frame as ``<prefix>_top.png`` and ``<prefix>_bottom.png``; returns the two paths. Under
        ``stereo=True`` (``top`` is the left eye) it also saves ``<prefix>_right.png`` and returns three paths."""
        self._live()
        prefix = str(Path(path_prefix).resolve())
        self._client.request("shot", (self._shot_screens(), _abi.AZH_FMT_PNG, prefix), Wait(total=self.timeout))
        paths = (Path(f"{prefix}_top.png"), Path(f"{prefix}_bottom.png"))
        return paths + (Path(f"{prefix}_right.png"),) if self._stereo else paths

    # ---- states ----
    def _state_wait(self, folder: Path, timeout: Optional[float]) -> Wait:
        """The wait of a state save or load: ``timeout`` if given, else this instance's timeout plus STATE_EXTRA_S plus
        the time to copy ``folder``'s regular files of one link at STATE_COPY_BPS (hard-linked files cost nothing)."""
        if timeout is not None:
            return Wait(total=float(timeout))
        return Wait(total=self.timeout + STATE_EXTRA_S + copy_bytes(folder) / STATE_COPY_BPS)

    def save_state(self, path: Union[str, Path], timeout: Optional[float] = None, *,
                   thumbnail: bool = False, leave_links_out: bool = False) -> SaveInfo:
        """Save a state at ``path`` (plus ``<path>.sd/`` and ``<path>.meta``). ``SaveInfo.k`` is the number of guest
        VBlanks the save's drain ran; a state "at frame N" is at N + k. The wait grows with the SD's bytes that are
        copied (``timeout`` seconds, if given, replaces it). Raises StateError; for a path that cannot be written, before
        any guest frame runs.

        ``thumbnail=True`` also writes both screens, as they are before the save, to ``<path>.png`` (400x480, the bottom
        screen centred) and names it in ``SaveInfo.thumbnail``. It takes a new raw picture as :meth:`screens` does. When
        the picture fails nothing is saved; when the save fails an older ``<path>.png`` stays. Without it an older
        ``<path>.png`` is left alone.

        ``leave_links_out=True`` keeps the files of ``sd_links=`` out of the state: ``<path>.links`` then stands in place
        of ``<path>.meta``, and a load takes each file from its source again, which must not have changed. When the app
        wrote to such a file or deleted it, or its source changed, StateError names it and the state is saved whole.
        ArgumentError when there is no linked file. ``<path>.links`` holds the full path of each source. Every save
        removes an older ``<path>.links``."""
        self._live()
        self._refuse_injected()
        thumbnail = _flag(thumbnail, "thumbnail")
        leave_out = _flag(leave_links_out, "leave_links_out")
        if leave_out and not self._links:
            raise ArgumentError("leave_links_out=True, but no file is linked: make the Emulator with sd_links=")
        target = str(Path(path).resolve())
        check_state_target(Path(target))
        for link in self._links if leave_out else ():
            if _links.within(Path(link.source), Path(f"{target}.sd")):
                raise ArgumentError(f"leave_links_out=True would delete {link.source}, the source of {link.place}: it lies "
                                    "in the state that this save replaces. Save to another path, or keep the file elsewhere")
        picture = pending = None
        if thumbnail:
            picture, pending = Path(f"{target}.png"), Path(f"{target}.png.tmp")
            if picture.is_dir():
                raise StateError(f"cannot write {picture}: it is a folder")
        self._send_kept()
        if picture is not None:
            top, bottom = self.screens()
            try:
                images._write_screens_png(pending, bytes(top), bytes(bottom))
            except OSError as exc:
                _drop(pending)
                raise StateError(f"cannot write {picture}: {exc.strerror or exc}") from exc
        try:
            with _links.old_links_removed(Path(target)):
                _, k = self._client.request("save_state", (target,), self._state_wait(self._sd, timeout))
            self._link_store().finish_save(Path(target), self._links, leave_out)
            _inject.open_copy(self._workdir, Path(f"{target}.sd"))
            self._note_title(Path(target))
            if picture is not None:
                try:
                    os.replace(pending, picture)
                except OSError as exc:
                    raise StateError(f"the state is saved, but cannot write {picture}: {exc.strerror or exc}") from exc
        finally:
            _drop(pending)
        return SaveInfo(path=Path(target), k=int(k), frame_total=self.frame_total, thumbnail=picture)

    def _note_title(self, target: Path) -> None:
        """Keep ``<target>.title`` beside a state of another title than the booted one; remove an older one else."""
        path = _title_file(target)
        try:
            if self._title_now is None or self._title_now == self._title_boot:
                path.unlink(missing_ok=True)
            else:
                path.write_text(f"{self._title_now:016x}\n", encoding="ascii")
        except OSError as exc:
            raise StateError(f"the state is saved, but cannot write {path}: {exc.strerror or exc}") from exc

    def load_state(self, path: Union[str, Path], timeout: Optional[float] = None) -> None:
        """Restore a state made by the same app; the SD folder becomes the snapshot's. A shot needs one frame
        run first, as after :meth:`reset`. The wait grows with the
        state's copied SD bytes (``timeout`` seconds, if given, replaces it). A state saved in another title than the one
        that runs now is refused (core lazpy.10; ``<path>.title`` names a title other than the booted one). The camera
        keeps the pictures it shows now;
        the NFC reader gets the state's tag, or none, and the tag that was on it is gone. Raises StateError, also
        while :meth:`sd_read_only` is on."""
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, "load_state")
        self._refuse_read_only("load_state")
        if self._model is not None:
            _model.check(_model.state_model(path), self._model)      # the core would die on the other console's state
        target = Path(path).resolve()
        if target.is_file():                # a missing state: the host says so
            saved_in = _saved_title(target)
            self._check_title(self._title_boot if saved_in is None else saved_in)
        self._send_kept()
        self._drop_domains()
        saved = _links.read_links(target)
        if saved is None:
            self._client.request("load_state", (str(target),), self._state_wait(Path(f"{target}.sd"), timeout))
            self._links = ()
            self._link_store().trim()
        else:
            self._load_left_out(target, saved, timeout)
        self._forget_guest()                # only now: a refused load leaves the stop
        self._unbend()
        self._ask_title()
        _split.changed(self, "load", ())
        self._reapply_debug()

    def _load_left_out(self, target: Path, saved: _links.Saved, timeout: Optional[float]) -> None:
        """Load the state at ``target`` through a private copy with its left-out files put in."""
        if self._rewind is not None and _links.way() == "link":
            raise ArgumentError(REWIND_LINKS)
        store = self._link_store()
        sources = store.check_sources(saved, self._overrides, self._sd)
        keep = self._links
        try:
            private, placed = store.build_copy(target, saved, sources)
            try:
                self._client.request("load_state", (str(private),), self._state_wait(Path(f"{private}.sd"), timeout))
            except LibAzaharError as exc:
                _rename_in(exc, private, target)
                raise
            keep = self._links = tuple(placed)
        finally:
            store.trim(keep)

    def save_raw_state(self, timeout: Optional[float] = None) -> bytes:
        """An in-memory state: the core's state as ``bytes`` behind a small header (frame counters, the app's sha256).
        No SD folder and no files; the save drains the guest as ``save_state`` does. ``timeout`` seconds, if given,
        replaces the default wait (this instance's timeout plus STATE_EXTRA_S). Raises StateError."""
        self._live()
        self._refuse_injected()
        self._send_kept()
        wait = Wait(total=float(timeout) if timeout is not None else self.timeout + STATE_EXTRA_S)
        _, data = self._client.request("raw_save", (), wait)
        assert isinstance(data, bytes)
        return data

    def load_raw_state(self, data: Union[bytes, bytearray, memoryview], timeout: Optional[float] = None) -> None:
        """Restore a state from ``save_raw_state``: the same app only (``LAZ_STATE_ANY_APP=1`` overrides), the SD
        folder is not touched, and the frame counters go back to the saved ones. The camera keeps its pictures and the NFC
        reader gets the state's tag, as in ``load_state``. A refused buffer (cut, damaged, another
        app) raises StateError and leaves the guest as it was; a failure inside the core ends the instance. Raises
        ArgumentError for a non-bytes ``data``."""
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, "load_raw_state")
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise ArgumentError("load_raw_state needs bytes")
        _model.check(_model.raw_model(data), self._model)
        self._send_kept()
        wait = Wait(total=float(timeout) if timeout is not None else self.timeout + STATE_EXTRA_S)
        self._client.request("raw_load", (bytes(data),), wait)
        self._forget_guest()                 # the saved layout can differ from the live one
        self._unbend()
        self._ask_title()
        _split.changed(self, "raw_load", ())
        self._reapply_debug()

    def reset(self) -> None:
        """Reset the guest as the console's reset does: the core reloads the app (the SD card is left as it is, the
        frame counters keep going). The camera keeps its pictures; no NFC tag is left on the reader (a tag given by ``nfc=``
        is not put back). A shot before the next frame raises HostError. The wait is ``boot_timeout``, not
        ``timeout``, because a reset is a boot. Raises BootError when the reload fails: the emulator is then dead and
        only ``close()`` works."""
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, "reset")
        self._send_kept()
        self._drop_domains()
        self._stop = None
        self._client.request("reset", (), Wait(total=self.boot_timeout))
        self._starts += 1
        self._forget_guest()
        self._unbend()
        if self._net != self._net_boot:             # set_net stays, whatever the core's reload did with it
            self._control("net_mode", NET_MODES[self._net])
        self._ask_title()
        _split.changed(self, "reset", ())
        self._write_args()
        self._reapply_debug()

    def reboot(self) -> None:
        """Stop the program and start it again, cold: the same app, ``args``, ``installed``, options and SD folder
        (``sd_seed``, ``fresh_sd`` and ``state=`` are not applied again; the guest clock starts at its fixed time and
        frame counts at 0). It also works after the program exited and after GuestError or HostCrashed. Breakpoints,
        watchpoints, ``sd_links``, cheats, the call log, ``camera`` and ``nfc`` are put back; rewind starts empty. Hooks,
        freezes and recordings stay, but the ones an exited program already closed stay closed; what the ``set_`` calls
        changed is as it was booted. Refused after
        :meth:`close`, in a Wireless link and inside a callback. BootError or HostError leaves it closed: it may be
        called again."""
        if self._user_closed:
            raise StateError("close() was called: make a new Emulator")
        self._refuse_in_group()
        _split.refuse_in_callback(self, "reboot")
        links = [(Path(link.source), link.place) for link in self._links]
        rewinder = self._rewind
        if rewinder is not None:                    # its points count the old boot's frames
            _split.detach(self, rewinder)
            self._rewind = None
        self._client.close(self.timeout)
        if self._finalizer is not None:
            self._finalizer.detach()
        _inject.restore_card(self._workdir, self._sd)
        self._forget_guest()
        self._held, self._sent, self._kept, self._voices = Held(), None, (), None
        self._net, self._slider = self._net_boot, None
        self._forget_switches()             # the new worker has no script, no fault and no counts
        self._client = self._new_client()
        self._finalizer = None
        try:
            self._boot(self._core, self._options, None, None, links)
            _split.changed(self, "load", ())        # to a cutter this is another past, and host.log is a new file
            self._reapply_debug()
            if rewinder is not None:
                _rewind.attach(self, rewinder.options)
        except BaseException as exc:
            self._client.close(self.timeout)
            if not is_refusal(exc):
                self._client.annotate(exc)
            raise
        self._starts += 1

    @property
    def starts(self) -> int:
        """How often the program has been started: 1 after the constructor, one more for each :meth:`reboot` and
        :meth:`reset`."""
        return self._starts

    def _forget_guest(self) -> None:
        """The guest is another one now (reset, reboot, load): drop what only held for the old one."""
        self._drop_domains()
        self._stop = None
        self._last_picture = None
        self._crashed = False
        for injection in self._injections:
            injection.drop()
        self._injections = ()

    # ---- the picture ----
    def picture(self) -> Picture:
        """Both screens as copies, and whether each differs from the picture of the last ``picture()`` call. The first
        call, and the first after :meth:`reset`, :meth:`reboot` or a state load, says changed. ``right`` is the right
        eye with ``stereo=True``, else None. The errors are those of :meth:`screens`."""
        top, bottom = (_own_copy(screen) for screen in self.screens())
        right = self.right_eye() if self._stereo else None
        before = self._last_picture
        self._last_picture = (top, bottom)
        return Picture(top, bottom, right, self.frame_total,
                       before is None or not _same_picture(before[0], top),
                       before is None or not _same_picture(before[1], bottom))

    # ---- faults ----
    def inject(self, kind: str, *, tid: Optional[int] = None) -> "_inject.Injection":
        """Write a fault at the pc of thread ``tid`` (None: the program's main thread): ``"hang"`` (a branch to itself),
        ``"abort"`` (a read of address 0; it is only seen by ``run(..., stop_on_fault=True)``) or ``"break"``
        (svcBreak). The result has ``undo()`` and is a context manager. The pc is often inside a system-call wrapper
        that all threads share, so another thread can run into it too. ``save_state`` is refused until it is undone."""
        self._live()
        self._refuse_in_group()
        injection = _inject.inject(self, kind, tid)
        self._injections = (*self._injections, injection)
        _split.changed(self, "inject", (kind,))
        return injection

    def sd_read_only(self, on: bool) -> None:
        """Make every file and folder of :attr:`sd` read-only for the guest (True) or writable again (False). Undone by
        :meth:`close`, :meth:`reboot` and the next open of the same folder. While it is on, :meth:`load_state` and
        :meth:`back` are refused. Not on Windows."""
        _inject.set_card(self._workdir, self._sd, _flag(on, "on"))
        _split.changed(self, "sd_read_only", (on,))

    def sd_fault(self, kind: Optional[str], *, after: int = 0, code: Optional[int] = None) -> None:
        """Make the SD card fail for the app: ``"full"`` (``after`` bytes still fit), ``"write"`` (``after`` bytes are
        written, then every write fails), ``"locked"``, ``"out"``, or None for a healthy card again. ``code`` replaces
        the result code the app gets; ours are a guess. Needs core lazpy.15. StateError in a Wireless link; allowed
        inside a callback. docs/USING.md 12y."""
        self._sd_fault(kind, after, code)

    def _sd_fault(self, kind: Optional[str], after: int = 0, code: Optional[int] = None,
                  failed: bool = False) -> None:
        """As :meth:`sd_fault`; ``failed`` sets ``"write"`` with its one failure over already, as a recipe that
        took over a card in that state needs it."""
        args = _sdfault.arguments(kind, after, code)
        if failed:
            args = (*args[:3], 1)
        changed = self._part_of_controls()
        self._control("sd_fault", *args)
        self._used_sd = True
        changed("sd_fault", args)

    def _forget_switches(self) -> None:
        """What a new worker does not have: a keyboard script, an SD fault, counts."""
        self._used_keyboard = self._used_sd = self._used_hot = False
        self._hot_on = self._hot_held = False
        self._hot_frames = 0
        self._counting = None

    def _count_frames(self, frames: int) -> None:
        """Frames that ran while ``hot`` counted: what its ticks a frame divide by."""
        if self._hot_on and not self._hot_held:
            self._hot_frames += frames

    def _refuse_read_only(self, what: str) -> None:
        """The host replaces the card's files in a state load: with a read-only card it would fail half way and be dead."""
        if _inject.card_is_read_only(self._workdir):
            raise self._client.annotate(StateError(f"{what}: the SD card is read-only: call sd_read_only(False) first"))

    def _refuse_injected(self) -> None:
        """A state saved now would hold the injected code."""
        if self._injections:
            kind = self._injections[0].kind
            raise self._client.annotate(StateError(f"an injected {kind} is active: undo it before saving a state"))

    # ---- rewind ----
    def back(self, frames: int) -> int:
        """Go back ``frames`` frames (0 to ``frame_total - rewind_range[0]``) and return the frame the emulator is on:
        where frame ``frame_total - frames`` had just ended. What came after it is forgotten. StateError without
        ``rewind=``, inside a callback, when the frame cannot be reached, when the SD folder would not fit, when the saved
        point is refused (it was not loaded), when a failed load left the host dead (the emulator is then closed) or
        when the replay ended early; ArgumentError for a bad ``frames``; HostTimeout and HostCrashed as in any call.
        After an error look at ``closed`` and ``frame_total``: when the frame count moved, that is where you are."""
        if self._rewind is not None and not self._in_callback and not self._in_group:     # else back() refuses
            self._refuse_read_only("back")
            self._send_kept()
        return _rewind.back(self, frames)

    @property
    def past(self) -> "_past.Past":
        """What already happened (``rewind=Rewind(debug=True)``): ``emu.past.changed(addr)``, ``emu.past.fault()`` and
        ``emu.past.stop()``. StateError without it."""
        rewinder = self._rewind
        if rewinder is None or rewinder.recorder is None:
            raise self._client.annotate(StateError("boot with rewind=Rewind(debug=True) to go back in this way"))
        return _past.Past(rewinder)

    @property
    def rewind_range(self) -> Tuple[int, int]:
        """(oldest frame :meth:`back` reaches now, ``frame_total``); both ``frame_total`` when there is none, as without
        ``rewind=``."""
        return _rewind.rewind_range(self)

    @property
    def recorded_from(self) -> Optional[int]:
        """The frame the first entry of :meth:`recorded_inputs` belongs to; None when that list is empty. Raises as that
        does."""
        return _rewind.recorded_from(self)

    def recorded_inputs(self) -> List[Tuple[int, Item]]:
        """The inputs of the frames after the oldest one :meth:`back` reaches in the newest unbroken stretch, for
        ``run(inputs=...)``: buttons, touch, pads and motion, not pokes, pictures, tags or ``exact_inputs``. StateError
        without ``rewind=`` and on a closed emulator."""
        return _rewind.recorded_inputs(self)

    def set_mic(self, wav: Union[str, Path, None]) -> None:
        """Swap the microphone feed to the WAV ``wav`` (the same formats as ``mic=``), restarting it at sample 0; ``None``
        gives silence. ArgumentError when the emulator was booted without ``mic=`` (the core was refused the interface at
        boot: boot with mic= to swap feeds) and for a file that cannot be read as a WAV (the old feed then stays).
        The guest may keep playing the part it has already buffered."""
        self._live()
        self._mic_check(wav)
        if not self._mic:
            raise ArgumentError("this emulator was booted without mic=: boot with mic= to swap feeds")
        path = self._mic_make(wav) if wav is not None else None
        fed = str(path) if path is not None else None
        self._client.request("mic_feed", (fed,), Wait(total=self.timeout))
        _split.changed(self, "mic", (fed,))

    def mic_info(self) -> MicInfo:
        """The microphone feed's counters: samples delivered to the core, samples due by frame count, 1 while the guest
        samples (else 0) and the live feed bytes (0 with no feed or after ``set_mic(None)``)."""
        self._live()
        _, raw = self._client.request("mic_info", (), Wait(total=self.timeout))
        delivered, due, state, live = raw
        return MicInfo(delivered=delivered, due=due, state=state, bytes=live)

    # ---- system controls (core lazpy.6) ----
    # Every one raises HostError after close() and NeedsLazpyCore on a core before lazpy.6. A load or a reset keeps what
    # was set (the host sends it again).
    def _control(self, op: str, *args: Any) -> Any:
        self._live()
        _, value = self._client.request(op, args, Wait(total=self.timeout))
        return value

    def _control_alone(self, op: str, *args: Any) -> Any:
        """:meth:`_control` for voices, gpu and cheats: a script may keep these objects, so each request refuses a
        link itself."""
        self._refuse_in_group()
        return self._control(op, *args)

    def _controlling(self, what: str) -> Callable[[str, tuple], None]:
        """The refusals of a change (closed, in a link, inside a callback); returns ``changed`` for ``_controls``."""
        self._live()
        self._refuse_in_group()
        _split.refuse_in_callback(self, what)
        return functools.partial(_split.changed, self)

    def _part_of_controls(self) -> Callable[[str, tuple], None]:
        """As :meth:`_controlling`, for voices, gpu and cheats: allowed inside a callback."""
        self._live()
        self._refuse_in_group()
        return functools.partial(_split.changed, self)

    def close_lid(self) -> None:
        """Close the lid, as the app is told it. A second close does nothing. StateError in a Wireless link and inside a
        callback, as are the other changes down to :meth:`set_steps`."""
        _controls.set_lid(self._control, self._controlling("close_lid"), False)

    def open_lid(self) -> None:
        """Open the lid. A second open does nothing."""
        _controls.set_lid(self._control, self._controlling("open_lid"), True)

    @property
    def lid(self) -> str:
        """``"open"`` or ``"closed"``."""
        return _controls.lid(self._control)

    def set_battery(self, level: Optional[int] = None, *, charging: Optional[bool] = None,
                    adapter: Optional[bool] = None) -> None:
        """Set what the app is told about the battery; None leaves that value. ``level`` is 0..5 (ArgumentError)."""
        _controls.set_battery(self._control, self._controlling("set_battery"), level, charging=charging,
                              adapter=adapter)

    @property
    def battery(self) -> _controls.Battery:
        """What the app is told about the battery now."""
        return _controls.battery(self._control)

    def press_power(self) -> None:
        """One press of POWER. StateError when the lid is closed, a message is unread or the app has not reached
        ``aptInit``."""
        _controls.press_power(self._control, self._controlling("press_power"))

    def set_slider(self, value: Optional[float]) -> None:
        """The 3D slider, 0.0..1.0; None goes back to the option's value. ArgumentError outside that."""
        self._slider = _controls.set_slider(self._control, self._controlling("set_slider"), value)

    @property
    def slider(self) -> Optional[float]:
        """What :meth:`set_slider` set, None when it is not set (the option's value then applies)."""
        return self._slider

    def set_steps(self, total: Optional[int], *, per_hour: Optional[int] = 0) -> None:
        """The step counter: ``total`` 0..2147483647, ``per_hour`` 0..65535 (the steps of each past hour); None or -1
        leaves that one to the core. ArgumentError outside that."""
        _controls.set_steps(self._control, self._controlling("set_steps"), total, per_hour=per_hour)

    @property
    def cycles(self) -> int:
        """The guest's CPU cycles so far; 268,111,856 are one second."""
        return _controls.cycles(self._control)

    @property
    def busy(self) -> Tuple[int, int, int, int]:
        """The CPU ticks in which each of the four cores ran code and did not wait, so far; 268,111,856 are one second.
        A load starts the counts again, so take differences after it. It counts the emulator's ticks, not the time of a
        real 3DS. NeedsLazpyCore on an older core."""
        ticks = self._control("busy")
        return (ticks[0], ticks[1], ticks[2], ticks[3])

    @property
    def card_work(self) -> _card.CardWork:
        """Opens, reads, writes and bytes that the file service was asked for since the boot, by group: ``sd``, ``romfs``
        and ``rest``. The difference of two readings is ``later - earlier``. A load or a reset changes nothing, and frames that
        ``back()`` runs again count again. Requests of other programs count too. They are counts, not times.
        NeedsLazpyCore on a core before lazpy.17."""
        return _card.of(self._control("card_work"))

    def watch_threads(self, seconds: float = 2.0) -> "_starved.ThreadWatch":
        """Watch, until ``stop()`` or the end of the ``with`` block, for a thread of the app that is ready to run and gets
        no time for ``seconds`` of the emulated console; ``found`` names them (docs/USING.md). One look every 30 frames.
        NeedsLazpyCore on a core before lazpy.17, StateError in a Wireless link and inside a callback."""
        return _starved.start(self, seconds)

    def memory_use(self) -> "_memuse.MemoryUse":
        """The app's heap, linear memory and VRAM now: total, used, free and the largest free piece (docs/USING.md).
        It reads the lists of libctru and of its C library by their names, so it needs the app's ELF (``elf=``).
        StateError without one, before the app has set up its heap, while a thread was changing the memory (run one
        more frame) and inside a callback."""
        _split.refuse_in_callback(self, "memory_use")
        return _memuse.look(self)

    def watch_memory(self, every: int = _memuse.EVERY) -> "_memuse.MemoryWatch":
        """Watch, until ``stop()`` or the end of the ``with`` block, the heap and the linear memory: one look now and
        one every ``every`` frames; ``result`` says for each whether its use keeps rising (docs/USING.md). A load or a
        reset begins a new series. StateError without the app's ELF, in a Wireless link and inside a callback."""
        return _memuse.watch(self, every)

    def _thread_runs(self) -> List[Tuple[int, int, int]]:
        """``(tid, flags, tick)`` of every guest thread (core lazpy.17)."""
        return self._control("thread_runs")

    @property
    def voices(self) -> _controls.Voices:
        """The sound's 24 voices: ``mute``, ``unmute``, ``solo``, ``muted``, ``table()``, ``stems()``. StateError in a
        Wireless link; all but ``stems()`` are allowed inside a callback."""
        changed = self._part_of_controls()
        if self._voices is None:
            self._voices = _controls.Voices(self._control_alone, changed, self._stems)
        return self._voices

    def _stems(self, *args: Any, **kwargs: Any) -> Any:
        from . import _stems as module           # it needs this module, as _hooks does
        self._send_kept()                        # it puts the held input it finds at its start back at its end
        return module.stems(self, *args, **kwargs)

    @property
    def gpu(self) -> _controls.Gpu:
        """Textures, targets and physical memory: ``watch()``, ``textures()``, ``targets()``, ``read()``, ``picture()``,
        ``save_textures()``, ``depth_image()``. StateError in a Wireless link; allowed inside a callback."""
        changed = self._part_of_controls()
        return _controls.Gpu(self._control_alone, changed)

    @property
    def calls(self) -> _calls.Calls:
        """The call log: ``watch()``, ``last(n)``, ``waiting()``. The last two only read files, so they also work after
        the emulator has ended. Allowed in a Wireless link and inside a callback."""
        return _calls.Calls(self._control, self._workdir)

    @property
    def cover(self) -> _cover.Cover:
        """Which functions of the app ran: ``start()``, ``functions()``, ``save(file, test)``, ``record(file, test)``.
        Needs ``elf=`` and core lazpy.9. StateError in a Wireless link; allowed inside a callback."""
        return _cover.Cover(self)

    def atomics(self) -> BadAtomics:
        """The 64-bit atomics at an address that does not divide by 8, counted since the boot (core lazpy.16): how many
        loads and stores, and the address, kind and thread of the first one. One Old 3DS was reported to stop at
        one (not measured here); ``align_stop=True`` stops the app there. StateError in a Wireless link; allowed inside
        a callback."""
        return bad_atomics(self._control_alone("align"))

    @property
    def keyboard(self) -> _keyboard.Keyboard:
        """Answers for the software keyboard, and what the app asked: ``answer()``, ``clear()``, ``asked``. Needs core
        lazpy.15. StateError in a Wireless link; allowed inside a callback."""
        return _keyboard.Keyboard(self)

    @property
    def hot(self) -> _hot.Hot:
        """Where the time goes: ``start()``, ``stop()``, ``table()``, ``save()``. Needs ``elf=``, the CPU JIT and core
        lazpy.15. StateError in a Wireless link; allowed inside a callback."""
        return _hot.Hot(self)

    def count_pictures(self) -> _shown.PictureCount:
        """Count from here on how many new pictures each screen shows, and the longest stretch in which one stayed the
        same, until ``stop()`` or the end of the ``with`` block (docs/USING.md 9). No picture is handed to Python.
        StateError in a Wireless link, inside a callback and while a count runs; ArgumentError at a resolution factor
        without side-by-side stereo."""
        return _shown.start(self)

    @property
    def cheats(self) -> _controls.Cheats:
        """The loaded cheats' names; ``cheats[name or index].enabled`` switches one. StateError in a Wireless link;
        allowed inside a callback."""
        changed = self._part_of_controls()
        return _controls.Cheats(self._control_alone, changed)

    # ---- camera and NFC (core lazpy.5) ----
    def _send_picture(self, cam: int, picture: CameraPicture) -> None:
        width, height, rgb = picture
        self._client.request("camera", (cam, rgb, width, height), Wait(total=self.timeout))
        _split.changed(self, "camera", (cam, rgb, width, height))

    def set_camera(self, picture: Any, which: str = "all") -> None:
        """Change what the guest's cameras show, for every capture that completes from now on. ``picture`` is a PNG path,
        a numpy ``(H, W, 3 or 4)`` uint8 array or ``(width, height, rgb_bytes)``, each side 1..2048; ``None`` is black.
        ``which`` is ``"all"``, ``"outer"`` (both outer lenses), ``"outer_right"``, ``"outer_left"`` or ``"inner"``. The core
        fits the picture to the size the guest asks for (fills it, keeps the shape, cuts the overhang). The console
        mirrors the inner camera unless the app asks otherwise. Raises ArgumentError for a bad picture or name,
        NeedsLazpyCore on a core before lazpy.5, StateError "a frame is open: run on first" after a debug stop inside a
        frame."""
        self._live()
        cams = camera_ids(which)
        loaded = _picture(picture)
        for cam in cams:
            self._send_picture(cam, loaded)

    def nfc_place(self, tag: Tag) -> None:
        """Put a plain NFC tag on the reader: 540 bytes (``libazahar.make_test_tag`` makes one) or the path of a tag file.
        It may be placed at any time, also before the guest searches, and stays on until :meth:`nfc_remove`. The guest
        writes to the emulator's copy: a tag file is never written, so keep the changes with :meth:`nfc_read`. Raises
        ArgumentError for anything but a plain tag, StateError when a tag is already on or a frame is open, NeedsLazpyCore
        on a core before lazpy.5."""
        self._live()
        data = _tag_bytes(tag)
        self._client.request("nfc_place", (data,), Wait(total=self.timeout))
        _split.changed(self, "nfc_place", (data,))

    def nfc_remove(self) -> bytes:
        """Take the NFC tag off the reader and return its 540 bytes as the guest last wrote them. Raises StateError when
        none is on or a frame is open."""
        self._live()
        _, data = self._client.request("nfc_remove", (), Wait(total=self.timeout))
        assert isinstance(data, bytes)
        _split.changed(self, "nfc_remove", ())
        return data

    def nfc_read(self) -> bytes:
        """The 540 bytes of the NFC tag on the reader as the guest last wrote them; the tag stays on. Raises StateError when
        none is on or a frame is open."""
        self._live()
        _, data = self._client.request("nfc_read", (), Wait(total=self.timeout))
        assert isinstance(data, bytes)
        return data

    def nfc_state(self) -> NfcState:
        """The NFC reader as the guest uses it: ``state`` is one of ``off``, ``ready``, ``searching``, ``found``, ``removed``,
        ``mounted``, ``partly_mounted`` (``off`` until the app opens the reader), ``tag_on`` says if a tag is on it. Raises
        StateError while a frame is open."""
        self._live()
        _, (number, tag_on) = self._client.request("nfc_state", (), Wait(total=self.timeout))
        name = STATE_NAMES[number] if 0 <= number < len(STATE_NAMES) else f"state_{number}"
        return NfcState(state=name, tag_on=bool(tag_on))

    def nfc_wait_searching(self, max_frames: int = 600) -> int:
        """Run frame by frame until the guest searches for an NFC tag; returns the frames run (0 when it already does).
        Raises StateError, with the last state seen, when ``max_frames`` frames were not enough or a run ended early (a
        guest exit, a debug stop); the frames stay run."""
        max_frames = _index(max_frames, "max_frames must be an integer, 0 or more")
        if max_frames < 0:
            raise ArgumentError("max_frames must be an integer, 0 or more")
        frames = 0
        state = self.nfc_state().state
        while state != "searching":
            if frames >= max_frames:
                raise self._client.annotate(StateError(
                    f"the guest did not search for an NFC tag within {max_frames} frames; the reader's last state: {state}"))
            result = self.run(1)
            frames += result.frames
            if result.stopped_by != "frames":       # no new state read: a frame may be open, or the guest is gone
                raise self._client.annotate(StateError(
                    f"the wait for an NFC search ended after {frames} frames ({result.stopped_by}); "
                    f"the reader's last state: {state}"))
            state = self.nfc_state().state
        return frames

    def _probe(self, addr: int, pages: int) -> bytes:
        """The mapped-page bitmap of ``pages`` pages from the page-aligned ``addr`` (our core only; quiet on unmapped
        pages). Bit ``i % 8`` of byte ``i // 8`` is 1 when page ``i`` is mapped. The domain list is built on this."""
        self._live()
        _, raw = self._client.request("probe", (int(addr), int(pages)), Wait(total=self.timeout))
        assert isinstance(raw, bytes) and len(raw) == (pages + 7) // 8
        return raw

    def threads(self) -> Tuple[ThreadInfo, ...]:
        """Every guest thread on every core, with its pc, lr, sp and cpsr, read between batches (core lazpy.2).
        System-module threads are listed too: filter by ``pid``. Raises NeedsLazpyCore on the stock core and on a
        lazpy.1 core."""
        self._live()
        _, raw = self._client.request("threads", (), Wait(total=self.timeout))
        assert isinstance(raw, bytes) and len(raw) % struct.calcsize("<10I") == 0
        out = []
        for tid, pid, status, core, priority, flags, pc, lr, sp, cpsr in struct.iter_unpack("<10I", raw):
            out.append(ThreadInfo(tid, pid, status, _abi.THREAD_STATUS_NAMES.get(status, f"status_{status}"), core,
                                  priority, bool(flags & _abi.AZH_THREAD_CURRENT), pc, lr, sp, cpsr))
        return tuple(out)

    # ---- debugging (core lazpy.4) ----
    def _debug_request(self, op: str, args: Tuple[Any, ...]) -> Any:
        """One debug call to the worker (the lists in ``debug.py`` use it)."""
        self._live()
        _, payload = self._client.request(op, args, Wait(total=self.timeout))
        return payload

    def _reapply_debug(self) -> None:
        """A load or a reset cleared the core's lists: put Python's lists back (a no-op when both are empty)."""
        for debug_list in (getattr(self, "breakpoints", None), getattr(self, "watchpoints", None),
                           getattr(self, "call_stops", None)):
            if debug_list is not None:      # test doubles built without __init__ have none
                debug_list.reapply()

    def regs(self, tid: Optional[int] = None) -> Registers:
        """The registers of guest thread ``tid`` (core lazpy.4): when ``tid`` is None the stopped thread, else core 0's
        current thread (the same rule the core uses; ``Registers.tid`` is the tid the core says it read). Raises ArgumentError for a tid that does not exist, NeedsLazpyCore on an older core."""
        self._live()
        if tid is not None:
            tid = _index(tid, "tid must be an integer")
            if not 0 <= tid < _abi.AZH_TID_STOPPED:
                raise ArgumentError(f"tid {tid} must be 0..{_abi.AZH_TID_STOPPED - 1}")
        try:
            words = self._debug_request("regs", (_abi.AZH_TID_STOPPED if tid is None else tid,))
        except ArgumentError as exc:
            if tid is not None or f"tid {_abi.AZH_TID_STOPPED:#x}" not in str(exc):
                raise
            raise ArgumentError("no thread is current (the program has not run a frame since it started): run a frame "
                                "first, run(1), or give a tid from emu.threads()") from None
        assert len(words) == _abi.AZH_REGS_N
        return Registers(r=tuple(words[:16]), cpsr=words[16], fpscr=words[81], fpexc=words[82],
                         vfp=tuple(words[17:81]), tid=self._regs_tid(words[83], tid))

    def _regs_tid(self, word: int, asked: Optional[int]) -> Optional[int]:
        """The tid of a ``regs`` read: the core's word 83 when it gave one (the thread it really read), else the tid asked
        for, else the fallback of an older core (``_thread_now``)."""
        if word != _abi.AZH_TID_STOPPED:
            return int(word)
        return asked if asked is not None else self._thread_now()

    def _thread_now(self) -> Optional[int]:
        """The tid ``regs(None)`` most likely read, used only when the core does not report it (an older core): the last
        stop's thread, else core 0's current thread (None when there is none)."""
        if self._stop is not None:
            return self._stop.tid
        for info in self.threads():
            if info.is_current and info.core == 0:
                return info.tid
        return None

    def set_reg(self, index: int, value: int, tid: Optional[int] = None) -> None:
        """Set one register word of thread ``tid`` (None: as ``regs``). ``index`` is the core's order: 0-15 r0-r15, 16
        cpsr, 17-80 the 64 VFP words, 81 fpscr, 82 fpexc; ``value`` is 0..0xFFFFFFFF. Writing the pc moves the thread."""
        self._live()
        index = _index(index, "register index must be an integer")
        if not 0 <= index < _abi.AZH_REGS_N - 1:        # word 83 (the tid) is read-only
            raise ArgumentError(f"register index {index} must be 0..{_abi.AZH_REGS_N - 2}")
        value = _index(value, "register value must be an integer")
        if not 0 <= value <= 0xFFFFFFFF:
            raise ArgumentError(f"register value {value:#x} must be 0..0xFFFFFFFF")
        if tid is not None:
            tid = _index(tid, "tid must be an integer")
            if not 0 <= tid < _abi.AZH_TID_STOPPED:
                raise ArgumentError(f"tid {tid} must be 0..{_abi.AZH_TID_STOPPED - 1}")
        args = (_abi.AZH_TID_STOPPED if tid is None else tid, index, value)
        self._debug_request("set_reg", args)
        _split.changed(self, "reg", args)

    def disasm(self, target: Union[int, str, None] = None, count: int = 10, *,
               thumb: Optional[bool] = None) -> Tuple["Instruction", ...]:
        """``count`` (1..4096) instructions of guest memory from ``target``: an address, ``NAME+OFFSET``, or None for the
        pc of the thread ``regs()`` reads. The ELF says what is ARM, Thumb or data; where it does not, ``thumb`` does,
        else bit 0 of the address, else the thread's state when the address is its pc. Needs
        ``pip install libazahar-py[disasm]`` (ArgumentError without it). The list ends at an unmapped page."""
        from ._disasm import disassemble
        self._live()
        addr = None if target is None else self._address(target)
        if thumb is None and addr is not None and addr & 1:
            thumb = True
        if addr is None or thumb is None:
            try:
                regs = self.regs()
            except (NeedsLazpyCore, ArgumentError):     # an older core, or no thread to read now
                if addr is None:
                    raise
            else:
                addr = regs.pc if addr is None else addr
                if thumb is None and addr == regs.pc:
                    thumb = bool(regs.cpsr & CPSR_THUMB)
        return disassemble(self.memory.read, addr, count, self._code_map(), thumb)

    def backtrace(self, tid: Optional[int] = None, *, limit: int = 64) -> Tuple["Frame", ...]:
        """The calls that led to where thread ``tid`` is now (None: as ``regs``), innermost first, at most ``limit``.
        From the first frame with ``guessed`` on, the list may be wrong. Without an ELF every frame after the first is
        such a guess and has no name. Works at any time for a named thread (core lazpy.4). After a run that ended on its
        frame count there may be no current thread: then give a tid from ``emu.threads()``."""
        from ._unwind import walk
        limit = _index(limit, "limit must be an integer")
        if limit < 1:
            raise ArgumentError(f"limit {limit} must be at least 1")
        regs = self.regs(tid)
        code = self._code_map()
        return walk(self.memory.read, regs, code, self._lines, limit)

    def gdb_server(self, port: int = 0) -> "GdbServer":
        """A server for one GDB on 127.0.0.1 (``port`` 0: any free one): ``with emu.gdb_server() as server``, then
        ``target remote 127.0.0.1:<server.port>`` in GDB while ``server.serve()`` runs. It has no password: while it is
        open, any program on this computer can read and change the guest (core lazpy.4)."""
        from ._gdb import GdbServer
        return GdbServer(self, port)

    def step(self, n: int = 1) -> StopInfo:
        """Run ``n`` (1..10000) single instructions of the stopped thread, else core 0's current thread (core lazpy.4)
        and return where it ended. ``reason`` is ``"thread_switch"`` when the thread blocked, ``"breakpoint"`` when
        another thread hit a breakpoint, ``"call"`` before a call of ``call_stops``, else ``"frames"`` (all ``n`` steps ran). The guest then counts as stopped: a
        state save is refused until the next ``run()``, load or reset. Raises ArgumentError for a bad ``n``."""
        self._live()
        _split.refuse_in_callback(self, "step")
        if self._stop is None:                  # a stopped copy may step: its frame is open and stays its own
            self._refuse_in_group()
        n = _index(n, f"n must be an integer 1..{_abi.AZH_STEP_MAX}")
        if not 1 <= n <= _abi.AZH_STEP_MAX:
            raise ArgumentError(f"n must be an integer 1..{_abi.AZH_STEP_MAX}")
        self._drop_domains()
        data, _ = self._debug_request("step", (n,))
        raw = _abi.Result.from_buffer_copy(data)
        self._stop, self._open_frame = self._stop_info(raw), raw.frame_open
        if raw.frame_open:
            self._sent_frame = self.frame_total + 1     # the guest is in that frame with the input of the one before
        _split.changed(self, "step", (n,))
        return self._stop

    def stats(self) -> Stats:
        """The host's counters."""
        self._live()
        _, raw = self._client.request("stats", (), Wait(total=self.timeout))
        return Stats(**raw)

    # ---- closing ----
    def close(self) -> None:
        """Stop the worker (graceful, then SIGKILL of our own worker) and reap it. Safe to call twice."""
        self._user_closed = True
        self._close(self.timeout)

    def _close(self, graceful: float) -> None:
        if self._in_callback and self._close_wanted is not None:     # in a split run's callback: after it returns
            self._close_wanted = True
            if self._stop_request is not None:
                _split.request_stop(self, "closed")
            return
        self._kept = ()
        cutters, self._cutters = self._cutters, ()
        try:
            _split.closing(self, cutters)
        finally:
            self._client.close(graceful)
            if self._finalizer is not None:
                self._finalizer.detach()
            if self._store is not None:
                self._store.trim()
            workdir = getattr(self, "_workdir", None)       # test doubles built without __init__ have none
            if workdir is not None and hasattr(self, "_sd"):
                _inject.restore_card(workdir, self._sd)

    def __enter__(self) -> "Emulator":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
