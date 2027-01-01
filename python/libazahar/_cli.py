"""The command line: ``python -m libazahar`` with ``doctor``, ``run``, ``info``, ``make-test-tag``, ``fetch``,
``live``, ``states``, ``smooth`` and ``sound``
(docs/USING.md sections 2a and 2b).

Standard library only. Exit codes follow the table in USING section 3: 0 ok, 1 a failed check, 2 bad usage or
argument, 3 boot failure, 10 guest exited, 11 guest error, 12 timed out, 13 worker or host crashed or could not run.
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
import dataclasses
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

from . import __version__, _abi, _calls, _card, _cfg, _host, _keyboard, _paths, _settings, _slots, _split, _starved, elf as _elf
from . import _links, _live_sd, _memuse
from ._pace import NOT_CONSOLE_SPEED
from ._atomics import BadAtomics, line_of
from ._live_proto import core_flags
from ._live_steps import compile_steps
from ._stick import expand_paths
from ._model import TIMES_HELP
from ._picture_in import WHICH, load_picture
from .emulator import APP_MEMORY, NET_MODES, Emulator, _tag_bytes, sd_folder
from .errors import (ArgumentError, BootError, GuestError, HostTimeout, KeyboardError, LibAzaharError, NeedsLazpyCore,
                     StateError)
from .inputs import Buttons, Circle, CStick, Item, Motion, Touch
from .nfc import make_test_tag
from .results import RunResult

__all__ = ["main", "parse_script", "to_jsonable"]

EXIT_OK, EXIT_FAILED, EXIT_USAGE, EXIT_BOOT = 0, 1, 2, 3
EXIT_GUEST_EXITED, EXIT_GUEST_ERROR, EXIT_TIMEOUT, EXIT_CRASHED = 10, 11, 12, 13
DOCTOR_FRAMES = 60
MAX_SCRIPT_LINE = 511
INT32_MIN, INT32_MAX = -(1 << 31), (1 << 31) - 1
_NUMBER = re.compile(r"^-?(0[xX][0-9a-fA-F]+|[0-9]+)$")
_AT = re.compile(r"^([0-9]+):(.+)$", re.DOTALL)
_SKIP = object()       # a value that is not JSON (an array or bytes): left out


# ---- the input script (USING section 4a) ----
def _script_int(text: str, where: str) -> int:
    if not _NUMBER.match(text):
        raise ArgumentError(f"{where}: {text!r} is not a decimal or 0x hex integer")
    negative = text.startswith("-")
    body = text[1:] if negative else text
    value = int(body, 16) if body[:2] in ("0x", "0X") else int(body, 10)     # a leading 0 is not octal
    value = -value if negative else value
    if not INT32_MIN <= value <= INT32_MAX:
        raise ArgumentError(f"{where}: {text!r} does not fit an int32")
    return value


def parse_script(path: Path) -> List[Tuple[int, Item]]:
    """Read an ``azhost --inputs`` script as ``(frame, item)`` pairs for ``Emulator.run(inputs=...)``.

    One record per line, ``frame buttons touch_x touch_y touch_down circle_x circle_y`` plus an optional
    ``cstick_x cstick_y`` and then ``accel_x accel_y accel_z gyro_x gyro_y gyro_z`` in milli-g and milli-degrees per
    second (7, 9 or 15 int32 fields, nothing between), split on spaces, tabs or commas; ``#`` starts a
    comment. A record is the whole held state, so it becomes up to four items on its frame: the button mask,
    ``Touch(x, y)`` or ``Touch.up``, ``Circle(x, y)`` and, for a 9-field record, ``CStick(x, y)`` and, for a 15-field
    record, ``Motion(...)``. Fields a line does not give are neutral, as azhost reads them: once a 9 or 15-field
    record has been seen, a shorter one also emits ``CStick(0, 0)``, and once a 15-field one has, a shorter one emits
    a neutral ``Motion()``. Raises ArgumentError
    ``<file> line N: ...`` for a bad line or a file that cannot be read.
    """
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise ArgumentError(f"cannot read the input script {path}: {exc.strerror or exc}") from exc
    pairs: List[Tuple[int, Item]] = []
    seen_stick = seen_motion = False        # a later line that omits the fields returns them to neutral (host/input.c)
    for number, line in enumerate(raw.split(b"\n"), 1):
        where = f"{path} line {number}"
        if line.endswith(b"\r"):
            line = line[:-1]
        if len(line) > MAX_SCRIPT_LINE:
            raise ArgumentError(f"{where}: the line is {len(line)} bytes, over the {MAX_SCRIPT_LINE} byte limit")
        if b"\0" in line:
            raise ArgumentError(f"{where}: NUL byte in the line")
        text = line.decode("utf-8", "replace").split("#", 1)[0]
        fields = [part for part in re.split(r"[ \t,]+", text) if part]
        if not fields:
            continue
        if len(fields) not in (7, 9, 15):
            raise ArgumentError(f"{where}: expected 7, 9 or 15 fields, got {len(fields)}")
        frame, buttons, touch_x, touch_y, touch_down, circle_x, circle_y, *stick = (_script_int(f, where) for f in fields)
        pairs.append((frame, Buttons(buttons)))
        pairs.append((frame, Touch(touch_x, touch_y) if touch_down else Touch.up))
        pairs.append((frame, Circle(circle_x, circle_y)))
        if stick:
            pairs.append((frame, CStick(stick[0], stick[1])))
            seen_stick = True
        elif seen_stick:
            pairs.append((frame, CStick(0, 0)))
        if len(stick) == 8:
            pairs.append((frame, Motion(*stick[2:])))
            seen_motion = True
        elif seen_motion:
            pairs.append((frame, Motion()))
    return pairs


# ---- --watch (USING section 2a) ----
class UsageError(ArgumentError):
    """A bad ``--watch`` or ``--elf`` value; exit 2 like every ArgumentError, printed as ``UsageError: ...``."""


def _watch_entry(text: str, table: Dict[str, _elf.Symbol], has_elf: bool, unit: str = "WORDS",
                 max_count: int = _abi.AZH_WATCH_MAX_WORDS) -> Tuple[int, int]:
    """One ``--watch TARGET:<unit>`` as ``(address, count)``; every failure is a UsageError naming the entry.

    ``run`` counts u32 WORDS (1..256); ``live start`` shares this parser and counts BYTES (1..``max_count``)."""
    def fail(reason: str) -> UsageError:
        return UsageError(f"--watch {text!r}: {reason}")

    target, colon, count = text.rpartition(":")
    if not colon or not target:
        raise fail(f"expected TARGET:{unit}")
    if not re.fullmatch(r"[0-9]+", count) or not 1 <= int(count) <= max_count:
        raise fail(f"{unit} must be a decimal number 1..{max_count}, not {count!r}")
    if not _elf.is_number(target) and not has_elf:
        raise fail(f"{target} is a name: --watch NAME needs --elf or an .elf APP")
    try:
        return _elf.resolve(table, target), int(count)
    except ArgumentError as exc:
        raise fail(str(exc)) from None


def _check_watch(args: argparse.Namespace) -> List[Tuple[int, int]]:
    """The ``--watch`` entries as ``(address, words)``, with the ELF read; before the folder is made or anything boots."""
    if not args.watch:
        return []
    if len(args.watch) > _abi.AZH_MAX_WATCH:
        raise UsageError(f"--watch: {len(args.watch)} entries, at most {_abi.AZH_MAX_WATCH}")
    source = args.elf if args.elf is not None else (Path(args.app) if str(args.app).lower().endswith(".elf") else None)
    table: Dict[str, _elf.Symbol] = {}
    if source is not None:
        try:
            table = _elf.symbols(source)
        except _elf.NoSymbolTable:
            if args.elf is not None:
                raise
    return [_watch_entry(text, table, source is not None) for text in args.watch]


def _watch_json(result: RunResult) -> List[Dict[str, Any]]:
    """The watch rows of a result for ``--json``: frame, status and one hex string per entry."""
    return [{"frame": row.frame, "status": row.status, "data": [part.hex() for part in row.data]} for row in result.watch]


def _print_watch(result: RunResult, args: argparse.Namespace) -> None:
    """The batch's last watch row as one line, each TARGET as typed."""
    if not result.watch:
        return
    row = result.watch[-1]
    fields = [f"{text.rpartition(':')[0]}={part.hex()}" for text, part in zip(args.watch, row.data)]
    print(" ".join([f"watch frame={row.frame} status={row.status}"] + fields))


# ---- --break and --watchpoint (USING section 12d) ----
# ---- --camera, --nfc and their -at forms (USING 12e, 12f); live.py and _live_recipe.py use these parsers too ----
def split_which(text: str) -> Tuple[str, str]:
    """``[WHICH=]FILE`` as ``(which, file)``. ``WHICH=`` counts only when it is a camera name, so ``a=b.png`` is a file."""
    which, equals, path = text.partition("=")
    if not equals or which not in WHICH:
        which, path = "all", text
    if not path:
        raise UsageError(f"{text!r} names no file: write [WHICH=]FILE, WHICH one of {', '.join(WHICH)}")
    return which, path


def split_at(text: str, flag: str) -> Tuple[int, str]:
    """``FRAME:REST`` as ``(frame, rest)``. FRAME is the digits before the first colon, so ``120:C:\\a.png`` works."""
    match = _AT.match(text)
    if match is None:
        raise UsageError(f"{flag} {text!r}: write FRAME:FILE or FRAME:none, FRAME a batch frame number")
    return int(match.group(1)), match.group(2)


def parse_birthday(text: Optional[str]) -> Optional[Tuple[int, int]]:
    """``--birthday MM-DD`` as ``(month, day)``, or None when not given."""
    if text is None:
        return None
    match = re.fullmatch(r"([0-9]{2})-([0-9]{2})", text)
    if match is None:
        raise UsageError(f"--birthday needs MM-DD, not {text!r}")
    day = int(match.group(1)), int(match.group(2))
    _cfg.encode_birthday(day)
    return day


def add_boot_flags(parser: argparse.ArgumentParser) -> None:
    """The boot-time flags that ``run`` and ``live start`` share."""
    parser.add_argument("--username", metavar="NAME", help="the console's user name, 1 to 10 characters (not with --state or --keyboard-text)")
    parser.add_argument("--birthday", metavar="MM-DD", help="the console user's birthday (not with --state)")
    parser.add_argument("--patch", type=Path, metavar="FILE", help="an IPS or BPS file. Applies the patch to a copy. Use it on an app you built or are allowed to change.")
    parser.add_argument("--mods", type=Path, metavar="DIR", help="a folder of replaced files (code.bin or code.ips/bps, romfs/); the app is booted from a copy")
    parser.add_argument("--stay", action="store_true",
                        help="when the program ends or crashes, stop there and stay alive: stop=app_ended (exit 10) or "
                             "app_crashed (exit 11) (core lazpy.10)")
    parser.add_argument("--net", choices=tuple(NET_MODES), default="on",
                        help="the program's network: on (default), off, or loopback: only this machine (core lazpy.10)")
    parser.add_argument("--app-memory", type=int, choices=APP_MEMORY, metavar="MB",
                        help=f"the memory a .3dsx gets: {', '.join(map(str, APP_MEMORY))} (core lazpy.10)")


def camera_map(texts: Sequence[str]) -> Dict[str, Path]:
    """The ``--camera`` texts as ``Emulator(camera=)`` takes them; UsageError for a name given twice (the Emulator
    refuses names that overlap)."""
    pictures: Dict[str, Path] = {}
    for text in texts:
        which, path = split_which(text)
        if which in pictures:
            raise UsageError(f"--camera names {which} twice: give one picture for each of {', '.join(WHICH)}")
        pictures[which] = Path(path)
    return pictures


def _camera_events(texts: Sequence[str]) -> List[Tuple[int, Optional[Path], str]]:
    """The ``--camera-at`` texts as ``(frame, file or None, which)``; ``none`` (a file of that name is ``./none``) is black."""
    events: List[Tuple[int, Optional[Path], str]] = []
    for text in texts:
        frame, rest = split_at(text, "--camera-at")
        which, path = split_which(rest)
        events.append((frame, None if path == "none" else Path(path), which))
    return events


def _nfc_events(texts: Sequence[str]) -> List[Tuple[int, Optional[Path]]]:
    """The ``--nfc-at`` texts as ``(frame, file or None)``; ``none`` takes the tag off."""
    pairs = [split_at(text, "--nfc-at") for text in texts]
    return [(frame, None if path == "none" else Path(path)) for frame, path in pairs]


def _set_events(texts: Sequence[str], frames: int) -> List[Tuple[int, _settings.Setting]]:
    """The ``--set`` texts as ``(frame, pair)``, in frame order; a frame's pairs keep the order given."""
    events: List[Tuple[int, _settings.Setting]] = []
    for text in texts:
        match = _AT.match(text)
        if match is None:
            raise UsageError(f"--set {text!r}: write FRAME:KEY=VALUE, FRAME a batch frame number")
        frame = int(match.group(1))
        if not 1 <= frame <= frames:
            raise UsageError(f"--set {text!r}: frame {frame} is outside the batch frames 1..{frames}")
        events.append((frame, _settings.parse(match.group(2))))
    return sorted(events, key=lambda event: event[0])


@contextlib.contextmanager
def _settings_applied(emu: Emulator, events: Sequence[Tuple[int, _settings.Setting]]) -> Iterator[None]:
    """The ``--set`` pairs applied at their frames by the run inside; all are checked before the first is applied."""
    if not events:
        yield
        return
    _settings.check([setting for _, setting in events], emu)
    cutter = _settings.SetCutter(emu, events)
    _split.attach(emu, cutter)
    try:
        yield
    finally:
        _split.detach(emu, cutter)       # a save after the run drains frames: nothing may be applied again


def _run_with_settings(emu: Emulator, events: Sequence[Tuple[int, _settings.Setting]], frames: int,
                       **run_kwargs: Any) -> RunResult:
    """``emu.run`` with the ``--set`` pairs applied at their frames."""
    with _settings_applied(emu, events):
        return emu.run(frames, **run_kwargs)


@dataclasses.dataclass(frozen=True)
class _Devices:
    """The camera and tag options of ``run``, parsed: the boot pictures and the two event lists."""
    boot: Dict[str, Path]
    camera: List[Tuple[int, Optional[Path], str]]
    nfc: List[Tuple[int, Optional[Path]]]

    @classmethod
    def parse(cls, args: argparse.Namespace) -> "_Devices":
        return cls(camera_map(args.camera), _camera_events(args.camera_at), _nfc_events(args.nfc_at))

    def run_kwargs(self) -> Dict[str, Any]:
        """The events as ``Emulator.run`` keywords, every file read now, so a bad one is refused before the boot."""
        kwargs: Dict[str, Any] = {}
        if self.camera:
            kwargs["camera"] = [(frame, None if path is None else load_picture(path), which)
                                for frame, path, which in self.camera]
        if self.nfc:
            kwargs["nfc"] = [(frame, None if path is None else _tag_bytes(path)) for frame, path in self.nfc]
        return kwargs


def _check_nfc_out(out: Path) -> None:
    """Refuse a ``--nfc-out`` that cannot be written, before anything boots; nothing is made or changed."""
    target = out.resolve()
    if not target.parent.is_dir():
        raise UsageError(f"--nfc-out {out}: its folder does not exist")
    if target.is_dir():
        raise UsageError(f"--nfc-out {out}: it is a folder, name a file")
    if target.exists() and not os.access(target, os.W_OK):
        raise UsageError(f"--nfc-out {out}: the file cannot be written")


def _save_tag(emu: Emulator, out: Path) -> Optional[Path]:
    """``--nfc-out``: write the bytes of the tag on the reader to ``out``. When there is nothing to read (no tag, a closed
    emulator, an open frame) say so on stderr, write no file and return None. A failed write is told on stderr and its
    OSError goes on to the caller."""
    try:
        if emu.closed:
            raise StateError("the guest exited and the emulator is closed")
        data = emu.nfc_read()
    except StateError as exc:
        print(f"--nfc-out: {out} not written: {exc}", file=sys.stderr)
        return None
    try:
        out.write_bytes(data)
    except OSError as exc:
        print(f"--nfc-out: {out} not written: {exc}", file=sys.stderr)
        raise
    return out


def _break_target(text: str) -> Any:
    """One ``--break`` value: an address (0x hex or decimal) as an int, else a symbol name (``NAME`` or ``NAME+OFFSET``)."""
    if not text:
        raise UsageError("--break: expected ADDR or SYMBOL")
    if not _elf.is_number(text):
        return text
    return int(text, 16) if text[:2] in ("0x", "0X") else int(text, 10)


def _watchpoint_spec(text: str) -> Tuple[Any, int, str]:
    """One ``--watchpoint TARGET[:LEN][:r|w|rw]`` as ``(target, length, kind)`` (defaults 4 and ``w``); a UsageError names it."""
    parts = text.split(":")
    if not parts[0] or len(parts) > 3:
        raise UsageError(f"--watchpoint {text!r}: expected TARGET[:LEN][:r|w|rw]")
    length, kind = 4, "w"
    rest = parts[1:]
    if rest and re.fullmatch(r"[0-9]+", rest[0]):
        length = int(rest.pop(0))
    if rest:
        kind = rest.pop(0)
    if rest or kind not in ("r", "w", "rw"):
        raise UsageError(f"--watchpoint {text!r}: expected TARGET[:LEN][:r|w|rw], the kind is r, w or rw")
    if not 1 <= length <= 4096:
        raise UsageError(f"--watchpoint {text!r}: LEN must be 1..4096, not {length}")
    return _break_target(parts[0]), length, kind


def _debug_stop(result: RunResult, emu: Any) -> Optional[Dict[str, Any]]:
    """The registers (r0-r15 and cpsr) of a debug stop, read before the emulator closes; None when the batch did not stop on one."""
    if result.stop is None or emu.closed:
        return None
    regs = emu.regs()
    return {"r": list(regs.r), "cpsr": regs.cpsr}


# ---- JSON ----
def to_jsonable(value: Any) -> Any:
    """``value`` as plain JSON data: dataclasses by their fields, paths as text, tuples as lists, dict keys as text.
    Arrays and bytes are not JSON: they are left out of a dict and a list (the ``_SKIP`` marker never escapes)."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Path):
        return str(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return _clean({f.name: to_jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)})
    if isinstance(value, dict):
        return _clean({str(k): to_jsonable(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return [v for v in (to_jsonable(item) for item in value) if v is not _SKIP]
    return _SKIP


def _clean(mapping: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in mapping.items() if v is not _SKIP}


def _error_json(exc: BaseException) -> Dict[str, Any]:
    return {"class": type(exc).__name__, "message": str(exc),
            "workdir": to_jsonable(getattr(exc, "workdir", None)), "log_path": to_jsonable(getattr(exc, "log_path", None))}


# ---- run ----
def exit_code_of(exc: BaseException) -> int:
    """The exit code of an error, by USING section 3's table."""
    if isinstance(exc, ArgumentError):
        return EXIT_USAGE
    if isinstance(exc, BootError):
        return EXIT_BOOT
    if isinstance(exc, (GuestError, KeyboardError)):
        return EXIT_GUEST_ERROR
    if isinstance(exc, HostTimeout) and not isinstance(exc, _slots.SlotTimeout):
        return EXIT_TIMEOUT
    return EXIT_CRASHED          # HostCrashed, HostError, StateError, SlotTimeout and any other library error


def _check_batch(frames: int, shots: Sequence[int], inputs: Sequence[Tuple[int, Item]],
                 events: Sequence[Tuple[str, Sequence[int]]] = ()) -> None:
    """Refuse a shot, input, camera or tag frame outside 1..frames before anything boots (the Emulator would, after the
    boot). ``events`` is ``(flag, its frames as given)``; these may not fall either."""
    for shot in shots:
        if not 1 <= shot <= frames:
            raise ArgumentError(f"--shot {shot} is outside the batch frames 1..{frames}")
    for frame, _ in inputs:
        if not 1 <= frame <= frames:
            raise ArgumentError(f"the input script has frame {frame}, outside the batch frames 1..{frames}")
    for flag, listed in events:
        for before, frame in zip([1, *listed], listed):
            if not 1 <= frame <= frames:
                raise ArgumentError(f"{flag} frame {frame} is outside the batch frames 1..{frames}")
            if frame < before:
                raise ArgumentError(f"{flag} frame {frame} comes after frame {before}: list them in frame order")


def _sd_pairs(args: argparse.Namespace) -> Tuple[List[Tuple[Path, str]], List[Tuple[Path, str]]]:
    """The ``--sd-file`` and ``--sd-link`` pairs as ``(Path, rel)`` lists; ArgumentError for a bad pair."""
    from . import live
    files = [(Path(src), rel) for src, rel in live._pairs(args.sd_file, "--sd-file")]
    links = [(Path(src), rel) for src, rel in live._pairs(args.sd_link, "--sd-link")]
    return files, links


def _check_leave_links_out(args: argparse.Namespace, files: Sequence[Tuple[Path, str]],
                           links: Sequence[Tuple[Path, str]]) -> None:
    """The refusals of ``--leave-links-out``, before anything is made (ArgumentError, exit 2)."""
    if not args.leave_links_out:
        return
    if args.save is None:
        raise ArgumentError("--leave-links-out needs --save")
    if not links and args.state is None:
        raise ArgumentError("--leave-links-out needs --sd-link: no file is linked")
    both = {rel.casefold() for _, rel in files} & {rel.casefold() for _, rel in links}
    if both:
        raise ArgumentError(f"--leave-links-out: {', '.join(sorted(both))} is named by both --sd-file and --sd-link")


def _steps_text(value: str) -> str:
    """The steps of ``--steps``: the value itself, or the text of FILE for ``@FILE``; ``path @`` in them is read,
    a relative name from FILE's folder (typed steps: from the current one)."""
    if not value.startswith("@"):
        return expand_paths(value, Path("."))
    try:
        return expand_paths(Path(value[1:]).read_text(encoding="utf-8-sig"), Path(value[1:]).parent)
    except (OSError, UnicodeError) as exc:
        raise UsageError(f"--steps: cannot read {value[1:]}: {getattr(exc, 'strerror', None) or exc}") from exc


def _batch_length(args: argparse.Namespace) -> Tuple[Optional[str], int]:
    """``(steps text or None, frames of the batch)``; refuses a flag that --steps replaces (argparse already wants
    exactly one of --frames and --steps)."""
    if args.steps is None:
        return None, args.frames
    given = (("--inputs", args.inputs is not None), ("--shot", args.shot),
             ("--watch", args.watch), ("--camera-at", args.camera_at), ("--nfc-at", args.nfc_at))
    for flag, present in given:
        if present:
            raise UsageError(f"--steps does not go with {flag}")
    text = _steps_text(args.steps)
    return text, compile_steps(text, auto_shot=False).frames


def _run_once(args: argparse.Namespace, inputs: List[Tuple[int, Item]], workdir: Path,
              watch: List[Tuple[int, int]], devices: _Devices,
              events: Sequence[Tuple[int, _settings.Setting]], steps: Optional[str] = None
              ) -> Tuple[RunResult, Optional[Any], Optional[List[Dict[str, Any]]], Optional[Dict[str, Any]], Optional[Path],
                         Optional[OSError], Optional[Path]]:
    """Boot, run, save; returns the result, the SaveInfo (None unless ``--save`` and the guest did not exit and did not
    stop on a debug stop, where a save would be refused), the ``--domains`` rows (None without the flag or after a guest
    exit), the registers of a debug stop (None without one), the ``--nfc-out`` file (None when none was written) and the
    error that stopped its write (the save is still made then), and the app's save folder (None without one)."""
    files, links = _sd_pairs(args)
    placed = bool(files or links) or args.leave_links_out       # the SD is built here, as the live holder builds it
    own: List[Tuple[Path, str]] = []                            # the --sd-link pairs that Emulator(sd_links=) places
    if args.leave_links_out:
        own, links = links, []
    named = _links.left_out(args.state) if args.state is not None and placed else set()
    if args.leave_links_out and not own and not named:          # before the frames, not at the save
        raise ArgumentError("--leave-links-out needs --sd-link: the state left no file out")
    if named and not args.leave_links_out:                      # too late for those once the state has loaded
        own = [pair for pair in links if pair[1].casefold() in named]
        links = [pair for pair in links if pair[1].casefold() not in named]
    # --leave-links-out: nothing of the seed is hard-linked, so that no state shares bytes with its source
    link_min = sys.maxsize if args.leave_links_out and _live_sd.default_mode() == "link" else _live_sd.DEFAULT_LINK_MIN
    kwargs: Dict[str, Any] = {"state": args.state, "sd_seed": None if placed else args.sd_seed}
    if args.timeout is not None:
        kwargs["timeout"] = args.timeout
    if args.elf is not None:
        kwargs["elf"] = args.elf
    if args.cheats is not None:
        kwargs["cheats"] = args.cheats
    if args.keyboard_text is not None:
        kwargs["keyboard_text"] = args.keyboard_text
    for text in args.keyboard_answer:                           # refused before anything boots
        _keyboard.encoded(text, "ok")
    if args.motion:
        kwargs["motion"] = True
    if args.stereo:
        kwargs["stereo"] = True
    if args.model is not None:
        kwargs["model"] = args.model
    if args.speedup:
        kwargs["speedup"] = True
    if args.strict:
        kwargs["strict"] = True
    if args.align_stop:
        kwargs["align_stop"] = True
    if args.times is not None:
        kwargs["times"] = args.times
    if args.mic is not None:
        kwargs["mic"] = args.mic
    if args.home:
        kwargs["home"] = args.home if args.home == "hold" else True
    if args.stay:
        kwargs["after_end"] = "stay"
    if args.net != "on":
        kwargs["net"] = args.net
    if args.app_memory is not None:
        kwargs["app_memory"] = args.app_memory
    if args.installed:
        kwargs["installed"] = args.installed
    if args.exact_watch:
        kwargs["exact_watch"] = True
    if args.username is not None:
        kwargs["username"] = args.username
    if args.birthday is not None:
        kwargs["birthday"] = parse_birthday(args.birthday)
    if args.patch is not None:
        kwargs["patch"] = args.patch
    if args.mods is not None:
        kwargs["mods"] = args.mods
    if devices.boot:
        kwargs["camera"] = devices.boot
    if args.nfc is not None:
        kwargs["nfc"] = args.nfc
    if args.calls is not None:
        kwargs["calls"] = args.calls
    if own:
        kwargs["sd_links"] = own
    if args.fixed_ids:
        kwargs["fixed_ids"] = True
    run_kwargs: Dict[str, Any] = {"watch": watch, "watch_every": args.watch_every} if watch else {}
    run_kwargs.update(exact_inputs=args.exact_inputs, stop_on_fault=args.stop_on_fault, **devices.run_kwargs())
    sd = sd_folder(workdir)
    report = None
    if placed and args.state is None:
        _links.check_outside(own, sd)                           # Emulator checks it too, but populate writes first
        report = _live_sd.populate(sd, args.sd_seed, files, links, link_min)
    with Emulator(args.app, workdir, **kwargs) as emu:
        if placed and args.state is not None:
            report = _live_sd.populate(sd, args.sd_seed, files, links, link_min)
            if named or own:
                emu._replace_shadowed(args.sd_seed, skip=[rel for _, rel in files])
        for text in args.keyboard_answer:
            emu.keyboard.answer(text)
        for target in args.break_:
            emu.breakpoints.add(_break_target(target))
        for text in args.watchpoint:
            target, length, kind = _watchpoint_spec(text)
            emu.watchpoints.add(target, length, kind)
        counted = emu.count_pictures() if getattr(args, "count_pictures", False) else None
        recording = emu.record(args.record) if args.record is not None else contextlib.nullcontext()
        starved = getattr(args, "starved", None)
        watching = contextlib.nullcontext() if starved is None else emu.watch_threads(starved)
        memory, args.memory_found = _memory_watch(emu) if getattr(args, "free_memory", False) else (None, None)
        try:
            with recording, watching as watched:    # the file is finished after the run, also after an error
                if steps is None:
                    result = _run_with_settings(emu, events, args.frames, inputs=inputs, shots=args.shot,
                                                **run_kwargs)
                else:
                    with _settings_applied(emu, events):
                        result = emu.do(steps, exact_inputs=args.exact_inputs, stop_on_fault=args.stop_on_fault)
        finally:
            if memory is not None:                  # also of a run that failed: a leak may be why
                args.memory_found = memory.result
                memory.stop()
        args.pictures_found = None if counted is None else _pictures_of(emu, counted)
        save_dir = getattr(emu, "save_dir", None)
        model = getattr(emu, "model", None)
        regs = _debug_stop(result, emu)
        domains = _domain_rows(emu) if args.domains else None
        args.atomics_found = _bad_atomics_of(emu)
        args.card_found = _card_of(emu)
        args.starved_found = () if watched is None else watched.found
        tag_file, tag_error = None, None
        if args.nfc_out is not None:
            try:
                tag_file = _save_tag(emu, args.nfc_out)     # before a save drains frames
            except OSError as exc:
                tag_error = exc                             # told already: the save and the result still follow
        leave = {"leave_links_out": True} if args.leave_links_out else {}
        saved = emu.save_state(args.save, **leave) if args.save and not emu.closed and result.stop is None else None
    changed = [] if report is None or not links else _live_sd.guard(report)
    if changed:
        print(f"sd-link: the source of {', '.join(changed)} changed during the run (the app writes to the linked file "
              "itself)", file=sys.stderr)
    return result, saved, domains, regs, tag_file, tag_error, save_dir, model


def _memory_watch(emu: Emulator) -> Tuple[Optional["_memuse.MemoryWatch"], Optional[str]]:
    """The watch of ``--free-memory``, or why there is none: the run goes on without it."""
    if not emu.symbols:
        return None, "give --elf for the free bytes"
    try:
        return emu.watch_memory(), None
    except StateError as exc:                   # a name the reader needs is not in the ELF
        return None, str(exc)


def _memory_lines(found: Any) -> List[str]:
    """The text of ``--free-memory``; ``found`` is the watch's result, or the sentence that says why there is none."""
    if found is None:
        return []
    return [found] if isinstance(found, str) else _memuse.lines(found)


def _memory_json(found: Any) -> Dict[str, Any]:
    return {"note": found} if isinstance(found, str) else found.to_dict()


def _seconds(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = 0.0
    if not 0 < value < 1e9:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number of seconds above 0")
    return value


def _bad_atomics_of(emu: Emulator) -> Optional[BadAtomics]:
    """The badly aligned 64-bit atomics of the run; None when there were none, the emulator closed or the core is older
    than lazpy.16."""
    ask = getattr(emu, "atomics", None)          # a stand-in emulator of a test has none
    if emu.closed or ask is None:
        return None
    try:
        found = ask()
    except NeedsLazpyCore:
        return None
    return found if found.loads or found.stores else None


def _card_of(emu: Emulator) -> Optional[_card.CardWork]:
    """The card work of the run; None when the emulator closed or the core is older than lazpy.17."""
    if emu.closed:
        return None
    try:
        return getattr(emu, "card_work", None)       # a stand-in emulator of a test has none
    except NeedsLazpyCore:
        return None


def _pictures_of(emu: Emulator, counted: Any) -> Optional[Dict[str, int]]:
    """The numbers of ``--count-pictures``; None when the emulator closed before they could be read."""
    if emu.closed:
        return None
    counted.stop()
    return {"comparisons": counted.frames, "new_top": counted.top, "new_bottom": counted.bottom,
            "longest_top": counted.longest_top[0], "longest_bottom": counted.longest_bottom[0]}


def _pictures_line(found: Optional[Mapping[str, int]]) -> str:
    if found is None:
        return "pictures: not read, the emulator closed during the run"
    return (f"pictures: new in {found['new_top']} (top) and {found['new_bottom']} (bottom) of "
            f"{found['comparisons']} comparisons, longest still {found['longest_top']} (top) and "
            f"{found['longest_bottom']} (bottom) frames")


def _domain_rows(emu: Emulator) -> Optional[List[Dict[str, Any]]]:
    """The guest's memory domains after the run (``--domains``); None when the guest exited and the emulator closed."""
    if emu.closed:
        return None
    return [{"name": d.name, "base": d.base, "size": d.size} for d in emu.memory.domains()]


def _print_result(result: RunResult, saved: Optional[Any], workdir: Path, args: argparse.Namespace,
                  domains: Optional[List[Dict[str, Any]]] = None, regs: Optional[Dict[str, Any]] = None,
                  tag_file: Optional[Path] = None) -> None:
    print(f"frames={result.frames} stop={result.stopped_by} first={result.first_frame} last={result.last_frame} "
          f"vblanks={result.vblanks} wall={result.wall_s:.3f}")
    for frame in sorted(result.shots):
        shot = result.shots[frame]
        print(f"shot {frame}: {shot.top} {shot.bottom}" + (f" {shot.right}" if shot.right is not None else ""))
    if args.watch:
        _print_watch(result, args)
    if result.fault is not None:
        f = result.fault
        print(f"fault {f.kind} addr={f.addr:#x} pc={f.pc:#x} size={f.size} frame={f.frame} count={f.count}")
    if result.stop is not None:
        s = result.stop
        print(f"stop {s.reason} addr={s.addr:#x} value={s.value:#x} size={s.size} pc={s.pc:#x} pc_exact={s.pc_exact} tid={s.tid}")
    if regs is not None:
        print(" ".join([f"r{i}={v:#x}" for i, v in enumerate(regs["r"])] + [f"cpsr={regs['cpsr']:#x}"]))
    for e in result.events:
        print(f"event {e.frame} {e.kind} {e.title_id:016x} {e.name}" + (f": {e.detail}" if e.detail else ""))
    if result.crash is not None:
        c = result.crash
        pc, lr = ("-" if at is None else f"{at:#x}" for at in (c.pc, c.lr))
        print(f"crash {c.exception} pc={pc} lr={lr} tid={'-' if c.thread is None else c.thread} {c.where or ''}".rstrip())
    if args.atomics_found is not None:
        print(line_of(args.atomics_found, args.align_stop))
    for row in domains or ():
        print(f"domain {row['name']} base={row['base']:#010x} size={row['size']:#x}")
    for found in getattr(args, "starved_found", ()):
        print(_starved.warning(found))
    for line in _memory_lines(getattr(args, "memory_found", None)):
        print(line)
    card = _card.lines(getattr(args, "card_found", None))
    for line in card:
        print(line)
    if saved is not None:
        print(f"saved k={saved.k} frame={saved.frame_total} path={saved.path}")
    if tag_file is not None:
        print(f"nfc-out: {tag_file}")
    print(f"workdir: {workdir}")
    if getattr(args, "count_pictures", False):
        print(_pictures_line(args.pictures_found))
        if NOT_CONSOLE_SPEED not in card:                   # the sentence once
            print(NOT_CONSOLE_SPEED)


def _report_failure(args: argparse.Namespace, exc: BaseException, workdir: Optional[Path]) -> int:
    """Print an error (one JSON object with ``--json``, else two lines on stderr); returns its exit code."""
    if isinstance(exc, NeedsLazpyCore) and core_flags(str(exc)) != str(exc):     # an old core: name the typed flags
        exc = ArgumentError(core_flags(str(exc)))
    code = exit_code_of(exc)
    shown = None if workdir is None else str(workdir.resolve())
    memory = getattr(args, "memory_found", None)
    if args.json:
        body = {"ok": False, "exit_code": code, "workdir": shown, "error": _error_json(exc)}
        if getattr(args, "watch", None):
            body["watch"] = None
        if memory is not None:
            body["free_memory"] = _memory_json(memory)
        print(json.dumps(body))
    else:
        for line in _memory_lines(memory):
            print(line)
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        if shown is not None:
            print(f"workdir: {shown}", file=sys.stderr)
    return code


def command_run(args: argparse.Namespace) -> int:
    """``run``: boot APP, run ``--frames`` frames or the ``--steps``, print one summary (or one JSON object); returns the
    exit code.

    The arguments and the script are checked before the working folder is made or anything boots. A library error or an
    ``OSError`` (a folder that cannot be made) exits by the table; only a bug in this code exits 1.
    """
    workdir: Optional[Path] = None
    try:
        steps, frames = _batch_length(args)
        inputs = parse_script(args.inputs) if args.inputs else []
        devices = _Devices.parse(args)
        if steps is None:
            _check_batch(frames, args.shot, inputs, (("--camera-at", [event[0] for event in devices.camera]),
                                                     ("--nfc-at", [event[0] for event in devices.nfc])))
        if args.nfc_out is not None:
            _check_nfc_out(args.nfc_out)
        watch = _check_watch(args)
        events = _set_events(args.set_, frames)
        parse_birthday(args.birthday)
        _check_leave_links_out(args, *_sd_pairs(args))
        for target in args.break_:
            _break_target(target)
        for text in args.watchpoint:
            _watchpoint_spec(text)
        workdir = Path(args.workdir) if args.workdir is not None else Path(tempfile.mkdtemp(prefix="libazahar-run-"))
        result, saved, domains, regs, tag_file, tag_error, save_dir, model = _run_once(args, inputs, workdir, watch,
                                                                                      devices, events, steps)
    except LibAzaharError as exc:
        return _report_failure(args, exc, workdir)
    except OSError as exc:
        return _report_failure(args, exc, workdir)
    code = EXIT_GUEST_EXITED if result.stopped_by in ("guest_exited", "app_ended") else EXIT_OK
    if result.stopped_by in ("fault", "app_crashed"):
        code = EXIT_GUEST_ERROR
    if tag_error is not None:
        code = exit_code_of(tag_error)
    calls_file = None if args.calls is None else _calls.write_text(workdir.resolve())    # None: nothing to write
    if args.json:
        saved_json = to_jsonable(saved)
        if saved_json:
            del saved_json["thumbnail"]         # run has no thumbnail switch yet, so its reply stays as it was
        body = {"ok": code == EXIT_OK, "exit_code": code, "workdir": str(workdir.resolve()),
                "result": to_jsonable(result), "saved": saved_json, "fault": to_jsonable(result.fault),
                "stop": to_jsonable(result.stop), "regs": regs, "save_dir": to_jsonable(save_dir),
                "model": model}
        if args.watch:
            body["watch"] = _watch_json(result)
            body["result"].pop("watch", None)               # one ``watch`` key: the top one, with the data
        if args.domains:
            body["domains"] = domains
        if args.count_pictures:
            body["pictures"] = args.pictures_found
        if getattr(args, "starved", None) is not None:
            body["starved"] = [found._asdict() for found in args.starved_found]
        memory = getattr(args, "memory_found", None)
        if memory is not None:
            body["free_memory"] = _memory_json(memory)
        if args.atomics_found is not None:
            body["atomics"] = args.atomics_found._asdict()
        if args.nfc_out is not None:
            body["nfc_out"] = None if tag_file is None else str(tag_file.resolve())
        if args.calls is not None:
            body["calls_path"] = None if calls_file is None else str(calls_file)
        if tag_error is not None:
            body["error"] = _error_json(tag_error)
        print(json.dumps(body))
    else:
        _print_result(result, saved, workdir.resolve(), args, domains, regs, tag_file)
        if calls_file is not None:
            print(f"calls: {calls_file}")
    return code


# ---- info ----
def command_info(args: argparse.Namespace) -> int:
    """``info``: print the title information of APP (names, ids), or one JSON object with ``--json``; no emulator."""
    from .title import title_info
    try:
        info = title_info(args.app)
    except (LibAzaharError, OSError) as exc:
        return _report_failure(args, exc, None)
    fields = info.as_dict()
    if args.json:
        print(json.dumps({"ok": True, "exit_code": EXIT_OK, "title": fields}))
    else:
        for key, value in fields.items():
            print(f"{key}: {'' if value is None else value}")
    return EXIT_OK


# ---- doctor ----
def vulkan_lines(log: Path) -> List[str]:
    """The Vulkan device lines of a ``host.log`` (the text after the log prefix); empty when there are none."""
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [line[line.index("vulkan device:"):].strip() for line in text.splitlines() if "vulkan device:" in line
            and "ready" not in line]


def _slot_is_free(folder: Path, index: int) -> bool:
    """Try slot ``index`` and let go at once: True when it was free. At most this one slot is held, for a moment."""
    return _slots.probe_free(folder / f"slot-{index}.lock")


def slot_report() -> Tuple[str, bool]:
    """The slots: how many are in use and the PIDs holding them. Probes one slot at a time, taking it and letting go
    at once, so a free slot is held for microseconds and never two together. PIDs come from the Restart Manager on
    Windows and from ``lsof`` where it exists, else ``unknown``."""
    cap, folder = _slots.cap(), _slots.slot_dir()
    held = [index for index in range(cap) if not _slot_is_free(folder, index)]
    lines = [f"{len(held)} of {cap} in use ({folder})"]
    lines.extend(f"  slot {index}: pid {_holder_pid(folder / f'slot-{index}.lock')}" for index in held)
    return "\n".join(lines), True


def _holder_pid(lock: Path) -> str:
    """The pid holding a lock file, via ``lsof -t``, on Windows via the Restart Manager (``_win_locks``); ``unknown``
    when it cannot be told, or the tool fails or is slow."""
    if sys.platform == "win32":
        from . import _win_locks
        try:
            found = _win_locks.holders(lock)
        except OSError:
            return "unknown"
        return ",".join(str(pid) for pid in found) or "unknown"
    tool = shutil.which("lsof")
    if tool is None:
        return "unknown"
    try:
        done = subprocess.run([tool, "-t", "--", str(lock)], capture_output=True, text=True, check=False, timeout=20)
    except (subprocess.TimeoutExpired, OSError):
        return "unknown"
    pids = done.stdout.split()
    return ",".join(pids) if pids else "unknown"


def _check_host() -> Tuple[str, bool]:
    path = _paths.host_path()
    lib, layout = _host.load(path)
    del lib
    return f"{path} (abi {layout.abi})", True


def _check_core() -> Tuple[str, bool]:
    core = _paths.core_path()
    if not core.is_file():
        return f"{core} is missing", False
    return f"{core} (version in the boot below)", True


def _check_loader() -> Tuple[str, bool]:
    """Linux: the Vulkan loader is the system's own; when it cannot be opened, name the package that holds it."""
    loader = str(_paths.mvk_path())
    try:
        ctypes.CDLL(loader)
    except OSError as exc:
        return (f"cannot load {loader} ({exc}); install it: Debian/Ubuntu: apt install libvulkan1; "
                "Fedora: dnf install vulkan-loader", False)
    return loader, True


def _check_boot() -> Tuple[List[str], bool, bool]:
    """Boot the test app for 60 frames; returns the report lines, whether it worked, and whether it was skipped."""
    folder = _paths.repo_root() / "build" if _paths.in_checkout() else _paths.fetched_dir()
    app = folder / "testapp.3dsx"
    if not app.is_file():
        return ["skipped (no test app at " + str(app) + ")", "vulkan: unknown"], True, True
    workdir = Path(tempfile.mkdtemp(prefix="libazahar-doctor-"))
    lines: List[str] = []
    ok = True
    try:
        with Emulator(app, workdir) as emu:
            result = emu.run(DOCTOR_FRAMES)
            stats = emu.stats()
        lines.append(f"{result.frames} frames, stopped by {result.stopped_by}; core {stats.core_name} {stats.core_version}")
        ok = result.frames == DOCTOR_FRAMES
    except LibAzaharError as exc:
        lines.append(f"FAILED: {type(exc).__name__}: {exc}")
        ok = False
    devices = vulkan_lines(workdir / "host.log")
    lines.extend(f"vulkan: {line}" for line in devices or ["unknown"])
    if ok:
        shutil.rmtree(workdir, ignore_errors=True)
    else:
        lines.append(f"kept: {workdir}")
    return lines, ok, False


def command_doctor(args: argparse.Namespace) -> int:
    """``doctor``: print what works; returns 0 when every part works, else 1."""
    del args
    print(f"libazahar {__version__}; {platform.platform()}; Python {platform.python_version()}")
    ok, skipped = True, False
    checks = [("host", _check_host), ("core", _check_core), ("slots", slot_report)]
    if sys.platform.startswith("linux"):
        print("linux: run on software Vulkan only; never on a real graphics card or its driver")
        checks.insert(2, ("vulkan loader", _check_loader))
    for name, check in checks:
        try:
            text, part = check()
        except LibAzaharError as exc:
            text, part = f"FAILED: {type(exc).__name__}: {exc}", False
        print(f"{name}: {text}" + ("" if part else "   [FAIL]"))
        ok = ok and part
    if ok:
        lines, part, skipped = _check_boot()
        print(f"boot: {lines[0]}" + ("" if part else "   [FAIL]"))
        for line in lines[1:]:
            print(f"  {line}")
        ok = ok and part
    else:
        print("boot: skipped (a part above failed)\n  vulkan: unknown")
    if not ok:
        print("doctor: FAILED")
    else:
        print("doctor: ok (boot skipped: no test app)" if skipped else "doctor: ok")
    return EXIT_OK if ok else EXIT_FAILED


# ---- parser ----
# ---- make-test-tag ----
def command_make_test_tag(args: argparse.Namespace) -> int:
    """``make-test-tag``: write a made-up tag file with ``libazahar.make_test_tag``; print its path and size."""
    given = {"serial": args.serial, "name": args.name, "character_id": args.character, "app_id": args.app_id}
    try:
        data = make_test_tag(args.out, **{key: value for key, value in given.items() if value is not None})
    except (LibAzaharError, OSError) as exc:
        return _report_failure(args, exc, None)
    print(f"{args.out.resolve()} {len(data)} bytes")
    return EXIT_OK


def _whole_number(text: str) -> int:
    """argparse type: a decimal or 0x hex whole number (the range is the called function's to check)."""
    if not _NUMBER.match(text):
        raise argparse.ArgumentTypeError(f"{text!r} is not a decimal or 0x hex whole number")
    return int(text, 0) if "x" in text.lower() else int(text, 10)


def _positive_int(text: str) -> int:
    """argparse type: a whole number of 1 or more."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"{value} is not 1 or more")
    return value


def _bounded(top: int):
    """argparse type: a whole number from 1 to ``top``."""
    def parse(text: str) -> int:
        value = _positive_int(text)
        if value > top:
            raise argparse.ArgumentTypeError(f"{value} is over {top}")
        return value
    return parse


def build_parser() -> argparse.ArgumentParser:
    """The argument parser of every command."""
    parser = argparse.ArgumentParser(prog="python -m libazahar", description="A headless, scriptable Azahar (docs/USING.md).")
    parser.add_argument("--version", action="version", version=f"libazahar {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="{doctor,run,info,make-test-tag,fetch,live,states,reached,hunt,compare,speed,hot,stick,guide}")
    sub.add_parser("doctor", help="check the host, the core, the slots and a 60-frame boot of the test app",
                   description="Print the OS, Python, host and core, the slots in use and a 60-frame boot of the test app. "
                               "Exit 0 when every part works, else 1.")
    info = sub.add_parser("info", help="print an app's title information (no emulator)",
                          description="Print the names (SMDH) and ids (NCCH) of APP, one 'key: value' line each, or one "
                                      "JSON object with --json. Exit 0, or 2 for a file that is not a 3DSX, CIA, CXI or 3DS file.")
    info.add_argument("app", metavar="APP", help="the .3dsx / .cia / .cxi / .3ds file to read")
    info.add_argument("--json", action="store_true", help="print one JSON object instead of lines")
    tag = sub.add_parser("make-test-tag", help="write a made-up NFC tag file for testing your own app (no emulator)",
                         description="Write a synthetic plain tag file (540 bytes) to OUT and print its path and size. It "
                                     "is not a copy of any product and not signed (USING 12f).")
    tag.add_argument("out", metavar="OUT", type=Path, help="the file to write")
    tag.add_argument("--serial", type=_whole_number, metavar="N", help="the tag's serial number")
    tag.add_argument("--name", metavar="TEXT", help="the name stored on the tag, at most 10 characters")
    tag.add_argument("--character", type=_whole_number, metavar="N", help="the character number stored on the tag")
    tag.add_argument("--app-id", type=_whole_number, metavar="N", help="give the tag an app area with this id")
    tag.set_defaults(json=False)
    run = sub.add_parser("run", help="boot an app and run frames", description="Boot APP, run --frames frames (or the --steps), "
                         "print one summary (or one JSON object with --json). Exit codes: USING section 3.")
    run.add_argument("app", metavar="APP", help="the .3dsx, .elf, unencrypted .cxi or unencrypted homebrew .cia file to run")
    length = run.add_mutually_exclusive_group(required=True)
    length.add_argument("--frames", type=_positive_int, metavar="N", help="guest frames to run (one frame = one VBlank)")
    length.add_argument("--steps", metavar="TEXT|@FILE",
                     help="instead of --frames and --inputs: the step language of 'live do' (USING section 2b), as text or "
                          "@FILE; shots come from its shot steps (not with --shot, --watch, --camera-at, --nfc-at)")
    run.add_argument("--inputs", type=Path, metavar="FILE", help="an azhost input script (USING section 4a)")
    run.add_argument("--shot", type=_positive_int, action="append", default=[], metavar="F", help="save both screens at batch frame F (repeatable)")
    run.add_argument("--state", type=Path, metavar="P", help="boot from this savestate")
    run.add_argument("--save", type=Path, metavar="P", help="save a state here after the run")
    run.add_argument("--leave-links-out", action="store_true",
                     help="with --save: keep the --sd-link files out of the state; the guest then never gets the source "
                          "file itself (USING)")
    run.add_argument("--fixed-ids", action="store_true",
                     help="the same console ids and wireless address in every working folder (not with --state)")
    run.add_argument("--json", action="store_true", help="print one JSON object instead of the summary")
    run.add_argument("--workdir", type=Path, metavar="DIR", help="the working folder (default: a new temporary one, kept)")
    run.add_argument("--sd-seed", type=Path, metavar="DIR", help="a folder copied onto the emulated SD card")
    run.add_argument("--elf", type=Path, metavar="PATH", help="the app's ELF, for symbol names in --watch and for --free-memory (default: APP when it is an .elf)")
    run.add_argument("--watch", action="append", default=[], metavar="TARGET:WORDS",
                     help="read WORDS u32 words at TARGET (0x hex or decimal address, or NAME[+OFFSET] from the ELF) after "
                          "every --watch-every frames; repeatable, at most 32; our core only")
    run.add_argument("--watch-every", type=_bounded(100000), default=1, metavar="N",
                     help="read the --watch entries after every N-th frame (1..100000, default 1)")
    run.add_argument("--cheats", type=Path, metavar="FILE", help="a Gateway cheat file placed for this app (USING 14a)")
    run.add_argument("--keyboard-text", metavar="TEXT", help="the text the software keyboard returns, 1 to 10 characters (not with --state)")
    run.add_argument("--keyboard-answer", action="append", default=[], metavar="TEXT",
                     help="the answer to the next software keyboard the app opens, its OK pressed; repeatable (USING)")
    run.add_argument("--set", dest="set_", action="append", default=[], metavar="FRAME:KEY=VALUE",
                     help="set a control so that batch frame FRAME is the first to see it; KEY: lid, battery, charging, "
                          "adapter, power, slider, steps, mute, cheat:NAME, freeze:TARGET, textures, calls, draws, net, app, answer:TEXT, keyboard, sd-fault (USING); repeatable")
    run.add_argument("--calls", nargs="?", const=True, choices=("services",),
                     help="log the calls the app makes to the system (services: service requests only); the last ones go to "
                          "calls.txt in the work folder. It hides nothing: read it before you share it")
    run.add_argument("--record", type=Path, metavar="FILE",
                     help="record the screens and sound of the run (.mp4 .mkv .mov .webm need ffmpeg; .png needs none)")
    add_boot_flags(run)
    run.add_argument("--count-pictures", action="store_true",
                     help="say at the end how many new pictures each screen showed and the longest still one (USING 9)")
    run.add_argument("--starved", type=_seconds, nargs="?", const=_starved.SECONDS, metavar="SECONDS",
                     help="warn about a thread of the app that is ready to run and gets no time for SECONDS of the "
                          "console (default 2; USING 12ze; core lazpy.17)")
    run.add_argument("--free-memory", action="store_true",
                     help="say at the end whether the app's heap or linear memory keeps rising over the run; needs the "
                          "app's ELF (--elf). A text only: it never changes the exit code (USING 12zf)")
    run.add_argument("--motion", action="store_true",
                     help="let the guest read the script's accel and gyro fields (citra_enable_motion=enabled; USING 6b)")
    run.add_argument("--model", choices=("old", "new"), help="the console: an Old or a New 3DS (Emulator(model=))")
    run.add_argument("--speedup", action="store_true",
                     help="the fast mode of a New 3DS, for an app that asks for it (Emulator(speedup=True))")
    run.add_argument("--strict", action="store_true",
                     help="refuse what a console refuses, as far as USING 10d lists (Emulator(strict=True))")
    run.add_argument("--align-stop", action="store_true",
                     help="end the app with a data abort at a 64-bit atomic not divisible by 8 (USING 10f; core lazpy.16)")
    run.add_argument("--times", metavar="NAMES",
                     help=f"take a console's time for {TIMES_HELP} (Emulator(times=))")
    run.add_argument("--stereo", action="store_true",
                     help="render both eyes (side-by-side-full, factor 2): each --shot also saves <prefix>_right.png; touch is accepted in left-eye coordinates (USING 9)")
    run.add_argument("--mic", type=Path, metavar="FILE",
                     help="a WAV the guest hears as the microphone (8 or 16 bit PCM, mono or stereo, 8-192 kHz, at most 87 s at 48 kHz; USING 12c)")
    run.add_argument("--camera", action="append", default=[], metavar="[WHICH=]FILE",
                     help=f"a PNG the guest's cameras show from the start; WHICH is one of {', '.join(WHICH)} (default all); "
                          "repeatable, one per lens; our core only (USING 12e)")
    run.add_argument("--camera-at", action="append", default=[], metavar="FRAME:[WHICH=]FILE|none",
                     help="change the picture before batch frame FRAME, none is black; repeatable, in frame order")
    run.add_argument("--nfc", type=Path, metavar="FILE",
                     help="a plain NFC tag file on the reader from the start; the file is only read; our core only (USING 12f)")
    run.add_argument("--nfc-at", action="append", default=[], metavar="FRAME:FILE|none",
                     help="put a tag on the reader before batch frame FRAME, none takes it off; repeatable, in frame order")
    run.add_argument("--nfc-out", type=Path, metavar="FILE",
                     help="after the run write the 540 bytes of the tag on the reader here (no tag: no file, a line on stderr)")
    run.add_argument("--break", dest="break_", action="append", default=[], metavar="ADDR|SYM",
                     help="stop at this code address (0x hex, decimal, or NAME[+OFFSET] from the ELF); repeatable, at most 64; "
                          "our core only, JIT only (USING 12d)")
    run.add_argument("--watchpoint", action="append", default=[], metavar="TARGET[:LEN][:r|w|rw]",
                     help="stop on an access to LEN bytes (1..4096, default 4) at TARGET, kind r, w or rw (default w); "
                          "repeatable, at most 16; not --watch, which samples memory (USING 12d)")
    run.add_argument("--home", action="store_true",
                     help="let the script press HOME (Emulator(home=True); USING 4); --home hold: HOME suspends the program "
                          "until --set FRAME:app=resume or app=close (core lazpy.10)")
    run.add_argument("--home-hold", dest="home", action="store_const", const="hold", help=argparse.SUPPRESS)
    run.add_argument("--installed", action="append", default=[], type=Path, metavar="FILE",
                     help="a .cia put in the emulated SD before the boot, for programs that jump to it; needs --home "
                          "(Emulator(installed=); repeatable)")
    run.add_argument("--exact-watch", action="store_true",
                     help="a watch stop reports the accessing instruction as pc (pc_exact; USING 12d)")
    run.add_argument("--domains", action="store_true",
                     help="after the run, list the guest's memory domains (name, base, size; our core only)")
    run.add_argument("--timeout", type=float, metavar="S", help="no-progress limit in seconds (default 30)")
    run.add_argument("--exact-inputs", action="store_true", help="apply each input on its own frame (our core only)")
    run.add_argument("--stop-on-fault", action="store_true",
                     help="stop at the first unmapped CPU access and exit 11 (our core only)")
    run.add_argument("--sd-file", action="append", default=[], metavar="SRC=REL",
                     help="copy SRC to SD path REL, replacing the seed's file (repeatable)")
    run.add_argument("--sd-link", action="append", default=[], metavar="SRC=REL",
                     help="clone or hard-link SRC to SD path REL (repeatable)")
    from . import _compare_cli, _cover, _fetch, _hunt_cli, _hot_cli, _library_cli, _smooth_cli, _sound_cli, _speed_cli, live
    _fetch.add_parser(sub)
    live.add_parser(sub)
    _library_cli.add_parser(sub)
    _hunt_cli.add_parser(sub)
    _compare_cli.add_parser(sub)
    _speed_cli.add_parser(sub)
    _hot_cli.add_parser(sub)
    _cover.add_parser(sub)
    _smooth_cli.add_parser(sub)
    _sound_cli.add_parser(sub)
    sub.add_parser("stick", add_help=False,         # its words go to _stickrec.main (see main)
                   help="turn a recording of a real stick into a path or inputs (USING 12za)")
    sub.add_parser("guide", help="print the guide for agents (libazahar/data/AGENTS.md)")
    return parser


GUIDE = Path(__file__).with_name("data") / "AGENTS.md"


def command_guide() -> int:
    """``guide``: print the agent guide that ships with the package; a missing file is said plainly (exit 2)."""
    try:
        text = GUIDE.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error ArgumentError: the agent guide is not in this install: {GUIDE} cannot be read "
              f"({exc.strerror or exc})", file=sys.stderr)
        return 2
    sys.stdout.write(text)
    return 0


def _parse_live(words: List[str]) -> Any:
    """Parse a ``live`` command line; a usage error prints one JSON object (``--plain``: lines) and returns 2 (m5)."""
    import contextlib
    import io
    from . import live
    captured = io.StringIO()
    try:
        with contextlib.redirect_stderr(captured):
            return build_parser().parse_args(words)
    except SystemExit as stop:
        if stop.code in (0, None):
            raise
        print(live.usage_error_reply(captured.getvalue(), "--plain" in words))
        return 2


def _home_words(words: List[str]) -> List[str]:
    """``--home hold`` and ``--home=hold`` as the one flag ``--home-hold``: ``--home`` itself takes no value."""
    out: List[str] = []
    for at, word in enumerate(words):
        if word == "--":
            return out + words[at:]
        if word == "hold" and out and out[-1] == "--home":
            out[-1] = "--home-hold"
        else:
            out.append("--home-hold" if word == "--home=hold" else word)
    return out


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the command line; returns the exit code."""
    words = _home_words(list(sys.argv[1:] if argv is None else argv))
    if words[:1] == ["stick"]:
        from . import _stickrec
        return _stickrec.main(words[1:])
    if words[:1] == ["live"]:
        args = _parse_live(words)
        if isinstance(args, int):
            return args
    else:
        args = build_parser().parse_args(words)
    if args.command == "guide":
        return command_guide()
    if args.command == "live":
        from . import live
        return live.command_live(args)
    if args.command == "states":
        from . import _library_cli
        return _library_cli.command_states(args)
    if args.command == "compare":
        from . import _compare_cli
        return _compare_cli.command_compare(args)
    if args.command == "reached":
        from . import _cover
        return _cover.command_reached(args)
    if args.command == "smooth":
        from . import _smooth_cli
        return _smooth_cli.command_smooth(args)
    if args.command == "sound":
        from . import _sound_cli
        return _sound_cli.command_sound(args)
    if args.command == "speed":
        from . import _speed_cli
        return _speed_cli.command_speed(args)
    if args.command == "hot":
        from . import _hot_cli
        return _hot_cli.command_hot(args)
    if args.command == "hunt":
        from . import _hunt_cli
        return _hunt_cli.command_hunt(args)
    if args.command == "fetch":
        from . import _fetch
        return _fetch.command_fetch(args)
    if args.command == "info":
        return command_info(args)
    if args.command == "make-test-tag":
        return command_make_test_tag(args)
    return command_doctor(args) if args.command == "doctor" else command_run(args)
