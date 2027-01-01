"""Live sessions: an emulator that stays open between calls (docs/plans/phase-10.md D2, D5, D6, D17).

``start`` makes a holder process (``_live_holder``) that owns one ``Emulator`` and outlives the caller; every other
call opens one connection to it, sends one request and closes. The command line (``python -m libazahar live ...``) is a
thin printer over this module.

    from libazahar import live
    s = live.start("s1", "game.3dsx", log="testapp/log.txt")
    r = s.do("press A 6; wait 30; shot")
    s.stop()
"""
from __future__ import annotations

import argparse
import base64
import dataclasses
import json
import os
import re
import shutil
import signal
import stat
import sys
import time
from dataclasses import dataclass, field
from multiprocessing.connection import AuthenticationError, Client, answer_challenge, deliver_challenge
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from . import _appfile, _cfg, _keyboard, _links, _live_sd, _past, _paths, _sdfault, _settings, _slots
from . import elf as _elf
from ._live_proto import (CAMERA_DIR, LAST_FAILED_MARK, LAST_REFUSED, LIVE_PROTOCOL, NFC_DIR, copy_name,
                          require as _require_protocol, restart_message, folder_digest)
from ._live_sd import DEFAULT_LINK_MIN, check_rel, copy_out
from ._live_spawn import route_name, spawn_holder
from ._model import MODELS, TIMES_HELP, times_of
from .emulator import APP_MEMORY, NET_MODES, REWIND_LINKS, sd_folder
from ._thumb import Thumb
from .errors import (ArgumentError, BootError, HostError, HostTimeout, KeyboardError, LibAzaharError, SessionEnded, SessionNotFound,
                     SlotTimeout)
from ._live_steps import MAX_FRAMES, _split as _split_steps
from ._callstop import parse_call
from ._stick import expand_paths
from ._picture_in import WHICH, camera_ids
from ._rewind import Rewind
from .memory import Domain
from .nfc import NfcState
from ._unwind import Frame
from .results import SaveInfo, ThreadInfo
from .title import TitleInfo, title_info

__all__ = ["start", "attach", "LiveSession", "DoResult", "SessionInfo", "sessions", "clean", "live_root", "command_live"]

REMOVE_WAIT_S = 5.0 if os.name == "nt" else 0.0       # clean: how long a file still in use is tried again
NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
DEFAULT_MAX = 2
MAX_LIVE = 4
POLL_S = 0.05
WATCH_STEP_S = 0.5                   # how often a call that waits looks whether its holder still runs
GONE_WAIT_S = 1.0                    # how long a call waits for a silent holder's end record or its lock to go
CLAIM_TRIES = 200
LOCK_TRIES = 10
LOCK_TRY_S = 0.02
ENV_EXACT = frozenset(["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "LOCALAPPDATA",
                       "APPDATA", "USERPROFILE", "USERNAME", "HOME", "NUMBER_OF_PROCESSORS", "TMPDIR"])
ENV_PREFIXES = ("LAZ_", "VK_", "MVK_", "PROCESSOR_")
TEST_SEAMS = ("LAZ_LIVE_TESTING", "LAZ_LIVE_HOLDER_SNIPPET", "LAZ_LIVE_IDLE_S", "LAZ_LIVE_CLIENT_WAIT_S",
              "LAZ_LIVE_SD_MODE", "LAZ_FAKE_")          # kept only while the caller itself has LAZ_LIVE_TESTING=1
CALL_WAIT_S = 600.0
EXIT_BUSY = 13
EXIT_GONE = 14


def live_root() -> Path:
    """The folder of all sessions: ``LAZ_LIVE_DIR``, else ``~/Library/Caches/libazahar-py/live`` (Linux: ``$XDG_CACHE_HOME`` or ``~/.cache``; Windows:
    ``%LOCALAPPDATA%\\libazahar-py\\live``)."""
    text = os.environ.get("LAZ_LIVE_DIR")
    if text:
        return Path(text).resolve()
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "libazahar-py" / "live"
    return _paths.cache_dir("live")


def allowed_env(environ: Dict[str, str]) -> Dict[str, str]:
    """The part of ``environ`` a session may keep (D16): ``LAZ_*``, ``VK_*``, ``MVK_*``, ``PROCESSOR_*`` and a short list
    of system names. Never ``SSH_*``, never tokens. The test seams (``TEST_SEAMS``) pass only when the caller has
    ``LAZ_LIVE_TESTING=1``. The holder is started with exactly this environment (m8)."""
    testing = environ.get("LAZ_LIVE_TESTING") == "1"
    return {k: v for k, v in environ.items()
            if (k.upper() in ENV_EXACT or k.startswith(ENV_PREFIXES)) and (testing or not k.startswith(TEST_SEAMS))}


def _check_name(name: str) -> str:
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise ArgumentError(f"session name {name!r} must match [A-Za-z0-9_-]{{1,32}}")
    return name


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _held(path: Path) -> bool:
    """True when the lock file ``path`` exists and somebody holds it (never creates it)."""
    return path.exists() and not _slots.probe_free(path)


def _alive(folder: Path) -> bool:
    """A session is alive while ``holder.lock`` or ``start.lock`` is held (D5)."""
    return _held(folder / "holder.lock") or _held(folder / "start.lock")


def _stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


# ---- start ----
def _max_sessions(value: Optional[int]) -> int:
    text = os.environ.get("LAZ_LIVE_MAX")
    try:
        chosen = value if value is not None else int(text) if text else DEFAULT_MAX
    except ValueError:
        raise ArgumentError(f"LAZ_LIVE_MAX={text!r} must be a whole number 1..{MAX_LIVE}") from None
    if not 1 <= chosen <= MAX_LIVE:
        raise ArgumentError(f"the live session cap {chosen} must be 1..{MAX_LIVE}")
    return chosen


def _check_cap(root: Path, limit: int) -> None:
    folder = root / "slots"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if all(not _slots.probe_free(folder / f"slot-{k}.lock") for k in range(limit)):
        raise HostError(f"cap {limit} of {limit}: stop a live session first (live list)")


def _check_alone() -> None:
    alone = os.environ.get("LAZ_LIVE_ALONE_FILE")
    if alone and os.path.exists(alone) and os.environ.get("LAZ_LIVE_ALONE_OK") != "1":
        raise HostError("PC reserved (ALONE)")


def _claim(root: Path, name: str) -> Tuple[Path, _slots.Slot]:
    """Make ``<root>/<name>`` and hold its ``start.lock``. The check, the move of a dead folder and the lock are done
    under one short ``<name>.claim`` lock, so two ``start`` calls for one name cannot both win."""
    claim = None
    for _ in range(CLAIM_TRIES):
        claim = _slots.try_lock(root / f".{name}.claim")
        if claim is not None:
            break
        time.sleep(0.02)
    if claim is None:
        raise HostError(f"cannot claim the name {name}: another start holds the claim")
    try:
        folder = root / name
        for _ in range(3):
            try:
                folder.mkdir(mode=0o700)
                break
            except FileExistsError:
                if _alive(folder):
                    raise ArgumentError(f"session {name} is already running") from None
                _retire(root, folder, name)
        else:
            raise HostError(f"cannot make the session folder {folder}")
        os.chmod(folder, 0o700)
        if sys.platform == "win32":                 # m2: the folder is the user's alone before any file is made in it
            _protect_folder(folder)
        lock = None
        for _ in range(LOCK_TRIES):                 # m7: a list or clean probe holds the lock for a moment: retry ~200 ms
            lock = _slots.try_lock(folder / "start.lock")
            if lock is not None:
                break
            time.sleep(LOCK_TRY_S)
        if lock is None:
            raise ArgumentError(f"session {name} is already running")
        return folder, lock
    finally:
        claim.release()


def _retire(root: Path, folder: Path, name: str) -> None:
    """Move a dead session's folder to ``_ended/<name>-<UTC stamp>``."""
    ended = root / "_ended"
    ended.mkdir(mode=0o700, exist_ok=True)
    target = ended / f"{name}-{_stamp()}"
    count = 1
    while target.exists():
        count += 1
        target = ended / f"{name}-{_stamp()}-{count}"
    os.rename(folder, target)


def _pairs(items: Sequence[Any], what: str) -> List[List[str]]:
    """``SRC=REL`` strings (or ``(src, rel)`` pairs) as ``[absolute src, clean rel]``."""
    out = []
    for item in items:
        if isinstance(item, str):
            src, sep, rel = item.rpartition("=")
            if not sep or not src:
                raise ArgumentError(f"{what} {item!r} must be SRC=REL")
        else:
            src, rel = item
        path = Path(src).resolve()
        if not path.is_file():
            raise ArgumentError(f"{what} source {src} is not a file")
        out.append([str(path), check_rel(str(rel))])
    return out


def resolve_watch(entries: Sequence[str], elf: Any) -> List[Dict[str, Any]]:
    """``TARGET:BYTES`` entries as ``[{"target", "addr", "len"}]``; ArgumentError (exit 2) for a bad entry, a symbol
    without ``elf``, more than ``AZH_MAX_WATCH`` entries or a range past the end of the address space."""
    from . import _abi
    from ._cli import _watch_entry
    if not entries:
        return []
    if len(entries) > _abi.AZH_MAX_WATCH:
        raise ArgumentError(f"--watch: {len(entries)} entries, at most {_abi.AZH_MAX_WATCH}")
    table = _elf.symbols(elf) if elf else {}
    rows = []
    for text in entries:
        addr, count = _watch_entry(text, table, bool(elf), "BYTES", _elf.MAX_PEEK_BYTES)
        if addr + count > 1 << 32:
            raise ArgumentError(f"--watch {text!r}: 0x{addr:08x}+{count} passes the end of the 4 GiB address space")
        rows.append({"target": text.rpartition(":")[0], "addr": addr, "len": count})
    return rows


def start(name: str, app: Any, *, sd_seed: Any = None, sd_files: Sequence[Any] = (), sd_links: Sequence[Any] = (),
          link_min: Optional[int] = None, state: Any = None, idle_min: float = 30, exact: Optional[bool] = None,
          fault: str = "die", log: Optional[str] = None, max_sessions: Optional[int] = None, slot_wait: float = 60,
          boot_timeout: float = 300, wait: bool = True, elf: Any = None,
          watch: Sequence[str] = (), motion: bool = False, cheats: Any = None,
          keyboard_text: Optional[str] = None, stereo: bool = False, mic: Any = None,
          home: Any = False, exact_watch: bool = False, camera: Any = None, username: Optional[str] = None,
          birthday: Optional[Tuple[int, int]] = None, patch: Any = None, mods: Any = None,
          rewind: Any = None, past: bool = False, fixed_ids: bool = False, leave_links_out: bool = False,
          model: Optional[str] = None, keep: bool = False, installed: Sequence[Any] = (), after_end: str = "close",
          net: str = "on", app_memory: Optional[int] = None, speedup: bool = False, strict: bool = False,
          times: Optional[str] = None, align_stop: bool = False) -> "LiveSession":
    """Start a live session ``name`` on ``app`` and return it (after ``ready`` unless ``wait=False``).

    ``sd_seed`` is a folder for the SD card; ``sd_files`` ``SRC=REL`` entries always copied (they replace the seed's
    file), ``sd_links`` ``SRC=REL`` entries placed by clone or hard link; ``link_min`` the size in bytes from which a
    seed file is linked. ``exact=False`` and ``fault="off"`` turn the exact inputs and stop-on-fault off; ``log`` is an
    SD file whose new bytes each ``do`` reports. ``watch`` is ``TARGET:BYTES`` entries (TARGET a symbol of ``elf`` or a
    ``0x`` address, BYTES 1..4096, at most 32), resolved here before boot; each ``do`` reply then carries their bytes.
    ``motion=True`` lets the guest read the ``motion`` step's accel and gyro; ``cheats`` is a Gateway cheat file, copied into
    the session folder and placed before boot; ``keyboard_text`` is the text the app's keyboard returns (1 to 10
    characters, one line; not with ``state``). ``stereo=True`` also saves the right eye of every shot (the shot's ``right`` key);
    ``mic`` is a WAV file the guest hears as the microphone, copied into the session folder (live protocol 5; USING 12c).
    ``home=True`` lets the ``home`` step press HOME and ``exact_watch=True`` boots the emulator with exact watchpoints
    (both boot-time, live protocol 6; USING 2b). ``camera`` is the PNG file the guest's cameras show from the start, or
    ``{which: file}`` as ``Emulator(camera=)`` takes it, copied into the session folder (live protocol 8; USING 12e).
    ``username``, ``birthday`` ``(month, day)``, ``patch`` (an IPS or BPS file, copied into the session folder) and
    ``mods`` (a folder of replaced files) are ``Emulator``'s (live protocol 9).
    ``rewind`` (True for the defaults, or a ``Rewind``; not with ``mic``) lets ``back`` go back (live protocol 9).
    ``fixed_ids=True`` gives the console the same ids in every new session (not with ``state``).
    ``leave_links_out=True`` places the ``sd_links`` files as ``Emulator(sd_links=)`` does, so never your own file, and
    every ``save_state`` of the session leaves them out (needs ``sd_links`` or a ``state`` that left files out; both
    switches are live protocol 11).
    ``model`` (``"old"`` or ``"new"`` 3DS) is ``Emulator(model=)`` (live protocol 12). ``speedup``, ``strict`` and
    ``times`` are ``Emulator``'s too (live protocol 14), and so is ``align_stop`` (live protocol 21).
    ``keep=True`` (``live start --keep``) keeps the session when the program crashes, faults or exits: it then takes
    ``status``, ``reboot``, ``load-state`` and ``stop``. ``installed`` is ``.cia`` files put in the emulated SD before the
    boot (``Emulator(installed=)``; needs ``home``). Both need live protocol 13.
    Raises ArgumentError (exit 2), BootError (3), HostTimeout (12) and
    HostError (13: cap full, ALONE, host crash).
    """
    _check_name(name)
    app_path = Path(app).resolve()
    if not app_path.is_file():
        raise ArgumentError(f"app {app} is not a file")
    try:
        _appfile.check_plain(app_path)      # here: from the holder the refusal comes back inside a traceback
    except OSError as exc:
        raise HostError(f"cannot read {app_path}: {exc.strerror or exc}") from exc
    if fault not in ("die", "off"):
        raise ArgumentError("fault must be die or off")
    if model is not None and model not in MODELS:
        raise ArgumentError("model must be old or new")
    for given, what in ((speedup, "speedup"), (strict, "strict"), (align_stop, "align_stop")):
        if not isinstance(given, bool):
            raise ArgumentError(f"{what} must be True or False, got {given!r}")
    if speedup and model == "old":
        raise ArgumentError("speedup=True is the fast mode of a New 3DS: an Old 3DS has none")
    times = ",".join(times_of(times)) or None
    if after_end not in ("close", "stay"):
        raise ArgumentError("after_end must be 'close' or 'stay'")
    if net not in NET_MODES:
        raise ArgumentError("net must be on, off or loopback")
    if app_memory is not None and app_memory not in APP_MEMORY:
        raise ArgumentError(f"app_memory must be one of {', '.join(map(str, APP_MEMORY))} (MB)")
    if sd_seed is not None and not Path(sd_seed).is_dir():
        raise ArgumentError(f"sd_seed {sd_seed} is not a folder")
    if state is not None and not Path(state).exists():
        raise ArgumentError(f"state {state} does not exist")
    if log is not None:
        check_rel(log)
    files, links = _pairs(sd_files, "sd-file"), _pairs(sd_links, "sd-link")
    titles = [Path(p).resolve() for p in installed]
    for given, path in zip(installed, titles):
        if not path.is_file():
            raise ArgumentError(f"installed file {given} cannot be read: no such file")
    cheats_src = _check_cheats(cheats)
    mic_src = _check_mic(mic)
    pictures = _check_camera(camera)
    _check_keyboard_text(keyboard_text, state)
    _check_user(username, birthday, keyboard_text, state)
    patch_src = _check_patch(patch)
    rewind_args = _check_rewind(rewind, mic)
    if past and rewind_args is None:
        raise ArgumentError("past needs rewind: live start --rewind EVERY,KEEP,MB --past")
    if past:
        _past.check_boot({}, sd_links)
    if fixed_ids and state is not None:
        raise ArgumentError("--fixed-ids does not go with --state: the state has its own ids")
    if leave_links_out:
        _check_leave_links_out(files, links, state, rewind_args)
    mods_dir = _check_mods(mods)
    watches = resolve_watch(watch, elf)
    limit = _max_sessions(max_sessions)
    route = route_name()
    root = live_root()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    _check_alone()
    if sys.platform == "win32":
        _protect_root(root)
    folder, start_lock = _claim(root, name)         # the name first: a running name is 2, a full cap 13 (m6)
    try:
        _check_cap(root, limit)
        if sys.platform == "win32":
            from ._live_win import check_ram
            check_ram(_held_live_slots(root, limit))
    except BaseException:
        start_lock.release()
        shutil.rmtree(folder, ignore_errors=True)   # nothing spawned: the empty folder goes
        raise
    try:
        config = {"name": name, "app": str(app_path), "elf": str(Path(elf).resolve()) if elf else None,
                  "sd_seed": str(Path(sd_seed).resolve()) if sd_seed else None, "sd_files": files, "sd_links": links,
                  "watch": watches, "link_min": _link_min(link_min, leave_links_out),
                  "state": str(Path(state).resolve()) if state else None, "idle_min": idle_min, "exact": exact,
                  "fault": fault, "log": log, "max": limit, "slot_wait": slot_wait, "boot_timeout": boot_timeout,
                  "live_root": str(root), "env": allowed_env(dict(os.environ)), "created": time.time(),
                  "route": route, "protocol": LIVE_PROTOCOL, "title": _title_of(app_path), "motion": bool(motion),
                  "cheats": str(folder / CHEATS_COPY) if cheats_src else None, "keyboard_text": keyboard_text,
                  "stereo": bool(stereo), "mic": str(folder / MIC_COPY) if mic_src else None,
                  "home": "hold" if home == "hold" else bool(home), "stay": after_end == "stay",
                  "net": None if net == "on" else net, "app_memory": app_memory, "exact_watch": bool(exact_watch),
                  "camera": [[which, str(folder / CAMERA_DIR / copy_name(data, ".png"))] for which, data in pictures],
                  "username": username, "birthday": list(birthday) if birthday is not None else None,
                  "patch": str(folder / PATCH_COPY) if patch_src else None,
                  "mods": str(mods_dir) if mods_dir else None,
                  "mods_sha256": folder_digest(mods_dir) if mods_dir else None, "rewind": rewind_args, "past": bool(past),
                  "fixed_ids": bool(fixed_ids), "leave_links_out": bool(leave_links_out), "model": model,
                  "keep_alive": bool(keep), "installed": [str(p) for p in titles], "speedup": speedup, "strict": strict,
                  "times": times, "align_stop": align_stop}
        if cheats_src is not None:                  # before the holder boots: the emulator reads the file at boot
            _write_private(folder / CHEATS_COPY, cheats_src.read_bytes())
        if mic_src is not None:                     # the holder's emulator converts it at boot
            _write_private(folder / MIC_COPY, mic_src.read_bytes())
        if patch_src is not None:                   # the holder's emulator applies it at boot
            _write_private(folder / PATCH_COPY, patch_src.read_bytes())
        if pictures:                                # the holder's emulator reads them at boot
            (folder / CAMERA_DIR).mkdir(mode=0o700)
        for (_, copy), (_, data) in zip(config["camera"], pictures):
            _write_private(Path(copy), data)
        _write_private(folder / "session.json", json.dumps(config, ensure_ascii=True).encode("ascii"))
        _write_private(folder / "authkey", os.urandom(32))
        pid = spawn_holder(folder)
        ready = _wait_ready(folder, pid, slot_wait + boot_timeout + 10, wait)
    finally:
        start_lock.release()
    session = LiveSession(name, folder, ready)
    old_keys = [(5, "--stereo and --mic")] * bool(stereo or mic_src is not None) + \
               [(6, "--home and --exact-watch")] * bool(home or exact_watch) + \
               [(8, "--camera")] * bool(pictures) + \
               [(9, flag) for flag, value in (("--username", username), ("--birthday", birthday), ("--patch", patch),
                                              ("--mods", mods), ("--rewind", rewind_args)) if value is not None] + \
               [(11, "--fixed-ids")] * bool(fixed_ids) + [(11, "--leave-links-out")] * bool(leave_links_out) + \
               [(12, "--model")] * (model is not None) + \
               [(13, "--keep")] * bool(keep) + [(13, "--installed")] * bool(installed) + \
               [(13, "--stay")] * (after_end == "stay") + [(13, "--home hold")] * (home == "hold") + \
               [(13, "--net")] * (net != "on") + [(13, "--app-memory")] * (app_memory is not None) + \
               [(15, "--past")] * bool(past) + [(14, "--speedup")] * speedup + [(14, "--strict")] * strict + [(14, "--times")] * (times is not None) + \
               [(21, "--align-stop")] * align_stop
    if old_keys and wait:
        try:
            for needed, what in old_keys:                        # a holder of older code ignores these keys: say so
                _require_protocol(ready, what, needed)
        except ArgumentError:
            try:
                session.stop()                                   # the refused start leaves no running session in the slot
            except (LibAzaharError, OSError):
                pass
            raise
    return session


def _check_leave_links_out(files: Sequence[Sequence[str]], links: Sequence[Sequence[str]], state: Any,
                           rewind: Optional[List[int]]) -> None:
    """The refusals of ``leave_links_out=True``, before anything is made (ArgumentError, exit 2)."""
    both = {rel.casefold() for _, rel in files} & {rel.casefold() for _, rel in links}
    if both:
        raise ArgumentError(f"--leave-links-out: {', '.join(sorted(both))} is named by both --sd-file and --sd-link")
    _links.check_places([rel for _, rel in links])      # the Emulator places them and would refuse in the holder
    if not links:
        if state is None:
            raise ArgumentError("--leave-links-out needs --sd-link: no file is linked")
        if not _links.left_out(Path(state)):
            raise ArgumentError("--leave-links-out needs --sd-link: the state left no file out")
    if rewind is not None and _links.way() == "link":
        raise ArgumentError(REWIND_LINKS)


def _link_min(link_min: Optional[int], leave_links_out: bool) -> int:
    """The size from which a seed file is linked. With ``leave_links_out`` on the ``link`` way, nothing of the seed is
    hard-linked, so that no state shares bytes with its source."""
    if leave_links_out and _live_sd.default_mode() == "link":
        return sys.maxsize
    return DEFAULT_LINK_MIN if link_min is None else int(link_min)


CHEATS_COPY = "cheats.txt"          # the session folder's copy of ``--cheats FILE``; the recipe's replay reads it


MIC_COPY = "mic.wav"                # the session folder's copy of ``--mic FILE``; the recipe's replay reads it


PATCH_COPY = "patch.bin"            # the session folder's copy of ``--patch FILE`` (IPS or BPS, known by its bytes)


def _check_user(username: Optional[str], birthday: Optional[Tuple[int, int]], keyboard_text: Optional[str],
                state: Any) -> None:
    """ArgumentError for a user name or birthday ``Emulator`` would refuse, or a name of two lines."""
    if username is None and birthday is None:
        return
    if state is not None:
        raise ArgumentError("username and birthday cannot be combined with a state: the state carries its own")
    if birthday is not None:
        _cfg.encode_birthday(birthday)
    if username is None:
        return
    if keyboard_text is not None:
        raise ArgumentError("username cannot be combined with keyboard_text: both set the console's user name")
    _cfg.encode(username, "username")
    if "\n" in username or "\r" in username:
        raise ArgumentError("username must be one line")


def _check_rewind(rewind: Any, mic: Any) -> Optional[List[int]]:
    """``[every, keep, max_mb]`` of the session's rewind, or None; ArgumentError for another value or with ``mic``."""
    if rewind is None or rewind is False:
        return None
    options = Rewind() if rewind is True else rewind
    if not isinstance(options, Rewind):
        raise ArgumentError(f"rewind must be True or a Rewind(), got {rewind!r}")
    if mic is not None:
        raise ArgumentError("rewind does not go with mic: a replay would hear other sound")
    return [options.every, options.keep, options.max_mb]


def _parse_rewind(text: Optional[str]) -> Any:
    """``--rewind`` (the defaults) or ``--rewind=EVERY,KEEP,MB``."""
    if text is None:
        return None
    if not text:
        return True
    try:
        every, keep, max_mb = (int(word) for word in text.split(","))
    except ValueError:
        raise ArgumentError(f"--rewind takes EVERY,KEEP,MB (three integers), got {text!r}") from None
    return Rewind(every, keep, max_mb)


def _check_patch(patch: Any) -> Optional[Path]:
    """The resolved patch file, or None; ArgumentError for a path that is not a file."""
    if patch is None:
        return None
    path = Path(patch).resolve()
    if not path.is_file():
        raise ArgumentError(f"patch {patch} is not a file")
    return path


def _check_mods(mods: Any) -> Optional[Path]:
    """The resolved mods folder, or None; ArgumentError for a path that is not a folder."""
    if mods is None:
        return None
    path = Path(mods).resolve()
    if not path.is_dir():
        raise ArgumentError(f"mods {mods} is not a folder")
    return path


def _check_mic(mic: Any) -> Optional[Path]:
    """The resolved microphone WAV, or None; ArgumentError for a path that is not a readable file."""
    if mic is None:
        return None
    path = Path(mic).resolve()
    try:
        path.read_bytes()
    except OSError as exc:
        raise ArgumentError(f"mic file {mic} cannot be read: {exc.strerror or exc}") from exc
    return path


def _check_camera(camera: Any) -> List[Tuple[str, bytes]]:
    """``start(camera=)`` as ``(which, the file's bytes)`` pairs; ArgumentError for an unknown name or a file that cannot
    be read. The emulator checks the pictures themselves at boot."""
    if camera is None:
        return []
    named = camera if isinstance(camera, Mapping) else {"all": camera}
    pairs: List[Tuple[str, bytes]] = []
    for which, picture in named.items():
        camera_ids(which)
        if not isinstance(picture, (str, Path)):
            raise ArgumentError(f"a live session's camera picture must be the path of a PNG file, not {type(picture).__name__}")
        try:
            pairs.append((which, Path(picture).read_bytes()))
        except OSError as exc:
            raise ArgumentError(f"camera picture {picture} cannot be read: {exc.strerror or exc}") from exc
    return pairs


def _check_cheats(cheats: Any) -> Optional[Path]:
    """The resolved cheat file, or None; ArgumentError for a path that is not a readable file."""
    if cheats is None:
        return None
    path = Path(cheats).resolve()
    try:
        path.read_bytes()
    except OSError as exc:
        raise ArgumentError(f"cheats file {cheats} cannot be read: {exc.strerror or exc}") from exc
    return path


def _check_keyboard_text(text: Optional[str], state: Any) -> None:
    """ArgumentError for keyboard text the console name cannot hold, a line break (the recipe header is lines) or a state."""
    if text is None:
        return
    if state is not None:
        raise ArgumentError("keyboard_text cannot be combined with a state: the state carries its own console name")
    _cfg.encode(text)
    if "\n" in text or "\r" in text:
        raise ArgumentError("keyboard_text must be one line")


def _title_of(app: Path) -> Dict[str, Any]:
    """The app's ``TitleInfo`` as a JSON dict for ``session.json``; a file with no title block (an ELF) is ``kind`` unknown."""
    try:
        return title_info(app).as_dict()
    except (ArgumentError, OSError):
        return TitleInfo(app, "unknown").as_dict()


def _held_live_slots(root: Path, limit: int) -> int:
    """How many of the ``limit`` live slots are held now."""
    folder = root / "slots"
    return sum(1 for k in range(limit) if not _slots.probe_free(folder / f"slot-{k}.lock"))


def _protect_folder(folder: Path) -> None:
    """Windows (D16, m2): ``folder`` to the current user alone. On failure the empty folder is removed and the
    HostError goes on (nothing was made in it yet, so there is nothing to retire)."""
    from ._live_win import protect
    try:
        protect(folder)
    except HostError:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def _protect_root(root: Path) -> None:
    """Windows (m2): the live root, once (marker ``.protected``): its children (``slots``, the claim and lock files,
    every session folder) inherit the user-only ACL, so another account cannot take slot files and fill the cap."""
    marker = root / ".protected"
    if marker.exists():
        return
    from ._live_win import protect
    protect(root)
    marker.write_text("1\n", encoding="ascii")


def _write_private(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


def _raise_for_end(name: str, end: Dict[str, Any]) -> None:
    """The error a ``start`` or ``wait`` raises when the session ended instead of getting ready."""
    code, text = int(end.get("exit_code") or 0), f"session {name} ended during boot: {end.get('reason')}"
    if end.get("error"):
        text += f" ({end['error']})"
    tail = end.get("holder_log_tail")
    if tail:
        text += f"\n--- holder.log tail ---\n{tail}"
    if code == 2:
        raise ArgumentError(text)
    if code == 3:
        raise BootError(text)
    if code == 12:
        raise HostTimeout("start", 0.0, text)
    raise HostError(text)


def _wait_ready(folder: Path, pid: Optional[int], limit: float, wait: bool) -> Dict[str, Any]:
    """Wait for ``ready.json`` (or, with ``wait=False``, for ``holder.lock`` to be held). On ``end.json`` raise by its
    exit code; on the time limit end the holder if ``pid`` is ours (a start's own spawn) and raise HostTimeout."""
    name = folder.name
    began = time.monotonic()
    seen_held = False
    while True:
        end = _read_json(folder / "end.json")
        if end is not None:
            _raise_for_end(name, end)
        ready = _read_json(folder / "ready.json")
        if ready is not None:
            return ready
        held = _held(folder / "holder.lock")
        if not wait and held:
            return {"state": "booting", "name": name, "pid": pid}
        if held:
            seen_held = True
        elif seen_held and _read_json(folder / "ready.json") is None and _read_json(folder / "end.json") is None:
            record = {"reason": "crashed", "exit_code": 13, "error": "the holder died",
                      "holder_log_tail": _tail(folder / "holder.log")}
            try:
                _write_json_file(folder / "end.json", record)
            except OSError:                                 # no record can be written: raise from the one in memory
                _raise_for_end(name, record)
            continue
        if time.monotonic() - began > limit:
            if pid is not None:
                _kill_own(pid)
                try:
                    _write_json_file(folder / "end.json", {"reason": "boot-timeout", "exit_code": 12,
                                                           "error": f"not ready after {limit:g} s",
                                                           "holder_log_tail": _tail(folder / "holder.log")})
                except OSError:
                    pass
            tail = _tail(folder / "holder.log")
            late = HostTimeout("start", limit)
            if tail:
                late.args = (f"{late}\n--- holder.log tail ---\n{tail}",)
            raise late
        time.sleep(POLL_S)


def _kill_own(pid: int) -> None:
    """End a holder this call started, by its pid."""
    try:
        os.kill(pid, signal.SIGTERM if sys.platform == "win32" else signal.SIGKILL)   # Windows: TerminateProcess
    except (ProcessLookupError, PermissionError, OSError):
        pass


def _write_json_file(path: Path, data: Any) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=True), encoding="ascii")
    os.replace(tmp, path)


def _tail(path: Path, lines: int = 20) -> str:
    try:
        return "\n".join(path.read_bytes()[-65536:].decode("utf-8", "replace").splitlines()[-lines:])
    except OSError:
        return ""


# ---- results ----
@dataclass(frozen=True)
class DoResult:
    """What one ``do`` did (the reply of D8, minus the end record). ``fault`` is a dict (addr, pc, kind, size, frame,
    count) when the batch ended on a memory fault; ``end`` is the end record when this call ended the session."""

    frames: int
    frame_total: int
    stopped_by: str
    wall_s: float
    shots: Tuple[Dict[str, Any], ...]
    log: Tuple[str, ...]
    log_more: int
    recipe: Dict[str, Any]
    fault: Optional[Dict[str, Any]] = None
    end: Optional[Dict[str, Any]] = None
    exit_code: int = 0
    audio: Optional[Dict[str, Any]] = None      # {"path", "frames", "rate"} of the WAV when ``audio=True`` gave samples
    events: Tuple[Dict[str, Any], ...] = ()     # app starts, ends, jumps, HOME and crashes in these frames (lazpy.10)
    crash: Optional[Dict[str, Any]] = None      # the crash record when ``stopped_by`` is ``app_crashed`` (--stay)


@dataclass(frozen=True)
class SessionInfo:
    """One row of ``sessions()``."""

    name: str
    state: str
    pid: Optional[int]
    frames: int
    idle_s: Optional[float]
    app: str
    size_mb: float
    route: str
    folder: Path = field(default=Path("."))
    title: str = ""


# ---- a connection to one holder ----
class _Watched:
    """A connection as the authkey challenge uses it: every read first waits for the holder, watching that it lives."""

    def __init__(self, session: "LiveSession", conn: Any, info: Dict[str, Any]) -> None:
        self.session, self.conn, self.info = session, conn, info

    def send_bytes(self, data: bytes) -> None:
        self.conn.send_bytes(data)

    def recv_bytes(self, maxlength: Optional[int] = None) -> bytes:
        self.session._await_holder(self.conn, self.info)
        return self.conn.recv_bytes(maxlength)


class LiveSession:
    """A handle on one session. Each method opens one connection, sends one request and closes it, so any number of
    processes can attach to the same session; calls are serialised by ``call.lock``."""

    def __init__(self, name: str, folder: Path, ready: Optional[Dict[str, Any]] = None) -> None:
        self.name = name
        self.folder = Path(folder)
        self.ready = ready or {}

    # -- plumbing --
    def _end_record(self) -> Optional[Dict[str, Any]]:
        return _read_json(self.folder / "end.json")

    def _gone(self) -> LibAzaharError:
        """The error for a holder that did not answer: SessionEnded with its end record, or with a note. A holder that
        still holds its lock after a second dropped only this call, so it is not reported as ended."""
        end = self._end_record()
        deadline = time.monotonic() + GONE_WAIT_S               # a killed holder's lock goes a moment after its connection
        while end is None and _alive(self.folder) and time.monotonic() < deadline:
            time.sleep(POLL_S)
            end = self._end_record()
        if end is None and _alive(self.folder):
            return HostError(f"session {self.name} gave no answer to this call, but it still runs: ask live status {self.name}, "
                             "then send the call again if it did not run (see holder.log)")
        if end is None:
            end = {"reason": "holder-died", "exit_code": 13, "holder_log_tail": _tail(self.folder / "holder.log")}
        return SessionEnded(self.name, end)

    def call(self, op: str, args: Optional[Dict[str, Any]] = None, wait: float = CALL_WAIT_S,
             timeout: Optional[float] = None) -> Dict[str, Any]:
        """Send one request and return the holder's reply dict (``ok``, ``exit_code``, ...). Raises SessionEnded when
        the session is not running, HostError (13) for ``busy`` or a holder that died mid-call, HostTimeout (12)."""
        if self._end_record() is not None:
            raise self._gone()
        info = _read_json(self.folder / "holder.json")
        if info is None:
            if _alive(self.folder):
                raise HostError(f"session {self.name} is still booting: live wait {self.name}")
            raise self._gone()
        lock = self._take_call_lock(wait)
        try:
            return self._exchange(info, op, args or {}, timeout)
        finally:
            lock.release()

    def _take_call_lock(self, wait: float) -> _slots.Slot:
        deadline = time.monotonic() + wait
        while True:
            lock = _slots.try_lock(self.folder / "call.lock")
            if lock is not None:
                return lock
            if time.monotonic() >= deadline:
                raise HostError(f"busy: another call to {self.name} is running (waited {wait:g} s)")
            time.sleep(POLL_S)

    def _exchange(self, info: Dict[str, Any], op: str, args: Dict[str, Any], timeout: Optional[float]) -> Dict[str, Any]:
        key = (self.folder / "authkey").read_bytes()
        try:
            family = "AF_PIPE" if str(info["address"]).startswith("\\\\.\\pipe\\") else "AF_UNIX"
            conn = Client(info["address"], family=family, authkey=None)
        except (OSError, EOFError):
            raise self._gone() from None
        try:
            answer_challenge(_Watched(self, conn, info), key)          # what Client(authkey=) does, but watched
            deliver_challenge(_Watched(self, conn, info), key)
            conn.send_bytes(json.dumps({"op": op, "args": args}, ensure_ascii=True).encode("ascii"))
            if not self._await_holder(conn, info, timeout):
                raise HostTimeout(op, timeout)
            return json.loads(conn.recv_bytes())
        except AuthenticationError as exc:
            raise HostError(f"the holder refused the key: {exc}") from exc
        except (EOFError, ConnectionError, OSError):
            time.sleep(0.2)                         # the holder writes end.json before it closes the connection
            raise self._gone() from None
        finally:
            conn.close()

    def _await_holder(self, conn: Any, info: Dict[str, Any], timeout: Optional[float] = None) -> bool:
        """Wait until ``conn`` can be read (True) or ``timeout`` seconds passed (False; None: no limit).

        A holder can die without the connection ever reaching its end (laz-1902), so while it waits this looks at the
        holder's lock: once it is free and nothing arrives for ``GONE_WAIT_S`` more, HostError (13, "crashed") when the
        holder left no end record, else SessionEnded (14). A live holder is waited for as long as it takes.
        """
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            step = WATCH_STEP_S if deadline is None else min(WATCH_STEP_S, max(deadline - time.monotonic(), 0.0))
            if conn.poll(step):
                return True
            if self._holder_left(info):
                if conn.poll(GONE_WAIT_S):          # its last bytes or its end of file may still be on the way
                    return True
                if self._end_record() is not None:
                    raise self._gone()
                raise HostError(f"session {self.name} crashed: its process ended while this call waited for the answer "
                                "(see holder.log)")
            if deadline is not None and time.monotonic() >= deadline:
                return False

    def _holder_left(self, info: Dict[str, Any]) -> bool:
        """True when the holder ``info`` names is gone: its lock is free, or a later start of this name holds it."""
        if not _held(self.folder / "holder.lock"):
            return True
        now = _read_json(self.folder / "holder.json")
        return now is not None and now != info

    # -- the verbs --
    def wait(self, timeout: Optional[float] = None) -> Dict[str, Any]:
        """Wait until the session is ready; returns the ready record. Raises HostTimeout, SessionEnded."""
        limit = float("inf") if timeout is None else float(timeout)
        began = time.monotonic()
        while True:
            end = self._end_record()
            if end is not None:
                raise SessionEnded(self.name, end)
            ready = _read_json(self.folder / "ready.json")
            if ready is not None:
                self.ready = ready
                return ready
            if not _alive(self.folder):
                raise self._gone()
            if time.monotonic() - began > limit:
                raise HostTimeout("wait", limit)
            time.sleep(POLL_S)

    def need_protocol(self, what: str, needed: int = 2) -> None:
        """Raise ArgumentError "restart the session: it runs older code" when this session's ``session.json`` has a
        protocol below ``needed`` (``what`` names the feature, USING 2b)."""
        _require_protocol(_read_json(self.folder / "session.json") or {}, what, needed)

    def _need_flag_protocol(self) -> None:
        """A session started with ``--stereo`` or ``--mic`` whose HOLDER reports a protocol below 5, or with ``--camera``
        and below 8, or with a protocol 9 start flag and below 9, gets the restart message. The holder's own ``ready.json`` is read (``session.json`` is written by the new client and always says
        5); a holder still booting has no ``ready.json`` yet, and ``start`` has already checked a waited start."""
        config = _read_json(self.folder / "session.json") or {}
        if config.get("stereo") or config.get("mic"):
            _require_protocol(_read_json(self.folder / "ready.json") or config, "--stereo and --mic", 5)
        if config.get("camera"):
            _require_protocol(_read_json(self.folder / "ready.json") or config, "--camera", 8)
        for key in ("username", "birthday", "patch", "mods", "rewind"):
            if config.get(key) is not None:
                _require_protocol(_read_json(self.folder / "ready.json") or config, f"--{key}", 9)

    def _new_op(self, op: str, args: Dict[str, Any], what: str, wait: float = CALL_WAIT_S,
                timeout: Optional[float] = None, needed: int = 2) -> Dict[str, Any]:
        """``call`` for an op of protocol ``needed``: the restart message instead of a holder's "unknown op"."""
        self.need_protocol(what, needed)
        reply = self.call(op, args, wait, timeout)
        message = str((reply.get("error") or {}).get("message", ""))
        if not reply.get("ok") and message.startswith("unknown op"):
            raise ArgumentError(restart_message(what, needed))
        return reply

    def do(self, steps: str, *, no_shot: bool = False, audio: bool = False, wait: float = CALL_WAIT_S,
           timeout: Optional[float] = None) -> DoResult:
        """Run steps (``press A 6; wait 30; shot``, USING 2b) and return a DoResult. A fault or a guest exit is a
        result with ``stopped_by`` ``fault`` / ``guest_exited`` and ``exit_code`` 11 / 10, not an exception.
        ``audio=True`` saves the segment's WAV (``shots/do-NNNN.wav``; the reply's ``audio``, in ``DoResult.audio``)."""
        self._need_flag_protocol()
        reply = self._do_reply(steps, no_shot, audio, wait, timeout)
        _raise_for_error(reply)
        return DoResult(frames=reply["frames"], frame_total=reply["frame_total"], stopped_by=reply["stopped_by"],
                        wall_s=reply["wall_s"], shots=tuple(reply["shots"]), log=tuple(reply["log"]),
                        log_more=reply["log_more"], recipe=reply["recipe"], fault=reply.get("fault"),
                        end=reply.get("end"), exit_code=reply["exit_code"], audio=reply.get("audio"),
                        events=tuple(reply.get("events", ())), crash=reply.get("crash"))

    def _do_reply(self, steps: str, no_shot: bool, audio: bool, wait: float, timeout: Optional[float]) -> Dict[str, Any]:
        """The ``do`` call; a step or flag of protocol 2 on an older session is refused with the restart message.
        ``path @FILE`` is read here, a relative FILE from the caller's current folder."""
        steps = expand_paths(steps, Path("."))
        args: Dict[str, Any] = {"steps": steps, "no_shot": no_shot}
        if audio:
            args["audio"] = True
        needed = {"until": 2, "drag": 2, "motion": 4, "home": 6, "combo": 7, "path": 18}
        words = [w for w in (parts[0].lower() for parts in map(str.split, _split_steps(steps))) if w in needed]
        if words:
            top = max(words, key=needed.__getitem__)       # the first of the highest number: it names the refusal
            what = "audio" if audio and needed[top] == 2 else f"step {top}"
            return self._new_op("do", args, what, wait, timeout, needed=needed[top])
        if audio:
            return self._new_op("do", args, "audio", wait, timeout)
        return self.call("do", args, wait, timeout)

    def threads(self) -> Tuple[ThreadInfo, ...]:
        """Every guest thread of the session's emulator (``Emulator.threads()``; core lazpy.2 or later)."""
        reply = self._new_op("threads", {}, "threads")
        _raise_for_error(reply)
        names = [f.name for f in dataclasses.fields(ThreadInfo)]     # pc_hex, function ... are for readers of the JSON
        return tuple(ThreadInfo(**{name: row[name] for name in names}) for row in reply["threads"])

    def symbols(self, pattern: str = "") -> Dict[str, Any]:
        """The session ELF's symbols whose name holds ``pattern``: ``symbols`` (name, addr as hex, size, kind; at most
        50), ``count`` and ``more``. Protocol 13."""
        return self._checked("symbols", {"pattern": pattern}, "symbols")

    def where(self) -> Dict[str, Any]:
        """Every thread with its state, function and backtrace, the main thread first (for a hang). Protocol 13."""
        return self._checked("where", {}, "where")

    def poke(self, target: str, data: Optional[bytes] = None, *, u32: Optional[int] = None) -> Dict[str, Any]:
        """Write ``data``, or the word ``u32``, at ``target`` (a symbol or an address) once. Protocol 13."""
        return self._checked("poke", {"target": target, "hex": None if data is None else bytes(data).hex(), "u32": u32},
                             "poke")

    def inject(self, kind: str, *, tid: Optional[int] = None) -> Dict[str, Any]:
        """``Emulator.inject`` in the session: ``kind`` is hang, abort or break; ``undo`` takes it out. Protocol 13."""
        return self._checked("inject", {"kind": kind, "tid": tid}, "inject")

    def reboot(self, *, shot: bool = False) -> Dict[str, Any]:
        """``Emulator.reboot()``: the program starts again on the same SD card; a new recipe segment. Protocol 13."""
        return self._checked("reboot", {"shot": shot}, "reboot")

    def _checked(self, op: str, args: Dict[str, Any], what: str) -> Dict[str, Any]:
        reply = self._new_op(op, args, what, needed=13)
        _raise_for_error(reply)
        return reply

    def events(self) -> Dict[str, Any]:
        """The app events since the boot, oldest first, at most 200: ``events`` (frame, kind, title_id, name, detail,
        pc_hex, tid) and ``dropped``. Protocol 13, core lazpy.10."""
        return self._checked("events", {}, "events")

    def resume_app(self) -> Dict[str, Any]:
        """``Emulator.resume_app()``: the program HOME holds goes on. Protocol 13, core lazpy.10."""
        return self._checked("resume", {}, "resume")

    def close_app(self) -> Dict[str, Any]:
        """``Emulator.close_app()``: ask the held program to end and run until it has; the last ``do`` reply with the
        frames and events of all of them. Protocol 13, core lazpy.10."""
        return self._checked("close_app", {}, "close-app")

    def set_net(self, mode: str) -> Dict[str, Any]:
        """``Emulator.set_net(mode)``: on, off or loopback. Protocol 13, core lazpy.10."""
        return self._checked("net", {"mode": mode}, "net")

    def regs(self, tid: Optional[int] = None) -> Dict[str, Any]:
        """The registers of thread ``tid`` (default: the stopped thread, else core 0's current): ``pc``, ``r`` (16),
        ``cpsr``, ``fpscr``, ``fpexc``, ``vfp``, ``tid``, ``stopped``. Protocol 6."""
        reply = self._new_op("regs", {} if tid is None else {"tid": tid}, "regs", needed=6)
        _raise_for_error(reply)
        return reply

    def step(self, n: int = 1) -> Dict[str, Any]:
        """Run ``n`` guest instructions from the stop (1..10000); the reply's ``stop`` is where it is now. Protocol 6."""
        reply = self._new_op("step", {"n": n}, "step", needed=6)
        _raise_for_error(reply)
        return reply

    def breakpoint(self, op: str, target: Optional[str] = None, *, call: Optional[str] = None) -> Dict[str, Any]:
        """``add`` / ``del`` a breakpoint at TARGET (an address or a symbol of ``--elf``) or ``clear`` them all. Protocol 6.
        With ``call`` (``NUMBER``, ``PORT``, ``PORT/WORD`` or ``/WORD``), ``add`` / ``del`` a stop before that system call
        or service request (``Emulator.call_stops``); ``clear`` removes those too and ``list`` says both. Protocol 21."""
        given, what, needed = _break_request(op, target, call)
        reply = self._new_op("break", given, what, needed=needed)
        _raise_for_error(reply)
        return reply

    def watchpoint(self, op: str, target: Optional[str] = None, length: int = 4, kind: str = "w") -> Dict[str, Any]:
        """``add`` / ``del`` a watchpoint (LENGTH bytes, kind ``r``, ``w`` or ``rw``) or ``clear`` them all. Protocol 6."""
        reply = self._new_op("watch", {"op": op, "target": target, "length": length, "kind": kind}, "watch", needed=6)
        _raise_for_error(reply)
        return reply

    def continue_(self, frames: int = 60) -> Dict[str, Any]:
        """Run ``frames`` frames from the stop with the held input; the reply is a ``do`` reply and may carry a new
        ``stop``. Protocol 6."""
        reply = self._new_op("continue", {"frames": frames}, "continue", needed=6)
        _raise_for_error(reply)
        return reply

    def domains(self) -> Tuple[Domain, ...]:
        """The guest's mapped memory as ``Domain(name, base, size)`` (``Memory.domains()``; our core only: NeedsLazpyCore
        otherwise). Protocol 3."""
        reply = self._new_op("domains", {}, "domains", needed=3)
        _raise_for_error(reply)
        return tuple(Domain(row["name"], row["base"], row["size"]) for row in reply["domains"])

    def search(self, value: int, *, width: Optional[int] = None,
               domain: Union[None, str, Sequence[str]] = None, limit: int = 10000) -> Dict[str, Any]:
        """Search guest memory for ``value`` (``Memory.search``); the holder keeps the results for ``narrow``. Returns
        the reply: ``count``, ``addresses`` and ``values`` (the first ``SEARCH_SHOW`` of ``_live_proto``), ``more``, ``width``,
        ``truncated``, ``bytes_scanned``. Protocol 3."""
        args: Dict[str, Any] = {"value": value, "limit": limit}
        if width is not None:
            args["width"] = width
        if domain is not None:
            args["domain"] = domain if isinstance(domain, str) else list(domain)
        reply = self._new_op("search", args, "search", needed=3)
        _raise_for_error(reply)
        return reply

    def narrow(self, mode: str, value: Optional[int] = None) -> Dict[str, Any]:
        """Narrow the kept results (``SearchResults.narrow``: changed, unchanged, increased, decreased, or equal with a
        ``value``). ArgumentError when no search ran yet. Protocol 3."""
        args: Dict[str, Any] = {"narrow": mode}
        if value is not None:
            args["value"] = value
        reply = self._new_op("search", args, "search", needed=3)
        _raise_for_error(reply)
        return reply

    def reset(self, shot: bool = False) -> Dict[str, Any]:
        """Reset the guest (``Emulator.reset``): the SD card is snapshotted first and a new recipe segment starts, so
        ``live recipe`` replays from the reset. ``shot=True`` runs one frame and shoots it (a shot before the next frame
        is refused). Returns the reply (``segment``, ``sd_snapshot``, ``shots``). Protocol 3."""
        reply = self._new_op("reset", {"shot": shot}, "reset", needed=3)
        _raise_for_error(reply)
        return reply

    def set_camera(self, picture_path: Any, which: str = "all") -> None:
        """Change what the guest's cameras show from the next frame on: a PNG file, or None for black. ``which`` is a
        camera name (``Emulator.set_camera``). The session keeps a copy for its recipe. Protocol 8."""
        _raise_for_error(self._camera_reply(picture_path, which))

    def _camera_reply(self, picture_path: Any, which: str) -> Dict[str, Any]:
        path = None if picture_path is None else str(Path(picture_path).resolve())
        return self._new_op("camera", {"path": path, "which": which}, "camera", needed=8)

    def _nfc_reply(self, mode: str, path: Any = None) -> Dict[str, Any]:
        args = {"do": mode} if path is None else {"do": mode, "path": str(Path(path).resolve())}
        return self._new_op("nfc", args, "nfc", needed=8)

    def _nfc_data(self, mode: str) -> bytes:
        reply = self._nfc_reply(mode)
        _raise_for_error(reply)
        return base64.b64decode(reply["data"])

    def nfc_place(self, path: Any) -> None:
        """Put the plain tag file ``path`` on the reader (``Emulator.nfc_place``); the file is only read, and the session
        keeps a copy for its recipe. Protocol 8."""
        _raise_for_error(self._nfc_reply("place", path))

    def nfc_remove(self) -> bytes:
        """Take the tag off the reader and return its 540 bytes with the guest's changes. Protocol 8."""
        return self._nfc_data("remove")

    def nfc_read(self) -> bytes:
        """The 540 bytes of the tag on the reader now; it stays on. Protocol 8."""
        return self._nfc_data("read")

    def nfc_state(self) -> NfcState:
        """The reader's state and whether a tag is on it (``Emulator.nfc_state``). Protocol 8."""
        reply = self._nfc_reply("state")
        _raise_for_error(reply)
        return NfcState(reply["state"], reply["tag_on"])

    def set(self, values: Mapping[str, Any]) -> Dict[str, Any]:
        """Change small controls from the next frame on: ``{"lid": "closed", "battery": 1}``, the keys and values of
        ``run --set`` (``"cheat:NAME"``, ``"freeze:TARGET"``; a bool is on or off, bytes are a freeze's hex, a tuple or
        list is joined with commas, an empty one is ``none``). All are
        checked before the first is applied. Returns the reply (``applied``, ``frame``). Protocol 9; the keys
        ``calls`` (the call log: a bool or ``"services"``) and ``draws`` (the draw list) need protocol 10."""
        def word(value: Any) -> str:
            if isinstance(value, bool):
                return "on" if value else "off"
            if isinstance(value, (tuple, list)):
                return ",".join(map(str, value)) or "none"
            return value.hex() if isinstance(value, (bytes, bytearray)) else str(value)

        reply = self._set_reply([f"{key}={word(value)}" for key, value in values.items()])
        _raise_for_error(reply)
        return reply

    def _set_reply(self, pairs: Sequence[str]) -> Dict[str, Any]:
        keys = [pair.rpartition("=")[0] for pair in pairs]
        if any(key in ("keyboard", "sd-fault") or key.startswith("answer:") for key in keys):
            return self._new_op("set", {"pairs": list(pairs)}, "set answer:, keyboard= and sd-fault=", needed=17)
        new = next((key for key in keys if key in ("calls", "draws")), None)
        if new is not None:
            return self._new_op("set", {"pairs": list(pairs)}, f"set {new}", needed=10)
        return self._new_op("set", {"pairs": list(pairs)}, "set", needed=9)

    def calls(self, n: int = 20) -> Dict[str, Any]:
        """The newest ``n`` rows of the call log and the threads that wait (``Emulator.calls``). The log must be on
        (``set({"calls": True})``, then a frame). The reply has ``calls``, ``waiting`` (dicts of ``Call`` and
        ``ThreadWait``), ``lost``, ``skipped``, ``threads_over`` and ``text`` (the lines). It hides nothing: the rows
        can hold a user name, a friend key and file paths. Protocol 10."""
        reply = self._calls_reply(n)
        _raise_for_error(reply)
        return reply

    def _calls_reply(self, n: int) -> Dict[str, Any]:
        return self._new_op("calls", {"last": n}, "calls", needed=10)

    def draws(self) -> Dict[str, Any]:
        """What the last full frame drew (``Gpu.draws``). The list must be on (``set({"draws": True})``, then a frame).
        The reply has ``draws`` (dicts of ``Draw``), ``dropped`` and ``text`` (the lines). Protocol 10."""
        reply = self._draws_reply()
        _raise_for_error(reply)
        return reply

    def _draws_reply(self) -> Dict[str, Any]:
        return self._new_op("draws", {}, "draws", needed=10)

    def record(self, path: Any, *, screens: Optional[str] = None, every: Optional[int] = None,
               audio: bool = True) -> Dict[str, Any]:
        """Record the screens and sound to ``path`` over the calls that follow (``Emulator.record``), until
        ``record_stop()`` or the session's end. Protocol 9."""
        reply = self._record_reply(path, screens, every, audio)
        _raise_for_error(reply)
        return reply

    def record_stop(self) -> Dict[str, Any]:
        """Finish the film; the reply has ``path``, ``audio_path`` and ``frames_recorded``. Protocol 9."""
        reply = self._new_op("record", {"stop": True}, "record", needed=9)
        _raise_for_error(reply)
        return reply

    def _record_reply(self, path: Any, screens: Optional[str], every: Optional[int], audio: bool) -> Dict[str, Any]:
        args: Dict[str, Any] = {"path": str(Path(path).resolve()), "audio": audio}
        args.update((key, value) for key, value in (("screens", screens), ("every", every)) if value is not None)
        return self._new_op("record", args, "record", needed=9)

    def smooth(self, box: Any, *, small: Any = None, max_shift: Optional[int] = None) -> Dict[str, Any]:
        """Look at the motion over the calls that follow (``Emulator.smooth``: how even the steps of the emulator's
        pictures are, not whether a console draws them in time), until ``smooth_stop()`` or the session's end.
        Protocol 18."""
        reply = self._smooth_reply(box, small, max_shift)
        _raise_for_error(reply)
        return reply

    def smooth_stop(self, *, limit: Optional[float] = None, holds: Optional[int] = None,
                    rows: bool = False) -> Dict[str, Any]:
        """End the look; the reply has ``jump``, ``jump_frame``, ``mean``, ``holds``, ``untold``, ``row_count``, with
        ``rows`` every row, and with ``limit`` the ``check`` (``answer``, ``reasons``); an answer other than pass is
        ``ok`` False and ``exit_code`` 1, not an exception. Protocol 18."""
        reply = self._smooth_stop_reply(limit, holds, rows)
        _raise_for_error(reply)
        return reply

    def _smooth_reply(self, box: Any, small: Any, max_shift: Optional[int]) -> Dict[str, Any]:
        def plain(value: Any) -> Any:                       # anything else goes as it is, for the holder to refuse
            return list(value) if isinstance(value, (list, tuple)) else value

        args: Dict[str, Any] = {"box": plain(box)}
        if small is not None:
            args["small"] = plain(small)
        if max_shift is not None:
            args["max_shift"] = max_shift
        return self._new_op("smooth", args, "smooth", needed=18)

    def _smooth_stop_reply(self, limit: Optional[float], holds: Optional[int], rows: bool) -> Dict[str, Any]:
        return self._new_op("smooth", {"stop": True, "limit": limit, "holds": holds, "rows": rows}, "smooth", needed=18)

    def thumb(self, thumb: Optional[Thumb], *, name: Optional[str] = None) -> Dict[str, Any]:
        """Put a :class:`~libazahar.Thumb` on the session (``Emulator.thumb``; ``name`` is what ``status`` calls it),
        or None to take it off. The recipe then holds what was sent, and replays with no thumb. Protocol 19."""
        reply = self._thumb_reply(thumb, name)
        _raise_for_error(reply)
        return reply

    def _thumb_reply(self, thumb: Optional[Thumb], name: Optional[str]) -> Dict[str, Any]:
        if thumb is None:
            args: Dict[str, Any] = {"off": True}
        elif isinstance(thumb, Thumb):
            args = {"thumb": dataclasses.asdict(thumb), "name": name}
        else:
            raise ArgumentError(f"thumb must be a Thumb or None, got {thumb!r}")
        return self._new_op("thumb", args, "thumb", needed=19)

    def var(self, path: str, set: Any = None) -> Dict[str, Any]:
        """Read the variable at ``path`` of the session's ELF (``Emulator.vars``; the reply has ``value``, ``type``,
        ``addr_hex``, ``size``, for an enum ``name`` too); with ``set`` write it first (a number, a bool or an enum's
        name; the recipe cannot replay a write and says so). Needs ``elf``. Protocol 20."""
        reply = self._var_reply(path, set, None)
        _raise_for_error(reply)
        return reply

    def var_names(self, pattern: str = "*") -> Dict[str, Any]:
        """The variables that match the shell ``pattern``: ``names`` (the first of them) and ``total``. Protocol 20."""
        reply = self._var_reply(None, None, pattern)
        _raise_for_error(reply)
        return reply

    def _var_reply(self, path: Optional[str], value: Any, pattern: Optional[str]) -> Dict[str, Any]:
        if isinstance(value, bool):
            value = "true" if value else "false"
        args = {"path": path, "set": None if value is None else str(value), "names": pattern}
        return self._new_op("var", args, "var", needed=20)

    def wait_until(self, frames: int, *, var: Optional[str] = None, picture: Any = None, screen: str = "top",
                   box: Any = None, max_delta: int = 0, max_pixels: int = 0, every: int = 1,
                   wait: float = CALL_WAIT_S, timeout: Optional[float] = None) -> Dict[str, Any]:
        """Run at most ``frames`` frames, until ``var`` ("PATH OP VALUE", as ``g_room==2``; needs ``elf``) holds or the
        screen shows ``picture`` (a file; ``screen``, ``box``, ``max_delta``, ``max_pixels`` as ``ScreenIs``). The
        reply has ``met``, ``frames`` and ``last``; not met is ``ok`` False and ``exit_code`` 1, not an exception. The
        recipe gets one ``wait`` of the frames that ran. Protocol 20."""
        reply = self._wait_until_reply(frames, var, picture, screen, box, max_delta, max_pixels, every, wait, timeout)
        _raise_for_error(reply)
        return reply

    def _wait_until_reply(self, frames: int, var: Optional[str], picture: Any, screen: str, box: Any, max_delta: int,
                          max_pixels: int, every: int, wait: float, timeout: Optional[float]) -> Dict[str, Any]:
        args: Dict[str, Any] = {"frames": frames, "every": every, "var": var}
        if picture is not None:                             # the holder runs elsewhere: the file's absolute path
            args.update(picture=str(Path(picture).resolve()), screen=screen,
                        box=list(box) if isinstance(box, (list, tuple)) else box,
                        max_delta=max_delta, max_pixels=max_pixels)
        return self._new_op("wait_until", args, "wait-until", wait, timeout, needed=20)

    def back(self, frames: int) -> Dict[str, Any]:
        """Go back ``frames`` frames in this recipe segment (``Emulator.back``); the recipe forgets what came after.
        The reply has ``frame``, ``segment`` and ``stale``. The session needs ``rewind``. Protocol 9."""
        reply = self._back_reply(frames)
        _raise_for_error(reply)
        return reply

    def _back_reply(self, frames: int) -> Dict[str, Any]:
        return self._new_op("back", {"frames": frames}, "back", needed=9)

    def past_changed(self, target: Union[int, str], length: int = 4, *, go: bool = False) -> Dict[str, Any]:
        """``emu.past.changed()`` in the session: the reply's ``found`` has the fields of ``Change`` (``old`` and ``new``
        as hex). ``go=True`` stays at the write, as ``back`` does. The session needs ``past``. Protocol 15."""
        reply = self._past_reply("changed", target=target, length=length, go=go)
        _raise_for_error(reply)
        return reply

    def past_fault(self) -> Dict[str, Any]:
        """``emu.past.fault()``: the reply's ``fault`` is the first bad access, or None. Protocol 15."""
        reply = self._past_reply("fault")
        _raise_for_error(reply)
        return reply

    def past_last(self, target: Union[int, str], kind: str = "w", length: int = 4, *,
                  go: bool = False) -> Dict[str, Any]:
        """``emu.past.last()``: the reply's ``place`` has the fields of ``Place`` (``value`` as hex). ``go=True`` stays
        there, as ``back`` does. Protocol 17."""
        reply = self._past_reply("last", target=target, kind=kind, length=length, go=go)
        _raise_for_error(reply)
        return reply

    def past_cont(self) -> Dict[str, Any]:
        """``emu.past.cont()``: back to the last hit of the session's breakpoints and watches. Protocol 17."""
        reply = self._past_reply("cont")
        _raise_for_error(reply)
        return reply

    def past_step(self, n: int = 1) -> Dict[str, Any]:
        """``emu.past.step(n)``: back ``n`` instructions of the thread the guest stands in. Protocol 17."""
        reply = self._past_reply("step", n=n)
        _raise_for_error(reply)
        return reply

    def past_stop(self, n: int = 1) -> Dict[str, Any]:
        """``emu.past.stop(n)``: back to your own n-th stop or step before this place. Protocol 15."""
        reply = self._past_reply("stop", n=n)
        _raise_for_error(reply)
        return reply

    def _past_reply(self, what: str, **args: Any) -> Dict[str, Any]:
        newer = what in ("last", "cont", "step")             # 1.18.0's sessions are protocol 15 and lack these
        return self._new_op("past", {"what": what, **args}, f"past {what}" if newer else "past",
                            needed=17 if newer else 15)

    def backtrace(self, tid: Optional[int] = None, *, limit: int = 64) -> Tuple[Frame, ...]:
        """The calls that led to where thread ``tid`` is now, innermost first (``Emulator.backtrace``). Protocol 9."""
        reply = self._backtrace_reply(tid, limit)
        _raise_for_error(reply)
        return tuple(Frame(**row) for row in reply["backtrace"])

    def _backtrace_reply(self, tid: Optional[int], limit: int) -> Dict[str, Any]:
        args: Dict[str, Any] = {"limit": limit}
        if tid is not None:
            args["tid"] = tid
        return self._new_op("backtrace", args, "backtrace", needed=9)

    def textures(self, path: Any = None) -> Dict[str, Any]:
        """Save the frame's textures as one PNG (``Gpu.save_textures``), at ``path`` or beside the shots. The watch must
        be on (``set({"textures": True})``, then a frame). The reply has ``path``, ``drawn``, ``skipped`` and
        ``dropped``. Protocol 9."""
        reply = self._view_reply("textures", path)
        _raise_for_error(reply)
        return reply

    def depth(self, path: Any = None) -> Dict[str, Any]:
        """Save the frame's depth target as a grey PNG (``Gpu.depth_image``), at ``path`` or beside the shots; the watch
        as for ``textures``. The reply has ``path``, ``size``, ``bits``, ``smallest`` and ``largest``. Protocol 9."""
        reply = self._view_reply("depth", path)
        _raise_for_error(reply)
        return reply

    def _view_reply(self, op: str, path: Any) -> Dict[str, Any]:
        return self._new_op(op, {} if path is None else {"path": str(Path(path).resolve())}, op, needed=9)

    def stems(self, folder: Any, frames: int = 600) -> Dict[str, Any]:
        """Write ``mix.wav`` and one WAV per voice heard in the next ``frames`` frames into ``folder``
        (``Voices.stems``); the app is then back at this moment, plus the frames a state save drains. Not with
        ``rewind``. The reply has ``folder``, ``mix``, ``files``, ``rate``, ``frames``, ``rest`` and ``clipped``.
        Protocol 9."""
        reply = self._stems_reply(folder, frames)
        _raise_for_error(reply)
        return reply

    def _stems_reply(self, folder: Any, frames: int) -> Dict[str, Any]:
        return self._new_op("stems", {"folder": str(Path(folder).resolve()), "frames": frames}, "stems", needed=9)

    def shot(self) -> Dict[str, Any]:
        """A shot of the frame now (exit 2 before any frame ran)."""
        self._need_flag_protocol()
        reply = self.call("shot")
        _raise_for_error(reply)
        return reply

    def save_state(self, path: Any) -> SaveInfo:
        """Save a state at ``path``; returns its SaveInfo."""
        reply = self.call("save_state", {"path": str(Path(path).resolve())})
        _raise_for_error(reply)
        return SaveInfo(path=Path(reply["path"]), k=reply["k"], frame_total=reply["frame_total"])

    def load_state(self, path: Any, show: bool = True) -> Dict[str, Any]:
        """Load a state; by default runs one frame and returns its shot in the reply."""
        reply = self.call("load_state", {"path": str(Path(path).resolve()), "no_show": not show})
        _raise_for_error(reply)
        return reply

    def copy_sd(self, rel: str, dest: Any) -> Dict[str, Any]:
        """Copy an SD file out (on an ended session, from the kept SD folder, with no holder)."""
        ended = self._end_record()
        if ended is not None or _read_json(self.folder / "holder.json") is None:
            if ended is not None and ended.get("sd_kept") is False:
                raise ArgumentError("the SD card was removed by a plain stop; use stop --keep to keep it")
            size = copy_out(sd_folder(self.folder), rel, Path(dest))
            return {"ok": True, "exit_code": 0, "op": "copy_sd", "session": self.name, "dest": str(dest), "bytes": size,
                    "note": "a guest may not have flushed a file it still has open"}
        reply = self.call("copy_sd", {"rel": rel, "dest": str(Path(dest).resolve())})
        _raise_for_error(reply)
        return reply

    def last(self) -> Dict[str, Any]:
        """The last reply (``last.json``), also of an ended session."""
        if (self.folder / LAST_FAILED_MARK).exists():       # the holder's latest write of last.json failed: the file may be stale
            raise ArgumentError(LAST_REFUSED)
        data = _read_json(self.folder / "last.json")
        if data is None:
            raise ArgumentError("no reply yet: run a do first")
        return data

    def stop(self, keep: bool = False) -> Dict[str, Any]:
        """End the session; returns the end record."""
        reply = self.call("stop", {"keep": keep})
        _raise_for_error(reply)
        return reply["end"]


def _break_request(op: str, target: Optional[str], call: Optional[str]) -> Tuple[Dict[str, Any], str, int]:
    """``(arguments, name for a refusal, protocol needed)`` of a ``break`` request; ArgumentError before it is sent."""
    if call is not None:
        if target is not None or op not in ("add", "del"):
            raise ArgumentError("break --call goes with add and del, and with no ADDR|SYM")
        parse_call(call)
        return {"op": op, "call": call}, "break --call", 21
    if op == "list":
        if target is not None:
            raise ArgumentError("break list takes nothing")
        return {"op": op}, "break list", 21
    if (op == "clear") == (target is not None):
        raise ArgumentError("break takes ADDR|SYM for add and del, nothing for clear")
    return {"op": op, "target": target}, "break", 6


def _raise_for_error(reply: Dict[str, Any]) -> None:
    """A reply that is an error (it has ``error`` and no result) raises: ArgumentError for exit 2, else HostError."""
    error = reply.get("error")
    if not error:
        return
    text = f"{error.get('class')}: {error.get('message')}"
    if error.get("class") == "KeyboardError":
        raise KeyboardError(error["message"])
    raise (ArgumentError(error["message"]) if reply.get("exit_code") == 2 else HostError(text))


def attach(name: str) -> LiveSession:
    """A handle on session ``name``. Raises SessionNotFound, or SessionEnded (with the end record) when it has ended."""
    _check_name(name)
    folder = live_root() / name
    if not folder.is_dir():
        raise SessionNotFound(f"no live session named {name}")
    session = LiveSession(name, folder, _read_json(folder / "ready.json"))
    end = session._end_record()
    if end is not None:
        raise SessionEnded(name, end)
    if not _alive(folder):
        raise session._gone()
    return session


# ---- list and clean ----
def _is_session(folder: Path) -> bool:
    """A session folder, not ``slots`` or a stray folder: it has a ``session.json`` or an ``end.json``."""
    return folder.is_dir() and NAME_RE.match(folder.name) is not None and (
        (folder / "session.json").exists() or (folder / "end.json").exists() or (folder / "start.lock").exists())


def _idle_seconds(folder: Path, has_last: bool) -> Optional[float]:
    """The holder's own idle clock (``activity.json``, m9); older holders: the mtime of ``last.json`` / ``ready.json``."""
    stamp = (_read_json(folder / "activity.json") or {}).get("t")
    if isinstance(stamp, (int, float)):
        return round(max(0.0, time.time() - stamp), 1)
    mark = folder / ("last.json" if has_last else "ready.json")
    return round(time.time() - mark.stat().st_mtime, 1) if mark.exists() else None


def _own_bytes(folder: Path) -> int:
    """The bytes in ``folder`` that belong to it: a hard-linked file (``st_nlink`` above 1) is shared, so not counted (m10)."""
    total = 0
    for item in folder.rglob("*"):
        try:
            info = item.lstat()
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and info.st_nlink <= 1:
            total += info.st_size
    return total


def _info(folder: Path, label: str) -> SessionInfo:
    holder = _read_json(folder / "holder.json") or {}
    config = _read_json(folder / "session.json") or {}
    end, last = _read_json(folder / "end.json"), _read_json(folder / "last.json")
    ready = _read_json(folder / "ready.json")
    if end is not None:
        state = f"ended:{end.get('reason')}"
    elif _alive(folder):
        state = "alive" if ready is not None else "booting"
    else:
        state = "dead"
    # an error reply and an end record can lack frame_total: the newest file that has it counts
    frames = next((r["frame_total"] for r in (end, last, ready) if r and r.get("frame_total") is not None), 0)
    idle = _idle_seconds(folder, last is not None) if state == "alive" else None
    size = _own_bytes(folder) / 1e6
    return SessionInfo(label, state, holder.get("pid"), int(frames or 0), idle, Path(config.get("app", "")).name,
                       round(size, 1), holder.get("route", ""), folder,
                       str((config.get("title") or {}).get("short_title") or ""))


def sessions(all: bool = False) -> List[SessionInfo]:
    """The sessions under the live root (``all`` adds the moved ones in ``_ended/``)."""
    root = live_root()
    if not root.is_dir():
        return []
    found = [_info(p, p.name) for p in sorted(root.iterdir()) if _is_session(p)]
    if all and (root / "_ended").is_dir():
        found += [_info(p, f"_ended/{p.name}") for p in sorted((root / "_ended").iterdir()) if p.is_dir()]
    return found


def clean(all: bool = False, older_than_h: float = 0.0, name: Optional[str] = None) -> List[str]:
    """Remove ended sessions that are not alive and older than ``older_than_h`` hours; returns what was removed.

    Without ``all`` the files ``recipe-*.txt`` and ``end.json`` stay; with it the whole folder goes. A session whose
    ``holder.lock`` or ``start.lock`` is held is never touched. With ``name`` (a session name, or ``_ended/...``) only
    that one is cleaned: SessionNotFound without it, ArgumentError while it runs.
    """
    root = live_root()
    removed: List[str] = []
    one: Optional[Path] = None
    if name is not None:
        from ._live_recipe import session_folder      # a plain name or _ended/<name>-<stamp>, as ``recipe`` takes
        one = session_folder(name)
        if _alive(one):
            raise ArgumentError(f"session {name} is running: live stop {name} first")
    if not root.is_dir():
        return removed
    folders = [p for p in sorted(root.iterdir()) if _is_session(p)]
    if (root / "_ended").is_dir():
        folders += [p for p in sorted((root / "_ended").iterdir()) if p.is_dir()]
    if one is not None:
        folders = [one]
    for folder in folders:
        claim = None
        if folder.parent == root:                   # m7: a start for this name holds .NAME.claim while it makes its folder
            claim = _slots.try_lock(root / f".{folder.name}.claim")
            if claim is None:
                continue
        try:
            age = max(0.0, time.time() - folder.stat().st_mtime)     # a new folder's time can lie just ahead of the clock
            if _alive(folder) or age < older_than_h * 3600:
                continue
            _clean_one(root, folder, all, removed)
        finally:
            if claim is not None:
                claim.release()
    return removed


def _remove(path: Path) -> bool:
    """Delete a file or folder; False when it is still there. On Windows a holder that has just ended keeps its log
    open for a moment, so it is tried again for ``REMOVE_WAIT_S``."""
    end = time.monotonic() + REMOVE_WAIT_S
    while True:
        try:
            shutil.rmtree(path, ignore_errors=True) if path.is_dir() and not path.is_symlink() else path.unlink()
        except OSError:
            pass
        if not path.exists() and not path.is_symlink():
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(0.05)


def _clean_one(root: Path, folder: Path, all: bool, removed: List[str]) -> None:
    """The body of ``clean`` for one dead session folder."""
    if all:
        gone = _remove(folder)
    else:
        keep = [f for f in folder.iterdir() if f.name in ("end.json", MIC_COPY, CAMERA_DIR, NFC_DIR) or re.match(r"recipe-.*\.txt$", f.name)]
        if not keep and not (folder / "end.json").exists() and _read_json(folder / "ready.json") is None \
                and _read_json(folder / "session.json") is None:
            return
        gone = True
        for item in [f for f in folder.iterdir() if f not in keep]:
            gone = _remove(item) and gone
    if gone:
        removed.append(str(folder.relative_to(root)))


# ---- the command line ----
def exit_code_of(exc: BaseException) -> int:
    """The exit code of an error: 14 for a missing or ended session, else the table of ``libazahar._cli``."""
    from . import _cli
    if isinstance(exc, (SessionNotFound, SessionEnded)):
        return EXIT_GONE
    return _cli.exit_code_of(exc)


def _embed(reply: Dict[str, Any], mode: str) -> None:
    """Add ``top_b64`` and ``bottom_b64`` to the shots of ``reply`` (all of them, or the last one)."""
    shots = reply.get("shots") or []
    chosen = shots if mode == "all" else shots[-1:] if mode == "last" else []
    for shot in chosen:
        for side in ("top", "bottom", "right"):
            if side == "right" and not shot.get("right"):
                continue
            try:
                shot[f"{side}_b64"] = base64.b64encode(Path(shot[side]).read_bytes()).decode("ascii")
            except OSError:
                shot[f"{side}_b64"] = None


def _brief(reply: Dict[str, Any]) -> None:
    """``--brief``: no app log and no host lines; a clean stop also drops the log tails of its end record."""
    if "log" in reply:
        reply["log"] = []
        reply.pop("log_more", None)
    end = reply.get("end")
    if isinstance(end, dict):
        clean_stop = end.get("reason") == "stopped"
        end.pop("host_log_tail", None)
        if clean_stop:
            for key in ("worker_err_tail", "holder_log_tail"):
                end.pop(key, None)


def _plain(reply: Dict[str, Any]) -> str:
    """The reply as lines: ``key=value`` facts, one line per shot and log line, then ``exit_code``."""
    lines: List[str] = []
    for key, value in reply.items():
        if key in ("shots", "log", "end", "error", "fault", "exit_code", "recipe", "text"):
            continue
        if key in ("calls", "waiting", "draws") and "text" in reply:      # ``text`` says them as lines
            continue
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=True)
        lines.append(f"{key}={value}")
    for shot in reply.get("shots") or []:
        lines.append(f"shot {shot['frame_total']}: {shot['top']} {shot['bottom']}" + (f" {shot['right']}" if shot.get("right") else ""))
    lines.extend(reply.get("log") or [])
    lines.extend(reply.get("text") or [])
    if reply.get("recipe"):
        lines.append(f"recipe segment={reply['recipe']['segment']} frames={reply['recipe']['frames'][0]}..{reply['recipe']['frames'][1]}")
    if isinstance(reply.get("fault"), dict):  # start's reply has "fault": True (the watch is on), not a record
        f = reply["fault"]
        lines.append(f"fault {f['kind']} addr={f['addr']:#x} pc={f['pc']:#x} size={f['size']} frame={f['frame']} count={f['count']}"
                     + (f" in {f['function']}" if f.get("function") else ""))
    if isinstance(reply.get("stop"), dict):
        stop = reply["stop"]
        lines.append(f"stop {stop['reason']} pc={stop['pc']:#x} addr={stop['addr']:#x} value={stop['value']:#x} size={stop['size']} tid={stop['tid']}"
                     + (f" in {stop['function']}" if stop.get("function") else ""))
    if reply.get("error"):
        lines.append(f"error {reply['error']['class']}: {reply['error']['message']}")
    if reply.get("end"):
        end = reply["end"]
        lines.append(f"end reason={end.get('reason')} frame_total={end.get('frame_total')}")
    lines.append(f"exit_code={reply['exit_code']}")
    return "\n".join(lines)


def _failure(exc: BaseException) -> Dict[str, Any]:
    reply: Dict[str, Any] = {"ok": False, "exit_code": exit_code_of(exc),
                             "error": {"class": type(exc).__name__, "message": str(exc)}}
    if isinstance(exc, SessionEnded):
        reply["end"] = exc.end
    return reply


def _keyboard_verb(session: LiveSession, args: argparse.Namespace) -> Dict[str, Any]:
    if args.action != "answer" and (args.text is not None or args.button is not None):
        raise ArgumentError(f"keyboard {args.action} takes no TEXT and no --button")
    if args.action == "asked":
        return session._new_op("keyboard", {}, "keyboard asked", needed=17)
    if args.action == "clear":
        return session._set_reply(["keyboard=clear"])
    text, button = args.text or "", args.button or "ok"
    return session._set_reply([f"answer:{_settings.answer_name(text)}={button}"])


def _smooth_verb(session: LiveSession, args: argparse.Namespace) -> Dict[str, Any]:
    if args.action == "stop":
        if args.box is not None or args.small is not None or args.max_shift is not None:
            raise ArgumentError("smooth stop takes no --box, --small and --max-shift")
        return session._smooth_stop_reply(args.limit, args.holds, args.json)
    if args.box is None:
        raise ArgumentError("smooth takes --box X,Y,W,H to start, or stop")
    if args.limit is not None or args.holds is not None or args.json:
        raise ArgumentError("--limit, --holds and --json go with smooth stop")
    return session._smooth_reply(args.box, args.small, args.max_shift)


def _wait_until_verb(session: LiveSession, args: argparse.Namespace) -> Dict[str, Any]:
    picture = {"--screen": args.screen, "--box": args.box, "--max-delta": args.max_delta,
               "--max-pixels": args.max_pixels}
    if args.var is not None and any(value is not None for value in picture.values()):
        raise ArgumentError(f"{', '.join(picture)} go with --picture")
    return session._wait_until_reply(args.frames, args.var, args.picture, args.screen or "top", args.box,
                                     args.max_delta or 0, args.max_pixels or 0, args.every, args.wait, args.timeout)


def _thumb_verb(session: LiveSession, args: argparse.Namespace) -> Dict[str, Any]:
    numbers = {key: getattr(args, key) for key in ("rest", "jitter", "reach", "seed") if getattr(args, key) is not None}
    if args.action == "off":
        if numbers or args.file is not None or args.pad is not None:
            raise ArgumentError("thumb off takes no other option")
        return session._thumb_reply(None, None)
    if args.file is not None or args.pad is not None:
        if args.file is None or args.pad is None or numbers:
            raise ArgumentError("--file and --name go together, without --rest, --jitter, --reach and --seed")
        return session._thumb_reply(Thumb.read(args.file, args.pad), args.pad)
    if not numbers:
        raise ArgumentError("thumb takes --file FILE --name NAME, or any of --rest X Y, --jitter, --reach and --seed, or off")
    return session._thumb_reply(Thumb(**numbers), None)


def _sd_fault_pair(args: argparse.Namespace) -> str:
    """The ``set`` pair of ``live sd-fault``."""
    if args.kind == "off":
        if args.after is not None or args.code is not None:
            raise ArgumentError("sd-fault off takes no --after and no --code")
        return "sd-fault=off"
    pair = f"sd-fault={args.kind}"
    if args.after is not None or args.code is not None:
        pair += f":{args.after or 0}"
    return pair if args.code is None else f"{pair}:{args.code:#x}"


def _steps_text(args: argparse.Namespace) -> str:
    if args.b64 is not None:
        try:
            return base64.b64decode(args.b64, validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            raise ArgumentError("--b64 is not base64 of UTF-8 text") from None
    if args.steps == "-":
        return sys.stdin.read()
    if args.steps is None:
        raise ArgumentError("do needs STEPS, - (stdin) or --b64 TEXT")
    return args.steps


def _positive(text: str) -> float:
    """argparse type: seconds above 0."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {text}") from None
    if not value > 0 or value != value or value == float("inf"):
        raise argparse.ArgumentTypeError("must be above 0")
    return value


def _state_args(args: argparse.Namespace) -> Dict[str, Any]:
    """The holder's arguments of save-state and load-state: the path, and ``--timeout`` when given."""
    out: Dict[str, Any] = {"path": str(args.path.resolve())}
    if args.timeout is not None:
        out["timeout"] = args.timeout
    return out


_NARROW_OPS = ("changed", "unchanged", "increased", "decreased", "equal")


def _search_args(args: argparse.Namespace) -> Dict[str, Any]:
    """The holder's arguments of ``live search``: a new search (VALUE, ``--width``, ``--domain``, ``--limit``) or ``--narrow``."""
    if args.narrow is not None:
        if args.width is not None or args.domain or args.limit is not None:
            raise ArgumentError("--narrow takes only OP and, for equal, VALUE (not --width, --domain or --limit)")
        op, rest = args.narrow[0], args.narrow[1:]
        if op not in _NARROW_OPS:
            raise ArgumentError(f"--narrow OP must be one of {', '.join(_NARROW_OPS)}, not {op!r}")
        if len(rest) > 1 or (rest and args.value is not None):
            raise ArgumentError("--narrow takes one VALUE at most")
        if rest:
            try:
                args.value = int(rest[0], 0)
            except ValueError:
                raise ArgumentError(f"--narrow VALUE must be an integer (0x.. allowed), not {rest[0]!r}") from None
        out: Dict[str, Any] = {"narrow": op}
    else:
        if args.value is None:
            raise ArgumentError("search needs VALUE (or --narrow OP)")
        out = {"limit": 10000 if args.limit is None else args.limit}
        if args.width is not None:
            out["width"] = args.width
        if args.domain:
            out["domain"] = args.domain[0] if len(args.domain) == 1 else args.domain
    if args.value is not None:
        out["value"] = args.value
    return out


def _watch_args(args: argparse.Namespace) -> Dict[str, Any]:
    """The ``watch`` op's arguments from ``live watch NAME add|del|clear [SYM|ADDR[:LEN][:r|w|rw]]``."""
    if (args.op == "clear") == (args.spec is not None):
        raise ArgumentError("watch takes SYM|ADDR[:LEN][:r|w|rw] for add and del, nothing for clear")
    if args.spec is None:
        return {"op": "clear"}
    parts = args.spec.split(":")
    kind = parts.pop() if len(parts) > 1 and parts[-1].lower() in ("r", "w", "rw") else "w"
    length = 4
    if len(parts) > 1:
        try:
            length = int(parts.pop(), 0)
        except ValueError:
            raise ArgumentError(f"watch {args.spec!r}: LEN must be an integer") from None
    if len(parts) != 1 or not parts[0]:
        raise ArgumentError(f"watch {args.spec!r}: use SYM|ADDR[:LEN][:r|w|rw]")
    return {"op": args.op, "target": parts[0], "length": length, "kind": kind.lower()}


def _nfc_verb(session: LiveSession, args: argparse.Namespace) -> Dict[str, Any]:
    """``live nfc NAME place FILE | remove [--out F] | read --out F | state``; the client writes ``--out``."""
    if (args.do == "place") != (args.file is not None):
        raise ArgumentError("nfc takes a tag FILE for place and nothing for remove, read and state")
    if args.out is not None and args.do not in ("remove", "read"):
        raise ArgumentError(f"nfc {args.do} takes no --out")
    if args.do == "read" and args.out is None:
        raise ArgumentError("nfc read needs --out FILE")
    out = None if args.out is None else args.out.resolve()
    if out is not None and not out.parent.is_dir():         # before the tag comes off
        raise ArgumentError(f"--out {args.out}: its folder does not exist")
    reply = session._nfc_reply(args.do, args.file)
    if out is None or not reply.get("ok"):
        return reply
    try:
        out.write_bytes(base64.b64decode(reply["data"]))
    except OSError as exc:                                  # the reply still has ``data``: a removed tag's bytes are not lost
        return {**reply, **_failure(ArgumentError(f"--out {args.out} cannot be written: {exc.strerror or exc}"))}
    return {**reply, "out": str(out)}


def _past_verb(session: "LiveSession", args: argparse.Namespace) -> Dict[str, Any]:
    """``live past NAME changed ADDR | fault | last ADDR [r|w|rw|x] | cont | step [N] | stop [N]``."""
    what, asks_address = args.what, args.what in ("changed", "last")
    if asks_address and args.arg is None:
        raise ArgumentError(f"past {what} takes ADDR: NAME[+OFFSET] or a 0x address")
    if args.kind is not None and what != "last":
        raise ArgumentError("r, w, rw and x go with past last")
    if not asks_address and (args.length != 4 or args.go):
        raise ArgumentError("--length and --go go with past changed and past last")
    if what == "changed":
        return session._past_reply(what, target=args.arg, length=args.length, go=args.go)
    if what == "last":
        return session._past_reply(what, target=args.arg, kind=args.kind or "w", length=args.length, go=args.go)
    if what in ("fault", "cont"):
        if args.arg is not None:
            raise ArgumentError(f"past {what} takes no argument")
        return session._past_reply(what)
    try:
        n = 1 if args.arg is None else int(args.arg)
    except ValueError:
        raise ArgumentError(f"past {what} takes a number, got {args.arg!r}") from None
    return session._past_reply(what, n=n)


def _run_verb(args: argparse.Namespace) -> Dict[str, Any]:
    """Run one verb and return its reply dict (with ``exit_code``)."""
    verb = args.verb
    if verb == "start":
        from ._cli import camera_map, parse_birthday
        session = start(args.name, args.app, sd_seed=args.sd_seed, sd_files=args.sd_file, sd_links=args.sd_link,
                        link_min=None if args.link_min is None else int(args.link_min * 1024 * 1024), state=args.state,
                        idle_min=args.idle, exact=False if args.no_exact else None, fault=args.fault, log=args.log,
                        max_sessions=args.max, slot_wait=args.slot_wait, boot_timeout=args.boot_timeout,
                        wait=not args.no_wait, elf=args.elf, watch=args.watch, motion=args.motion, cheats=args.cheats,
                        keyboard_text=args.keyboard_text, stereo=args.stereo, mic=args.mic, home=args.home,
                        exact_watch=args.exact_watch, camera=camera_map(args.camera) or None, username=args.username,
                        birthday=parse_birthday(args.birthday), patch=args.patch, mods=args.mods,
                        rewind=_parse_rewind(args.rewind), past=args.past, fixed_ids=args.fixed_ids,
                        leave_links_out=args.leave_links_out, model=args.model, keep=args.keep, installed=args.installed,
                        after_end="stay" if args.stay else "close", net=args.net, app_memory=args.app_memory,
                        speedup=args.speedup, strict=args.strict, times=args.times, align_stop=args.align_stop)
        return {"ok": True, "exit_code": 0, "op": "start", **{"name": args.name}, **session.ready}
    if verb == "list":
        return {"ok": True, "exit_code": 0, "op": "list",
                "sessions": [{"name": i.name, "state": i.state, "pid": i.pid, "frames": i.frames, "idle_s": i.idle_s,
                              "app": i.app, "title": i.title, "size_mb": i.size_mb, "route": i.route}
                             for i in sessions(args.all)]}
    if verb == "clean":
        return {"ok": True, "exit_code": 0, "op": "clean",
                "removed": clean(args.all, args.older_than or 0.0, args.name)}
    if verb == "recipe":
        from ._live_recipe import recipe_reply
        return recipe_reply(args.name, args.segment, args.out)
    if verb in ("copy-sd", "last"):
        from ._live_recipe import session_folder     # m11: a plain name or _ended/<name>-<stamp>, as ``recipe`` takes
        folder = session_folder(args.name)
        session = LiveSession(args.name, folder)
        if verb == "last":
            return session.last()
        return session.copy_sd(args.rel, args.dest)
    _check_name(args.name)
    session = attach(args.name) if verb != "wait" else _attach_any(args.name)
    if verb == "wait":
        return {"ok": True, "exit_code": 0, "op": "wait", **session.wait(args.timeout)}
    if verb == "do":
        session._need_flag_protocol()
        return session._do_reply(_steps_text(args), args.no_shot, args.audio, args.wait, args.timeout)
    if verb == "threads":
        return session._new_op("threads", {}, "threads")
    if verb in ("events", "resume"):
        return session._new_op(verb, {}, verb, needed=13)
    if verb == "close-app":
        return session._new_op("close_app", {}, verb, needed=13)
    if verb == "net":
        return session._new_op("net", {"mode": args.mode}, verb, needed=13)
    if verb == "domains":
        return session._new_op("domains", {}, "domains", needed=3)
    if verb == "regs":
        return session._new_op("regs", {} if args.tid is None else {"tid": args.tid}, "regs", needed=6)
    if verb == "step":
        return session._new_op("step", {"n": args.n}, "step", needed=6)
    if verb == "break":
        given, what, needed = _break_request(args.op, args.target, args.call)
        return session._new_op("break", given, what, needed=needed)
    if verb == "watch":
        return session._new_op("watch", _watch_args(args), "watch", needed=6)
    if verb == "continue":
        return session._new_op("continue", {"frames": args.frames}, "continue", needed=6)
    if verb == "search":
        return session._new_op("search", _search_args(args), "search", needed=3)
    if verb == "reset":
        return session._new_op("reset", {"shot": args.shot}, "reset", needed=3)
    if verb == "set":
        return session._set_reply(args.pairs)
    if verb == "keyboard":
        return _keyboard_verb(session, args)
    if verb == "sd-fault":
        return session._set_reply([_sd_fault_pair(args)])
    if verb == "record":
        if args.stop == (args.file is not None):
            raise ArgumentError("record takes FILE to start, or --stop")
        if args.stop:
            return session._new_op("record", {"stop": True}, "record", needed=9)
        return session._record_reply(args.file, args.screens, args.every, not args.no_audio)
    if verb == "smooth":
        return _smooth_verb(session, args)
    if verb == "thumb":
        return _thumb_verb(session, args)
    if verb == "var":
        return session._var_reply(args.path, args.set, args.names)
    if verb == "wait-until":
        return _wait_until_verb(session, args)
    if verb == "back":
        return session._back_reply(args.frames)
    if verb == "past":
        return _past_verb(session, args)
    if verb == "backtrace":
        return session._backtrace_reply(args.tid, args.limit)
    if verb in ("textures", "depth"):
        return session._view_reply(verb, args.file)
    if verb == "calls":
        return session._calls_reply(args.last)
    if verb == "draws":
        return session._draws_reply()
    if verb == "stems":
        return session._stems_reply(args.dir, args.frames)
    if verb == "symbols":
        return session._new_op("symbols", {"pattern": args.pattern}, "symbols", needed=13)
    if verb == "where":
        return session._new_op("where", {}, "where", needed=13)
    if verb == "poke":
        return session._new_op("poke", {"target": args.target, "hex": args.hex, "u32": args.u32}, "poke", needed=13)
    if verb == "inject":
        if args.kind == "undo" and args.tid is not None:
            raise ArgumentError("inject undo takes no --tid")
        return session._new_op("inject", {"kind": args.kind, "tid": args.tid}, "inject", needed=13)
    if verb == "reboot":
        return session._new_op("reboot", {"shot": args.shot}, "reboot", needed=13)
    if verb == "status":
        return session.call("status")
    if verb == "camera":
        return session._camera_reply(None if args.file == "none" else args.file, args.which)
    if verb == "nfc":
        return _nfc_verb(session, args)
    if verb == "shot":
        session._need_flag_protocol()
        return session.call("shot")
    if verb == "peek":
        return session.call("peek", {"target": args.target, "len": args.len})
    if verb == "save-state":
        return session.call("save_state", _state_args(args))
    if verb == "load-state":
        return session.call("load_state", {**_state_args(args), "no_show": args.no_show})
    if verb == "stop":
        return session.call("stop", {"keep": args.keep})
    raise ArgumentError(f"unknown verb {verb}")


def _raise(exc: BaseException) -> Dict[str, Any]:
    raise exc


def _attach_any(name: str) -> LiveSession:
    """``wait`` may attach to a session that is still booting."""
    folder = live_root() / name
    if not folder.is_dir():
        raise SessionNotFound(f"no live session named {name}")
    return LiveSession(name, folder)


def command_live(args: argparse.Namespace) -> int:
    """``python -m libazahar live VERB ...``: print one JSON object (or lines with ``--plain``); returns its exit code."""
    plain = getattr(args, "plain", False)
    embed = getattr(args, "embed", None)
    brief = getattr(args, "brief", False) or os.environ.get("LAZ_LIVE_BRIEF") == "1"
    if plain and embed is not None:
        print(json.dumps({"ok": False, "exit_code": 2, "error": {"class": "ArgumentError",
                                                                   "message": "--plain refuses --embed"}}))
        return 2
    try:
        reply = _run_verb(args)
    except LibAzaharError as exc:
        reply = _failure(exc)
    except Exception as exc:                # m5: one JSON object also for an OSError or a bug, never a traceback
        reply = {"ok": False, "exit_code": 13, "error": {"class": type(exc).__name__, "message": str(exc)}}
    if brief:
        _brief(reply)
        embed = embed or "none"                   # an --embed given with --brief still counts
    if embed != "none" and not plain and "shots" in reply and getattr(args, "verb", "") in ("do", "shot", "last",
                                                                                           "save-state", "load-state", "reset", "reboot"):
        _embed(reply, embed or "all")
    print(_plain(reply) if plain else json.dumps(reply, ensure_ascii=True))
    return int(reply["exit_code"])


def usage_error_reply(text: str, plain: bool) -> str:
    """A usage error (argparse's message ``text``) as the one JSON object (or the ``--plain`` lines) every verb prints."""
    message = (text.strip().splitlines() or ["bad usage"])[-1].partition("error: ")[2] or text.strip()
    if plain:
        return f"error ArgumentError: {message}\nexit_code=2"
    return json.dumps({"ok": False, "exit_code": 2, "error": {"class": "ArgumentError", "message": message}},
                      ensure_ascii=True)


def add_parser(sub: Any) -> None:
    """Add the ``live`` subparser tree to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    from ._cli import _bounded, _positive_int, add_boot_flags
    from ._smooth_cli import SENTENCE, _rectangle
    live = sub.add_parser("live", help="live sessions: an emulator that stays open between calls",
                          description="Live sessions (docs/USING.md section 2b). JSON by default; --plain prints lines.")
    verbs = live.add_subparsers(dest="verb", required=True, metavar="VERB")

    def verb(name: str, help_text: str, session: bool = True, output: bool = True) -> argparse.ArgumentParser:
        p = verbs.add_parser(name, help=help_text, description=help_text)
        if session:
            p.add_argument("name", metavar="NAME", help="the session name ([A-Za-z0-9_-], 1 to 32 characters)")
        if output:
            p.add_argument("--plain", action="store_true", help="print lines instead of one JSON object")
        p.add_argument("--brief", action="store_true",
                       help="a short reply: no embedded pictures, no app log, no host lines, no log tail on a clean stop "
                            "(also LAZ_LIVE_BRIEF=1; LAZ_LIVE_BRIEF=0 gives the full replies again)")
        return p

    def embed_flag(p: argparse.ArgumentParser) -> None:
        p.add_argument("--embed", choices=("all", "last", "none"), default=None,
                       help="embed the shots as base64 in the JSON: all (default), last or none")

    p = verb("start", "start a session (it keeps running after this call ends)")
    p.add_argument("app", metavar="APP", help="the .3dsx, .elf, unencrypted .cxi or unencrypted homebrew .cia file to run")
    p.add_argument("--sd-seed", type=Path, metavar="DIR", help="a folder placed on the SD card")
    p.add_argument("--sd-file", action="append", default=[], metavar="SRC=REL", help="copy SRC to SD path REL, replacing the seed's file (repeatable)")
    p.add_argument("--sd-link", action="append", default=[], metavar="SRC=REL", help="clone or hard-link SRC to SD path REL (repeatable)")
    p.add_argument("--link-min", type=float, metavar="MB", help="seed files of this many MB or more are cloned or linked (default 16)")
    p.add_argument("--fixed-ids", action="store_true",
                   help="the same console ids in every new session (not with --state)")
    p.add_argument("--leave-links-out", action="store_true",
                   help="keep the --sd-link files out of every saved state; the guest then never gets the source file")
    p.add_argument("--state", type=Path, metavar="P", help="boot from this savestate")
    p.add_argument("--idle", type=float, default=30, metavar="MIN", help="end after this many idle minutes (default 30, 0 = never)")
    p.add_argument("--log", metavar="REL", help="an SD file whose new lines each do reports")
    p.add_argument("--no-exact", action="store_true", help="turn exact inputs off")
    p.add_argument("--fault", choices=("die", "off"), default="die", help="a memory fault ends the session (die, default) or is ignored (off)")
    p.add_argument("--max", type=_bounded(MAX_LIVE), metavar="N", help="live sessions allowed (1..4, default LAZ_LIVE_MAX or 2)")
    p.add_argument("--slot-wait", type=float, default=60, metavar="S", help="seconds to wait for a machine slot (default 60)")
    p.add_argument("--boot-timeout", type=float, default=300, metavar="S", help="boot limit in seconds (default 300)")
    p.add_argument("--no-wait", action="store_true", help="return as soon as the holder runs; then use live wait")
    p.add_argument("--elf", type=Path, metavar="PATH", help="the app's ELF (symbols for --watch and peek)")
    p.add_argument("--watch", action="append", default=[], metavar="TARGET:BYTES",
                   help="read BYTES (1..4096) at TARGET (a symbol of --elf, or a 0x address) after every do; at most 32 (repeatable)")
    p.add_argument("--motion", action="store_true", help="let the guest read the motion step's accel and gyro (protocol 4; USING 6b)")
    p.add_argument("--cheats", type=Path, metavar="FILE", help="a Gateway cheat file, copied into the session and placed before boot (USING 14a)")
    p.add_argument("--model", choices=MODELS, help="the console: an Old or a New 3DS (protocol 12)")
    p.add_argument("--speedup", action="store_true", help="the fast mode of a New 3DS, for an app that asks for it (protocol 14)")
    p.add_argument("--strict", action="store_true", help="refuse what a console refuses (protocol 14; USING 10d)")
    p.add_argument("--align-stop", action="store_true",
                   help="end the app with a data abort at a 64-bit atomic not divisible by 8 (protocol 21; USING 10f)")
    p.add_argument("--times", metavar="NAMES", help=f"take a console's time for {TIMES_HELP} (protocol 14; USING 10d)")
    p.add_argument("--stereo", action="store_true", help="also save the right eye of every shot (protocol 5; touch steps use left-eye coordinates; USING 9)")
    p.add_argument("--mic", type=Path, metavar="FILE", help="a WAV the guest hears as the microphone, copied into the session (protocol 5; USING 12c)")
    p.add_argument("--camera", action="append", default=[], metavar="[WHICH=]FILE",
                   help=f"a PNG the guest's cameras show from the start, copied into the session; WHICH is one of "
                        f"{', '.join(WHICH)} (default all); repeatable (protocol 8; USING 12e)")
    p.add_argument("--home", action="store_true",
                   help="let the home step press HOME (protocol 6; USING 2b); --home hold: HOME suspends the program until "
                        "live resume or close-app (protocol 13; core lazpy.10)")
    p.add_argument("--home-hold", dest="home", action="store_const", const="hold", help=argparse.SUPPRESS)
    p.add_argument("--exact-watch", action="store_true", help="boot with exact watchpoints, a stop at the access itself (protocol 6; USING 2b)")
    p.add_argument("--keyboard-text", metavar="TEXT", help="the text the app's keyboard returns, 1 to 10 characters (not with --state)")
    add_boot_flags(p)
    p.add_argument("--keep", action="store_true",
                   help="keep the session when the program crashes, faults or exits; then reboot, load-state or stop (protocol 13)")
    p.add_argument("--installed", action="append", default=[], type=Path, metavar="FILE",
                   help="a .cia put in the emulated SD before the boot, for programs that jump to it; needs --home "
                        "(repeatable; protocol 13)")
    p.add_argument("--rewind", nargs="?", const="", metavar="EVERY,KEEP,MB",
                   help="save points so that live back can go back; bare for Emulator's defaults (protocol 9)")
    p.add_argument("--past", action="store_true",
                   help="keep the history too, so that live past can say what already happened (needs --rewind; protocol 15)")
    p = verb("wait", "wait until a session is ready")
    p.add_argument("--timeout", type=float, metavar="S", help="give up after S seconds (exit 12)")
    p = verb("do", "run steps: press A 6; hold B 30; wait 10; touch 100 80; shot (docs/USING.md 2b)")
    p.add_argument("steps", nargs="?", metavar="STEPS", help="the steps, or - to read them from stdin")
    p.add_argument("--b64", metavar="TEXT", help="the steps, base64-encoded")
    p.add_argument("--no-shot", action="store_true", help="no automatic shot of the last frame")
    p.add_argument("--audio", action="store_true", help="save the call's audio as a WAV beside its shots (reply key audio)")
    p.add_argument("--wait", type=float, default=CALL_WAIT_S, metavar="S", help="wait up to S seconds for a call in progress (default 600; exit 13 busy)")
    p.add_argument("--timeout", type=float, metavar="S", help="give up on the reply after S seconds (exit 12; the session goes on)")
    embed_flag(p)
    p = verb("peek", "read LEN guest bytes at TARGET (a symbol of the session's --elf, or an address) as hex")
    p.add_argument("target", metavar="TARGET", help="a symbol NAME[+OFFSET] (needs the session's --elf) or a 0x address")
    p.add_argument("len", type=_bounded(_elf.MAX_PEEK_BYTES), metavar="LEN", help="bytes to read, 1..4096")
    p = verb("threads", "every guest thread with its pc, lr, sp and cpsr (our core lazpy.2 or later)")
    p = verb("domains", "the guest's mapped memory as named runs: name, base, size (our core; needs protocol 3)")
    p = verb("regs", "the registers of a thread: pc, r0-r15, cpsr, vfp (protocol 6)")
    p.add_argument("--tid", type=int, metavar="T", help="the thread (default: the stopped thread, else core 0's current)")
    p = verb("step", "run N guest instructions from the stop (1..10000, default 1; protocol 6)")
    p.add_argument("n", nargs="?", type=_bounded(10000), default=1, metavar="N", help="instructions, 1..10000")
    p = verb("break", "add or delete a breakpoint or call stop, list them, or clear them all (protocol 6)")
    p.add_argument("op", choices=("add", "del", "clear", "list"))
    p.add_argument("target", nargs="?", metavar="ADDR|SYM", help="a 0x address or a symbol of the session's --elf")
    p.add_argument("--call", metavar="WHAT",
                   help="stop before a system call instead: NUMBER, PORT, PORT/WORD or /WORD (protocol 21; USING 12d)")
    p = verb("watch", "add or delete a watchpoint, or clear them all (protocol 6)")
    p.add_argument("op", choices=("add", "del", "clear"))
    p.add_argument("spec", nargs="?", metavar="SYM|ADDR[:LEN][:r|w|rw]", help="LEN 1..4096 (default 4), kind default w")
    p = verb("keyboard", "answer the app's software keyboard, say what it asked, or clear the answers (protocol 17)")
    p.add_argument("action", choices=("answer", "asked", "clear"))
    p.add_argument("text", nargs="?", metavar="TEXT", help="answer: the text to type (none: the keyboard's own)")
    p.add_argument("--button", choices=tuple(_keyboard.BUTTONS), help="answer: the button pressed (default ok)")
    p = verb("sd-fault", "make the SD card fail, or work again (protocol 17)")
    p.add_argument("kind", choices=(*_sdfault.KINDS, "off"))
    p.add_argument("--after", type=int, metavar="N", help="bytes still written before it fails")
    p.add_argument("--code", type=lambda t: int(t, 0), metavar="0x...", help="the result code the app gets")
    p = verb("continue", "run FRAMES frames (default 60) from the stop with the held input (protocol 6)")
    p.add_argument("frames", nargs="?", type=_bounded(MAX_FRAMES), default=60, metavar="FRAMES")
    p = verb("search", "search guest memory for VALUE; the session keeps the results for --narrow (protocol 3)")
    p.add_argument("value", nargs="?", type=lambda t: int(t, 0), metavar="VALUE", help="an integer (0x.. allowed)")
    p.add_argument("--width", type=int, choices=(1, 2, 4, 8), help="the value's width in bytes (default 4)")
    p.add_argument("--domain", action="append", default=[], metavar="D", help="a domain or window name (repeatable; default image, heap, stack, shared, linear, tls)")
    p.add_argument("--limit", type=_bounded(1 << 20), metavar="N", help="at most N addresses (default 10000)")
    # --narrow takes OP and, for equal, VALUE itself: on Python < 3.12 argparse fills the optional VALUE positional
    # (empty) together with NAME, so a VALUE after "--narrow equal" was "unrecognized" (PC bug, laz-1110 19:16).
    p.add_argument("--narrow", nargs="+", metavar="OP",
                   help="keep the results whose value is OP (changed, unchanged, increased, decreased, equal VALUE) "
                        "against the last snapshot")
    p = verb("reset", "reset the guest (the SD card is snapshotted and a new recipe segment starts; protocol 3)")
    p.add_argument("--shot", action="store_true", help="run one frame after the reset and shoot it")
    embed_flag(p)
    p = verb("set", "change small controls from the next frame on: lid, battery, charging, adapter, power, slider, "
                    "steps, mute, cheat:NAME, freeze:TARGET, textures (protocol 9), calls=on|off|services, draws=on|off (10)")
    p.add_argument("pairs", nargs="+", metavar="KEY=VALUE", help="one word each, cut at its last =")
    p = verb("record", "record the screens and sound over the calls that follow (protocol 9)")
    p.add_argument("file", nargs="?", metavar="FILE", help=".mp4 .mkv .mov .webm need ffmpeg; .png needs none")
    p.add_argument("--stop", action="store_true", help="finish the film")
    p.add_argument("--screens", metavar="S", help="which screens (as Emulator.record; default both)")
    p.add_argument("--every", type=int, metavar="N", help="keep every Nth frame")
    p.add_argument("--no-audio", action="store_true", help="no sound")
    p = verb("smooth", f"{SENTENCE} Starts with --box, ends with stop, over the calls in between (protocol 18; USING 12z)")
    p.add_argument("action", nargs="?", choices=("stop",), help="end the look and give the summary")
    p.add_argument("--box", type=_rectangle, metavar="X,Y,W,H",
                   help="start: the part of the top screen that scrolls (leave a still status bar out)")
    p.add_argument("--small", type=_rectangle, metavar="X,Y,W,H",
                   help="start: a small thing inside, such as the character: its own shift, left out of the box")
    p.add_argument("--max-shift", type=int, metavar="N",
                   help="start: how far a shift is searched (1..32, default 16; told up to one pixel less)")
    p.add_argument("--limit", type=float, metavar="L",
                   help="stop: judge: the largest jump allowed, pixels a frame; exit 0 on pass, 1 on fail or cannot tell")
    p.add_argument("--holds", type=int, metavar="N",
                   help="stop, with --limit: the longest and shortest hold of a stretch may differ by N frames")
    p.add_argument("--json", action="store_true", help="stop: give every row too")
    p = verb("thumb", "bend the stick positions you ask for as a real pad and thumb would, or off (protocol 19; USING 12za)")
    p.add_argument("action", nargs="?", choices=("off",), help="take the thumb off")
    p.add_argument("--file", type=Path, metavar="PADS.INI", help="your own pad file, with --name")
    p.add_argument("--name", dest="pad", metavar="N", help="the [N] of the pad file")
    p.add_argument("--rest", type=int, nargs=2, metavar=("X", "Y"), help="where the untouched pad sits, in console units")
    p.add_argument("--jitter", type=int, metavar="J", help="the most a side moves by chance each frame")
    p.add_argument("--reach", type=int, metavar="R", help="the radius the pad gets to")
    p.add_argument("--seed", type=int, metavar="S", help="picks the chance (default 0)")
    p = verb("var", "read or write a variable of the app by its C name (needs start --elf; protocol 20; USING 12zb)")
    p.add_argument("path", nargs="?", metavar="PATH", help="g_ctl.rooms, g_list[2]->next, *g_ptr, file.c:NAME")
    p.add_argument("--set", metavar="VALUE", help="write a number, true, false or an enum's name first")
    p.add_argument("--names", metavar="PATTERN", help="list the variables that match, in place of PATH")
    p = verb("wait-until", "run at most FRAMES frames, until a variable or a picture matches (exit 1 when never; "
                           "protocol 20; USING 12zb)")
    p.add_argument("frames", type=_positive_int, metavar="FRAMES")
    what = p.add_mutually_exclusive_group(required=True)
    what.add_argument("--var", metavar='"PATH OP VALUE"', help="as g_room==2; OP is == != < <= > >= (needs start --elf)")
    what.add_argument("--picture", metavar="FILE", help="the screen shows this picture")
    p.add_argument("--screen", choices=("top", "bottom"), help="--picture: which screen (default top)")
    p.add_argument("--box", type=_rectangle, metavar="X,Y,W,H", help="--picture: only this part of the screen")
    p.add_argument("--max-delta", type=int, metavar="D", help="--picture: how far a colour channel may be off")
    p.add_argument("--max-pixels", type=int, metavar="P", help="--picture: how many pixels may be off by more")
    p.add_argument("--every", type=_positive_int, default=1, metavar="N", help="look every N frames (default 1)")
    p.add_argument("--wait", type=float, default=CALL_WAIT_S, metavar="S", help="as do --wait")
    p.add_argument("--timeout", type=float, metavar="S", help="as do --timeout")
    p = verb("backtrace", "the calls that led to where a thread is now (also at a stop; protocol 9)")
    p.add_argument("--tid", type=int, metavar="T", help="the thread (default: the main thread; at a debug stop the stopped one)")
    p.add_argument("--limit", type=int, default=64, metavar="N", help="at most N calls (default 64)")
    p = verb("back", "go back FRAMES frames; the recipe forgets what came after (needs start --rewind; protocol 9)")
    p.add_argument("frames", type=int, metavar="FRAMES")
    p = verb("past", "what already happened: changed ADDR, fault, last ADDR [r|w|rw|x], cont, step [N] or stop [N] "
                     "(needs start --past; protocol 15)")
    p.add_argument("what", choices=("changed", "fault", "last", "cont", "step", "stop"))
    p.add_argument("arg", nargs="?", metavar="ADDR|N",
                   help="changed, last: NAME[+OFFSET] or 0x address; step: how many; stop: which one (1)")
    p.add_argument("kind", nargs="?", choices=("r", "w", "rw", "x"), help="last: read, written (default), either, run")
    p.add_argument("--length", type=int, default=4, metavar="N", help="changed, last: how many bytes (default 4)")
    p.add_argument("--go", action="store_true", help="changed, last: stay there; the recipe forgets what came after")
    p = verb("textures", "save the frame's textures as one PNG (needs set textures=on, then a frame; protocol 9)")
    p.add_argument("file", nargs="?", metavar="FILE", help="the PNG (default: beside the shots)")
    p = verb("depth", "save the frame's depth target as a grey PNG (needs set textures=on, then a frame; protocol 9)")
    p.add_argument("file", nargs="?", metavar="FILE", help="the PNG (default: beside the shots)")
    p = verb("calls", "the newest calls the app made to the system, and the threads that wait (needs set calls=on; "
                      "it hides nothing; protocol 10)")
    p.add_argument("--last", type=int, default=20, metavar="N", help="the newest N rows (default 20, at most 4096)")
    p = verb("draws", "what the last frame drew, filled and copied (needs set draws=on, then a frame; protocol 10)")
    p = verb("stems", "one WAV per voice heard in the next frames, and mix.wav (not with start --rewind; protocol 9)")
    p.add_argument("dir", metavar="DIR", help="the folder for the files; it must not hold a mix.wav")
    p.add_argument("--frames", type=int, default=600, metavar="N", help="frames of each pass, 1..36000 (default 600)")
    p = verb("symbols", "the symbols of the session's --elf whose name holds PATTERN: at most 50 (protocol 13)")
    p.add_argument("pattern", nargs="?", default="", metavar="PATTERN", help="a part of the name, or a glob with * ?")
    p = verb("where", "every thread with its state, function and backtrace, the main thread first: for a hang (protocol 13)")
    p = verb("poke", "write bytes at TARGET once (set freeze: writes every frame; protocol 13)")
    p.add_argument("target", metavar="TARGET", help="a symbol NAME[+OFFSET] (needs the session's --elf) or a 0x address")
    p.add_argument("hex", nargs="?", metavar="HEX", help="the bytes as pairs of hex digits, lowest address first")
    p.add_argument("--u32", type=lambda t: int(t, 0), metavar="VALUE", help="one 32-bit word instead of HEX")
    p = verb("inject", "put a fault at a thread's pc (hang, abort, break), or undo it (protocol 13)")
    p.add_argument("kind", choices=("hang", "abort", "break", "undo"))
    p.add_argument("--tid", type=int, metavar="N", help="the thread (default: the main thread)")
    p = verb("events", "the app's starts, ends, jumps, HOME presses and crashes (protocol 13; core lazpy.10)")
    p = verb("resume", "let the program that HOME holds go on (--home hold; protocol 13; core lazpy.10)")
    p = verb("close-app", "ask the program that HOME holds to end and run until it has (protocol 13; core lazpy.10)")
    p = verb("net", "change the program's network while it runs (protocol 13; core lazpy.10)")
    p.add_argument("mode", choices=tuple(NET_MODES))
    p = verb("reboot", "start the program again on the same SD card, also after a crash of a --keep session (protocol 13)")
    p.add_argument("--shot", action="store_true", help="run one frame after the boot and shoot it")
    p = verb("status", "the session's frame, protocol, stop, and the small controls as they are now")
    p = verb("camera", "change what the guest's cameras show from the next frame on (protocol 8; USING 12e)")
    p.add_argument("file", metavar="FILE|none", help="a PNG file, or none for black")
    p.add_argument("--which", choices=WHICH, default="all", help="the lenses that show it (default all)")
    p = verb("nfc", "the emulated NFC reader: put a tag file on it, take it off, read it, or show its state (protocol 8; USING 12f)")
    p.add_argument("do", choices=("place", "remove", "read", "state"))
    p.add_argument("file", nargs="?", metavar="FILE", help="place: a plain tag file (it is only read)")
    p.add_argument("--out", type=Path, metavar="F", help="remove and read: write the tag's 540 bytes here (read needs it)")
    p = verb("shot", "a shot of the frame now (exit 2 before any frame)")
    embed_flag(p)
    p = verb("save-state", "save a state")
    p.add_argument("path", type=Path, metavar="P")
    p.add_argument("--timeout", type=_positive, metavar="S", help="the wait for the SD copy, in seconds (default grows with the SD's copied bytes)")
    embed_flag(p)
    p = verb("load-state", "load a state; runs one frame and shoots it unless --no-show")
    p.add_argument("path", type=Path, metavar="P")
    p.add_argument("--no-show", action="store_true", help="no frame and no shot after the load")
    p.add_argument("--timeout", type=_positive, metavar="S", help="the wait for the SD copy, in seconds (default grows with the state's copied bytes)")
    embed_flag(p)
    p = verb("copy-sd", "copy a file out of the session's SD card (also after it ended)")
    p.add_argument("rel", metavar="REL", help="the path under the SD root")
    p.add_argument("dest", metavar="DEST", help="where to put the copy")
    p = verb("last", "the last reply of the session")
    embed_flag(p)
    p = verb("stop", "end the session")
    p.add_argument("--keep", action="store_true", help="keep sys/ (the SD card and caches)")
    p = verb("list", "the sessions", session=False)
    p.add_argument("--all", action="store_true", help="include the ended ones moved to _ended/")
    p = verb("clean", "remove ended sessions (not recipes or end records, unless --all)", session=False)
    p.add_argument("name", nargs="?", metavar="NAME", help="clean only this ended session")
    p.add_argument("--all", action="store_true", help="remove everything of an ended session")
    p.add_argument("--older-than", type=float, metavar="H", help="only sessions idle for H hours or more")
    p = verb("recipe", "write a session's input script trimmed to the frames that ran, and print the run command that replays it")
    p.add_argument("--segment", type=int, metavar="N", help="the segment (default: the highest)")
    p.add_argument("--out", type=Path, metavar="FILE", help="write the trimmed script here (default: beside the recipe)")
