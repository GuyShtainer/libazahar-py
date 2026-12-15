"""The cheat file the core loads at boot (docs/plans/phase-11.md D7).

The core reads ``<sys>/Azahar/cheats/<title id as 16 upper-case hex digits>.txt`` when the game loads. Our file's first
line is a marker comment; a file without it is somebody else's and is never touched.
"""
from __future__ import annotations

import warnings
from pathlib import Path
from typing import Sequence, Union

from .errors import ArgumentError, HostError

__all__ = ["MARKER", "cheat_file", "place"]

MARKER = "* libazahar-py cheats"
ENABLED = "*citra_enabled"      # the core's own marker for an enabled cheat (gateway_cheat.cpp)
CHEAT_NAME = "[libazahar-py]"
Cheats = Union[str, Path, Sequence[str], None]


def cheat_file(workdir: Path, title_id: int) -> Path:
    """The cheat file of ``title_id`` (0 for a ``.3dsx``) in ``workdir``: ``sys/Azahar/cheats/<16 upper-case hex>.txt``."""
    return Path(workdir) / "sys" / "Azahar" / "cheats" / f"{title_id:016X}.txt"


def _text(cheats: Union[str, Path, Sequence[str]]) -> str:
    """The file text for ``cheats``: a file path is copied after the marker (it must hold its own ``[name]`` and
    ``*citra_enabled`` lines); a list of Gateway code lines gets one enabled cheat around it."""
    if isinstance(cheats, Path):
        try:
            return f"{MARKER}\n{cheats.read_text()}"
        except OSError as exc:
            raise ArgumentError(f"cheats file {cheats} cannot be read: {exc.strerror or exc}") from exc
    if isinstance(cheats, str):
        raise ArgumentError("cheats must be a Path to a file or a list of code lines (a bare string is ambiguous)")
    lines = [str(line).strip() for line in cheats]
    if not lines or not all(lines):
        raise ArgumentError("cheats: give at least one code line, none empty")
    return "\n".join([MARKER, CHEAT_NAME, ENABLED, *lines]) + "\n"


def place(workdir: Path, title_id: int, cheats: Cheats) -> None:
    """Write our cheat file for ``cheats``, or, when ``cheats`` is None, remove our file from an earlier run.
    A file without our marker is left alone, with a warning when it would have been replaced or removed."""
    path = cheat_file(workdir, title_id)
    text = _text(cheats) if cheats is not None else None
    ours = False
    if path.is_file():
        try:
            ours = path.read_text(errors="replace").startswith(MARKER)
        except OSError as exc:
            raise HostError(f"cannot read the cheat file {path}: {exc.strerror or exc}") from exc
        if not ours:
            warnings.warn(f"{path} is not ours (no marker line); leaving it as it is", RuntimeWarning, stacklevel=3)
            return
    try:
        if text is None:
            if ours:
                path.unlink()
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    except OSError as exc:
        raise HostError(f"cannot write the cheat file {path}: {exc.strerror or exc}") from exc
