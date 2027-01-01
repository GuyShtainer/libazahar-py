"""The live-session holder (docs/plans/phase-10.md D1, D5, D8-D11, D14, D15): one plain Python process that owns one
``Emulator`` and answers requests on a socket until it ends. It loads no native code itself; its worker does.

``main(session_dir)`` is what ``_live_spawn`` starts. ``serve(session_dir, emu_factory)`` is the same with a stand-in
emulator for the tests. Every end goes through ``Holder._end``, which keeps the D9 order: ``end.json`` first, then the
pending reply, the emulator, the socket, the live slot, the slim-down, and ``holder.lock`` last.
"""
from __future__ import annotations

import base64
import dataclasses
import faulthandler
import fnmatch
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import stat
import sys
import threading
import time
import traceback
from array import array
from multiprocessing.connection import (AuthenticationError, Connection, Listener, answer_challenge,
                                        deliver_challenge)
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import _abi, _calls, _freeze, _keyboard, _sdfault, _settings, _slots, _split
from ._atomics import line_of
from ._callstop import parse_call
from . import elf as _elf
from ._links import left_out
from ._live_sd import SdReport, check_rel, copy_out, guard, populate
from ._live_proto import (CAMERA_DIR, LAST_FAILED_MARK, LAST_REFUSED, LIVE_PROTOCOL, NFC_DIR, SEARCH_SHOW, copy_name,
                          core_flags)
from ._live_recipe import cut_entries, kept_values
from ._live_steps import MAX_FRAMES, Compiled, _held_by, compile_steps
from ._smooth import Result as SmoothResult
from ._stick import short_steps
from ._picture_in import camera_ids
from ._rewind import Rewind
from .emulator import Emulator, sd_folder
from .results import Place
from .errors import (ArgumentError, BootError, GuestError, GuestMemoryError, HostError, HostTimeout, KeyboardError, LibAzaharError,
                     NeedsLazpyCore, SlotTimeout, StateError, newest_shots)
from ._thumb import Thumb
from ._hooks import _every
from ._pictures import ScreenIs
from ._wait import looking, parse_value, value_type, var_condition
from .inputs import Buttons, Circle, CStick, Held, Motion, Touch, fold, _TouchUp
from ._client import tail_lines
from ._wav import write_wav

__all__ = ["main", "serve", "Holder", "EXIT_OF_REASON"]

HOLDER_LOCK_TRIES = 50
HOLDER_LOCK_SLEEP_S = 0.02
CLIENT_WAIT_S = 5.0                         # m1: the authkey challenge and the first request each get this long


def client_wait_s() -> float:
    """``CLIENT_WAIT_S``; the test seam ``LAZ_LIVE_CLIENT_WAIT_S`` counts only with ``LAZ_LIVE_TESTING=1``."""
    env = os.environ.get("LAZ_LIVE_CLIENT_WAIT_S")
    return float(env) if env and os.environ.get("LAZ_LIVE_TESTING") == "1" else CLIENT_WAIT_S
LOG_LINES = 40
SYMBOLS_SHOW = 50            # the most symbols one ``live symbols`` lists
WHERE_FRAMES = 16            # the most frames of a backtrace ``live where`` shows per thread
KEPT_REASONS = ("fault", "exited", "guest-error", "crashed")      # ``--keep``: these leave the session up; a timeout ends it
KEPT_OPS = ("status", "reboot", "load_state", "stop")             # what a session whose program ended accepts
APP_STOPS = {"app_ended": 10, "app_crashed": 11}     # a --stay run's two ends and the exit code of each
EVENTS_KEPT = 200
CLOSE_FRAMES = 600
RESET_STATE = "none (a boot after a reset)"
REBOOT_STATE = "none (a boot after a reboot)"
SOCKET_PATH_LIMIT = 100                     # sun_path is 104 bytes on macOS
EXIT_OF_REASON = {"stopped": 0, "idle": 0, "alone": 0, "exited": 10, "fault": 11, "guest-error": 11, "timeout": 12,
                  "boot-timeout": 12, "crashed": 13, "cap": 13, "slot-timeout": 13, "sd-link-modified": 13,
                  "console": 13, "boot-failed": 3, "bad-argument": 2}
RESET_CAVEAT = ("this segment starts at a reset: the replay is a fresh boot with the SD card the reset copied, so it "
                "matches only where a reset equals a boot from that SD")
FREEZE_CAVEAT = ("a freeze is carried over a reset or load-state: its address must be mapped at frame 1 of the replay, "
                 "else the replay stops with an error")
STEMS_CAVEAT = "stems ran here: what its passes wrote to the SD card stays, and the replay does not run them"
MOTION_FIELDS = ("accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z")
# what a --past session adds to its recipe
PAST_CAVEAT = ("each rewind point of this session was loaded as soon as it was saved; a replay without --past "
               "saves none, so sound data and the last bytes made from it may differ")
GYRO_CAVEAT = ("the gyro replays only roughly (the core scales it by wall-clock frame time): compare gyro lines by sign, "
               "accel lines exactly (USING section 6b)")
FIXED_INPUT_CAVEAT = ("the console ID, MAC and random bytes differ in a fresh folder, so a replay can differ "
                      "(USING section 10a)")


def _file_sha256(path: Any) -> str:
    """The sha256 of a file, read in 1 MiB chunks."""
    sha = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


def _log(text: str) -> None:
    """Print one line to ``holder.log``; a print that fails (a closed or full log) never ends a call or an end."""
    try:
        print(text, flush=True)
    except Exception:
        pass


def _encode(reply: Dict[str, Any]) -> bytes:
    """The bytes of one reply on the wire (D7); one place, so a failure to build them can be answered with a short reply."""
    return json.dumps(reply, ensure_ascii=True).encode("ascii")


def _write_json(path: Path, data: Any) -> None:
    """Write ``data`` as JSON (ASCII only) through a temporary file, so a reader never sees half of it."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=True), encoding="ascii")
    os.replace(tmp, path)


PIPE_PREFIX = "\\\\.\\pipe\\"


def socket_address(session_dir: Path) -> str:
    """The control address. Windows (D2): a named pipe ``\\\\.\\pipe\\libazahar-live-<NAME>-<16 hex>``, the hex random so
    the hex only makes the name hard to guess (any local
    account can still connect: the authkey challenge, with a deadline, is the guard). POSIX: the AF_UNIX path ``<session>/ctl.sock``, or
    ``$TMPDIR/laz-<sha8 of the session path>.sock`` when that would be over 100 bytes."""
    if sys.platform == "win32":
        return f"{PIPE_PREFIX}libazahar-live-{session_dir.name}-{secrets.token_hex(8)}"
    path = session_dir / "ctl.sock"
    if len(os.fsencode(str(path))) <= SOCKET_PATH_LIMIT:
        return str(path)
    tag = hashlib.sha256(os.fsencode(str(session_dir))).hexdigest()[:8]
    import tempfile
    return str(Path(tempfile.gettempdir()) / f"laz-{tag}.sock")


def _core_n(version: str) -> int:
    """N of a ``...-lazpy.N`` core version, else 0."""
    head, sep, tail = version.rpartition("-lazpy.")
    return int(tail) if sep and tail.isdigit() else 0


_STOP_FIELDS = ("reason", "addr", "value", "size", "pc", "pc_exact", "tid")


def _frame_text(frame: Any, table: Any) -> str:
    """One backtrace frame as one short line; ``?`` marks a guessed one."""
    text = f"0x{frame.pc:08x} {frame.function or _elf.function_at(table, frame.pc) or '-'}"
    if frame.file:
        text += f" ({frame.file.rsplit('/', 1)[-1]}:{frame.line})"
    return text + (" ?" if frame.guessed else "")


def _stop_dict(stop: Any) -> Optional[Dict[str, Any]]:
    """A StopInfo (lane P) as the plain dict of a reply and of ``status``; None when there is no stop."""
    if stop is None:
        return None
    return {name: getattr(stop, name) for name in _STOP_FIELDS}


def _item_kwargs(item: Any) -> Dict[str, Any]:
    """``Emulator.set_input`` keyword for one trailing item."""
    if isinstance(item, (Touch, _TouchUp)):
        return {"touch": item}
    if isinstance(item, Circle):
        return {"circle": item}
    if isinstance(item, CStick):
        return {"cstick": item}
    if isinstance(item, Motion):
        return {"motion": item}
    return {"buttons": item}


def _length(spans: Sequence[Tuple[int, int]]) -> int:
    """The frames in ``(first, last)`` spans."""
    return sum(last - first + 1 for first, last in spans)


def _open_frame(result: Any) -> int:
    """1 when ``result`` (None when the run raised) is a debug stop that left the frame after its last whole one open
    (``RunResult.frame_open``, the host's own word): that frame's input records are in the guest although it did not
    finish; else 0."""
    return getattr(result, "frame_open", 0)


LENSES = {camera_ids(which)[0]: which for which in ("outer_right", "inner", "outer_left")}     # lens id -> its own name


RECIPE_LINE = 511       # the bytes of a line a replay reads (azhost, and _cli.MAX_SCRIPT_LINE)


class Recipe:
    """The input script of one segment (D11): header comments, ``# do`` comments and one record per change (7 fields, 9 when the C-stick is or was off centre, 15 from the first off-neutral motion on)."""

    def __init__(self, path: Path, header: List[str], base: int) -> None:
        self.path = path
        self.header = header
        self.base = base                                    # frame_total at the segment's frame 0
        self.entries: List[Tuple[Any, ...]] = []            # ("c", text) or ("r", frame, held)
        self.last: Optional[Held] = None

    def comments(self) -> List[str]:
        """The header and comment lines as the file holds them, in order."""
        return self.header + [f"# {entry[1]}" for entry in self.entries if entry[0] == "c"]

    def comment(self, text: str) -> None:
        """Add a ``# do`` comment; it reaches the file with the next ``flush`` (D7: a failed flush keeps the entries).
        A replay refuses a recipe line over 511 bytes, so a longer one is cut
        between two characters and ends in ``...``."""
        data = text.encode("utf-8")
        most = RECIPE_LINE - len("# ")
        if len(data) > most:
            text = data[:most - len("...")].decode("utf-8", "ignore") + "..."
        self.entries.append(("c", text))

    def record(self, frame: int, held: Held, force: bool = False) -> None:
        """Note the whole held state at session frame ``frame``; nothing is written when it did not change."""
        index = len(self.entries) - 1
        while index >= 0 and self.entries[index][0] == "c":  # a ``# do`` comment between two records on one frame (M2)
            index -= 1
        if index >= 0 and self.entries[index][1] == frame:
            del self.entries[index]                          # the later state on one frame wins
            self.last = self._previous()
        if force or held != (self.last if self.last is not None else Held()):
            self.entries.append(("r", frame, held))
            self.last = held

    def _previous(self) -> Optional[Held]:
        for entry in reversed(self.entries):
            if entry[0] == "r":
                return entry[2]
        return None

    def flush(self) -> None:
        lines = list(self.header)
        wide = False                                        # the record after an off-centre C-stick is 9 fields too, so it centres
        moved = False                                       # from the first off-neutral motion every record has 15 fields:
        neutral = Held()                                    # a short record keeps motion in Python but resets it in the C reader
        for entry in self.entries:
            if entry[0] == "c":
                lines.append(f"# {entry[1]}")
            else:
                held = entry[2]
                off = bool(held.cstick_x or held.cstick_y)
                moved = moved or any(getattr(held, name) != getattr(neutral, name) for name in MOTION_FIELDS)
                lines.append(" ".join(str(v) for v in held.as_record(entry[1])[:15 if moved else 9 if off or wide else 7]))
                wide = off
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)


def _jsonable(value: Any) -> Any:
    """A value of ``emu.vars`` as JSON holds it: text for bytes and for a float that is no number."""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


class _Parts(_split.Cutter):
    """With ``--rewind``: which frames each part of a run ran. A frame no part has was drained by a rewind point."""

    def __init__(self) -> None:
        self.seen: List[Tuple[int, int]] = []               # (first absolute frame, frames)

    def part_done(self, part: _split.Part) -> None:
        if part.frames:
            self.seen.append((part.first, part.frames))


class Holder:
    """One live session: boot, serve requests, end."""

    def __init__(self, session_dir: Path, emu_factory: Callable[..., Any]) -> None:
        self.dir = Path(session_dir)
        self.session: Dict[str, Any] = json.loads((self.dir / "session.json").read_text(encoding="utf-8"))
        self.name: str = self.session["name"]
        self.factory = emu_factory
        self.authkey = (self.dir / "authkey").read_bytes()
        self.live_root = Path(self.session["live_root"])
        self.began = time.time()
        self.emu: Any = None
        self.listener: Optional[Listener] = None
        self.address = ""
        self.lock: Optional[_slots.Slot] = None
        self.slot: Optional[Tuple[int, int, Path]] = None
        self.sd_report: Optional[SdReport] = None
        self.state_left_out: set = set()                    # only with leave_links_out: the places --state left out
        self.exact = False
        self.fault_on = False
        self.core = ""
        self.held = Held()
        self.thumbed = False                                # a thumb has been on: the recipe follows what was SENT
        self.thumb_name: Optional[str] = None
        self.have_frame = False
        self.stale = False
        self.at_entry = True                                # no frame has run since the program started
        self.events: List[Dict[str, Any]] = []              # app events (core lazpy.10), the newest EVENTS_KEPT
        self.events_dropped = 0
        self.seq = 0
        self.stopped: Optional[Dict[str, Any]] = None       # the debug stop the session sits at (protocol 6), else None
        self.segment = 0
        self.recipe: Optional[Recipe] = None
        self.host_off = 0
        self.sd_off = 0
        self.last_total = 0
        self.ended = False
        self.pending: List[Any] = []                        # trailing releases not yet sent: they go in at frame 1 of the next run
        self.recipe_failed = False                          # the last recipe flush failed (D7): replies say so until one works
        self.last_json_failed = False                       # the last write of last.json failed: ``last`` refuses until one works
        self.recipe_incomplete: List[int] = []              # segments whose file lacks entries (the flush before a new segment failed)
        self.base_total = 0
        self.keep = False
        self.end_req: Optional[Tuple[str, Dict[str, Any]]] = None
        self.dead: Optional[str] = None                     # ``--keep``: why the program ended; the session lives on
        self.injection: Any = None                          # the active ``live inject``, for its undo
        self.serve_lock = threading.Lock()
        self.pictures: Dict[int, str] = {}                  # lens id -> "PATH sha256=HEX" of the picture it shows now
        self._table: Optional[Dict[str, Any]] = None       # the ELF's symbols, read at the first peek
        self.results: Any = None                            # the last ``search``'s SearchResults, kept for ``narrow``
        self.recording: Any = None                          # the film of ``record``, until it is stopped
        self.smoothing: Any = None                          # the running look of ``smooth``, until it is stopped
        self.parts: Optional[_Parts] = None                 # only with --rewind
        # of each ``do`` that left a release to the next run: (its first frame, its last run frame, its last frame,
        # the trailing items, the held input after them), so that ``back`` can put the release back
        self.releases: List[Tuple[int, int, int, Tuple[Any, ...], Held]] = []
        self.idle_since = time.monotonic()

    # ---- boot ----
    def run(self) -> int:
        """Boot and serve; returns the process exit code."""
        if not self._take_holder_lock():
            _log(f"holder: {self.dir} is held by another holder")
            return 1
        try:
            self._boot()
        except BaseException as exc:                         # any boot failure is an end with a reason
            reason, extra = self._boot_reason(exc)
            old_core = isinstance(exc, ArgumentError) and "needs core lazpy.10" in str(exc)    # said plainly, no trace
            _log(f"holder: {exc}" if old_core else traceback.format_exc())   # first, so the end record's holder_log_tail shows the error's own line
            self._end(reason, error=f"{type(exc).__name__}: {exc}", **extra)
            return 0
        try:
            threading.Thread(target=self._watch, daemon=True, name="live-watchdog").start()
            self._loop()
        except Exception as exc:                             # an error outside a call (a thread that cannot start): end with a reason
            _log(traceback.format_exc())
            self._end("crashed", error=f"{type(exc).__name__}: {exc}")
        return 0

    def _take_holder_lock(self) -> bool:
        for _ in range(HOLDER_LOCK_TRIES):
            self.lock = _slots.try_lock(self.dir / "holder.lock")
            if self.lock is not None:
                return True
            time.sleep(HOLDER_LOCK_SLEEP_S)
        return False

    @staticmethod
    def _boot_reason(exc: BaseException) -> Tuple[str, Dict[str, Any]]:
        if isinstance(exc, _Cap):
            return "cap", {}
        if isinstance(exc, _Console):
            return "console", {}
        if isinstance(exc, _SdLinkModified):
            return "sd-link-modified", {"files": exc.files}
        if isinstance(exc, SlotTimeout):
            return "slot-timeout", {}
        if isinstance(exc, HostTimeout):
            return "boot-timeout", {}
        if isinstance(exc, BootError):
            return "boot-failed", {}
        if isinstance(exc, ArgumentError):
            return "bad-argument", {}
        return "crashed", {}

    def _boot(self) -> None:
        cfg = self.session
        if sys.platform == "win32":
            import ctypes
            if ctypes.windll.kernel32.GetConsoleWindow():
                raise _Console("the holder has a console window")
        self._take_live_slot()
        os.environ["LAZ_SLOT_TIMEOUT"] = str(cfg["slot_wait"])
        sd = sd_folder(self.dir)
        seed = Path(cfg["sd_seed"]) if cfg.get("sd_seed") else None
        args = dict(sd_files=[(Path(s), r) for s, r in cfg["sd_files"]], sd_links=[(Path(s), r) for s, r in cfg["sd_links"]],
                    link_min=cfg["link_min"])
        state = cfg.get("state")
        own: list = []                                      # sd-link pairs that Emulator(sd_links=) places
        named = set() if state is None else left_out(Path(state))
        leave = bool(cfg.get("leave_links_out"))
        if leave:                                           # all of them: the guest never gets your own file
            own, args["sd_links"] = args["sd_links"], []
            self.state_left_out = named
        if state is None:
            self.sd_report = populate(sd, seed, **args)
        elif named and not leave:
            own = [pair for pair in args["sd_links"] if pair[1].casefold() in named]
            args["sd_links"] = [pair for pair in args["sd_links"] if pair[1].casefold() not in named]
        extra: Dict[str, Any] = {}                          # only what the session asked for: the factory's defaults stay
        if own:
            extra["sd_links"] = own
        if cfg.get("fixed_ids"):
            extra["fixed_ids"] = True
        if cfg.get("cheats"):
            extra["cheats"] = Path(cfg["cheats"])
        if cfg.get("keyboard_text") is not None:
            extra["keyboard_text"] = cfg["keyboard_text"]
        if cfg.get("motion"):
            extra["motion"] = True
        if cfg.get("stereo"):
            extra["stereo"] = True
        if cfg.get("model"):
            extra["model"] = cfg["model"]
        for key in ("speedup", "strict", "times", "align_stop"):
            if cfg.get(key):
                extra[key] = cfg[key]
        if cfg.get("mic"):
            extra["mic"] = Path(cfg["mic"])
        if cfg.get("home"):
            extra["home"] = "hold" if cfg["home"] == "hold" else True
        if cfg.get("stay"):
            extra["after_end"] = "stay"
        if cfg.get("net"):
            extra["net"] = cfg["net"]
        if cfg.get("app_memory"):
            extra["app_memory"] = cfg["app_memory"]
        if cfg.get("installed"):
            extra["installed"] = [Path(p) for p in cfg["installed"]]
        if cfg.get("exact_watch"):
            extra["exact_watch"] = True
        if cfg.get("camera"):
            extra["camera"] = {which: Path(path) for which, path in cfg["camera"]}
            for which, path in cfg["camera"]:
                self.pictures.update(dict.fromkeys(camera_ids(which), f"{path} sha256={_file_sha256(path)}"))
        if cfg.get("username") is not None:
            extra["username"] = cfg["username"]
        if cfg.get("birthday"):
            extra["birthday"] = tuple(cfg["birthday"])
        if cfg.get("patch"):
            extra["patch"] = Path(cfg["patch"])
        if cfg.get("mods"):
            extra["mods"] = Path(cfg["mods"])
        if cfg.get("rewind"):
            extra["rewind"] = Rewind(*cfg["rewind"], debug=bool(cfg.get("past")))
        try:
            self.emu = self.factory(cfg["app"], self.dir, sd_seed=None, state=state, elf=cfg.get("elf"),
                                    boot_timeout=float(cfg["boot_timeout"]), **extra)
        except NeedsLazpyCore as exc:                       # an old core: name the flags that were typed
            if core_flags(str(exc)) == str(exc):
                raise
            raise ArgumentError(core_flags(str(exc))) from None
        if state is not None:
            self.sd_report = populate(sd, seed, **args)
            if named or (leave and own):
                self.emu._replace_shadowed(seed, skip=[rel for _, rel in args["sd_files"]])
        changed = guard(self.sd_report) if self.sd_report is not None else []
        if changed:                                         # m4: a linked source changed while the SD was built
            raise _SdLinkModified(changed)
        if cfg.get("rewind"):
            self.parts = _Parts()
            _split.attach(self.emu, self.parts)
        stats = self.emu.stats()
        self.core = stats.core_version
        modern = _core_n(self.core) >= 3
        self.exact = modern and cfg.get("exact") is not False
        self.fault_on = modern and cfg.get("fault", "die") != "off"
        self.address = socket_address(self.dir)
        self.listener = self._listen()
        self.base_total = self.emu.frame_total
        self.at_entry = state is None
        self._new_segment(self.base_total, cfg.get("state"), first=True)
        self.host_off = self._size(self.dir / "host.log")
        self.sd_off = 0
        self.idle_since = time.monotonic()
        route = self.session.get("route", "posix-double-spawn")
        _write_json(self.dir / "holder.json", {"pid": os.getpid(), "address": self.address, "route": route,
                                               "started": self.began, "slot": self.slot[0] if self.slot else None,
                                               "worker_pid": getattr(self.emu, "pid", None)})
        ready = {"name": self.name, "pid": os.getpid(), "frame_total": self.base_total, "exact": self.exact,
                 "fault": self.fault_on, "protocol": LIVE_PROTOCOL, "core": self.core, "session": str(self.dir), "route": route,
                 "sd": self.sd_report.to_json() if self.sd_report else None,
                 "worker_pid": getattr(self.emu, "pid", None)}
        _write_json(self.dir / "ready.json", ready)
        self._touch_idle()

    def _take_live_slot(self) -> None:
        folder = self.live_root / "slots"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        found = _slots._try_round(folder, int(self.session["max"]))
        if found is None:
            raise _Cap(f"cap {self.session['max']} of {self.session['max']}")
        self.slot = found

    def _release_live_slot(self) -> None:
        """Close the live slot's handle the way ``_slots.Slot.release`` does: CloseHandle on win32, close elsewhere."""
        if self.slot is None:
            return
        _slots.Slot(self.slot[0], self.slot[1], self.slot[2], 0.0).release()

    def _listen(self) -> Listener:
        if sys.platform == "win32":
            return Listener(self.address, family="AF_PIPE", backlog=1)
        try:
            os.unlink(self.address)
        except FileNotFoundError:
            pass
        return Listener(self.address, family="AF_UNIX", backlog=1)       # the challenge is ours, with a deadline

    # ---- recipe ----
    def _watch_header(self) -> List[str]:
        """The recipe's ``# watch:`` lines: an entry whose BYTES are whole u32 words (up to ``run``'s 256) replays as
        ``run --watch TARGET:WORDS``; any other entry gets a caveat, because ``run`` reads whole words."""
        lines = []
        for entry in self.session.get("watch") or []:
            if entry["len"] % 4 == 0 and entry["len"] // 4 <= _abi.AZH_WATCH_MAX_WORDS:
                lines.append(f"# watch: {entry['target']}:{entry['len'] // 4}")
            else:
                lines.append(f"# caveat: --watch {entry['target']}:{entry['len']} is not replayed: run reads whole 4-byte "
                             f"words (1..{_abi.AZH_WATCH_MAX_WORDS}), and this entry is {entry['len']} bytes")
        return lines

    def _record_sent(self) -> None:
        """With a thumb the recipe holds what the emulator sent, not what was asked: take in its log."""
        log = getattr(self.emu, "_sent_log", None)
        if log and self.recipe is not None:
            for frame, held in log:
                self.recipe.record(frame - self.recipe.base, held)
            log.clear()

    def _new_segment(self, base: int, state: Optional[str], first: bool = False, reset_sd: Optional[Path] = None,
                     upto: int = sys.maxsize, cold: bool = False) -> None:
        """Start the next recipe file. ``reset_sd`` is the SD snapshot a reset took (D4): the segment replays as a boot
        from that SD, so its ``# reset-sd:`` line makes ``live recipe`` pass it as ``--sd-seed``. The values and freezes
        in force at frame ``upto`` of the old segment are written into the new one."""
        self._record_sent()
        if self.recipe is not None and not self._flush_recipe():
            self.recipe_incomplete.append(self.segment)      # the old file lacks entries for good: replies and the end record say which
        # the small controls and freezes stay over a load and a reset; the lid does not
        kept = [] if self.recipe is None else kept_values(self.recipe.comments(), upto, cold=cold)
        self.segment += 1
        self.releases = []
        cfg = self.session
        files, links = cfg["sd_files"], cfg["sd_links"]
        if cfg.get("leave_links_out"):      # replayed as copies (run --leave-links-out needs --save): not your own file
            files = files + [pair for pair in links if pair[1].casefold() not in self.state_left_out]
            links = [pair for pair in links if pair[1].casefold() in self.state_left_out]
        header = [f"# libazahar live recipe, session {self.name}, segment {self.segment}",
                  f"# app: {cfg['app']} sha256={_file_sha256(cfg['app'])}",
                  *([f"# elf: {cfg['elf']}"] if cfg.get("elf") else []),
                  f"# seed: {cfg.get('sd_seed') or 'none'}" + ("" if first else " (a replay of this segment drops --sd-seed)"),
                  *self._watch_header(),
                  *([f"# cheats: {cfg['cheats']}"] if cfg.get("cheats") else []),
                  *([f"# keyboard-text: {cfg['keyboard_text']}"] if cfg.get("keyboard_text") is not None else []),
                  *(["# stereo: on"] if cfg.get("stereo") else []),
                  # the emulator says which console it is, not the session: a state it began with decides it too
                  *(["# model: old"] if getattr(self.emu, "model", None) == "old" else []),
                  *(["# speedup: on"] if cfg.get("speedup") else []),
                  *(["# strict: on"] if cfg.get("strict") else []),
                  *(["# align-stop: on"] if cfg.get("align_stop") else []),
                  *([f"# times: {cfg['times']}"] if cfg.get("times") else []),
                  *([f"# mic: {cfg['mic']} sha256={_file_sha256(cfg['mic'])}"] if cfg.get("mic") else []),
                  *([f"# username: {cfg['username']}"] if cfg.get("username") is not None else []),
                  *(["# birthday: {:02d}-{:02d}".format(*cfg["birthday"])] if cfg.get("birthday") else []),
                  *([f"# patch: {cfg['patch']} sha256={_file_sha256(cfg['patch'])}"] if cfg.get("patch") else []),
                  *([f"# mods: {cfg['mods']} sha256={cfg['mods_sha256']}"] if cfg.get("mods") else []),
                  *[f"# camera: {LENSES[cam]}={text}" for cam, text in sorted(self.pictures.items())],
                  *(["# motion: on", f"# caveat: {GYRO_CAVEAT}"] if cfg.get("motion") else []),
                  *[f"# sd-file: {s}={r}" for s, r in files],
                  *[f"# sd-link: {s}={r}" for s, r in links],
                  *(["# fixed-ids: on"] if cfg.get("fixed_ids") else []),
                  *(["# after-end: stay"] if cfg.get("stay") or cfg.get("past") else []),
                  *([f"# caveat: {PAST_CAVEAT}"] if cfg.get("past") else []),
                  *(["# home: hold"] if cfg.get("home") == "hold" else []),
                  *([f"# net: {cfg['net']}"] if cfg.get("net") else []),
                  *([f"# app-memory: {cfg['app_memory']}"] if cfg.get("app_memory") else []),
                  *[f"# installed: {p} sha256={_file_sha256(p)}" for p in cfg.get("installed") or []],
                  *([f"# reset-sd: {reset_sd}"] if reset_sd is not None else []),
                  f"# state: {state or ((REBOOT_STATE if cold else RESET_STATE) if reset_sd is not None else 'none (a boot)')}",
                  f"# exact-inputs: {'on' if self.exact else 'off'}; stop-on-fault: {'on' if self.fault_on else 'off'}; "
                  f"core: {self.core}",
                  f"# caveat: {FIXED_INPUT_CAVEAT}",
                  *([f"# caveat: {RESET_CAVEAT}"] if reset_sd is not None and not cold else []),
                  *([f"# caveat: {FREEZE_CAVEAT}"] if any(pair.startswith("freeze:") for pair in kept) else []),
                  "# frame buttons touch_x touch_y touch_down circle_x circle_y [cstick_x cstick_y [accel_x accel_y accel_z "
                  "gyro_x gyro_y gyro_z]]"]
        self.recipe = Recipe(self.dir / f"recipe-{self.segment}.txt", header, base)
        if not first:
            sent = getattr(self.emu, "_sent", None)
            self.recipe.record(1, self.held if sent is None else sent, force=True)
        for pair in [*kept, *self._kept_in_the_emulator()]:
            self.recipe.comment(f"set-at: 1 {pair}")
        if first:
            self.recipe.flush()                             # a boot whose folder cannot be written fails here
        else:
            self._flush_recipe()                            # the guest is already loaded or reset: recipe_failed, not an end

    def _kept_in_the_emulator(self) -> List[str]:
        """The pairs that give a replay the keyboard answers still waiting and the SD fault in force: a load and a reset
        keep both, and how far each got is the emulator's to say."""
        pairs: List[str] = []
        if getattr(self.emu, "_used_keyboard", False):
            for text, code in self.emu._control("keyboard_waiting"):
                button = next(name for name, value in _keyboard.BUTTONS.items() if value == code)
                pairs.append(f"answer:{_settings.answer_name(text.decode('utf-8'))}={button}")
        if getattr(self.emu, "_used_sd", False):
            kind, left, code, failed = self.emu._control("sd_fault_state")
            if kind:
                name = next(name for name, value in _sdfault.KINDS.items() if value == kind)
                pairs.append(f"sd-fault={name}:{left}" + (f":{code:#x}" if code else "")
                             + (":failed" if failed else ""))
        return pairs

    def _session_frame(self) -> int:
        assert self.recipe is not None
        return self.emu.frame_total - self.recipe.base

    # ---- the loop ----
    def _loop(self) -> None:
        assert self.listener is not None
        while not self.ended:
            try:
                conn = self.listener.accept()
            except (EOFError, OSError, AuthenticationError):
                if self.ended:
                    return
                continue
            if not self._authenticate(conn):
                continue
            with self.serve_lock:
                if self.ended:
                    conn.close()
                    return
                try:
                    self._handle(conn)
                except Exception as exc:                    # anything else out of a call (D7): log it, end, answer the caller
                    _log(traceback.format_exc())
                    self._end("crashed", conn=conn, reply=self._error_reply(exc, 13),
                              error=f"{type(exc).__name__}: {exc}")
                finally:
                    self._touch_idle()

    def _touch_idle(self) -> None:
        """Restart the idle clock and write its wall-clock time to ``activity.json`` for ``live list`` (m9)."""
        self.idle_since = time.monotonic()
        try:
            _write_json(self.dir / "activity.json", {"t": time.time()})
        except Exception as exc:                            # a full disk must not end a call
            _log(f"holder: activity.json: {type(exc).__name__}: {exc}")

    def _authenticate(self, conn: Connection) -> bool:
        """The authkey challenge with a deadline (m1): a client that connects and says nothing is dropped, not waited for."""
        outcome: List[bool] = []

        def challenge() -> None:
            try:
                deliver_challenge(conn, self.authkey)
                answer_challenge(conn, self.authkey)
                outcome.append(True)
            except (AuthenticationError, EOFError, OSError):
                outcome.append(False)

        worker = threading.Thread(target=challenge, daemon=True)
        try:
            worker.start()
        except Exception as exc:                            # e.g. "can't start new thread": drop this connection, the holder lives
            _log(f"holder: connection dropped, its thread did not start: {type(exc).__name__}: {exc}")
            try:
                conn.close()
            except OSError:
                pass
            return False
        worker.join(client_wait_s())
        if worker.is_alive() or not outcome or not outcome[0]:
            try:
                conn.close()
            except OSError:
                pass
            return False
        return True

    def _watch(self) -> None:
        """The idle watchdog and the ALONE check (D10, D15): acts only when it can take ``serve_lock`` without waiting."""
        idle_s = self._idle_seconds()
        alone_file = os.environ.get("LAZ_LIVE_ALONE_FILE")
        if os.environ.get("LAZ_LIVE_ALONE_OK") == "1":      # the ALONE owner's own session (D15) is never ended
            alone_file = None
        alone_every = float(os.environ.get("LAZ_LIVE_ALONE_S", "30"))
        tick = min(5.0, max(idle_s / 4, 0.05)) if idle_s else 5.0
        tick = min(tick, alone_every) if alone_file else tick
        last_alone = time.monotonic()
        while not self.ended:
            time.sleep(tick)
            if not self.serve_lock.acquire(blocking=False):
                continue
            reason = None
            try:
                if self.ended:
                    return
                now = time.monotonic()
                if idle_s and now - self.idle_since >= idle_s:
                    reason = "idle"
                elif alone_file and now - last_alone >= alone_every:
                    last_alone = now
                    if os.path.exists(alone_file):
                        reason = "alone"
                if reason:
                    self._end_from_watchdog(reason)
            finally:
                self.serve_lock.release()
                if reason:
                    os._exit(0)

    def _end_from_watchdog(self, reason: str) -> None:
        """End the session for the watchdog; an ``_end`` that raises is logged and never keeps the serve lock (m3)."""
        try:
            self._end(reason)
        except Exception as exc:
            _log(f"holder: end for {reason} failed: {type(exc).__name__}: {exc}")
            self.ended = True
            if self.lock is not None:
                self._quietly("lock", self.lock.release)

    def _idle_seconds(self) -> float:
        env = os.environ.get("LAZ_LIVE_IDLE_S")
        if env:
            return float(env)
        return float(self.session.get("idle_min", 30)) * 60.0

    # ---- one request ----
    def _handle(self, conn: Connection) -> None:
        try:
            if not conn.poll(client_wait_s()):
                conn.close()
                return
            raw = conn.recv_bytes()
        except (EOFError, OSError):
            conn.close()
            return
        self.end_req = None
        try:
            request = json.loads(raw)
            op, args = request["op"], request.get("args") or {}
            if not isinstance(op, str) or not isinstance(args, dict):
                raise ValueError("bad request")
        except (ValueError, KeyError, TypeError):
            self._send(conn, self._error_reply(ArgumentError("malformed request"), 2))
            return
        try:
            reply = self._dispatch(op, args)
        except ArgumentError as exc:
            reply = self._error_reply(exc, 2)
        except (StateError, NeedsLazpyCore) as exc:
            reply = self._error_reply(exc, 13)
            if self.emu.closed:
                _log(traceback.format_exc())
                self.end_req = ("crashed", {"error": f"{type(exc).__name__}: {exc}"})
        except GuestError as exc:
            reply = self._error_reply(exc, 11)
            self.end_req = ("guest-error", {"error": str(exc)})
        except HostTimeout as exc:
            reply = self._error_reply(exc, 12)
            self.end_req = ("timeout", {"error": str(exc)})
        except KeyboardError as exc:                        # the app refused an answer: the session goes on
            reply = self._error_reply(exc, 11)
        except Exception as exc:                            # HostCrashed, HostError and anything else ends the session
            reply = self._error_reply(exc, 13)
            _log(traceback.format_exc())
            self.end_req = ("crashed", {"error": f"{type(exc).__name__}: {exc}"})
        if self.end_req is not None and self.session.get("keep_alive") and self.end_req[0] in KEPT_REASONS:
            self._keep_dead(reply)
        if self.recipe_failed:
            reply["recipe_failed"] = True
        if self.recipe_incomplete:
            reply["recipe_incomplete"] = list(self.recipe_incomplete)
        if self.end_req is not None:
            reason, fields = self.end_req
            self._end(reason, conn=conn, reply=reply, **fields)
            return
        if op in ("do", "shot", "save_state", "load_state", "reset", "reboot", "back", "stems", "past", "wait_until"):
            self._write_last(reply)
        self._send(conn, reply)

    def _keep_dead(self, reply: Dict[str, Any]) -> None:
        """``live start --keep``: the program ended; the reply is what an end would say plus ``kept``, and the session
        stays for ``status``, ``reboot``, ``load-state`` and ``stop``."""
        assert self.end_req is not None
        reason, fields = self.end_req
        self.end_req = None
        self.dead = reason
        try:
            self.last_total = self.emu.frame_total
        except Exception:                                   # a dead emulator may not say
            pass
        self._flush_recipe()
        self._quietly("recording", self._finish_recording)
        self._quietly("end record", lambda: reply.update(end=self._end_record(reason, self.last_total, fields)))
        reply["kept"] = True

    @staticmethod
    def _error_reply(exc: BaseException, code: int) -> Dict[str, Any]:
        return {"ok": False, "exit_code": code, "error": {"class": type(exc).__name__, "message": str(exc)}}

    def _write_last(self, reply: Dict[str, Any]) -> None:
        """Write ``last.json``. A failure is logged, the stale file is removed (so ``last`` never shows an older reply)
        and the reply says ``last_json_failed`` (D7)."""
        try:
            _write_json(self.dir / "last.json", reply)
            self.last_json_failed = False
            try:
                os.unlink(self.dir / LAST_FAILED_MARK)
            except OSError:
                pass
        except Exception as exc:
            _log(f"holder: last.json failed: {type(exc).__name__}: {exc}")
            self.last_json_failed = True                    # ``last`` refuses until a write works (a stale file may survive)
            try:
                (self.dir / LAST_FAILED_MARK).write_text("1")       # the client's own read of last.json looks for it
            except Exception as mark_exc:                    # also MemoryError: the call ran, so its reply must go out
                _log(f"holder: {LAST_FAILED_MARK} failed: {type(mark_exc).__name__}: {mark_exc}")
            reply["last_json_failed"] = True
            try:
                os.unlink(self.dir / "last.json")
            except OSError:
                pass

    @staticmethod
    def _short_reply(reply: Dict[str, Any]) -> Dict[str, Any]:
        """A reply that is small and always has ``error`` (so ``LiveSession.do`` raises it); for an end it keeps the reason."""
        error = reply.get("error")
        if not isinstance(error, dict):
            message = "the reply could not be built (out of memory?); see holder.log"
            if reply.get("ok"):
                message += ("; the call DID run (its inputs are in the guest and in the recipe): do not send it again, "
                            "ask for status or last")
            error = {"class": "HostError", "message": message}
        short: Dict[str, Any] = {"ok": False, "exit_code": reply.get("exit_code") or 13, "error": error}
        end = reply.get("end")
        if isinstance(end, dict):
            short["end"] = {"reason": end.get("reason"), "exit_code": end.get("exit_code")}
        return short

    @staticmethod
    def _send(conn: Connection, reply: Dict[str, Any]) -> bool:
        """Send one reply and close; True when it went out whole. If it cannot be encoded a short reply goes instead;
        once bytes are going out nothing else is sent (a second message could land inside the first)."""
        try:
            try:
                data = _encode(reply)
            except Exception as exc:
                _log(f"holder: reply not built: {type(exc).__name__}: {exc}")
                data = _encode(Holder._short_reply(reply))
            conn.send_bytes(data)
            return True
        except (BrokenPipeError, ConnectionError, EOFError, OSError):
            return False                                    # the caller went away; last.json has the reply
        except Exception as exc:                            # not even the short reply could be built
            _log(f"holder: reply not sent: {type(exc).__name__}: {exc}")
            return False
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _dispatch(self, op: str, args: Dict[str, Any]) -> Dict[str, Any]:
        handlers = {"do": self._do, "shot": self._shot, "save_state": self._save_state, "load_state": self._load_state,
                    "peek": self._peek, "domains": self._domains, "search": self._search, "reset": self._reset, "threads": self._threads,
                    "regs": self._regs, "step": self._step, "break": self._break, "watch": self._watchpoint,
                    "continue": self._continue, "camera": self._camera, "nfc": self._nfc, "copy_sd": self._copy_sd, "status": self._status, "last": self._last, "stop": self._stop}
        handlers.update(symbols=self._symbol_list, where=self._where, poke=self._poke, inject=self._inject,
                        reboot=self._reboot, events=self._events_op, resume=self._resume_app,
                        close_app=self._close_app, net=self._set_net_op, keyboard=self._keyboard_asked)
        handlers.update(set=self._set, record=self._record, smooth=self._smooth, backtrace=self._backtrace, back=self._back, past=self._past,
                        textures=self._textures, depth=self._depth, stems=self._stems,
                        calls=self._calls_op, draws=self._draws_op, thumb=self._thumb)
        handlers.update(var=self._var, wait_until=self._wait_until)
        if op not in handlers:
            raise ArgumentError(f"unknown op {op!r}")
        if self.dead is not None and op not in KEPT_OPS and not (op == "past" and self.session.get("past")
                                                                and not self.emu.closed):
            return {"ok": False, "exit_code": 13, "op": op, "session": self.name, "error": {
                "class": "StateError", "message": f"the program has ended ({self.dead}): use reboot, load-state or stop"}}
        try:
            return handlers[op](args)
        finally:
            if self.thumbed:                                # releases sent by set_input, and runs of other ops
                self._record_sent()
                self._flush_recipe()

    # ---- ops ----
    def _rename_pair(self, top: Path, bottom: Path, total: int, prefix: str, right: Optional[Path] = None) -> Dict[str, Any]:
        """Move a shot's PNGs to their final names; the reply gains ``right`` (a path) when the session is stereo."""
        shots = self.dir / "shots"
        new_top, new_bottom = shots / f"{prefix}-top.png", shots / f"{prefix}-bottom.png"
        os.replace(top, new_top)
        os.replace(bottom, new_bottom)
        reply = {"frame_total": total, "top": str(new_top), "bottom": str(new_bottom)}
        if right is not None:
            new_right = shots / f"{prefix}-right.png"
            os.replace(right, new_right)
            reply["right"] = str(new_right)
        return reply

    def _take_shot(self, number: Optional[int] = None) -> Dict[str, Any]:
        """A shot of the frame now, named for ``number`` (a new sequence number when None)."""
        total = self.emu.frame_total
        if number is None:
            self.seq += 1
            number = self.seq
        top, bottom, *right = self.emu.shot(self.dir / "shots" / f"tmp-{number:04d}")
        return self._rename_pair(top, bottom, total, f"do-{number:04d}-f{total:06d}", right[0] if right else None)

    def _no_picture(self) -> bool:
        """With --past a point is loaded as soon as it is saved, and a load leaves no picture until a frame has run:
        true when no frame has run since, also at a stop in the frame after the point."""
        rewinder = self.emu._rewind
        return bool(self.session.get("past")) and not self.emu.closed and rewinder is not None and rewinder.at_point()

    def _run_steps(self, text: str, auto_shot: bool, label: Optional[str] = None, audio: bool = False) -> Dict[str, Any]:
        """Compile and run one ``do`` and build its reply (D8). Raises what the emulator raises, except for a film that
        fails while the emulator lives: that is an exit 13 reply."""
        comp = compile_steps(text, held=self.held, auto_shot=auto_shot)
        if not self.session.get("home") and any(isinstance(item, Buttons) and int(item) & int(Buttons.HOME) for _, item in comp.items):
            raise ArgumentError("the home step needs a session started with --home: start the session with --home")
        if not self.session.get("motion") and any(isinstance(item, Motion) for _, item in comp.items):
            raise ArgumentError("the motion step needs a session started with --motion: the guest ignores it otherwise")
        if comp.shot_at_start and not self.have_frame:
            raise ArgumentError("no frame yet: run a do first")
        began = time.monotonic()
        start_s = self._session_frame()
        held_before = self.held
        shots: List[Dict[str, Any]] = []
        self.seq += 1
        number = self.seq
        if comp.shot_at_start:
            shots.append(self._take_shot(number))
        result = None
        ran = 0
        drains: List[Tuple[int, int]] = []
        film_error: Optional[HostError] = None
        refused: Optional[KeyboardError] = None
        if self.parts is not None:
            self.parts.seen.clear()
        try:
            if comp.frames:
                stop = {"stop_file": comp.until.file, "stop_text": comp.until.text} if comp.until else {}
                inputs = [(1, item) for item in self.pending] + list(comp.items)    # pending first: a later item on frame 1 wins
                result = self.emu.run(comp.frames, inputs=inputs, shots=list(comp.shots),
                                      exact_inputs=self.exact, stop_on_fault=self.fault_on, audio=audio, **stop)
                ran = result.frames
                self.pending = []                           # delivered, also when the run stopped early (the ``_held_by`` branch below)
        except KeyboardError as exc:                        # raised after the run is complete: its reply is a ``do``'s
            result, refused = exc.result, exc
            ran = result.frames
            self.pending = []
        except (GuestError, HostTimeout) as exc:
            ran = self._frames_before_error(exc, comp.frames, start_s)    # M1: the inputs that ran stay in the recipe
            if ran > 0:
                self.pending = []                           # the first frame ran with them
            raise
        except HostError as exc:
            if self.recording is None or self.emu.closed or exc is not self.recording._error:
                raise
            film_error = exc                                # the film failed, not the emulator
            if self.parts is not None:                      # frame_total may hold drain frames: count the parts
                ran = sum(count for _, count in self.parts.seen)
            else:
                ran = self._frames_before_error(exc, comp.frames, start_s)
            if ran > 0:
                self.pending = []
        finally:
            drains = self._drained(start_s, result, whole=result is not None or film_error is not None)
            self._after_run(ran, comp, held_before, start_s, label or text, number,
                            opened=_open_frame(result), drains=drains)
        if film_error is not None:
            return self._film_failed(film_error, comp, held_before, ran, number)
        frames = result.frames if result is not None else 0
        stopped = result.stopped_by if result is not None else "frames"
        if result is not None:
            for frame in sorted(result.shots):
                shot = result.shots[frame]
                shots.append(self._rename_pair(shot.top, shot.bottom, shot.frame_total,
                                               f"do-{number:04d}-f{shot.frame_total:06d}", shot.right))
        wav = self._save_wav(result, number) if audio and result is not None else None
        until_hit = comp.until is not None and stopped == "sd_text"     # an until that found its text is a whole do
        stop = _stop_dict(getattr(result, "stop", None)) if result is not None else None
        events = self._note_events(getattr(result, "events", ()))
        if stop is not None:
            self.stopped = stop                             # exit line 10b: the session sits here until continue or step
        complete = result is None or ((frames == comp.frames or until_hit) and stopped not in ("fault", "guest_exited"))
        if (until_hit or stop is not None or stopped in APP_STOPS or refused is not None) and frames < comp.frames:
            self.held = _held_by(held_before, [pair for pair in comp.items if pair[0] <= frames + _open_frame(result)])
            # the automatic last shot was past the stop: shoot where it stopped, unless no frame exists yet (the host refuses)
            if comp.shots and comp.shots[-1] > frames and (frames or self.have_frame) and not self._no_picture():
                shots.append(self._take_shot(number))
        elif complete:
            self._end_of_steps(comp)
        if frames:
            self.have_frame = not self._no_picture()
            self.at_entry = False
            self.stale = False
        total = result.frame_total if result is not None and self.emu.closed else self.emu.frame_total
        self.last_total = total
        lines, more = self._log_delta()
        reply = {"ok": True, "exit_code": 0, "op": "do", "session": self.name, "do": number, "frames": frames,
                 "frame_total": total, "stopped_by": stopped, "wall_s": round(time.monotonic() - began, 3),
                 "shots": shots, "log": lines, "log_more": more,
                 "recipe": {"segment": self.segment, "frames": [start_s + 1, start_s + frames + _length(drains)]},
                 "fault": None, "end": None}
        if audio:
            reply["audio"] = wav
        if events:
            reply["events"] = events
        crash = getattr(result, "crash", None)
        if crash is not None:
            row = {"exception": crash.exception, "pc": crash.pc, "lr": crash.lr, "tid": crash.thread,
                   "where": crash.where}                    # None: the core does not know it
            reply["crash"] = row if crash.pc is None else self._named(row)
        if stop is not None:
            reply["stop"] = self._named(dict(stop))
        if stopped == "fault" and result is not None and result.fault is not None:
            f = result.fault
            reply["fault"] = self._named({"addr": f.addr, "pc": f.pc, "kind": f.kind, "size": f.size, "frame": f.frame,
                                          "count": f.count})
            reply.update(ok=False, exit_code=11)
            if not self.emu.closed and not shots:
                try:
                    reply["shots"].append(self._take_shot())     # the frame it stopped on, kept in end.json
                except Exception as exc:                        # a dead worker must not hide the fault
                    _log(f"holder: no shot at the fault: {type(exc).__name__}: {exc}")
            self.end_req = ("fault", {"fault": reply["fault"]})
        elif stopped == "guest_exited":
            reply.update(ok=False, exit_code=10)
            self.end_req = ("exited", {"message": result.message if result is not None else ""})
        else:
            if stopped in APP_STOPS:                        # --stay: the program is over, the session is not
                reply.update(ok=False, exit_code=APP_STOPS[stopped])
            if refused is not None:
                reply.update(self._error_reply(refused, 11))
            self._guard_sd(reply)
        self._add_watch(reply)
        return reply

    def _note_events(self, events: Sequence[Any]) -> List[Dict[str, Any]]:
        """Keep the run's app events for ``live events``; returns them as reply rows."""
        rows = [{"frame": e.frame, "kind": e.kind, "title_id": f"{e.title_id:016x}", "name": e.name,
                 "detail": e.detail, "pc_hex": f"0x{e.pc:08x}", "tid": e.tid} for e in events]
        self.events += rows
        over = len(self.events) - EVENTS_KEPT
        if over > 0:
            del self.events[:over]
            self.events_dropped += over
        return rows

    def _end_of_steps(self, comp: Compiled) -> None:
        """What follows the last frame of a whole ``do``: its trailing releases and the held input."""
        if self.exact:
            self.pending.extend(comp.trailing)              # applied at the start of the next frame run: the guest sees N whole frames
        else:
            for item in comp.trailing:
                self.emu.set_input(**_item_kwargs(item))
        self.held = comp.held_after

    def _film_failed(self, exc: HostError, comp: Compiled, held_before: Held, ran: int, number: int) -> Dict[str, Any]:
        """Drop the film that failed in a ``do`` after ``ran`` frames; the exit 13 reply. The session lives."""
        try:
            self._finish_recording()
        except HostError as again:                          # a film says its failure once more when it is stopped
            _log(f"holder: film dropped: {again}")
        if ran == comp.frames:
            self._end_of_steps(comp)
        else:
            self.held = _held_by(held_before, [pair for pair in comp.items if pair[0] <= ran])
        if ran:
            self.have_frame = not self._no_picture()
            self.stale = False
        self.last_total = self.emu.frame_total
        lines, more = self._log_delta()
        reply = {**self._error_reply(exc, 13), "op": "do", "session": self.name, "do": number, "frames": ran,
                 "frame_total": self.last_total, "stopped_by": "film", "shots": [], "log": lines, "log_more": more,
                 "fault": None}
        self._guard_sd(reply)
        return reply

    def _add_watch(self, reply: Dict[str, Any]) -> None:
        """Add ``watch`` (the ``--watch`` rows, read after the batch's last frame) to a ``do`` reply that has frames to
        read from; when the emulator no longer answers, ``watch`` is left out and ``watch_note`` says why."""
        if not self.session.get("watch"):
            return
        try:
            if self.emu.closed:
                raise HostError("the emulator is closed")
            reply["watch"] = self._watch_rows()
        except (HostError, HostTimeout, StateError, NeedsLazpyCore, OSError) as exc:
            reply["watch_note"] = f"watch not read: {type(exc).__name__}: {exc}"

    def _symbols(self) -> Dict[str, Any]:
        """The symbol table of the session's ELF, read once; empty without ``--elf``."""
        if self._table is None:
            self._table = _elf.symbols(self.session["elf"]) if self.session.get("elf") else {}
        return self._table

    def _peek(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live peek``: ``len`` bytes at ``target`` (an address or a symbol of the session's ELF) as hex. An unmapped
        range is exit 2 (a bad argument) and the session lives; a symbol without ``--elf`` is exit 2 too."""
        target, length = args.get("target"), args.get("len")
        if not isinstance(target, str) or not target:
            raise ArgumentError("peek needs a target")
        if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= _elf.MAX_PEEK_BYTES:
            raise ArgumentError(f"peek LEN must be an integer 1..{_elf.MAX_PEEK_BYTES}")
        if not _elf.is_number(target) and not self.session.get("elf"):
            raise ArgumentError(f"{target} is a name: peek needs the session's --elf (live start ... --elf PATH)")
        addr = _elf.resolve(self._symbols(), target)
        if addr + length > 1 << 32:
            raise ArgumentError(f"0x{addr:08x}+{length} passes the end of the 4 GiB address space")
        try:
            data = self.emu.memory.read(addr, length)
        except GuestMemoryError as exc:
            return {**self._error_reply(exc, 2), "op": "peek", "session": self.name, "target": target, "addr": addr,
                    "len": length}
        return {"ok": True, "exit_code": 0, "op": "peek", "session": self.name, "target": target, "addr": addr,
                "len": length, "hex": data.hex()}

    def _domains(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live domains``: the mapped guest memory as named runs (``Memory.domains``; NeedsLazpyCore is exit 13)."""
        rows = [{"name": d.name, "base": d.base, "size": d.size} for d in self.emu.memory.domains()]
        return {"ok": True, "exit_code": 0, "op": "domains", "session": self.name, "frame_total": self.emu.frame_total,
                "domains": rows}

    def _search(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live search``: a new search (``value``, ``width``, ``domain``, ``limit``) replaces the kept results; ``narrow``
        (an op name, with ``value`` for ``equal``) keeps the addresses that pass. The holder keeps every address; the
        reply lists the first ``SEARCH_SHOW``."""
        value = args.get("value")
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            raise ArgumentError("search: value must be an integer")
        mode = args.get("narrow")
        if mode is not None:
            if self.results is None:
                raise ArgumentError("no search results: run live search VALUE first")
            if not isinstance(mode, str):
                raise ArgumentError("search: narrow must be an op name")
            self.results.narrow(mode, value)
        else:
            if value is None:
                raise ArgumentError("search needs a value (or narrow)")
            domain = args.get("domain")
            if domain is not None and not isinstance(domain, str) and not (
                    isinstance(domain, list) and all(isinstance(item, str) for item in domain)):
                raise ArgumentError("search: domain must be a name or a list of names")
            limit = args.get("limit", 10000)
            self.results = self.emu.memory.search(value, width=args.get("width"), domain=domain, limit=limit)
        found = self.results
        shown = found.addresses[:SEARCH_SHOW]
        return {"ok": True, "exit_code": 0, "op": "search", "session": self.name, "frame_total": self.emu.frame_total,
                "count": len(found), "addresses": shown, "values": found.values[:SEARCH_SHOW],
                "more": len(found) - len(shown), "width": found.width, "truncated": found.truncated,
                "bytes_scanned": found.bytes_scanned}

    def _watch_rows(self) -> List[Dict[str, Any]]:
        """The ``--watch`` entries read now: ``target``, ``addr``, ``len`` and ``hex`` (``error`` instead of ``hex`` for
        a range that cannot be read). A dead or silent emulator gives ``[]`` and the caller says so."""
        rows: List[Dict[str, Any]] = []
        for entry in self.session.get("watch") or []:
            row = {"target": entry["target"], "addr": entry["addr"], "len": entry["len"]}
            try:
                row["hex"] = self.emu.memory.read(entry["addr"], entry["len"]).hex()
            except GuestMemoryError as exc:
                row["error"] = str(exc)
            rows.append(row)
        return rows

    def _guard_sd(self, reply: Dict[str, Any]) -> None:
        """The sd-link guard (m4), once per op that ran frames or ends the session: a hard-linked source that changed
        turns ``reply`` into exit 13 and ends the session (a pending ``stop`` too, so its end record says why)."""
        if self.sd_report is None or (self.end_req is not None and self.end_req[0] != "stopped"):
            return
        changed = guard(self.sd_report)
        if changed:
            reply.update(ok=False, exit_code=13)
            reply["sd_link_modified"] = changed
            self.end_req = ("sd-link-modified", {"files": changed})

    def _frames_before_error(self, exc: BaseException, wanted: int, start_s: int) -> int:
        """The frames of a ``do`` that ran before ``exc``: the GuestError's own result, else what the emulator reached."""
        result = getattr(exc, "result", None)
        if result is not None and isinstance(getattr(result, "frames", None), int):
            return max(0, min(wanted, result.frames))
        try:
            return max(0, min(wanted, self._session_frame() - start_s))
        except Exception:                                   # a dead worker: nothing is known
            return 0

    def _drained(self, start_s: int, result: Any, whole: bool) -> List[Tuple[int, int]]:
        """The ``(first, last)`` session frames a rewind point drained in the run that began after ``start_s``: those
        before and between its parts, and with ``whole`` (the run came to its end) also after the last one."""
        if self.parts is None or not self.parts.seen:
            return []
        assert self.recipe is not None
        gaps: List[Tuple[int, int]] = []
        expected = start_s + 1
        for first, count in self.parts.seen:
            session = first - self.recipe.base
            if session > expected:
                gaps.append((expected, session - 1))
            expected = session + count
        if whole:
            end = (result.frame_total if self.emu.closed else self.emu.frame_total) - self.recipe.base
            if end >= expected:
                gaps.append((expected, end))
        return gaps

    def _after_run(self, frames: int, comp: Compiled, held_before: Held, start_s: int, text: str, number: int,
                   opened: int = 0, drains: Sequence[Tuple[int, int]] = ()) -> None:
        """The recipe's part of a ``do``: its comment and the records of the ``frames`` that ran (plus ``opened``: the
        frame 1 a debug stop left open, whose records are already in the guest). ``drains`` are the frames a rewind
        point ran in between: each gets a line, and what comes after it moves by its length."""
        assert self.recipe is not None
        shown = " ".join(short_steps(text).split())          # a path's values stay out of the comment
        last = start_s + frames + _length(drains)

        def at(run_frame: int) -> int:
            """The session frame of the run's frame ``run_frame``."""
            frame = start_s + run_frame
            for first, end in drains:
                if first <= frame:
                    frame += end - first + 1
            return frame

        self.recipe.comment(f"do {number} frames {start_s + 1}..{last}: {shown}")   # flushed at the end of this method
        for first, end in drains:
            self.recipe.comment(f"rewind point drain frames {first}..{end} not exact")
        records, _ = fold(list(comp.items), max(comp.frames, 1), held_before, home=bool(self.session.get("home"))) if comp.items else (array("i"), None)
        step = _abi.AZH_INPUT_INTS
        bent = getattr(self.emu, "thumb", None) is not None     # then the recipe is what was sent, not these
        if bent:
            lost, self.emu._unfolded = self.emu._unfolded, None
            if lost is not None:                            # the batch raised: its first frames ran all the same
                self.emu._log_sent(lost[0], lost[1], self.recipe.base + start_s + frames + opened - lost[1])
            self._record_sent()
            records = array("i")
        for index in range(0, len(records), step):
            frame = records[index]
            if frame <= frames + opened:
                self.recipe.record(at(frame), Held(*records[index + 1:index + step]))
        if frames == comp.frames and comp.trailing:
            if not bent:                                    # with a thumb the release is recorded when it is sent
                self.recipe.record(at(frames + 1), comp.held_after)
            self.releases.append((start_s + 1, at(frames), last, comp.trailing, comp.held_after))
        self._flush_recipe()

    def _flush_recipe(self) -> bool:
        """Write the recipe; a failure is logged and kept as ``recipe_failed`` (the entries stay, the next flush writes
        them), never raised (D7)."""
        if self.recipe is None:
            return True
        try:
            self.recipe.flush()
        except Exception as exc:
            _log(f"holder: recipe flush failed: {type(exc).__name__}: {exc}")
            self.recipe_failed = True
            return False
        self.recipe_failed = False
        return True

    def _flush_pending(self) -> None:
        """Send the pending releases now (``set_input``); called before anything but ``_run_steps`` runs guest frames or
        starts a segment (``_step`` never calls it: nothing changes input at a debug stop)."""
        pending, self.pending = self.pending, []
        for index, item in enumerate(pending):
            try:
                self.emu.set_input(**_item_kwargs(item))
            except BaseException:
                self.pending = pending[index:] + self.pending     # not sent: kept for the next try
                raise

    def _do(self, args: Dict[str, Any]) -> Dict[str, Any]:
        text = args.get("steps")
        if not isinstance(text, str):
            raise ArgumentError("do needs steps")
        self._refuse_while_stopped()
        return self._run_steps(text, auto_shot=not args.get("no_shot"), audio=bool(args.get("audio")))

    def _refuse_while_stopped(self) -> None:
        """Exit line 10b: nothing runs while the session sits at a debug stop; continue or step moves it on."""
        if self.stopped is not None:
            stop = self.stopped
            raise ArgumentError(f"the session is stopped at {stop['reason']} pc=0x{stop['pc']:08x}: continue or step first")

    def _target_addr(self, target: Any, what: str) -> int:
        """An address or a symbol of the session's ELF, as ``peek`` resolves it."""
        if not isinstance(target, str) or not target:
            raise ArgumentError(f"{what} needs a target")
        if not _elf.is_number(target) and not self.session.get("elf"):
            raise ArgumentError(f"{target} is a name: {what} needs the session's --elf (live start ... --elf PATH)")
        return _elf.resolve(self._symbols(), target)

    def _debug_reply(self, op: str, **fields: Any) -> Dict[str, Any]:
        return {"ok": True, "exit_code": 0, "op": op, "session": self.name, "frame_total": self.emu.frame_total, **fields}

    def _regs(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live regs``: the registers of thread ``tid`` (default: the stopped thread after a stop, else core 0's current)."""
        tid = args.get("tid")
        if tid is not None and (isinstance(tid, bool) or not isinstance(tid, int)):
            raise ArgumentError("regs: tid must be an integer")
        regs = self.emu.regs(tid)
        table, lr = self._names(), regs.r[14]
        return self._debug_reply("regs", pc_hex=f"0x{regs.pc:08x}", lr_hex=f"0x{lr:08x}",
                                 function=_elf.function_at(table, regs.pc), lr_function=_elf.function_at(table, lr),
                                 tid=regs.tid, pc=regs.pc, r=list(regs.r), cpsr=regs.cpsr, fpscr=regs.fpscr,
                                 fpexc=regs.fpexc, vfp=list(regs.vfp), stopped=self.stopped)

    def _step(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live step``: ``n`` guest instructions from the stop (Emulator.step); the result is the new stop."""
        count = args.get("n", 1)
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 10000:
            raise ArgumentError("step: n must be an integer 1..10000")
        info = self.emu.step(count)
        self.stopped = _stop_dict(info)
        return self._debug_reply("step", n=count, stop=self.stopped)

    def _break(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live break``: add, del, clear or list (``Emulator.breakpoints``, and ``call_stops`` with ``call``)."""
        mode, call = args.get("op"), args.get("call")
        points = self.emu.breakpoints
        if call is not None:
            if mode not in ("add", "del"):
                raise ArgumentError("break: call goes with add and del")
            wanted = parse_call(str(call))
            target = wanted.port or (wanted.number if wanted.kind == _abi.AZH_CALLSTOP_SVC else None)
            word = wanted.number if wanted.kind in (_abi.AZH_CALLSTOP_WORD, _abi.AZH_CALLSTOP_PORT_WORD) else None
            change = self.emu.call_stops.add if mode == "add" else self.emu.call_stops.remove
            change(target, word)
        elif mode == "add":
            points.add(self._target_addr(args.get("target"), "break"))
        elif mode == "del":
            points.remove(self._target_addr(args.get("target"), "break"))
        elif mode == "clear":
            points.clear()
            if len(getattr(self.emu, "call_stops", ())):
                self.emu.call_stops.clear()
        elif mode != "list":
            raise ArgumentError("break: op must be add, del, clear or list")
        return self._debug_reply("break", mode=mode, breakpoints=sorted(points), **self._stops_and_atomics())

    def _stops_and_atomics(self) -> Dict[str, Any]:
        """``call_stops`` (the filters) and ``atomics`` (the line about badly aligned 64-bit atomics), each only when
        there is something to say."""
        said: Dict[str, Any] = {}
        calls = [str(found) for found in getattr(self.emu, "call_stops", ())]
        if calls:
            said["call_stops"] = calls
        try:
            line = line_of(self.emu.atomics(), bool(self.session.get("align_stop")))
        except (AttributeError, NeedsLazpyCore, StateError, HostError, HostTimeout):
            return said                             # a core before lazpy.16, or a session that cannot say now
        if line:
            said["atomics"] = line
        return said

    def _watchpoint(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live watch``: add, del or clear (``Emulator.watchpoints``); not ``_watch`` (the watchdog) or ``_watch_rows``."""
        mode = args.get("op")
        points = self.emu.watchpoints
        if mode == "add":
            length, kind = args.get("length", 4), args.get("kind", "w")
            if isinstance(length, bool) or not isinstance(length, int):
                raise ArgumentError("watch: length must be an integer")
            points.add(self._target_addr(args.get("target"), "watch"), length=length, kind=kind)
        elif mode == "del":
            points.remove(self._target_addr(args.get("target"), "watch"))
        elif mode == "clear":
            points.clear()
        else:
            raise ArgumentError("watch: op must be add, del or clear")
        return self._debug_reply("watch", mode=mode, watchpoints=[list(row) for row in points])

    def _continue(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live continue``: run ``frames`` frames with the held input from the stop; it may stop again."""
        frames = args.get("frames", 60)
        if isinstance(frames, bool) or not isinstance(frames, int) or not 1 <= frames <= MAX_FRAMES:
            raise ArgumentError(f"continue: frames must be an integer 1..{MAX_FRAMES}")
        self.stopped = None
        reply = self._run_steps(f"wait {frames}", auto_shot=False, label=f"continue {frames}")
        reply["op"] = "continue"
        return reply

    def _give_copy(self, folder: str, suffix: str, path: str, give: Callable[[Path], None]) -> Tuple[Path, str]:
        """Copy the file ``path`` into the session's ``folder`` and call ``give`` with the copy; returns the copy and its
        sha256. When the emulator refuses it no new copy stays, and the refusal names the caller's file."""
        try:
            data = Path(path).read_bytes()
        except OSError as exc:
            raise ArgumentError(f"{path} cannot be read: {exc.strerror or exc}") from exc
        copy = self.dir / folder / copy_name(data, suffix)
        known = copy.exists()
        part = copy.with_name(copy.name + ".tmp")
        try:
            copy.parent.mkdir(mode=0o700, exist_ok=True)
            part.write_bytes(data)
            os.replace(part, copy)
        except OSError as exc:                              # a full disk: the emulator got nothing and the session lives
            part.unlink(missing_ok=True)
            raise StateError(f"{path} cannot be copied into the session: {exc.strerror or exc}") from exc
        try:
            give(copy)
        except BaseException as exc:
            if not known:
                copy.unlink(missing_ok=True)
            if isinstance(exc, ArgumentError):
                raise ArgumentError(str(exc).replace(str(copy), path).replace(copy.name, Path(path).name)) from exc
            raise
        return copy, hashlib.sha256(data).hexdigest()

    def _note_change(self, key: str, text: str) -> int:
        """Record a camera or tag change in the recipe as ``# key: FRAME text``; returns FRAME, the first that sees it."""
        assert self.recipe is not None
        frame = self._session_frame() + 1
        self.recipe.comment(f"{key}: {frame} {text}")
        self._flush_recipe()
        return frame

    def _camera(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live camera``: show the picture file ``path`` (null: black) on the lenses of ``which`` from the next frame on."""
        self._refuse_while_stopped()
        path, which = args.get("path"), args.get("which", "all")
        if path is not None and (not isinstance(path, str) or not path):
            raise ArgumentError("camera: path must be a file or null")
        lenses = camera_ids(which)
        if path is None:
            self.emu.set_camera(None, which)
            for cam in lenses:
                self.pictures.pop(cam, None)
            return self._debug_reply("camera", which=which, picture=None, frame=self._note_change("camera-at", f"{which} none"))
        copy, digest = self._give_copy(CAMERA_DIR, ".png", path, lambda file: self.emu.set_camera(file, which))
        shown = f"{copy} sha256={digest}"
        self.pictures.update(dict.fromkeys(lenses, shown))
        return self._debug_reply("camera", which=which, picture=str(copy), frame=self._note_change("camera-at", f"{which} {shown}"))

    def _nfc(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live nfc``: ``do`` is place (the tag file ``path``), remove, read or state. A remove and a read reply with the
        tag's bytes (``data``, base64) and their ``sha256``; only a place and a remove are changes the recipe records."""
        self._refuse_while_stopped()
        mode, path = args.get("do"), args.get("path")
        if mode == "place":
            if not isinstance(path, str) or not path:
                raise ArgumentError("nfc place needs a tag file")
            copy, digest = self._give_copy(NFC_DIR, ".bin", path, self.emu.nfc_place)
            frame = self._note_change("nfc-at", f"{copy} sha256={digest}")
            return self._debug_reply("nfc", mode=mode, tag=str(copy), frame=frame)
        if mode == "state":
            now = self.emu.nfc_state()
            return self._debug_reply("nfc", mode=mode, state=now.state, tag_on=now.tag_on)
        if mode not in ("remove", "read"):
            raise ArgumentError("nfc: do must be place, remove, read or state")
        data = self.emu.nfc_remove() if mode == "remove" else self.emu.nfc_read()
        reply = self._debug_reply("nfc", mode=mode, data=base64.b64encode(data).decode("ascii"),
                                  sha256=hashlib.sha256(data).hexdigest())
        if mode == "remove":
            reply["frame"] = self._note_change("nfc-at", "none")
        return reply

    def _set(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live set``: all pairs are checked, then applied one by one from the next frame on; each but the ones that
        only watch (``textures``, ``calls``, ``draws``) is a ``set-at`` line of the recipe. A freeze of a range that is not mapped is exit 2 and the session lives."""
        pairs = args.get("pairs")
        if not isinstance(pairs, list) or not pairs or not all(isinstance(pair, str) for pair in pairs):
            raise ArgumentError("set needs KEY=VALUE pairs")
        settings = [_settings.parse(pair) for pair in pairs]
        self._refuse_while_stopped()
        for setting in settings:
            if setting.key in ("net", "app"):
                self._need_apps(f"set {setting.key}=")
        try:
            _settings.check(settings, self.emu, now=True)
            self._flush_pending()

            def note(setting: _settings.Setting) -> None:
                if setting.key not in _settings.WATCHES:
                    self._note_change("set-at", _settings.resolved(self.emu, setting))

            _settings.apply_all(self.emu, settings, after=note)
        except GuestMemoryError as exc:
            return {**self._error_reply(exc, 2), "op": "set", "session": self.name}
        return self._debug_reply("set", applied=pairs, frame=self._session_frame() + 1)

    # ---- what runs (core lazpy.10) ----
    def _need_apps(self, what: str) -> None:
        """NeedsLazpyCore, naming the verb that was typed, on a core older than lazpy.10."""
        try:
            self.emu.running
        except NeedsLazpyCore:
            raise NeedsLazpyCore(f"{what} needs core lazpy.10 or newer") from None

    def _events_op(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live events``: the app events of this boot, oldest first."""
        self._need_apps("events")
        return self._debug_reply("events", events=self.events, dropped=self.events_dropped)

    def _resume_app(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live resume``: the program HOME holds goes on."""
        self._need_apps("resume")
        self._refuse_while_stopped()
        self._flush_pending()
        self.emu.resume_app()
        return self._debug_reply("resume", frame=self._note_change("set-at", "app=resume"))

    def _keyboard_asked(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live keyboard asked``: the keyboards the app opened in this boot, oldest first."""
        keyboard = self.emu.keyboard
        rows = [dataclasses.asdict(row) for row in keyboard.asked]
        return self._debug_reply("keyboard", asked=rows, missed=keyboard.missed)

    def _set_net_op(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live net``: the program's network, on, off or loopback."""
        mode = args.get("mode")
        self._need_apps("net")
        self._refuse_while_stopped()
        self._flush_pending()
        self.emu.set_net(mode)
        return self._debug_reply("net", mode=mode, frame=self._note_change("set-at", f"net={mode}"))

    def _close_app(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live close-app``: ask the program HOME holds to end and run until it has. The frames run in ``do``s of the
        recipe, so a replay sees them."""
        self._need_apps("close-app")
        self._refuse_while_stopped()
        if not self.emu.suspended:
            raise StateError("no program is held: press HOME first")
        self._flush_pending()
        _settings.apply(self.emu, _settings.parse("app=close"))
        self._note_change("set-at", "app=close")
        ran, events = 0, []
        while ran < CLOSE_FRAMES:
            reply = self._run_steps("wait 10", auto_shot=False, label="close-app")
            ran += reply["frames"]
            events += reply.get("events", [])
            if reply["stopped_by"] == "app_ended":          # what was asked for, so not a failure here
                reply.update(ok=True, exit_code=0)
            over = not reply["ok"] or "stop" in reply or any(row["kind"] == "end" for row in events)
            if over:
                reply.update(op="close-app", frames=ran, events=events)
                return reply
            if reply["stopped_by"] != "frames":
                break
        raise StateError(f"the program did not end within {CLOSE_FRAMES} frames after it was asked to")

    def _apps_status(self) -> Dict[str, Any]:
        """``running`` and ``suspended`` for ``status``; None at a debug stop and on a core that cannot say."""
        unknown: Dict[str, Any] = {"running": None, "suspended": None}
        if self.stopped is not None:
            return unknown
        try:
            now = self.emu.running
        except NeedsLazpyCore:
            return {**unknown, "running_note": "needs core lazpy.10 or newer"}
        except LibAzaharError:
            return unknown
        if now is None:
            return {"running": None, "suspended": False}
        return {"running": {"title_id": f"{now.title_id:016x}", "name": now.name, "state": now.state},
                "suspended": now.state == "suspended"}

    def _record(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live record``: start a film at ``path``, or with ``stop`` finish it. A film that fails to start or to
        finish is exit 13 and the session lives."""
        try:
            if args.get("stop"):
                if self.recording is None:
                    raise ArgumentError("no film is being recorded")
                return self._debug_reply("record", recording=False, **self._finish_recording())
            if self.recording is not None:
                raise ArgumentError("a film is being recorded already: stop the recording first")
            path = args.get("path")
            if not isinstance(path, str) or not path:
                raise ArgumentError("record needs a file")
            options = {key: args[key] for key in ("screens", "every", "audio") if key in args}
            self.recording = self.emu.record(path, **options)
        except HostError as exc:                            # e.g. no ffmpeg: not the emulator's end
            if self.emu.closed:
                raise
            return {**self._error_reply(exc, 13), "op": "record", "session": self.name}
        return self._debug_reply("record", recording=True, path=str(self.recording.path))

    def _smooth(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live smooth``: start a look at the motion, or with ``stop`` end it and give what it saw. It is held in
        memory only, so a session that ends with it on leaves nothing behind."""
        if not args.get("stop"):
            if self.smoothing is not None:
                raise ArgumentError("smooth is on already: end it with smooth stop first")
            self.smoothing = self.emu.smooth(args.get("box"), args.get("small"), args.get("max_shift", 16))
            return self._debug_reply("smooth", smoothing=True)
        if self.smoothing is None:
            raise ArgumentError("smooth is not on: start it with smooth --box X,Y,W,H")
        limit, holds = args.get("limit"), args.get("holds")
        if limit is None:
            if holds is not None:
                raise ArgumentError("--holds needs --limit")
        else:
            SmoothResult(()).check(limit, holds)            # bad numbers are refused and the look goes on
        smoothing, self.smoothing = self.smoothing, None
        smoothing.stop()
        result = smoothing.result
        body = result.to_dict()
        rows = body.pop("rows")
        reply = self._debug_reply("smooth", smoothing=False, row_count=len(rows), **body)
        if args.get("rows"):
            reply["rows"] = rows
        if limit is not None:
            check = result.check(limit, holds)
            reply["check"] = {"answer": check.answer, "reasons": list(check.reasons)}
            if check.answer != "pass":
                reply.update(ok=False, exit_code=1)
        return reply

    def _var(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live var``: read the variable at ``path`` of the session's ELF, write it (``set``, a value as text) or list
        the names that match ``names``."""
        path, pattern, text = args.get("path"), args.get("names"), args.get("set")
        if (path is None) == (pattern is None) or (pattern is not None and text is not None):
            raise ArgumentError("var takes PATH (with or without --set VALUE) or --names PATTERN")
        self._need_elf("var")
        if pattern is not None:
            found = self.emu.vars.names(str(pattern))
            return self._debug_reply("var", names=found[:SEARCH_SHOW], total=len(found))
        path = str(path).strip()
        try:
            if text is not None:
                number = parse_value(str(text), value_type(self.emu, path))
                self._flush_pending()
                self.emu.vars[path] = number
                self._not_replayed(f"var {path} = {number}")
            value = self.emu.vars[path]
            place = self.emu.vars.at(path)
        except GuestMemoryError as exc:
            return {**self._error_reply(exc, 2), "op": "var", "session": self.name, "path": path}
        named = getattr(value, "name", None)
        return self._debug_reply("var", path=path, value=_jsonable(value), **({"name": named} if named else {}),
                                 type=place.type, addr_hex=f"0x{place.addr:08x}", size=place.size)

    def _need_elf(self, what: str) -> None:
        if not self.session.get("elf"):
            raise ArgumentError(f"{what} needs the session's --elf (live start ... --elf PATH)")

    def _wait_until(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live wait-until``: one ``wait`` of at most ``frames`` frames that ends where the condition holds (``var``:
        "PATH OP VALUE"; ``picture``: a file, with ``screen``, ``box``, ``max_delta``, ``max_pixels``)."""
        self._refuse_while_stopped()
        frames, every = args.get("frames"), _every(args.get("every", 1))
        if isinstance(frames, bool) or not isinstance(frames, int) or not 1 <= frames <= MAX_FRAMES:
            raise ArgumentError(f"wait-until: FRAMES must be 1..{MAX_FRAMES}")
        var, picture = args.get("var"), args.get("picture")
        if (var is None) == (picture is None):
            raise ArgumentError("wait-until takes --var \"PATH OP VALUE\" or --picture FILE")
        if var is not None:
            self._need_elf("wait-until --var")
            check, seen, shown = var_condition(self.emu, str(var))
        else:
            check = ScreenIs(str(picture), screen=args.get("screen", "top"), box=args.get("box"),
                             max_delta=args.get("max_delta", 0), max_pixels=args.get("max_pixels", 0))
            seen, shown = None, f"picture {Path(str(picture)).name}"
        with looking(self.emu, check, every, hold_errors=True) as wait:
            if wait.met:                                    # true already: nothing runs, the recipe gets no line
                lines, more = self._log_delta()
                reply = self._debug_reply("wait_until", frames=0, stopped_by="callback", shots=[], log=lines,
                                          log_more=more)
            else:
                reply = self._run_steps(f"wait {frames}", auto_shot=False, label=f"wait {frames} until {shown}")
        reply.update(op="wait_until", met=wait.met)
        if seen is None:
            reply["last"] = None if wait.last is None else str(wait.last)
        else:
            value = seen()                                  # None: the memory was never readable
            reply["last"] = wait.last if value is None else str(value)
        if wait.error is not None:
            reply.update(self._error_reply(wait.error, 2))
        elif not wait.met and reply["ok"]:
            reply.update(ok=False, exit_code=1)
        return reply

    def _thumb(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live thumb``: put a :class:`Thumb` on (``thumb``: its fields) or take it off (``off``)."""
        self._refuse_while_stopped()
        self._flush_pending()
        self._record_sent()
        if args.get("off"):
            if self.emu.thumb is not None:
                self.emu.thumb = None                       # sends the asked state again
                self.recipe.record(self._session_frame() + 1, self.emu._held)
                self._flush_recipe()
            self.thumb_name = None
        else:
            fields = dict(args.get("thumb") or {})
            if fields.get("cstick") is not None:
                fields["cstick"] = Thumb(**fields["cstick"])
            if self.emu._sent_log is None:
                self.emu._sent_log = []
            self.emu.thumb = Thumb(**fields)
            self.thumbed, self.thumb_name = True, args.get("name")
        return self._debug_reply("thumb", thumb=self._thumb_status())

    def _thumb_status(self) -> Optional[Dict[str, Any]]:
        thumb = getattr(self.emu, "thumb", None)
        return None if thumb is None else {"name": self.thumb_name, **dataclasses.asdict(thumb)}

    def _finish_recording(self) -> Dict[str, Any]:
        """Stop the film, if there is one, and name its files."""
        recording, self.recording = self.recording, None
        if recording is None:
            return {}
        recording.stop()
        audio = recording.audio_path
        return {"path": str(recording.path), "frames_recorded": recording.frames,
                "audio_path": None if audio is None else str(audio)}

    def _view_path(self, args: Dict[str, Any], what: str) -> Path:
        """Where ``textures`` or ``depth`` writes its PNG: the caller's file, else a numbered one beside the shots."""
        path = args.get("path")
        if path is None:
            self.seq += 1
            out = self.dir / "shots" / f"{what}-{self.seq:04d}-f{self.emu.frame_total:06d}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            return out
        if not isinstance(path, str) or not path:
            raise ArgumentError(f"{what}: the file must be a path")
        return Path(path)

    def _viewed(self, view: Callable[[], Any], key: str = "textures") -> Any:
        """``view()``; the core's refusal while nothing is watched becomes a usage error that says how to switch on."""
        try:
            return view()
        except StateError as exc:
            if "not watched" not in str(exc):
                raise
            raise ArgumentError(f"switch it on first: live set {self.name} {key}=on, then run a frame") from exc

    def _textures(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live textures``: one PNG with the textures of the last frame that drew."""
        self._refuse_while_stopped()
        path = self._view_path(args, "textures")
        sheet = self._viewed(lambda: self.emu.gpu.save_textures(path))

        def told(row: Any) -> Dict[str, Any]:
            return {"size": [row.width, row.height], "format": row.format, "address": row.address, "uses": row.uses}

        drawn = [{"number": number, **told(row), "box": list(box)} for number, row, box in sheet.drawn]
        skipped = [{**told(row), "reason": reason} for row, reason in sheet.skipped]
        return self._debug_reply("textures", path=str(sheet.path), drawn=drawn, skipped=skipped, dropped=sheet.dropped)

    def _depth(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live depth``: a grey PNG of the depth target most draws used."""
        self._refuse_while_stopped()
        path = self._view_path(args, "depth")
        image = self._viewed(self.emu.gpu.depth_image)
        image.save(path)
        return self._debug_reply("depth", path=str(path), size=[image.width, image.height], bits=image.bits,
                                 smallest=min(image.values), largest=max(image.values))

    def _calls_op(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live calls``: the newest rows of the call log and the threads that wait, read from ``calls.ring``; the
        emulator is not asked, so it works at a stop too."""
        try:
            rows = _calls.last(self.dir, args.get("last", 20))
            waits = _calls.waiting(self.dir)
        except HostError as exc:
            if not str(exc).startswith("no call log"):
                raise
            raise ArgumentError(f"switch it on first: live set {self.name} calls=on, then run a frame") from exc
        text = str(rows).splitlines()
        if waits:
            text += ["waiting threads:", *str(waits).splitlines()]
        return self._debug_reply("calls", calls=[dataclasses.asdict(row) for row in rows],
                                 waiting=[dataclasses.asdict(wait) for wait in waits], lost=rows.lost,
                                 skipped=rows.skipped, threads_over=waits.threads_over, text=text)

    def _draws_op(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live draws``: what the last full frame drew, filled and copied."""
        self._refuse_while_stopped()
        rows = self._viewed(self.emu.gpu.draws, "draws")
        return self._debug_reply("draws", draws=[dataclasses.asdict(row) for row in rows], dropped=rows.dropped,
                                 text=str(rows).splitlines())

    def _stems(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live stems``: ``Voices.stems``. Its state save drains frames as ``save-state`` does; the recipe says which,
        also when a pass fails. Unless it was refused, it also says that stems ran, with no drain frames too."""
        self._refuse_while_stopped()
        folder = args.get("folder")
        if not isinstance(folder, str) or not folder:
            raise ArgumentError("stems needs a folder")
        if self.session.get("rewind"):
            raise StateError("stems in a session with --rewind: loading a state would throw the rewind points away; "
                             "start a session without --rewind")
        assert self.recipe is not None
        self._flush_pending()
        before, ran, refused = self._session_frame(), False, False
        try:
            made = self.emu.voices.stems(folder, args.get("frames", 600))
            ran = True
        except (ArgumentError, StateError, NeedsLazpyCore):
            refused = True                                  # before the first pass
            raise
        except HostError as exc:                            # e.g. a file that cannot be written: not the emulator's end
            if self.emu.closed:
                raise
            return {**self._error_reply(exc, 13), "op": "stems", "session": self.name}
        finally:
            drained = 0 if self.emu.closed else self._session_frame() - before
            if drained > 0 or not refused:
                self.recipe.comment(f"stems drain frames {before + 1}..{before + drained} not exact" if drained > 0
                                    else f"stems ran at frame {before}, no drain frames")
                if f"# caveat: {STEMS_CAVEAT}" not in self.recipe.comments():
                    self.recipe.comment(f"caveat: {STEMS_CAVEAT}")
                self._flush_recipe()
            if ran or drained > 0:
                self._guest_moved()
        reply = self._debug_reply("stems", folder=str(made.folder), mix=str(made.mix),
                                  files={str(voice): str(path) for voice, path in made.files.items()},
                                  frames=made.frames, rate=made.rate, rest=made.rest, clipped=made.clipped, stale=True)
        self._guard_sd(reply)                               # the passes run guest frames
        return reply

    def _backtrace(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live backtrace``: ``Emulator.backtrace``; allowed at a debug stop."""
        tid, limit = args.get("tid"), args.get("limit", 64)
        if tid is not None and (isinstance(tid, bool) or not isinstance(tid, int)):
            raise ArgumentError("backtrace: tid must be an integer")
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ArgumentError("backtrace: limit must be an integer")
        which = "given"
        if tid is None and self.stopped is not None:        # at a debug stop: the thread that stopped, as ``regs``
            which = "stopped thread"
        elif tid is None:
            which = "main thread"
            try:
                tid = self._main_thread(self.emu.threads())
            except NeedsLazpyCore:                          # lazpy.1: no thread list
                which = "current thread"
        rows = [dataclasses.asdict(frame) for frame in self.emu.backtrace(tid, limit=limit)]
        return self._debug_reply("backtrace", tid=tid, thread=which, backtrace=rows, stopped=self.stopped)

    @staticmethod
    def _read_now(read: Callable[[], Any]) -> Any:
        """One ``status`` field; None when the emulator cannot give it."""
        try:
            return read()
        except LibAzaharError:
            return None

    def _values_now(self) -> Dict[str, Any]:
        """The small controls as they are now, ``cycles`` and ``save_dir`` for ``status``. The host cannot read the step
        counter back, so ``steps`` is what this session set, else None."""
        emu, now = self.emu, self._read_now
        assert self.recipe is not None
        steps = next((pair.partition("=")[2] for pair in kept_values(self.recipe.comments(), sys.maxsize)
                      if pair.startswith("steps=")), None)
        return {"lid": now(lambda: emu.lid), "battery": now(lambda: dataclasses.asdict(emu.battery)),
                "slider": now(lambda: emu.slider), "steps": steps,
                "mute": now(lambda: [voice for voice in range(24) if emu.voices.muted >> voice & 1]),
                "cheats": now(lambda: [{"name": name, "enabled": emu.cheats[index].enabled}
                                       for index, name in enumerate(emu.cheats)]),
                "cycles": now(lambda: emu.cycles),
                "save_dir": now(lambda: None if emu.save_dir is None else str(emu.save_dir))}

    def _nfc_status(self) -> Optional[Dict[str, Any]]:
        """The reader's state for ``status``; None at a debug stop, on a core without the calls and when it cannot be read."""
        if self.stopped is not None:
            return None
        try:
            now = self.emu.nfc_state()
        except LibAzaharError:
            return None
        return {"state": now.state, "tag_on": now.tag_on}

    def _save_wav(self, result: Any, number: int) -> Optional[Dict[str, Any]]:
        """The batch's audio as ``shots/do-NNNN.wav`` (None when the core gave no samples, e.g. after a guest exit)."""
        samples = result.audio
        if samples is None or len(samples) == 0 or not result.audio_rate:
            return None
        path = self.dir / "shots" / f"do-{number:04d}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        return {"path": str(path), "frames": write_wav(path, samples, result.audio_rate), "rate": result.audio_rate}

    def _threads(self, args: Dict[str, Any]) -> Dict[str, Any]:
        table = self._names()
        rows = [{"tid": t.tid, "pid": t.pid, "status": t.status, "status_name": t.status_name, "core": t.core,
                 "priority": t.priority, "is_current": t.is_current, "pc": t.pc, "lr": t.lr, "sp": t.sp, "cpsr": t.cpsr,
                 "pc_hex": f"0x{t.pc:08x}", "lr_hex": f"0x{t.lr:08x}", "function": _elf.function_at(table, t.pc),
                 "lr_function": _elf.function_at(table, t.lr)}
                for t in self.emu.threads()]
        return {"ok": True, "exit_code": 0, "op": "threads", "session": self.name, "frame_total": self.emu.frame_total,
                "threads": rows}

    def _shot(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if not self.have_frame:
            raise ArgumentError("no frame yet: run a do first")
        shot = self._take_shot()
        return {"ok": True, "exit_code": 0, "op": "shot", "session": self.name, "frame_total": shot["frame_total"],
                "shots": [shot], "stale": self.stale}

    def _save_state(self, args: Dict[str, Any]) -> Dict[str, Any]:
        path = args.get("path")
        if not isinstance(path, str) or not path:
            raise ArgumentError("save-state needs a path")
        assert self.recipe is not None
        self._flush_pending()
        before = self._session_frame()
        before_links = _tree_link_bytes(sd_folder(self.dir))
        switch = bool(self.session.get("leave_links_out"))      # both: a session without it saves as 1.11.0 did
        linked = self.emu._links if switch else ()
        leave = {"leave_links_out": True} if linked else {}
        try:
            info = self.emu.save_state(path, timeout=_state_timeout(args), **leave)
        except Exception:
            ran = self._session_frame() - before            # a refusal after the drain: those frames ran all the same
            if ran > 0:
                self.recipe.comment(f"save-state {path} was refused, drain frames {before + 1}..{before + ran} not exact")
                self._flush_recipe()
            raise
        self.recipe.comment(f"save-state {info.path} k={info.k} drain frames {before + 1}..{before + info.k} not exact")
        self._flush_recipe()
        if info.k:
            self.have_frame = True
            self.stale = False
        shot = self._take_shot() if self.have_frame else None
        reply = {"ok": True, "exit_code": 0, "op": "save_state", "session": self.name, "path": str(info.path),
                 "k": info.k, "frame_total": info.frame_total, "shots": [shot] if shot else [],
                 "sd_bytes": _tree_bytes(Path(str(info.path) + ".sd")), "sd_linked_bytes": before_links}
        if switch:
            reply["left_out"] = [link.place for link in linked]
        self._guard_sd(reply)                               # the drain runs guest frames
        return reply

    def _load_state(self, args: Dict[str, Any]) -> Dict[str, Any]:
        path = args.get("path")
        if not isinstance(path, str) or not path:
            raise ArgumentError("load-state needs a path")
        timeout = _state_timeout(args)
        if self.dead is not None and self.emu.closed:
            self._restart()
        self._flush_pending()
        self.emu.load_state(path, timeout=timeout)
        self.dead = None
        self.injection = None
        self.stopped = None                                 # D4: a load clears the core's stop
        self.at_entry = False
        self.have_frame = False                             # the host refuses a shot until a frame has run
        self.stale = True
        self.host_off = self._size(self.dir / "host.log")
        self.sd_off = self._size(self._sd_log()) if self._sd_log() else 0
        self._new_segment(self.emu.frame_total, path)
        reply = {"ok": True, "exit_code": 0, "op": "load_state", "session": self.name, "path": path,
                 "segment": self.segment, "frame_total": self.emu.frame_total, "shots": [], "stale": True}
        if not args.get("no_show"):
            self._show_one_frame(reply)
            reply["stale"] = False
        else:
            self._guard_sd(reply)
        return reply

    def _show_one_frame(self, reply: Dict[str, Any]) -> None:
        """Run one frame with its shot and copy that ``do``'s fields into ``reply`` (after a load or a reset)."""
        shown = self._run_steps("wait 1", auto_shot=True)
        for key in ("frames", "frame_total", "shots", "stopped_by", "fault", "ok", "exit_code", "log", "log_more"):
            reply[key] = shown[key]
        for key in ("error", "events", "crash"):            # error: the film failed in this frame
            if key in shown:
                reply[key] = shown[key]

    def _reset(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live reset``: snapshot the SD the way a state does, reset the guest, start a new recipe segment that replays
        as a boot from that snapshot. ``shot`` runs one frame and shoots it (a shot before the next frame is refused by
        the host, D4). The frame counters keep going; the kept search results stay (addresses of the old run)."""
        shot = args.get("shot", False)
        if not isinstance(shot, bool):
            raise ArgumentError("reset: shot must be true or false")
        snapshot = self.dir / f"reset-{self.segment + 1}-sd"
        try:
            shutil.rmtree(snapshot, ignore_errors=True)
            shutil.copytree(sd_folder(self.dir), snapshot, symlinks=False)
        except OSError as exc:
            shutil.rmtree(snapshot, ignore_errors=True)
            raise StateError(f"reset: cannot snapshot the SD card: {exc}") from exc
        self._flush_pending()
        self.emu.reset()
        self.injection = None
        self.stopped = None                                 # D4: a reset clears the core's stop
        self.at_entry = True
        self.have_frame = False
        self.stale = False
        self.host_off = self._size(self.dir / "host.log")
        self.sd_off = self._size(self._sd_log()) if self._sd_log() else 0
        self._new_segment(self.emu.frame_total, None, reset_sd=snapshot)
        reply = {"ok": True, "exit_code": 0, "op": "reset", "session": self.name, "segment": self.segment,
                 "frame_total": self.emu.frame_total, "sd_snapshot": str(snapshot), "shots": []}
        if shot:
            self._show_one_frame(reply)
        else:
            self._guard_sd(reply)
        return reply

    def _restart(self) -> Path:
        """``Emulator.reboot()`` with a new recipe segment that replays as a boot from the SD as it is now; returns that
        snapshot."""
        snapshot = self.dir / f"reset-{self.segment + 1}-sd"
        try:
            shutil.rmtree(snapshot, ignore_errors=True)
            shutil.copytree(sd_folder(self.dir), snapshot, symlinks=False)
        except OSError as exc:
            shutil.rmtree(snapshot, ignore_errors=True)
            raise StateError(f"reboot: cannot snapshot the SD card: {exc}") from exc
        if self.dead is None:
            self._flush_pending()
        self.emu.reboot()
        if self.smoothing is not None and self.smoothing._cutter.done:     # it ended with the program that died
            self.smoothing = None
        self.dead = self.stopped = self.injection = None
        self.events, self.events_dropped = [], 0            # the frames count from 0 again
        self.pending = []
        self.held = Held()                                  # a new boot holds nothing
        self.at_entry = True
        self.have_frame = False
        self.stale = False
        self.host_off = self._size(self.dir / "host.log")
        self.sd_off = self._size(self._sd_log()) if self._sd_log() else 0
        self._new_segment(self.emu.frame_total, None, reset_sd=snapshot, cold=True)
        return snapshot

    def _reboot(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live reboot``: close the program and start it again on the same SD card. ``shot`` runs one frame and shoots it."""
        shot = args.get("shot", False)
        if not isinstance(shot, bool):
            raise ArgumentError("reboot: shot must be true or false")
        snapshot = self._restart()
        reply = {"ok": True, "exit_code": 0, "op": "reboot", "session": self.name, "segment": self.segment,
                 "frame_total": self.emu.frame_total, "sd_snapshot": str(snapshot), "shots": []}
        if shot:
            self._show_one_frame(reply)
        else:
            self._guard_sd(reply)
        return reply

    def _inject(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live inject``: ``Emulator.inject`` of ``kind`` (hang, abort, break), or ``undo`` of the active one."""
        kind, tid = args.get("kind"), args.get("tid")
        if kind not in ("hang", "abort", "break", "undo"):
            raise ArgumentError("inject: kind must be hang, abort, break or undo")
        if tid is not None and (isinstance(tid, bool) or not isinstance(tid, int)):
            raise ArgumentError("inject: tid must be an integer")
        if kind == "undo":
            if self.injection is None:
                raise ArgumentError("nothing is injected")
            injection, self.injection = self.injection, None
            injection.undo()
        else:
            if self.injection is not None:
                raise ArgumentError("a fault is injected already: live inject NAME undo first")
            if self.at_entry:                               # a fault at the entry point stops the boot itself
                raise ArgumentError("inject: no frame has run yet: do 'wait 60' first, then inject")
            self.injection = self.emu.inject(kind, tid=tid)
        self._not_replayed(f"inject {kind}")
        return self._debug_reply("inject", kind=kind, tid=getattr(self.injection, "tid", tid))

    def _not_replayed(self, what: str) -> None:
        """A change of the guest that the recipe cannot replay: the file says it and the replies mark the segment."""
        assert self.recipe is not None
        self.recipe.comment(f"caveat: {what} at frame {self._session_frame() + 1} is not replayed")
        self._flush_recipe()
        if self.segment not in self.recipe_incomplete:
            self.recipe_incomplete.append(self.segment)

    def _poke(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live poke``: write ``hex`` bytes, or the word ``u32``, at ``target`` once."""
        text, word = args.get("hex"), args.get("u32")
        if (text is None) == (word is None):
            raise ArgumentError("poke takes HEX or --u32 VALUE")
        if word is not None:
            if isinstance(word, bool) or not isinstance(word, int) or not 0 <= word <= 0xFFFFFFFF:
                raise ArgumentError("poke: --u32 VALUE must be 0..0xFFFFFFFF")
            data = word.to_bytes(4, "little")
        else:
            try:
                data = bytes.fromhex(text) if isinstance(text, str) else b""
            except ValueError:
                data = b""
            if not 1 <= len(data) <= _elf.MAX_PEEK_BYTES:
                raise ArgumentError(f"poke HEX must be 1..{_elf.MAX_PEEK_BYTES} bytes as pairs of hex digits")
        target = args.get("target")
        addr = self._target_addr(target, "poke")
        self._flush_pending()
        try:
            self.emu.memory.write(addr, data)
        except GuestMemoryError as exc:
            return {**self._error_reply(exc, 2), "op": "poke", "session": self.name, "target": target, "addr": addr}
        self._not_replayed(f"poke 0x{addr:08x} {data.hex()}")
        return self._debug_reply("poke", target=target, addr=addr, len=len(data), hex=data.hex())

    def _symbol_list(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live symbols``: the ELF's symbols whose name holds ``pattern`` (any case; with ``*`` or ``?``, a glob)."""
        pattern = args.get("pattern") or ""
        if not isinstance(pattern, str):
            raise ArgumentError("symbols: pattern must be text")
        if not self.session.get("elf"):
            raise ArgumentError("symbols needs the session's --elf (live start ... --elf PATH)")
        table = self._symbols()
        every = list(table.values()) + [s for same in getattr(table, "ambiguous", {}).values() for s in same]
        low = pattern.lower()
        glob = any(mark in low for mark in "*?[")
        found = sorted((s for s in every if (fnmatch.fnmatchcase(s.name.lower(), low) if glob else low in s.name.lower())),
                       key=lambda s: (s.name, s.addr))
        rows = [{"name": s.name, "addr": f"0x{s.addr:08x}", "size": s.size, "kind": s.kind} for s in found[:SYMBOLS_SHOW]]
        return {"ok": True, "exit_code": 0, "op": "symbols", "session": self.name, "symbols": rows,
                "count": len(found), "more": len(found) - len(rows)}

    def _main_thread(self, threads: Any) -> Optional[int]:
        """The program's main thread: the lowest tid of the program's process. That process is the one of the lowest tid
        whose pc is in a function of the ELF (without an ELF, or when none is: of the lowest tid)."""
        ordered = sorted(threads, key=lambda t: t.tid)
        if not ordered:
            return None
        table = self._symbols()
        first = next((t for t in ordered if _elf.function_at(table, t.pc) is not None), ordered[0])
        return next(t.tid for t in ordered if t.pid == first.pid)

    def _where(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live where``: every thread with its state, function and backtrace, the main thread first."""
        threads = list(self.emu.threads())
        main = self._main_thread(threads)
        pid = next((t.pid for t in threads if t.tid == main), None)
        table = self._symbols()
        rows = []
        for t in sorted(threads, key=lambda t: (t.tid != main, t.pid != pid, t.tid)):
            row = {"tid": t.tid, "main": t.tid == main, "pid": t.pid, "status_name": t.status_name, "core": t.core,
                   "priority": t.priority, "pc_hex": f"0x{t.pc:08x}", "function": _elf.function_at(table, t.pc)}
            try:
                frames = self.emu.backtrace(t.tid, limit=WHERE_FRAMES)
                row["backtrace"] = [_frame_text(f, table) for f in frames]
            except LibAzaharError as exc:
                if self.emu.closed:
                    raise
                row["backtrace_error"] = str(exc)
            rows.append(row)
        return self._debug_reply("where", threads=rows, stopped=self.stopped)

    def _named(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """``pc_hex`` and ``function`` beside the ``pc`` of a stop or fault."""
        record["pc_hex"] = f"0x{record['pc']:08x}"
        record["function"] = _elf.function_at(self._names(), record["pc"])
        return record

    def _names(self) -> Dict[str, Any]:
        """``_symbols`` where a missing or broken ELF must not fail the call: names are only an extra."""
        try:
            return self._symbols()
        except (LibAzaharError, OSError) as exc:
            _log(f"holder: no function names: {type(exc).__name__}: {exc}")
            return {}

    def _back(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live back``: ``Emulator.back``, then the recipe, the holder's own marks and the freezes are made to fit
        frame F = now - FRAMES of this segment. Allowed at a debug stop."""
        frames = args.get("frames")
        if isinstance(frames, bool) or not isinstance(frames, int) or frames < 0:
            raise ArgumentError("back: FRAMES must be an integer 0 or more")
        if not self.session.get("rewind"):
            raise StateError("back needs a session started with --rewind")
        if self.recording is not None:
            raise ArgumentError("a film is being recorded: stop the recording first")
        assert self.recipe is not None
        base, now = self.recipe.base, self.emu.frame_total
        oldest = self.emu.rewind_range[0]
        if now <= base or oldest >= now:
            raise StateError("no frame of this segment to go back to")
        oldest = max(base + 1, oldest)
        if now - frames < oldest:
            raise StateError(f"frame {now - frames - base} of this segment cannot be reached: the oldest frame back "
                             f"reaches is {oldest - base}")
        try:
            self.emu.back(frames)
        except StateError as exc:
            if self.emu.closed or self.emu.frame_total == now:
                raise                                       # nothing was loaded: nothing changes
            self._back_ended_early(max(0, self.emu.frame_total - base))
            raise StateError(f"{exc}; the recipe goes on in segment {self.segment}, which cannot be replayed") from exc
        return self._went_back("back", self.emu.frame_total - base)

    def _went_back(self, op: str, frame: int) -> Dict[str, Any]:
        """The guest went back to frame ``frame`` of this segment: the recipe, the holder's marks and the freezes follow."""
        assert self.recipe is not None
        self.recipe.entries = cut_entries(self.recipe.entries, frame)
        self.recipe.last = self.recipe._previous()
        self._guest_moved()
        self._show_pictures(self.recipe.comments())
        self.held = self.emu._held if self.thumbed else self.recipe.last or Held()
        self.pending = []
        if self.thumbed:
            self.recipe.record(frame + 1, self.emu._core_held())
        releases, self.releases = [r for r in self.releases if r[0] <= frame and r[1] <= frame], []
        for first, run_end, last, trailing, held_after in releases:
            self.releases.append((first, run_end, min(last, frame), trailing, held_after))
            if frame <= last:                               # F ends that do: its release waits again, as it did then
                if self.exact:
                    self.pending.extend(trailing)
                else:
                    for item in trailing:
                        self.emu.set_input(**_item_kwargs(item))
                self.held = held_after
                if getattr(self.emu, "thumb", None) is None:
                    self.recipe.record(frame + 1, held_after)
        self._flush_recipe()
        reply = self._debug_reply(op, frame=frame, segment=self.segment, frame_total=self.emu.frame_total,
                                  stale=True, shots=[])
        self._freeze_as_at(reply, self.recipe.comments(), frame)
        self._guard_sd(reply)                               # the load wrote the SD card
        return reply

    def _past(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """``live past``: ``emu.past.changed``, ``fault``, ``last``, ``cont``, ``step`` or ``stop``."""
        what = args.get("what")
        if what not in ("changed", "fault", "last", "cont", "step", "stop"):
            raise ArgumentError("past: what must be changed, fault, last, cont, step or stop")
        if not self.session.get("past"):
            raise StateError("past needs a session started with --rewind EVERY,KEEP,MB --past")
        go = what in ("cont", "step", "stop") or bool(args.get("go"))
        if go and self.recording is not None:
            raise ArgumentError("a film is being recorded: stop the recording first")
        assert self.recipe is not None
        base, was = self.recipe.base, self.emu.frame_total
        fields: Dict[str, Any] = {}
        try:
            if what == "changed":
                found = self.emu.past.changed(self._target_addr(args.get("target"), "past"),
                                              args.get("length", 4), go=go)
                row = {name: getattr(found, name) for name in ("frame", "addr", "by", "sure", "hits", "pc", "function",
                                                               "thread", "note")}
                row.update(old=found.old.hex(), new=found.new.hex(), stack=[dataclasses.asdict(f) for f in found.stack],
                           segment_frame=found.frame - base)
                fields["found"] = row if found.pc is None else self._named(row)
                go = go and found.hits > 0 and found.by == "store"
            elif what == "fault":
                fault = self.emu.past.fault()
                fields["fault"] = None if fault is None else self._named(
                    {name: getattr(fault, name) for name in ("frame", "addr", "kind", "size", "pc", "function",
                                                             "pc_exact")})
            elif what == "stop":
                self.emu.past.stop(args.get("n", 1))
            else:
                if what == "last":
                    place = self.emu.past.last(self._target_addr(args.get("target"), "past"), args.get("kind", "w"),
                                               args.get("length", 4), go=go)
                    go = go and place.reason != "history_start"
                elif what == "cont":
                    place = self.emu.past.cont()
                else:
                    place = self.emu.past.step(args.get("n", 1))
                fields["place"] = self._place_row(place, base)
        except LibAzaharError:
            if not self.emu.closed and self.emu.frame_total != was:      # the replay went another way: we moved
                self._back_ended_early(max(0, self.emu.frame_total - base))
            raise
        if go:
            frame = self.emu.frame_total - base
            if frame < 0:
                self._back_ended_early(0)
                reply = self._debug_reply("past", frame=0, segment=self.segment, stale=True, shots=[])
            else:
                reply = self._went_back("past", frame)
            self.stopped = None if self.emu._stop is None else _stop_dict(self.emu._stop)
            if self.stopped is not None:
                reply["stop"] = self._named(dict(self.stopped))
                self.held = self.emu._held
                if self.emu._frame_is_open():
                    self.recipe.record(frame + 1, self.held if not self.thumbed else self.emu._core_held())
                    self._flush_recipe()
        else:                                                           # the guest stands where it stood
            reply = self._debug_reply("past")
            rewinder = self.emu._rewind
            if rewinder is not None and rewinder.at_point():
                self.have_frame, self.stale = False, True
            self._guard_sd(reply)                                       # the loads wrote the SD card
        reply.update(fields, what=what)
        return reply

    def _place_row(self, place: Place, base: int) -> Dict[str, Any]:
        """A ``Place`` as ``live past last``, ``cont`` and ``step`` answer it."""
        row = dataclasses.asdict(place)             # asdict turns the stack's frames into dicts too
        row.update(value=None if place.value is None else place.value.hex(), segment_frame=place.frame - base,
                   stack=None if place.stack is None else list(row["stack"]))
        return row if place.pc is None else self._named(row)

    def _back_ended_early(self, frame: int) -> None:
        """``back`` loaded a point but the replay stopped at ``frame`` of the segment, short of the target: a new
        segment starts there. No state file holds that frame, so the segment says it cannot be replayed."""
        assert self.recipe is not None
        entries = cut_entries(self.recipe.entries, frame)
        records = [entry[2] for entry in entries if entry[0] == "r"]
        self.held = self.emu._held if self.thumbed else records[-1] if records else Held()
        self.pending = []
        self._guest_moved()
        self._show_pictures(self.recipe.header + [f"# {entry[1]}" for entry in entries if entry[0] == "c"])
        self._new_segment(self.emu.frame_total, None, upto=frame)
        assert self.recipe is not None
        self.recipe.comment("caveat: this segment starts where a back ended early, a state no file holds: "
                            "it cannot be replayed")
        self._flush_recipe()
        self._freeze_as_at({}, self.recipe.comments(), 1)

    def _guest_moved(self) -> None:
        """The marks a loaded state makes wrong."""
        self.injection = None
        self.stopped = None
        rewinder = self.emu._rewind
        self.have_frame = rewinder is None or not rewinder.at_point()
        self.stale = True
        self.host_off = self._size(self.dir / "host.log")
        self.sd_off = self._size(self._sd_log()) if self._sd_log() else 0

    def _show_pictures(self, lines: List[str]) -> None:
        """``self.pictures`` from the ``camera`` header and ``camera-at`` lines: the rewinder shows them again itself."""
        self.pictures = {}
        for line in lines:
            match = re.match(r"# camera: (\w+)=(.*)$", line) or re.match(r"# camera-at: \d+ (\w+) (.*)$", line)
            if match is None:
                continue
            for cam in camera_ids(match.group(1)):
                if match.group(2) == "none":
                    self.pictures.pop(cam, None)
                else:
                    self.pictures[cam] = match.group(2)

    def _freeze_as_at(self, reply: Dict[str, Any], lines: List[str], frame: int) -> None:
        """Make the frozen words those of the ``set-at`` lines up to ``frame``: rewind undoes a freeze's writes, not
        the freeze. One whose address is not mapped now is named in the reply's ``not_frozen``."""
        wanted: Dict[int, bytes] = {}
        for pair in kept_values(lines, frame):
            if pair.startswith("freeze:"):
                address, _, word = pair[len("freeze:"):].partition("=")
                wanted[int(address, 16)] = bytes.fromhex(word)
        freezer = _freeze._freezer(self.emu)
        attached = {} if freezer is None else {address: word[0] for address, word in freezer.words.items()}
        for address, data in attached.items():
            if wanted.get(address) != data:
                _freeze.unfreeze(self.emu, address)
        for address, data in wanted.items():
            if attached.get(address) != data:
                try:
                    _freeze.freeze(self.emu, address, data)
                except GuestMemoryError:
                    reply.setdefault("not_frozen", []).append(f"0x{address:08x}")

    def _copy_sd(self, args: Dict[str, Any]) -> Dict[str, Any]:
        rel, dest = args.get("rel"), args.get("dest")
        if not isinstance(rel, str) or not isinstance(dest, str):
            raise ArgumentError("copy-sd needs rel and dest")
        size = copy_out(sd_folder(self.dir), rel, Path(dest))
        return {"ok": True, "exit_code": 0, "op": "copy_sd", "session": self.name, "dest": dest, "bytes": size,
                "note": "a guest may not have flushed a file it still has open"}

    def _status(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if self.dead is not None:
            return {"ok": True, "exit_code": 0, "op": "status", "session": self.name, "frame_total": self.last_total,
                    "ended": self.dead, "kept": True, "segment": self.segment, "protocol": LIVE_PROTOCOL}
        return {"ok": True, "exit_code": 0, "op": "status", "session": self.name, "frame_total": self.emu.frame_total,
                "idle_s": round(time.monotonic() - self.idle_since, 1), "segment": self.segment, "protocol": LIVE_PROTOCOL,
                "stereo": bool(self.session.get("stereo")), "mic": self.session.get("mic"),
                "model": getattr(self.emu, "model", None),
                "home": "hold" if self.session.get("home") == "hold" else bool(self.session.get("home")),
                **self._apps_status(), "net": getattr(self.emu, "_net", "on"), "exact_watch": bool(self.session.get("exact_watch")),
                "stopped": self.stopped, "camera": [LENSES[cam] for cam in sorted(self.pictures)], "nfc": self._nfc_status(),
                **self._values_now(),
                **self._stops_and_atomics(),
                **({} if self._thumb_status() is None else {"thumb": self._thumb_status()})}

    def _last(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if self.last_json_failed:
            raise ArgumentError(LAST_REFUSED)
        try:
            return json.loads((self.dir / "last.json").read_text(encoding="ascii"))
        except FileNotFoundError:
            raise ArgumentError("no reply yet: run a do first") from None

    def _stop(self, args: Dict[str, Any]) -> Dict[str, Any]:
        self.keep = bool(args.get("keep"))
        self.end_req = ("stopped", {})
        reply = {"ok": True, "exit_code": 0, "op": "stop", "session": self.name}
        try:
            self._finish_recording()                        # before the reply: the film is whole when stop returns
        except LibAzaharError as exc:
            reply["record_note"] = f"the film was not finished: {type(exc).__name__}: {exc}"
        self._guard_sd(reply)
        return reply

    # ---- the log deltas (D8) ----
    def _sd_log(self) -> Optional[Path]:
        rel = self.session.get("log")
        return sd_folder(self.dir) / check_rel(rel) if rel else None

    @staticmethod
    def _size(path: Path) -> int:
        try:
            return path.stat().st_size
        except OSError:
            return 0

    @staticmethod
    def _new_lines(path: Optional[Path], offset: int) -> Tuple[List[str], int]:
        """The complete lines ``path`` gained after ``offset`` and the new offset (a shorter file starts from 0)."""
        if path is None:
            return [], offset
        try:
            with open(path, "rb") as handle:
                size = os.fstat(handle.fileno()).st_size
                if size < offset:
                    offset = 0
                handle.seek(offset)
                data = handle.read()
        except OSError:
            return [], offset
        cut = data.rfind(b"\n") + 1
        text = data[:cut].decode("utf-8", "replace")
        return text.splitlines(), offset + cut

    def _log_delta(self) -> Tuple[List[str], int]:
        host, self.host_off = self._new_lines(self.dir / "host.log", self.host_off)
        sdl, self.sd_off = self._new_lines(self._sd_log(), self.sd_off)
        more = 0
        out: List[str] = []
        for prefix, lines in (("host: ", host), ("sd: ", sdl)):
            more += max(0, len(lines) - LOG_LINES)
            out.extend(prefix + line for line in lines[-LOG_LINES:])
        return out, more

    # ---- the end (D9) ----
    def _end(self, reason: str, conn: Optional[Connection] = None, reply: Optional[Dict[str, Any]] = None,
             **fields: Any) -> None:
        """End the session in the fixed order of D9; ``holder.lock`` is released last."""
        if self.ended:
            return
        self.ended = True
        try:
            total = self.emu.frame_total if self.emu is not None else self.last_total
        except Exception:
            total = self.last_total
        recipe_ok = self._flush_recipe()                    # before the record is built, so the record can say it failed
        try:
            record = self._end_record(reason, total, fields)
            if not recipe_ok:
                record["recipe_failed"] = True
            if self.recipe_incomplete:
                record["recipe_incomplete"] = list(self.recipe_incomplete)
        except Exception as exc:                            # e.g. MemoryError: a short record beats none (D7)
            _log(f"holder: end record not built: {type(exc).__name__}: {exc}")
            record = {"reason": reason, "exit_code": EXIT_OF_REASON.get(reason, 13), "session": self.name,
                      "error": str(fields.get("error") or f"end record not built: {type(exc).__name__}: {exc}")}
            if not recipe_ok:
                record["recipe_failed"] = True
        wrote = self._quietly("end.json", lambda: _write_json(self.dir / "end.json", record))     # 1
        if conn is not None and reply is not None:                          # 2
            reply["end"] = record
            self._quietly("reply", lambda: self._send(conn, reply))
        self._quietly("recording", self._finish_recording)                  # an end without ``stop``
        self._quietly("emulator", lambda: self.emu is not None and self.emu.close())    # 3
        self._quietly("listener", self._close_listener)                     # 4
        if self.slot is not None:                                           # 5
            self._quietly("slot", self._release_live_slot)
        if not wrote:                                                       # the emulator is closed: memory may be free now
            self._quietly("end.json", lambda: _write_json(self.dir / "end.json", record))
        self._quietly("sd", lambda: self._slim(reason))                     # 6
        if self.lock is not None:                                           # 7
            self._quietly("lock", self.lock.release)

    def _end_record(self, reason: str, total: int, fields: Dict[str, Any]) -> Dict[str, Any]:
        return {"reason": reason, "exit_code": EXIT_OF_REASON.get(reason, 13), "session": self.name,
                "sd_kept": not (reason == "stopped" and not self.keep),
                "frame_total": total, "wall_s": round(time.time() - self.began, 1),
                "ended_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "shots": [str(p) for p in newest_shots(self.dir)],
                "host_log_tail": tail_lines(self.dir / "host.log"),
                "worker_err_tail": tail_lines(self.dir / "worker.err"),
                "holder_log_tail": tail_lines(self.dir / "holder.log"), **fields}

    @staticmethod
    def _quietly(step: str, action: Callable[[], Any]) -> bool:
        """Run one end step; True when it did not raise. A failure is logged and the end goes on (D7)."""
        try:
            action()
            return True
        except Exception as exc:                            # an end must finish: say what failed in holder.log
            _log(f"holder: end step {step} failed: {type(exc).__name__}: {exc}")
            return False

    def _close_listener(self) -> None:
        if self.listener is not None:
            self.listener.close()
        if sys.platform == "win32":
            return                                          # a pipe name goes away with its last handle
        try:
            os.unlink(self.address)
        except (FileNotFoundError, TypeError):
            pass

    def _slim(self, reason: str) -> None:
        stopped = reason == "stopped"
        sd = sd_folder(self.dir)
        targets = [self.dir / "host.map", self.dir / _calls.RING_NAME]     # calls.txt stays
        sys_dir = self.dir / "sys"
        if stopped and not self.keep:
            targets.append(sys_dir)
        elif sys_dir.is_dir():                              # everything but sys/Azahar/sdmc, so copy-sd still works
            targets.extend(p for p in sys_dir.iterdir() if p.name != sd.parent.name)
            azahar = sd.parent
            if azahar.is_dir():
                targets.extend(p for p in azahar.iterdir() if p.name != sd.name)
        for target in targets:
            for attempt in range(5):
                try:
                    if target.is_dir() and not target.is_symlink():
                        shutil.rmtree(target)
                    elif target.exists() or target.is_symlink():
                        target.unlink()
                    break
                except OSError:
                    time.sleep(0.2)


class _Cap(RuntimeError):
    """The live cap was full when the holder took its slot."""


class _SdLinkModified(RuntimeError):
    """A hard-linked SD file's source changed (m4)."""

    def __init__(self, files: List[str]) -> None:
        super().__init__("a hard-linked SD source changed: " + ", ".join(files))
        self.files = files


class _Console(RuntimeError):
    """The holder found a console window (Windows): a loud failure, never a silent window."""


def _tree_link_bytes(folder: Path) -> int:
    """The bytes of regular files under ``folder`` with more than one link: a state save hard-links or clones them
    instead of copying (best effort; the count is taken just before the save)."""
    total = 0
    for base, _, files in os.walk(folder):
        for name in files:
            try:
                st = os.lstat(os.path.join(base, name))
            except OSError:
                continue
            if stat.S_ISREG(st.st_mode) and st.st_nlink > 1:
                total += st.st_size
    return total


def _state_timeout(args: Dict[str, Any]) -> Optional[float]:
    """The ``timeout`` of a save-state or load-state request: None, or seconds above 0 (anything else is exit 2)."""
    value = args.get("timeout")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not value > 0:
        raise ArgumentError("timeout must be a number of seconds above 0")
    return float(value)


def _tree_bytes(folder: Path) -> int:
    total = 0
    for base, _, files in os.walk(folder):
        total += sum((Path(base) / name).stat().st_size for name in files if (Path(base) / name).exists())
    return total


def main(session_dir: str, emu_factory: Optional[Callable[..., Any]] = None) -> int:
    """The holder process: send stdout, stderr and faulthandler to ``holder.log``, apply the saved environment
    allowlist and serve."""
    folder = Path(session_dir)
    log = open(folder / "holder.log", "a", buffering=1, encoding="utf-8")
    sys.stdout = sys.stderr = log
    if sys.platform != "win32":
        os.dup2(log.fileno(), 1)
        os.dup2(log.fileno(), 2)
    faulthandler.enable(file=log)
    session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    os.environ.update(session.get("env", {}))
    return serve(folder, emu_factory or Emulator)


def serve(session_dir: Path, emu_factory: Callable[..., Any] = Emulator) -> int:
    """Run one session in ``session_dir`` (it holds ``session.json`` and ``authkey``) until it ends; returns 0."""
    return Holder(Path(session_dir), emu_factory).run()
