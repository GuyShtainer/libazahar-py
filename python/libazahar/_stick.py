"""The stick path of the step language (docs/USING.md 2b): the path file, ``path @FILE`` written out as ``path rows``,
the short text that stands for the values, and ``stick_path()`` for ``run(inputs=)``.

A *row* is one frame: ``(cx, cy)`` or ``(cx, cy, sx, sy)`` for the circle pad and the C-stick. The files are read by
the front ends, never by the step compiler. Only the standard library, ``errors`` and ``inputs``.
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple, Union

from .errors import ArgumentError
from .inputs import CStick, Circle, Item

__all__ = ["stick_path"]

MAX_ROWS = 36_000               # the frames one batch of steps can hold
STICK_MAX = 32767
NAME_RULE = "a path file's name cannot hold a space, ';' or '#' in a step; use run(inputs=stick_path(file))"
_INT = re.compile(r"^-?[0-9]+$")

Row = Tuple[int, ...]


class PathFileError(ArgumentError):
    """A path file that cannot be read, or has a bad line, or a ``path @`` step whose name cannot be written."""


def parse_row(words: Sequence[str]) -> Row:
    """2 or 4 whole numbers in -32767..32767 as a row. ArgumentError says what is wrong."""
    if len(words) not in (2, 4):
        raise ArgumentError(f"a line has 2 or 4 values, not {len(words)}")
    for word in words:
        if not _INT.match(word):
            raise ArgumentError(f"{word!r} is not a whole number")
        if len(word) > 12 or not -STICK_MAX <= int(word) <= STICK_MAX:    # int() refuses thousands of digits
            raise ArgumentError(f"{word[:12]} is outside -{STICK_MAX}..{STICK_MAX}")
    return tuple(int(word) for word in words)


def read_path(file: Union[str, os.PathLike]) -> List[Row]:
    """The rows of a path file: UTF-8 (a BOM is fine), 2 or 4 whole numbers a line split by spaces or commas, ``#``
    starts a comment, empty lines are skipped, every line has as many values as the first, at most 36,000 rows.
    PathFileError when it cannot be read or a line is bad (named by file and number)."""
    try:
        text = Path(file).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise PathFileError(f"cannot read the path file {file}: {getattr(exc, 'strerror', None) or exc}") from exc
    rows: List[Row] = []
    for number, line in enumerate(text.split("\n"), 1):
        words = [word for word in re.split(r"[\s,]+", line.split("#", 1)[0]) if word]
        if not words:
            continue
        where = f"path file {file}, line {number}:"
        try:
            row = parse_row(words)
        except ArgumentError as exc:
            raise PathFileError(f"{where} {exc}") from None
        if rows and len(row) != len(rows[0]):
            raise PathFileError(f"{where} {len(row)} values where the lines before have {len(rows[0])}")
        if len(rows) == MAX_ROWS:
            raise PathFileError(f"{where} more than {MAX_ROWS} frames")
        rows.append(row)
    if not rows:
        raise PathFileError(f"path file {file}: it has no line with values")
    return rows


def rewrite_paths(text: str, replace: Callable[[List[str]], Optional[str]]) -> str:
    """``text`` with every step that starts with ``path`` given to ``replace(words)``: its answer takes the step's
    place, None keeps it. Everything else, separators and comments included, stays word for word, and the very same
    object comes back when nothing was replaced. Steps are cut as the compiler cuts them."""
    changed = False
    lines = re.split(r"([\r\n])", text)                     # the line ends are the odd entries
    for at in range(0, len(lines), 2):
        code, mark, comment = lines[at].partition("#")
        parts = code.split(";")
        for index, part in enumerate(parts):
            words = part.split()
            if len(words) < 2 or words[0].lower() != "path":
                continue
            new = replace(words)
            if new is None:
                continue
            parts[index] = part[:len(part) - len(part.lstrip())] + new + part[len(part.rstrip()):]
            changed = True
        lines[at] = ";".join(parts) + mark + comment
    return "".join(lines) if changed else text


def rows_step(name: str, rows: Sequence[Row]) -> str:
    """The step ``path rows NAME cx,cy ...`` that holds every value."""
    return f"path rows {name} " + " ".join(",".join(map(str, row)) for row in rows)


def _load_step(words: List[str], folder: Path) -> str:
    name = words[1][1:]
    if len(words) > 2:
        raise PathFileError(f"path @{name}: nothing may follow the file's name; {NAME_RULE}")
    if not name:
        raise PathFileError(f"path @ needs a file's name; {NAME_RULE}")
    try:
        rows = read_path(folder / name)
    except PathFileError as exc:
        if isinstance(exc.__cause__, OSError):
            raise PathFileError(f"{exc}; {NAME_RULE}") from exc.__cause__
        raise
    return rows_step(Path(name).name, rows)


def expand_paths(text: str, folder: Union[str, os.PathLike], broken: Optional[List[str]] = None) -> str:
    """``text`` with each ``path @FILE`` step written out as ``path rows NAME ...``; a relative FILE counts from
    ``folder``. Text without such a step comes back as the same object. PathFileError for a bad file; with a list
    ``broken`` the reason is added there instead, and the step becomes ``wait 1`` so the rest can still be checked."""
    def load(words: List[str]) -> Optional[str]:
        if not words[1].startswith("@"):
            return None
        try:
            return _load_step(words, Path(folder))
        except PathFileError as exc:
            if broken is None:
                raise
            broken.append(str(exc))
            return "wait 1"

    return rewrite_paths(text, load)


def _short(words: List[str]) -> Optional[str]:
    if len(words) < 4 or words[1].lower() != "rows":
        return None
    rows = words[3:]
    digest = hashlib.sha256(" ".join(rows).encode("utf-8", "surrogatepass")).hexdigest()[:8]
    return f"path {words[2]} ({len(rows)} frames, {digest})"


def short_steps(text: str) -> str:
    """``text`` with every ``path rows NAME ...`` step as ``path NAME (120 frames, 1a2b3c4d)``, for people: the
    eight characters are the start of the sha256 over the rows. All other text is unchanged."""
    return rewrite_paths(text, _short)


def stick_items(values: Sequence[Tuple[int, int]], start: int, make: Callable[[int, int], Item]) -> List[Tuple[int, Item]]:
    """``(frame, make(x, y))`` for one stick's value per frame from frame ``start``: the first frame, then only the
    frames where the value changes."""
    out: List[Tuple[int, Item]] = []
    last = None
    for frame, value in enumerate(values, start):
        if value != last:
            out.append((frame, make(*value)))
            last = value
    return out


def stick_path(rows_or_file: Union[str, os.PathLike, Sequence[Sequence[int]]], start: int = 1) -> List[Tuple[int, Item]]:
    """A path as pairs for ``run(inputs=...)``, from frame ``start`` (1 or later), one row a frame.

    ``rows_or_file`` is a path file (any name) or a sequence of rows ``(cx, cy)`` or ``(cx, cy, sx, sy)``, values
    -32767..32767, y up. The pairs are ``(frame, Circle)`` and, with four values, ``(frame, CStick)``, only where a
    value changes, and the return to the middle on the frame after the last row. ArgumentError for bad rows or a bad
    file."""
    if isinstance(start, bool) or not isinstance(start, int) or start < 1:
        raise ArgumentError(f"stick_path: start must be a whole number from 1, got {start!r}")
    if isinstance(rows_or_file, (str, os.PathLike)):
        rows = read_path(rows_or_file)
    else:
        rows = []
        for number, given in enumerate(rows_or_file, 1):
            try:
                row = parse_row([str(value) for value in given])
            except (ArgumentError, TypeError) as exc:
                raise ArgumentError(f"stick_path: row {number}: {exc}") from None
            if rows and len(row) != len(rows[0]):
                raise ArgumentError(f"stick_path: row {number}: {len(row)} values where row 1 has {len(rows[0])}")
            rows.append(row)
        if not 1 <= len(rows) <= MAX_ROWS:
            raise ArgumentError(f"stick_path: 1..{MAX_ROWS} rows, not {len(rows)}")
    out: List[Tuple[int, Item]] = []
    for at, make in zip(range(0, len(rows[0]), 2), (Circle, CStick)):
        values = [(row[at], row[at + 1]) for row in rows]
        out += stick_items(values, start, make)
        if values[-1] != (0, 0):
            out.append((start + len(rows), make(0, 0)))
    out.sort(key=lambda pair: pair[0])
    return out
