"""Which functions of an app ran, and the table that says which tests reach which code (docs/USING.md 12w).

``Cover`` is ``emu.cover``; everything else reads and writes plain values and needs no emulator."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import posixpath
import re
import sys
import time
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple, Union

from . import _paths, _slots
from ._lcov import Lcov, lcov, line_ranges
from .errors import ArgumentError, HostError, NeedsLazpyCore

if TYPE_CHECKING:
    from ._code import Function
    from .emulator import Emulator

__all__ = ["Cover"]

# Where an application's code and the modules it loads at run time can be (host/controls.h).
CODE_START, CODE_END = 0x00100000, 0x04000000
_BYTES = CODE_END - CODE_START
_SOURCES = (".c", ".cc", ".cpp", ".cxx", ".c++")            # a change in any other kind of file means "run all"
_LOCK_S = 60.0
_NONZERO = re.compile(rb"[^\x00]")

PathLike = Union[str, Path]
Table = Dict[str, Any]


def marked(bits: bytes, start: int) -> Iterator[int]:
    """The address of every 4 bytes of code whose bit is set, lowest first; bit n stands for ``start + 4n``."""
    for found in _NONZERO.finditer(bits):
        at, byte = found.start(), found.group()[0]
        for bit in range(8):
            if byte >> bit & 1:
                yield start + 4 * (8 * at + bit)


def reached(functions: Sequence["Function"], words: Iterable[int]) -> Tuple[List["Function"], List[int]]:
    """``(functions, outside)``: the functions (sorted by start) that hold a byte of a marked word, and the marked
    words that no function holds. Two Thumb functions that share a word are both listed."""
    starts = [function.start for function in functions]
    reach = list(accumulate((function.end for function in functions), max))
    found: Dict[int, "Function"] = {}
    outside: List[int] = []
    for word in words:
        index = bisect_right(starts, word + 3) - 1
        hit = False
        while index >= 0 and reach[index] > word:
            if functions[index].end > word:
                found[index] = functions[index]
                hit = True
            index -= 1
        if not hit:
            outside.append(word)
    return [found[index] for index in sorted(found)], outside


def clean(name: str) -> str:
    """A source file's name as it is compared: forward slashes, no ``./`` and no ``x/..``."""
    return posixpath.normpath(name.replace("\\", "/"))


def _checkout_top() -> Optional[Path]:
    """The folder of this checkout: the current folder or the nearest one above it that holds ``.git``."""
    here = Path.cwd().resolve()
    return next((folder for folder in (here, *here.parents) if (folder / ".git").exists()), None)


def _another_file_here(asked: str, stored: str) -> bool:
    """Whether the disk shows that ``stored``, a file of this checkout, is not the file ``asked`` names. ``asked`` is
    taken from the current folder and from the checkout's top. False when the disk cannot tell: a table of another
    checkout or machine, or a file that is gone."""
    top, path = _checkout_top(), Path(stored)
    if top is None or not path.is_absolute() or not path.is_file() or top not in path.resolve().parents:
        return False
    named = [folder / asked for folder in (Path.cwd(), top) if (folder / asked).is_file()]
    return bool(named) and not any(path.samefile(file) for file in named)


def same_file(asked: str, stored: str) -> bool:
    """Whether ``asked`` (often a path from the top of a repository) names the file ``stored`` in the app's line
    table (often an absolute path): equal, or one is the other's last parts. A bare stored name matches only itself.
    A longer stored path does not match when both are files on this disk, in this checkout, and are not the same."""
    if asked == stored:
        return True
    if stored.endswith("/" + asked):
        return not _another_file_here(asked, stored)
    relative = not (stored.startswith("/") or stored[1:3] == ":/")
    return relative and "/" in stored and asked.endswith("/" + stored)


def read(path: PathLike) -> Table:
    """The table at ``path``. ArgumentError when it is missing or is not a table."""
    try:
        table = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArgumentError(f"cannot read the table {path}: {exc}") from exc
    if not isinstance(table, dict) or not isinstance(table.get("tests"), dict):
        raise ArgumentError(f"{path} is not a table of reached code")
    for name, entry in table["tests"].items():
        if not (isinstance(entry, dict) and all(isinstance(entry.get(key), list) for key in ("functions", "files"))):
            raise ArgumentError(f"{path}: the entry of test {name!r} is damaged")
    return table


def _change(path: PathLike, edit: Callable[[Table], None]) -> None:
    """Read, ``edit`` and write the table under its lock file, so that tests running side by side all get in."""
    path = Path(path)
    deadline = time.monotonic() + _LOCK_S
    lock = _slots.try_lock(path.with_name(path.name + ".lock"))
    while lock is None:
        if time.monotonic() > deadline:
            raise HostError(f"{path}.lock stayed taken for {_LOCK_S:g} seconds")
        time.sleep(0.02)
        lock = _slots.try_lock(path.with_name(path.name + ".lock"))
    try:
        table = read(path) if path.exists() else {"tests": {}}
        edit(table)
        _paths.write_whole(path, (json.dumps(table, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    finally:
        lock.release()


def put(path: PathLike, name: str, entry: Dict[str, Any]) -> None:
    """``entry`` becomes the entry of the test ``name``; the other tests' entries stay."""
    _change(path, lambda table: table["tests"].update({name: entry}))


def full_run(path: PathLike) -> None:
    """Mark that every test has just recorded: keep the list of the tests and of their source files."""
    def edit(table: Table) -> None:
        files = sorted({file for entry in table["tests"].values() for file in entry["files"]})
        table["full_run"] = {"tests": sorted(table["tests"]), "files": files}
    read(path)                                              # a table that is not there is an error, not a new one
    _change(path, edit)


def functions_of(table: Table, test: str) -> List[str]:
    """The functions that ``test`` reached. ArgumentError for a test with no entry."""
    entry = table["tests"].get(test)
    if entry is None:
        raise ArgumentError(f"no test {test!r} in the table")
    return sorted(entry["functions"])


def tests_of_function(table: Table, function: str) -> List[str]:
    """The tests that reached ``function``."""
    return sorted(name for name, entry in table["tests"].items() if function in entry["functions"])


def tests_of_files(table: Table, files: Sequence[str]) -> Tuple[List[str], Optional[str]]:
    """``(tests, None)``: the tests that reached a function with a line in one of ``files``. ``([], reason)`` when the
    table cannot say, so every test has to run."""
    full = table.get("full_run")
    if not isinstance(full, dict):
        return [], "no full run is marked in the table"
    missing = [name for name in full.get("tests", []) if name not in table["tests"]]
    if missing:
        return [], f"test {missing[0]!r} of the marked full run has no entry"
    blank = sorted(name for name, entry in table["tests"].items() if not entry["files"])
    if blank:
        return [], f"the entry of test {blank[0]!r} has no source files"
    found: set = set()
    for asked in map(clean, files):
        if posixpath.splitext(asked)[1].lower() not in _SOURCES:
            return [], f"{asked} is a header, assembly or data"
        if not any(same_file(asked, stored) for stored in full.get("files", [])):
            return [], f"{asked} is not in the marked full run's list of files"
        found.update(name for name, entry in table["tests"].items()
                     if any(same_file(asked, stored) for stored in entry["files"]))
    return sorted(found), None


def never(table: Table, names: Iterable[str]) -> List[str]:
    """Those of ``names`` that no test reached."""
    seen = {function for entry in table["tests"].values() for function in entry["functions"]}
    return sorted(set(names) - seen)


def add_parser(sub: Any) -> None:
    """The ``reached`` command."""
    parser = sub.add_parser("reached", help="ask a table of reached code which tests reach what (no emulator)",
                            description="Ask the table that emu.cover wrote. Exit 0, 2 for a table, test or app that "
                                        "cannot be read, 3 when --files cannot say: run every test (the reason is "
                                        "on standard error).")
    parser.add_argument("table", metavar="FILE", help="the table, such as tests.json")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--test", metavar="NAME", help="list the functions that this test reached")
    what.add_argument("--function", metavar="NAME", help="list the tests that reached this function")
    what.add_argument("--files", nargs="*", metavar="FILE",
                      help="list the tests that reached any function of these source files")
    what.add_argument("--never", metavar="ELF", help="list the functions of this ELF that no test reached")


def command_reached(args: argparse.Namespace) -> int:
    """One name on each line; see :func:`add_parser`."""
    try:
        table = read(args.table)
        if args.test is not None:
            names = functions_of(table, args.test)
        elif args.function is not None:
            names = tests_of_function(table, args.function)
        elif args.never is not None:
            from ._code import Code
            names = never(table, (function.name for function in Code(Path(args.never)).functions))
        else:
            names, reason = tests_of_files(table, args.files)
            if reason is not None:
                print(f"run all: {reason}", file=sys.stderr)
                return 3
    except ArgumentError as exc:
        print(f"reached: {exc}", file=sys.stderr)
        return 2
    for name in names:
        print(name)
    return 0


class Cover:
    """``emu.cover``: which functions ran. It needs ``elf=`` and core lazpy.9 with the fast CPU mode."""

    def __init__(self, emu: "Emulator") -> None:
        self._emu = emu

    full_run = staticmethod(full_run)

    def start(self) -> None:
        """Forget what ran so far and note what runs from here on. A state load or a reset keeps the notes."""
        self._code()                                        # no ELF: refused before the core is told
        self._emu._control_alone("cover_watch", CODE_START, _BYTES)
        self._ran_watch(CODE_START, _BYTES)

    def stop(self) -> None:
        """Stop noting."""
        self._emu._control_alone("cover_watch", 0, 0)
        self._ran_watch(0, 0)

    def _marks(self) -> Tuple[List["Function"], List[int]]:
        code = self._code()
        bits = self._emu._control_alone("cover_read", _BYTES // 32)
        return reached(code.functions, marked(bits, CODE_START))

    def _code(self) -> Any:
        code = self._emu._code_map()
        if code is None:
            raise ArgumentError("cover: no ELF given (Emulator(elf=...))")
        return code

    def _ran_watch(self, start: int, size: int) -> None:
        """The table of instructions that ran, for :meth:`lcov`; a core before lazpy.16 has none."""
        with contextlib.suppress(NeedsLazpyCore):
            self._emu._control_alone("cover_ran_watch", start, size)

    def lcov(self, path: PathLike) -> Lcov:
        """Write which source lines of the app ran since :meth:`start` to ``path`` as an lcov file, and return what
        was written (USING 12w). ARM code only; a ``1`` says that the line ran, not how often. Needs core lazpy.16."""
        code = self._code()
        ran = set(marked(self._emu._control_alone("cover_ran_read", _BYTES // 32), CODE_START))
        base, text = code.section(".text")

        def word_at(addr: int) -> int:
            return int.from_bytes(text[addr - base:addr - base + 4], "little")

        found = lcov(line_ranges(self._emu._lines), ran.__contains__, word_at, code.kind_at,
                     sum(function.thumb for function in code.functions))
        _paths.write_whole(Path(path), found.text.encode("utf-8"))
        return found

    def functions(self) -> List[str]:
        """The names of the functions that ran since :meth:`start`, one already running then included."""
        return sorted({function.name for function in self._marks()[0]})

    def outside(self) -> List[int]:
        """Addresses of code that ran and is in no function of the ELF, as code of a module loaded at run time."""
        return self._marks()[1]

    def save(self, path: PathLike, name: str) -> None:
        """Keep what ran since :meth:`start` as the entry of the test ``name`` in the table at ``path``. ArgumentError,
        and nothing written, when nothing at all was marked."""
        found, outside = self._marks()
        if not found and not outside:
            raise ArgumentError("cover: nothing was marked, so there is nothing to keep (no code ran, or the fast CPU "
                                "mode, the JIT, is off)")
        files: set = set()
        for function in found:
            files.update(map(clean, self._emu._lines.files(function.start, function.end)))
        app = hashlib.sha256(Path(self._emu._booted).read_bytes()).hexdigest()
        put(path, name, {"app": app, "functions": sorted({function.name for function in found}),
                         "files": sorted(files), "outside": len(outside)})

    @contextlib.contextmanager
    def record(self, path: PathLike, name: str) -> Iterator["Cover"]:
        """:meth:`start`, the block, :meth:`save`, :meth:`stop`. A block that raises writes nothing: a test that
        stopped half way reached less than it should."""
        self.start()
        yield self
        self.save(path, name)
        self.stop()
