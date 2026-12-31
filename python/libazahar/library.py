"""A library of saved states (docs/plans/roadmap-5.md 4.2): one INI file says what each state shows and how it is made.

A state is *fresh* when ``Emulator(lib.app, workdir, state=path)`` loads it and its recipe would start from the same
bytes. :meth:`StateLibrary.status` says why a state is not; :meth:`StateLibrary.make` makes only those again. The new
state is made and loaded once beside the old one, which is replaced only then.

On disk: ``<folder>/<name>/`` holds ``state``, ``state.sd/``, ``state.meta`` or ``state.links``, ``state.png`` and
``record.json``, written last. ``<folder>/.lock`` lets one maker work at a time.
"""
from __future__ import annotations

import configparser
import contextlib
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple, Union

from . import _links, _model, _paths, _slots
from ._appfile import _SYSTEM_FILES
from ._live_sd import check_rel
from ._live_steps import compile_steps
from ._stick import expand_paths, rewrite_paths
from .emulator import Emulator, _check_sd_file
from .errors import ArgumentError, GuestError, HostError, LibAzaharError, SlotTimeout, StateError
from .inputs import Buttons, Motion

__all__ = ["StateLibrary", "StateStatus", "MadeState"]

VERSION = 1
PROOF_FRAMES = 60
RENAME_TRIES_S = 5.0
LOCK_SLEEP_S = 0.1
SETTINGS = "library"
_LIBRARY_KEYS = ("app", "folder", "seed", "links", "fixed_ids", "stop_on_fault", "model", "speedup",
                 "strict", "times")
_OLD_FOLDER = "old.model"            # the Old 3DS states, inside the folder: a state's name cannot hold a dot
_STATE_KEYS = ("shows", "parent", "seed", "steps", "exact_inputs")
_NAME = re.compile(r"[A-Za-z0-9_-]{1,40}")
_RESERVED = frozenset({"con", "prn", "aux", "nul"} | {f"{port}{n}" for port in ("com", "lpt") for n in range(10)})
_HEADER = re.compile(r"\s*\[(.+)\]")
_LEFT_OUT_OF_SUMS = frozenset(_SYSTEM_FILES) | {".ds_store"}
# what a state folder may hold; a folder with anything else is somebody else's and is never replaced
_PARTS = frozenset({"state", "state.sd", "state.meta", "state.links", "state.png", "state.png.tmp", "state.links.tmp",
                    "state.tmp", "state.sd.old", "state.sd.tmp", "state.meta.tmp", "state.title", "record.json"}) | _LEFT_OUT_OF_SUMS
_ON_WINDOWS = sys.platform == "win32"
_SUMS = _links.Store(Path("."))      # only its sha(): sums by path for the life of the process (plan 4.2, "once")


@dataclass(frozen=True)
class StateStatus:
    """One state of the file. ``why`` is empty when ``fresh``; ``picture`` and ``made`` are None until it was made."""

    name: str
    shows: str
    parent: Optional[str]
    fresh: bool
    why: str
    path: Path
    picture: Optional[Path]
    made: Optional[str]


@dataclass(frozen=True)
class MadeState:
    """What :meth:`StateLibrary.make` did with one state: ``result`` is ``made``, ``fresh``, ``failed`` or
    ``skipped``; ``picture_changed`` says that the new picture is not the old one."""

    name: str
    result: str
    why: str = ""
    seconds: float = 0.0
    picture_changed: bool = False


@dataclass(frozen=True)
class _State:
    name: str
    shows: str
    parent: Optional[str]
    seed: Optional[Path]                        # what the card starts with; None for a child and for an empty card
    steps: Tuple[str, ...]
    exact_inputs: bool = False                  # the guest sees whole frames of input (``hunt --map`` writes this)
    written: Tuple[str, ...] = ()               # the lines as the file has them; ``steps`` has ``path @`` written out
    path_error: str = ""                        # a path file that cannot be used: this state is old and cannot be made


@dataclass(frozen=True)
class _Settings:
    app: Path
    folder: Path
    links: Tuple[Tuple[Path, str], ...]          # (source, SD place)
    fixed_ids: bool
    stop_on_fault: bool
    model: Optional[str]                        # None: nobody wrote one
    speedup: bool = False                       # the New 3DS's fast mode
    strict: bool = False                        # refuse what a console refuses
    times: Optional[str] = None                 # Emulator(times=), in the order of _model.TIMES


class _Failed(Exception):
    """This state could not be made; the text is the reason."""


# ---- reading the file ----
class _Reader:
    """The INI file as ``(settings, states)``. Every refusal is an ArgumentError that names the file and the section."""

    def __init__(self, file: Path, app: Union[str, Path, None], folder: Union[str, Path, None],
                 model: Optional[str] = None, speedup: bool = False, strict: bool = False,
                 times: Optional[str] = None) -> None:
        self.file = file
        self.base = file.resolve().parent
        parser = self._parse()
        keys = dict(parser[SETTINGS]) if parser.has_section(SETTINGS) else {}
        self._known(SETTINGS, keys, _LIBRARY_KEYS)
        self.seed = self._path(keys.get("seed"))
        self.states = self._states(parser)
        self.settings = _Settings(self._app(app, keys), self._folder(folder, keys), self._links(keys),
                                  self._yes_no(keys, "fixed_ids"), self._yes_no(keys, "stop_on_fault"),
                                  self._console(model, keys),
                                  self._yes_no(keys, "speedup", "no") or speedup,
                                  self._yes_no(keys, "strict", "no") or strict,
                                  self._times(times, keys))
        if self.settings.speedup and self.settings.model == "old":
            raise self._bad(SETTINGS, "speedup is the fast mode of a New 3DS: it does not go with model = old")
        self._check_folder()
        if self.settings.model == "old":            # after the check, which looks at the folder itself
            self.settings = replace(self.settings, folder=self.settings.folder / _OLD_FOLDER)

    def _bad(self, section: Optional[str], text: str) -> ArgumentError:
        where = f"{self.file}: [{section}]" if section is not None else f"{self.file}:"
        return ArgumentError(f"{where} {text}")

    def _times(self, given: Optional[str], keys: Dict[str, str]) -> Optional[str]:
        """``times=`` of the caller, else of the file, in one spelling; None when neither has one."""
        written = keys.get("times")
        try:
            names = _model.times_of(written)
        except ArgumentError as exc:
            raise self._bad(SETTINGS, str(exc)) from None
        return ",".join(_model.times_of(given) if given is not None else names) or None

    def _parse(self) -> configparser.ConfigParser:
        parser = configparser.ConfigParser(interpolation=None, delimiters=("=",), comment_prefixes=("#",),
                                           inline_comment_prefixes=None, empty_lines_in_values=False,
                                           default_section="\n")       # a name nobody can write
        parser.optionxform = str                                         # a key is what the file says
        try:
            text = self.file.read_text(encoding="utf-8-sig")
            parser.read_string(text, source=str(self.file))
        except (OSError, UnicodeError) as exc:
            raise self._bad(None, f"cannot be read: {exc}") from exc
        except configparser.DuplicateSectionError as exc:
            raise self._bad(exc.section, "the section is there twice") from exc
        except configparser.DuplicateOptionError as exc:
            raise self._bad(exc.section, f"the key {exc.option!r} is there twice") from exc
        except configparser.MissingSectionHeaderError as exc:
            raise self._bad(None, f"line {exc.lineno}: a key before the first section") from exc
        except configparser.Error as exc:
            line = (getattr(exc, "errors", None) or [(getattr(exc, "lineno", 0), "")])[0][0]
            headers = [m.group(1) for m in map(_HEADER.match, text.splitlines()[:line]) if m]
            raise self._bad(headers[-1] if headers else None, f"line {line}: not a 'key = value' line") from exc
        return parser

    def _known(self, section: str, keys: Iterable[str], known: Sequence[str]) -> None:
        for key in keys:
            if key not in known:
                raise self._bad(section, f"unknown key {key!r} (known: {', '.join(known)})")

    def _path(self, text: Optional[str]) -> Optional[Path]:
        return (self.base / text).resolve() if text else None

    def _yes_no(self, keys: Dict[str, str], key: str, default: str = "yes", section: str = SETTINGS) -> bool:
        value = keys.get(key, default)
        if value not in ("yes", "no"):
            raise self._bad(section, f"{key} must be yes or no, not {value!r}")
        return value == "yes"

    def _console(self, given: Optional[str], keys: Dict[str, str]) -> Optional[str]:
        written = keys.get("model")
        if written is not None and written not in _model.MODELS:
            raise self._bad(SETTINGS, f"model must be old or new, not {written!r}")
        return written if given is None else given

    def _app(self, given: Union[str, Path, None], keys: Dict[str, str]) -> Path:
        app = Path(given).resolve() if given is not None else self._path(keys.get("app"))
        if app is None:
            raise self._bad(SETTINGS, "no app: write app = FILE, or give --app (app=)")
        return app

    def _folder(self, given: Union[str, Path, None], keys: Dict[str, str]) -> Path:
        if given is not None:
            folder = Path(given).resolve()
        else:
            folder = self._path(keys.get("folder")) or self.base / self.file.stem
        if folder.exists() and not folder.is_dir():
            raise self._bad(SETTINGS, f"the library folder {folder} is a file")
        return folder

    def _links(self, keys: Dict[str, str]) -> Tuple[Tuple[Path, str], ...]:
        pairs = []
        for line in filter(None, (raw.strip() for raw in keys.get("links", "").split("\n"))):
            source, sep, place = line.rpartition("=")
            if not sep or not source.strip():
                raise self._bad(SETTINGS, f"links: {line!r} must be SOURCE=SD/PLACE")
            try:
                pairs.append(((self.base / source.strip()).resolve(), check_rel(place.strip())))
            except ArgumentError as exc:
                raise self._bad(SETTINGS, f"links: {exc}") from None
        try:
            _links.check_places([place for _, place in pairs])
        except ArgumentError as exc:
            raise self._bad(SETTINGS, f"links: {exc}") from None
        return tuple(pairs)

    def _check_name(self, name: str, seen: Set[str]) -> None:
        if not _NAME.fullmatch(name):
            raise self._bad(name, "a state's name is 1 to 40 letters, digits, '_' or '-'")
        if name.casefold() in _RESERVED:
            raise self._bad(name, "Windows keeps this name for itself")
        if name.casefold() in seen:
            raise self._bad(name, "two names differ only in upper and lower case")
        seen.add(name.casefold())

    def _states(self, parser: configparser.ConfigParser) -> Dict[str, _State]:
        states: Dict[str, _State] = {}
        seen = {SETTINGS}
        for name in parser.sections():
            if name == SETTINGS:
                continue
            self._check_name(name, seen)
            states[name] = self._state(name, dict(parser[name]))
        for name, state in states.items():
            if state.parent is not None and state.parent not in states:
                raise self._bad(name, f"unknown parent {state.parent!r}")
        for name in states:
            self._check_circle(name, states)
        return states

    def _state(self, name: str, keys: Dict[str, str]) -> _State:
        self._known(name, keys, _STATE_KEYS)
        for key in ("shows", "steps"):
            if not keys.get(key, "").strip():
                raise self._bad(name, f"{key} is missing")
        parent = keys.get("parent") or None
        if parent is not None and keys.get("seed"):
            raise self._bad(name, "seed does not go with parent: the card comes from the parent's state")
        seed = None if parent is not None else self._path(keys.get("seed")) or self.seed
        steps, written, path_error = self._steps(name, keys["steps"])
        return _State(name, " ".join(keys["shows"].split()), parent, seed, steps,
                      self._yes_no(keys, "exact_inputs", "no", name), written, path_error)

    def _steps(self, name: str, text: str) -> Tuple[Tuple[str, ...], Tuple[str, ...], str]:
        """``(the lines with path files written out, the lines as written, the first path file error)``."""
        lines = tuple(" ".join(raw.split()) for raw in text.split("\n") if raw.strip())
        held = None
        steps: List[str] = []
        first_broken = ""
        for number, line in enumerate(lines, 1):
            broken: List[str] = []
            checked = expand_paths(line, self.base, broken)     # a broken path step is checked as ``wait 1``
            steps.append(line if broken else checked)
            if broken and not first_broken:
                first_broken = f"steps line {number}: {broken[0]}"
            try:
                compiled = compile_steps(checked, held=held, auto_shot=False)
                if compiled.until is not None:
                    _check_sd_file(compiled.until.file)
            except ArgumentError as exc:
                raise self._bad(name, f"steps line {number}: {exc}") from None
            held = compiled.held_after
            items = [item for _, item in compiled.items] + list(compiled.trailing)
            home = any(isinstance(item, Buttons) and int(item) & int(Buttons.HOME) for item in items)
            if home or compiled.shots or compiled.shot_at_start or any(isinstance(item, Motion) for item in items):
                raise self._bad(name, f"steps line {number}: home, motion and shot steps are not possible in a library")
        return tuple(steps), lines, first_broken

    def _check_circle(self, name: str, states: Dict[str, _State]) -> None:
        seen = [name]
        parent = states[name].parent
        while parent is not None:
            if parent in seen:
                raise self._bad(name, f"the parents go in a circle: {' <- '.join([*seen, parent])}")
            seen.append(parent)
            parent = states[parent].parent

    def _check_folder(self) -> None:
        """The library folder must not be or lie in a seed, and nothing that is read may lie in it."""
        folder = self.settings.folder
        seeds = sorted({state.seed for state in self.states.values() if state.seed is not None}
                       | ({self.seed} if self.seed is not None else set()))
        try:
            for seed in seeds:
                if seed.is_dir() and ((folder.is_dir() and os.path.samefile(folder, seed)) or _links.within(folder, seed)):
                    raise self._bad(SETTINGS, f"the library folder {folder} is or lies in the seed {seed}")
            for what in (self.settings.app, *seeds, *(source for source, _ in self.settings.links)):
                if _links.within(what, folder):
                    raise self._bad(SETTINGS, f"{what} lies in the library folder {folder}")
        except OSError as exc:
            raise self._bad(SETTINGS, f"cannot look at the library folder: {exc}") from exc


# ---- writing a file: the states of one library, and more that start from them ----
def _screen_prefix(lib: "StateLibrary") -> str:
    """What the names ``screen<n>`` of new states begin with, so that none is a name of ``lib``."""
    prefix = ""
    while any(re.fullmatch(f"{prefix}screen[0-9]+", name, re.IGNORECASE) for name in lib._states):
        prefix += "x-"
    return prefix


def _ini_text(lib: "StateLibrary", names: Sequence[str], folder: Path,
              more: Sequence[Tuple[str, str, Sequence[str], str]]) -> Tuple[str, List[str]]:
    """The text of a library file in ``folder``: the states ``names`` of ``lib`` with their parents, as they are, then
    ``more`` as ``(name, parent, steps, shows)`` with ``exact_inputs``. Paths are relative to ``folder``; the second
    result lists those that could not be (another drive)."""
    settings, base = lib._settings, folder.resolve()
    whole: List[str] = []

    def beside(path: Path) -> str:
        try:
            return Path(os.path.relpath(path, base)).as_posix()
        except ValueError:
            whole.append(str(path))
            return str(path)

    def section(name: str, shows: str, steps: Sequence[str], keys: Sequence[str]) -> List[str]:
        return ["", f"[{name}]", f"shows = {shows}", *keys, "steps =", *(f"    {line}" for line in steps)]

    lines = [f"[{SETTINGS}]", f"app = {beside(settings.app)}"]
    if settings.links:
        lines += ["links =", *(f"    {beside(source)}={place}" for source, place in settings.links)]
    lines += [f"fixed_ids = {'yes' if settings.fixed_ids else 'no'}",
              f"stop_on_fault = {'yes' if settings.stop_on_fault else 'no'}"]
    if settings.model is not None:
        lines.append(f"model = {settings.model}")
    if settings.speedup:
        lines.append("speedup = yes")
    if settings.strict:
        lines.append("strict = yes")
    if settings.times is not None:
        lines.append(f"times = {settings.times}")
    for state in (lib._states[name] for name in lib._order(names)):
        keys = [f"parent = {state.parent}"] if state.parent is not None else []
        keys += [f"seed = {beside(state.seed)}"] if state.seed is not None else []
        keys += ["exact_inputs = yes"] if state.exact_inputs else []
        lines += section(state.name, state.shows, _moved_steps(state, lib._base, base), keys)
    for name, parent, steps, shows in more:
        lines += section(name, shows, steps, [f"parent = {parent}", "exact_inputs = yes"])
    return "\n".join(lines) + "\n", whole


def _moved_steps(state: _State, old: Path, new: Path) -> List[str]:
    """The lines of ``state`` for a library file in ``new``: as they are, but a ``path @`` name (counted from ``old``)
    is made relative to ``new``. A name that cannot be written in a step (a space, ``;``, ``#``, another drive) gives
    the ``path rows`` line with every value instead."""
    out: List[str] = []
    for written, expanded in zip(state.written, state.steps):
        full: List[str] = []                    # the path steps with their values, in order
        rewrite_paths(expanded, lambda words: full.append(" ".join(words)))

        def move(words: List[str]) -> Optional[str]:
            values = full.pop(0) if full else None
            if not words[1].startswith("@"):
                return None
            try:
                name = Path(os.path.relpath((old / words[1][1:]).resolve(), new)).as_posix()
            except ValueError:                  # another drive
                return values
            return values if any(c in ";#" or c.isspace() for c in name) else f"path @{name}"

        out.append(rewrite_paths(written, move))
    return out


# ---- sums and stamps ----
def _stamp(path: Path) -> Optional[Tuple[int, int]]:
    try:
        info = os.stat(path)
    except OSError:
        return None
    return info.st_size, info.st_mtime_ns


def _walk(folder: Path, under: str = "", above: Tuple[Tuple[int, int], ...] = ()) -> Iterator[Tuple[str, Optional[Path]]]:
    """What ``copytree(symlinks=False)`` puts on the card from ``folder``: ``(place, file)``, with None for a folder.
    Hidden files and what symlinks lead to are included; the system's own files are not. OSError; _Failed for a folder
    link that leads back into itself."""
    info = os.stat(folder)
    here = (info.st_dev, info.st_ino)
    if here in above:
        raise _Failed(f"the folder link {folder} leads back into itself")
    with os.scandir(folder) as scan:
        entries = sorted(scan, key=lambda entry: entry.name)
    for entry in entries:
        place, path = under + entry.name, Path(entry.path)
        if entry.is_dir():
            yield place, None
            yield from _walk(path, place + "/", (*above, here))
        elif entry.name.casefold() not in _LEFT_OUT_OF_SUMS:
            if not entry.is_file():
                raise OSError(f"{path} is not a file or a folder")
            yield place, path


def _tree_sum(seed: Optional[Path]) -> str:
    """The sha256 over the places and file contents of a seed folder; empty for no seed."""
    if seed is None:
        return ""
    digest = hashlib.sha256()
    for place, path in _walk(seed):
        line = f"d\0{place}\0" if path is None else f"f\0{place}\0{_SUMS.sha(path)}\0"
        digest.update(line.encode("utf-8", "surrogatepass"))      # a name that is not valid text is summed too
    return digest.hexdigest()


def _tree_stamps(seed: Optional[Path]) -> Dict[str, Optional[Tuple[int, int]]]:
    if seed is None:
        return {}
    return {place: None if path is None else _stamp(path) for place, path in _walk(seed)}


def _system() -> str:
    return {"darwin": "macos", "win32": "windows"}.get(sys.platform, "linux")


def _first_line(exc: BaseException) -> str:
    args = getattr(exc, "args", ())
    text = str(args[0]) if isinstance(exc, LibAzaharError) and args and isinstance(args[0], str) else str(exc)
    return text.strip().split("\n", 1)[0] or type(exc).__name__


def _recipe(state: _State, settings: _Settings) -> str:
    """The text that is compared: the parent, the two switches and every line of the steps."""
    head = (f"parent={state.parent or ''}", f"fixed_ids={int(settings.fixed_ids)}",
            f"stop_on_fault={int(settings.stop_on_fault)}")
    if settings.model == "old":
        head += ("model=old",)
    if settings.speedup:                            # only when on, as above
        head += ("speedup=1",)
    if settings.strict:
        head += ("strict=1",)
    if settings.times is not None:
        head += (f"times={settings.times}",)
    if state.exact_inputs:                          # only when on: no state made without it becomes old
        head += ("exact_inputs=1",)
    return "\n".join((*head, *state.steps))


# ---- what is on disk ----
def _read_record(target: Path) -> Dict[str, Any]:
    """``record.json`` of the state folder ``target``; _Failed with the reason when it is not usable."""
    try:
        data = json.loads((target / "record.json").read_text(encoding="utf-8"))
        if data["version"] != VERSION:
            raise _Failed(f"damaged: record.json has version {data['version']!r}, this libazahar reads {VERSION}")
        texts = ("id", "made", "app_sha256", "recipe", "seed_sha256", "parent_id", "core_sha256", "core_version",
                 "system")
        if not all(isinstance(data[key], str) for key in texts) or not isinstance(data["links"], dict):
            raise ValueError("a value of another kind")
        int(data["state_size"])
    except FileNotFoundError:
        raise _Failed("damaged: record.json is not there" if target.is_dir() else "missing") from None
    except (OSError, ValueError, KeyError, TypeError):
        raise _Failed("damaged: record.json cannot be read") from None
    return data


def _check_parts(target: Path, record: Dict[str, Any]) -> None:
    linked = bool(record["links"])
    for part in ("state", "state.sd", "state.links" if linked else "state.meta"):
        path = target / part
        if not (path.is_dir() if part == "state.sd" else path.is_file()):
            raise _Failed(f"damaged: {part} is not there")
    if linked and (target / "state.meta").exists():
        raise _Failed("damaged: state.meta stands beside state.links")
    size = os.stat(target / "state").st_size
    if size != record["state_size"]:
        raise _Failed(f"damaged: state is {size} bytes, not {record['state_size']}")


def _check_link_sources(target: Path, record: Dict[str, Any]) -> None:
    """A load takes each left-out file from the full path in ``.links``: it must still be there, with the same bytes."""
    if not record["links"]:
        return
    try:
        saved = _links.read_links(target / "state")
    except StateError:
        saved = None
    if saved is None or {row.place: row.sha256 for row in saved.files} != record["links"]:
        raise _Failed("damaged: state.links cannot be read or is not this state's")
    for row in saved.files:
        source = Path(row.source)
        try:
            same = os.stat(source).st_size == row.size and _SUMS.sha(source) == row.sha256
        except OSError:
            same = False
        if not same:
            raise _Failed(f"{row.place} moved")


def _foreign(target: Path) -> bool:
    """True when ``target`` is there and is not a folder that holds only a state's parts."""
    if not target.exists() and not target.is_symlink():
        return False
    if target.is_symlink() or not target.is_dir():
        return True
    return any(path.name.casefold() not in _PARTS for path in target.iterdir())


def _rename(source: Path, dest: Path) -> None:
    """``os.rename`` with five seconds of tries (Windows refuses while a file in the folder is open); _Failed."""
    deadline = time.monotonic() + RENAME_TRIES_S
    while True:
        try:
            os.rename(source, dest)
            return
        except OSError as exc:
            if time.monotonic() >= deadline:
                in_use = source if not source.name.startswith(".") else dest
                raise _Failed(f"{in_use} is in use ({exc.strerror or exc})") from exc
            time.sleep(0.2)


def _swap(new: Path, target: Path, old: Path) -> None:
    """``new`` takes the place of ``target``; the old folder goes only when the new one is in place."""
    shutil.rmtree(old, ignore_errors=True)
    had = target.exists()
    if had:
        _rename(target, old)
    try:
        _rename(new, target)
    except _Failed:
        if had:
            _rename(old, target)
        raise
    shutil.rmtree(old, ignore_errors=True)


def _repair(folder: Path, names: Iterable[str]) -> None:
    """Under the lock: finish or undo a swap that a kill cut off, then drop what a making left behind."""
    for old in sorted(folder.glob(".old-*")):
        name = old.name[len(".old-"):]
        if not _NAME.fullmatch(name):
            continue
        target = folder / name
        if (target / "record.json").is_file():
            shutil.rmtree(old, ignore_errors=True)
        elif not _foreign(target):
            if target.exists():
                shutil.rmtree(target)
            _rename(old, target)
    for new in folder.glob(".new-*"):
        if _NAME.fullmatch(new.name[len(".new-"):]):
            shutil.rmtree(new, ignore_errors=True)
    for name in names:
        shutil.rmtree(folder / ".work" / name, ignore_errors=True)


def _keep_evidence(work: Path) -> None:
    """After a failure: keep ``host.log`` and the last picture, drop the rest (the SD card, the linked copies)."""
    if not work.is_dir():
        return
    for path in work.iterdir():
        if path.name == "host.log" or (path.name.startswith("last_") and path.suffix == ".png"):
            continue
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, ignore_errors=True)
        else:
            with contextlib.suppress(OSError):
                path.unlink()


def _check_room() -> None:
    """Windows: the memory check of ``live start`` before each emulator; HostError when there is no room."""
    if _ON_WINDOWS:
        from . import _live_win
        _live_win.check_ram(0)


def _quoted(value: Union[str, Path]) -> str:
    """``value`` as one word of the command that is suggested."""
    text = str(value)
    return subprocess.list2cmdline([text]) if sys.platform == "win32" else shlex.quote(text)


class StateLibrary:
    """The states of one INI file (docs/USING.md): ``status()`` says which are old, ``make()`` makes those again,
    ``path(name)`` gives one for ``Emulator(state=)`` or ``live start --state``.

    ``app``, ``folder`` and ``model`` (``"old"`` or ``"new"`` 3DS) win over the keys of the file. The Old 3DS states
    lie in ``<folder>/old.model``. A bad file is an ArgumentError here, before any emulator."""

    _factory: Callable[..., Any] = Emulator          # a test puts a stand-in here

    def __init__(self, file: Union[str, Path], app: Union[str, Path, None] = None,
                 folder: Union[str, Path, None] = None, model: Optional[str] = None,
                 speedup: bool = False, strict: bool = False, times: Optional[str] = None) -> None:
        _model.times_of(times)
        if model is not None and model not in _model.MODELS:
            raise ArgumentError(f"model must be 'old', 'new' or None, not {model!r}")
        self._file = str(file)
        self._given = (("--app", app), ("--folder", folder), ("--model", model),
                       ("--speedup", True if speedup else None), ("--strict", True if strict else None),
                       ("--times", times))
        reader = _Reader(Path(file), app, folder, model, speedup, strict, times)
        self._base = reader.base
        self._states = reader.states
        self._settings = reader.settings
        self._on_wait: Optional[Callable[[str], None]] = None

    @property
    def app(self) -> Path:
        """The app file, resolved."""
        return self._settings.app

    @property
    def model(self) -> str:
        """The console the states are for: ``"old"`` or ``"new"`` (3DS)."""
        return self._settings.model or "new"

    @property
    def speedup(self) -> bool:
        """True when the states are for the fast mode of a New 3DS (``speedup = yes``)."""
        return self._settings.speedup

    @property
    def strict(self) -> bool:
        """True when the states are made with ``strict=True`` (``strict = yes``)."""
        return self._settings.strict

    @property
    def times(self) -> Optional[str]:
        """The ``times=`` the states are made with (``times = sd``), or None."""
        return self._settings.times

    # ---- what is old ----
    def status(self) -> Tuple[StateStatus, ...]:
        """One :class:`StateStatus` per state, in file order. No emulator; nothing is written."""
        known: Dict[str, str] = {}
        return tuple(self._status(name, known) for name in self._states)

    def _status(self, name: str, known: Dict[str, str]) -> StateStatus:
        state, target = self._states[name], self._settings.folder / name
        why = self._why(name, known)
        try:
            made: Optional[str] = _read_record(target)["made"]
        except _Failed:
            made = None
        picture = target / "state.png"
        return StateStatus(name, state.shows, state.parent, not why, why, target / "state",
                           picture if picture.is_file() else None, made)

    def _why(self, name: str, known: Dict[str, str]) -> str:
        """Why ``name`` is not fresh, or ``""``; ``known`` keeps the answers of one call."""
        if name not in known:
            try:
                self._check_fresh(self._states[name], known)
                known[name] = ""
            except _Failed as exc:
                known[name] = str(exc)
            except OSError as exc:
                what = " ".join(str(part) for part in (exc.filename, exc.strerror or exc) if part)
                known[name] = f"cannot be read: {what}"
        return known[name]

    def _missing_input(self, state: _State) -> str:
        """What the making of ``state`` needs and is not there, or ``""``."""
        if not self._settings.app.is_file():
            return f"the app is not there: {self._settings.app}"
        if state.seed is not None and not state.seed.is_dir():
            return f"the seed is not there: {state.seed}"
        for source, place in self._settings.links:
            if not source.is_file():
                return f"{place}: its source {source} is not there"
        return state.path_error

    def _check_fresh(self, state: _State, known: Dict[str, str]) -> None:
        """_Failed with the first reason that applies, in the order of the plan's table."""
        missing = self._missing_input(state)
        if missing:
            raise _Failed(missing)
        target = self._settings.folder / state.name
        if not target.is_dir():
            raise _Failed("missing")
        record = _read_record(target)
        _check_parts(target, record)
        if record["system"] != _system():
            raise _Failed(f"made on {record['system']}")
        if record["app_sha256"] != _SUMS.sha(self._settings.app):
            raise _Failed("the app was rebuilt")
        core = _paths.core_path()
        if not core.is_file():
            raise _Failed(f"the core is not there: {core}")
        if record["core_sha256"] != _SUMS.sha(core):
            raise _Failed(f"the core changed (it was {record['core_version']})")
        if record["recipe"] != _recipe(state, self._settings):
            raise _Failed("the recipe changed")
        if record["seed_sha256"] != _tree_sum(state.seed):
            raise _Failed("the seed changed")
        self._check_linked(record)
        _check_link_sources(target, record)
        self._check_parent(state, record, known)

    def _check_linked(self, record: Dict[str, Any]) -> None:
        sources = {place: source for source, place in self._settings.links}
        if set(sources) != set(record["links"]):
            raise _Failed("the linked files changed")
        for place, source in sources.items():
            if _SUMS.sha(source) != record["links"][place]:
                raise _Failed(f"{place} changed")

    def _check_parent(self, state: _State, record: Dict[str, Any], known: Dict[str, str]) -> None:
        if state.parent is None:
            return
        if self._why(state.parent, known):
            raise _Failed(f"its parent {state.parent} is old")
        if _read_record(self._settings.folder / state.parent)["id"] != record["parent_id"]:
            raise _Failed(f"its parent {state.parent} was made again")

    def _not_in_file(self) -> List[str]:
        """The state folders whose section is gone. Nothing deletes them."""
        folder, known = self._settings.folder, {name.casefold() for name in self._states}
        if not folder.is_dir():
            return []
        return sorted(path.name for path in folder.iterdir()
                      if _NAME.fullmatch(path.name) and path.name.casefold() not in known
                      and (path / "record.json").is_file())

    # ---- one state for an emulator ----
    def path(self, name: str, make: bool = False) -> Path:
        """The state file of ``name``. StateError when it is not fresh; with ``make=True`` it is made first, with the
        parents it needs, and StateError when that fails. While another maker works in the folder this waits."""
        self._check_known((name,))
        why = self._why(name, {})
        if why and not make:
            raise StateError(f"state {name} is old: {why}. Make it: {self._command(name)}")
        if why:
            done = {made.name: made for made in self.make([name])}
            if done[name].result in ("failed", "skipped"):
                reasons = "; ".join(f"{m.name}: {m.why}" for m in done.values() if m.result in ("failed", "skipped"))
                raise StateError(f"state {name} could not be made: {reasons}")
        return self._settings.folder / name / "state"

    def _command(self, name: str) -> str:
        given = "".join(f" {flag}" if value is True else f" {flag} {_quoted(value)}"
                        for flag, value in self._given if value is not None)
        return f"python -m libazahar states make {_quoted(self._file)} {name}{given}"

    # ---- making ----
    def make(self, names: Optional[Iterable[str]] = None, *, force: bool = False,
             report: Optional[Callable[[MadeState], None]] = None) -> Tuple[MadeState, ...]:
        """Make the states that are not fresh (``names``: those and the parents they need), parents first, one
        emulator at a time. ``force`` also makes the named ones that are fresh. ``report`` is called with each
        :class:`MadeState`. A state that fails keeps its old folder, and its children are skipped.

        HostError when there is no room or the wait for another maker runs out; SlotTimeout when no slot came free."""
        if names is None:
            names = list(self._states)
        asked = [names] if isinstance(names, str) else list(names)
        self._check_known(asked)
        order = self._order(asked)
        for name in order:
            missing = self._missing_input(self._states[name])
            if missing:
                raise ArgumentError(f"{self._file}: [{name}] {missing}")
        results: List[MadeState] = []
        with self._locked():
            try:
                _repair(self._settings.folder, self._states)
            except (_Failed, OSError) as exc:
                raise HostError(f"cannot repair the library folder {self._settings.folder}: {exc}") from exc
            bad: Set[str] = set()
            for name in order:
                made = self._one(name, force and name in asked, bad)
                if made.result in ("failed", "skipped"):
                    bad.add(name)
                if name not in asked and made.result == "fresh":
                    continue                    # a parent that was only looked at
                results.append(made)
                if report is not None:
                    report(made)
            with contextlib.suppress(OSError):
                (self._settings.folder / ".work").rmdir()       # only when every making left nothing
        return tuple(results)

    def _check_known(self, names: Sequence[str]) -> None:
        unknown = [name for name in names if name not in self._states]
        if unknown:
            raise ArgumentError(f"{self._file}: no state {', '.join(map(repr, unknown))} "
                                f"(there are: {', '.join(self._states) or 'none'})")

    def _order(self, asked: Sequence[str]) -> List[str]:
        """``asked`` and all their parents, every parent before its children, else in file order."""
        order: List[str] = []

        def add(name: str) -> None:
            parent = self._states[name].parent
            if parent is not None:
                add(parent)
            if name not in order:
                order.append(name)

        for name in self._states:
            if name in asked:
                add(name)
        return order

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        """Hold ``<folder>/.lock``, after waiting for another maker up to ``LAZ_SLOT_TIMEOUT``."""
        folder = self._settings.folder
        try:
            folder.mkdir(parents=True, exist_ok=True)
            lock = _slots.try_lock(folder / ".lock")
        except OSError as exc:
            raise HostError(f"cannot use the library folder {folder}: {exc.strerror or exc}") from exc
        if lock is None:
            if self._on_wait is not None:
                self._on_wait(f"waiting for another process that makes states in {folder}")
            limit = _slots._timeout_default()
            deadline = time.monotonic() + limit
            while lock is None:
                if time.monotonic() >= deadline:
                    raise HostError(f"waited {limit:g} s for another process that makes states in {folder}")
                time.sleep(LOCK_SLEEP_S)
                lock = _slots.try_lock(folder / ".lock")
        with lock:
            yield

    def _one(self, name: str, forced: bool, bad: Set[str]) -> MadeState:
        parent = self._states[name].parent
        if parent in bad:
            return MadeState(name, "skipped", f"its parent {parent} failed")
        if not forced and not self._why(name, {}):
            return MadeState(name, "fresh")
        began = time.monotonic()
        try:
            changed = self._make_one(self._states[name])
        except _Failed as exc:
            return MadeState(name, "failed", str(exc), time.monotonic() - began)
        return MadeState(name, "made", "", time.monotonic() - began, changed)

    def _stamps(self, state: _State) -> Dict[str, Any]:
        """Size and time of everything a making reads, by the name the failure gives it."""
        stamps: Dict[str, Any] = {"the app": _stamp(self._settings.app), "the core": _stamp(_paths.core_path()),
                                  "the seed": _tree_stamps(state.seed)}
        stamps.update((place, _stamp(source)) for source, place in self._settings.links)
        return stamps

    def _ingredients(self, state: _State) -> Dict[str, Any]:
        """The part of ``record.json`` that is taken before the boot."""
        core = _paths.core_path()
        if not core.is_file():
            raise _Failed(f"the core is not there: {core}")
        parent_id = "" if state.parent is None else _read_record(self._settings.folder / state.parent)["id"]
        return {"version": VERSION, "name": state.name, "app_sha256": _SUMS.sha(self._settings.app),
                "recipe": _recipe(state, self._settings), "seed_sha256": _tree_sum(state.seed),
                "links": {place: _SUMS.sha(source) for source, place in self._settings.links},
                "parent_id": parent_id, "core_sha256": _SUMS.sha(core), "system": _system(),
                **({"model": "old"} if self._settings.model == "old" else {})}

    def _make_one(self, state: _State) -> bool:
        """Make, prove and swap in one state; True when its picture changed. _Failed leaves the old folder as it was."""
        folder = self._settings.folder
        target, new, work = folder / state.name, folder / f".new-{state.name}", folder / ".work" / state.name
        _check_room()
        done = False
        try:
            if _foreign(target):
                raise _Failed(f"{target} holds other files than a state's: move it away")
            stamps = self._stamps(state)
            record = self._ingredients(state)
            shutil.rmtree(work, ignore_errors=True)
            if os.path.lexists(work):           # the app would boot on the card of an earlier making
                raise _Failed(f"{work} is in use and cannot be cleared")
            shutil.rmtree(new, ignore_errors=True)
            new.mkdir()
            record.update(self._run_recipe(state, stamps, new / "state", work))
            (new / "record.json").write_text(json.dumps(record, indent=1), encoding="ascii")
            old_picture, new_picture = target / "state.png", new / "state.png"
            changed = (old_picture.is_file() and new_picture.is_file()
                       and old_picture.read_bytes() != new_picture.read_bytes())
            _swap(new, target, folder / f".old-{state.name}")
            done = True
        except SlotTimeout:
            raise
        except StateError as exc:
            text = _first_line(exc)
            if text.endswith("the app wrote to it"):
                text += "; keep what the app writes in another file"
            raise _Failed(text) from exc
        except (LibAzaharError, OSError) as exc:
            raise _Failed(f"{_first_line(exc)} (see {work / 'host.log'})") from exc
        finally:
            shutil.rmtree(new, ignore_errors=True)      # at once: it can hold a whole copy of a linked file
            if done:
                shutil.rmtree(work, ignore_errors=True)
            else:
                _keep_evidence(work)
        return changed

    def _run_recipe(self, state: _State, stamps: Dict[str, Any], saved: Path, work: Path) -> Dict[str, Any]:
        """Boot, run the steps, save at ``saved``, load that once; the rest of the record."""
        settings = self._settings
        pairs = list(settings.links)
        given: Dict[str, Any] = {"core": str(_paths.core_path()), "sd_links": pairs}
        if state.parent is None:
            given.update(sd_seed=state.seed, fixed_ids=settings.fixed_ids)
        else:
            given.update(state=settings.folder / state.parent / "state")
        if settings.model is not None:
            given["model"] = settings.model
        if settings.speedup:
            given["speedup"] = True
        if settings.strict:
            given["strict"] = True
        if settings.times is not None:
            given["times"] = settings.times
        with self._factory(settings.app, work, **given) as emu:
            try:
                for number, line in enumerate(state.steps, 1):
                    self._step(emu, number, line, state.exact_inputs)
                info = emu.save_state(saved, thumbnail=True, leave_links_out=bool(pairs))
                self._check_unchanged(state, stamps)
                emu.load_state(saved)
                proof = emu.run(PROOF_FRAMES, stop_on_fault=settings.stop_on_fault)
                if proof.stopped_by != "frames":
                    raise _Failed(f"the new state was loaded and the app stopped ({proof.stopped_by})")
                core_version = emu.stats().core_version
            except BaseException:
                with contextlib.suppress(Exception):         # a hint only: the failure is what is reported
                    emu.shot(work / "last")
                raise
        from . import __version__
        return {"id": uuid.uuid4().hex, "made": time.strftime("%Y-%m-%d %H:%M:%S"), "core_version": core_version,
                "libazahar": __version__, "state_size": os.stat(saved).st_size, "frame_total": info.frame_total}

    def _step(self, emu: Any, number: int, line: str, exact_inputs: bool) -> None:
        """One line of the steps as one ``do``; _Failed names the line."""
        until = compile_steps(line, auto_shot=False).until
        where = f"steps line {number}:"
        if until is not None:
            seen = emu.sd / until.file
            if seen.is_file() and until.text.encode() in seen.read_bytes():
                raise _Failed(f"{where} {until.text} is already in {until.file}: name a word that comes later")
        given = {"exact_inputs": True} if exact_inputs else {}
        try:
            result = emu.do(line, stop_on_fault=self._settings.stop_on_fault, **given)
        except GuestError as exc:
            raise _Failed(f"{where} the app stopped (guest_error)") from exc
        except LibAzaharError as exc:
            raise _Failed(f"{where} {_first_line(exc)}") from exc
        if result.stopped_by in ("fault", "guest_exited", "guest_error"):
            raise _Failed(f"{where} the app stopped ({result.stopped_by})")
        if until is not None and result.stopped_by != "sd_text":
            raise _Failed(f"{where} {until.text} did not come in {until.file}")

    def _check_unchanged(self, state: _State, before: Dict[str, Any]) -> None:
        """A state of the old files must not carry the sums of the new ones."""
        after = self._stamps(state)
        for what in before:
            if after.get(what) != before[what]:
                raise _Failed(f"{what} changed while the state was made")
