"""The live session's SD card (docs/plans/phase-10.md D12 and D13): built by the holder before the Emulator boots.

``populate`` puts the seed tree first, then ``sd_links``, then ``sd_files`` (which replace what is there). Big files are
placed without copying their data: an APFS clone (``cp -c``) on macOS, a hard link elsewhere. A link or clone that fails
becomes a copy and is listed in the report with the reason. A hard link shares its data with its source, so ``guard``
reports a source that changed after ``populate``.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Dict, List, Optional, Sequence, Tuple

from .errors import ArgumentError

__all__ = ["SdReport", "populate", "check_rel", "guard", "copy_out", "default_mode", "DEFAULT_LINK_MIN"]

DEFAULT_LINK_MIN = 16 * 1024 * 1024
MODES = ("clone", "link")
Pair = Tuple[Path, str]


@dataclass
class SdReport:
    """What ``populate`` did. ``placed`` maps each SD-relative path to ``clone``, ``link`` or ``copy``; ``copied`` lists
    the files that were meant to be cloned or linked but were copied, with the reason; ``linked`` maps a hard-linked
    path to ``(source, size, mtime_ns)`` as it was when placed; ``bytes_shared`` is the data not copied."""

    mode: str
    link_min: int
    placed: Dict[str, str] = field(default_factory=dict)
    copied: List[Dict[str, str]] = field(default_factory=list)
    linked: Dict[str, Tuple[str, int, int]] = field(default_factory=dict)
    bytes_shared: int = 0

    def to_json(self) -> Dict[str, object]:
        """The report as JSON data (the ``sd`` field of the ``ready`` reply)."""
        counts: Dict[str, int] = {}
        for how in self.placed.values():
            counts[how] = counts.get(how, 0) + 1
        return {"mode": self.mode, "link_min": self.link_min, "files": counts, "copied": self.copied,
                "linked": sorted(self.linked), "bytes_shared": self.bytes_shared}


def default_mode() -> str:
    """``clone`` on macOS, ``link`` elsewhere. The tests force ``LAZ_LIVE_SD_MODE`` (honoured only with ``LAZ_LIVE_TESTING=1``)."""
    forced = os.environ.get("LAZ_LIVE_SD_MODE")
    if forced in MODES and os.environ.get("LAZ_LIVE_TESTING") == "1":
        return forced
    return "clone" if sys.platform == "darwin" else "link"


def check_rel(rel: str, sd: Optional[Path] = None) -> str:
    """``rel`` as a clean SD-relative path (``/`` separators). An empty path, an absolute one, one with a ``..`` part,
    and (when ``sd`` is given) one that resolves outside the SD, symlinks included, are ArgumentError."""
    if not isinstance(rel, str) or not rel.strip():
        raise ArgumentError("an SD path is empty")
    flat = rel.replace("\\", "/")
    if "\0" in rel or PurePosixPath(flat).is_absolute() or PureWindowsPath(rel).is_absolute() or PureWindowsPath(rel).drive:
        raise ArgumentError(f"SD path {rel!r} must be relative to the SD root")
    parts = [part for part in flat.split("/") if part not in ("", ".")]
    if not parts or ".." in parts:
        raise ArgumentError(f"SD path {rel!r} must not be empty or hold '..'")
    clean = "/".join(parts)
    if sd is not None:
        root = Path(sd).resolve()
        target = (root / clean).resolve()
        if target != root and root not in target.parents:
            raise ArgumentError(f"SD path {rel!r} resolves outside the SD card")
    return clean


def _remove(dest: Path) -> None:
    """Drop the name ``dest`` (a hard link's source is untouched), so a later write never reaches a shared file."""
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    elif dest.is_dir():
        shutil.rmtree(dest)


def _clone(src: Path, dest: Path) -> None:
    done = subprocess.run(["cp", "-c", str(src), str(dest)], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise OSError(done.stderr.strip() or f"cp -c exit {done.returncode}")


def _place(src: Path, dest: Path, rel: str, mode: str, report: SdReport) -> None:
    """One big file by ``mode``; a failure falls back to a copy and is reported."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    _remove(dest)
    try:
        if mode == "link":
            info = src.stat()       # before the link: a write between the two is then seen by ``guard``
            os.link(src, dest)
            report.linked[rel] = (str(src), info.st_size, info.st_mtime_ns)
        else:
            _clone(src, dest)
        report.placed[rel] = mode
        report.bytes_shared += src.stat().st_size
    except OSError as exc:
        _remove(dest)
        shutil.copyfile(src, dest)
        report.placed[rel] = "copy"
        report.copied.append({"path": rel, "wanted": mode, "reason": f"{type(exc).__name__}: {exc}"})


def _copy(src: Path, dest: Path, rel: str, report: SdReport) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    _remove(dest)
    shutil.copyfile(src, dest)
    report.placed[rel] = "copy"


def _source(path: Path, what: str) -> Path:
    src = Path(path).resolve()
    if not src.is_file():
        raise ArgumentError(f"{what} {path} is not a file")
    return src


def populate(sd: Path, seed: Optional[Path], sd_files: Sequence[Pair] = (), sd_links: Sequence[Pair] = (),
             link_min: int = DEFAULT_LINK_MIN, mode: Optional[str] = None) -> SdReport:
    """Build the SD folder ``sd``: the ``seed`` tree, then ``sd_links`` (``(source, rel)``), then ``sd_files``.

    Seed files of ``link_min`` bytes or more, and every ``sd_links`` file, are cloned or hard-linked by ``mode``
    (default: :func:`default_mode`); smaller seed files and every ``sd_files`` file are copied, and an ``sd_files``
    entry replaces whatever is at its path. Returns the SdReport. Raises ArgumentError for a bad path or source.
    """
    chosen = default_mode() if mode is None else mode
    if chosen not in MODES:
        raise ArgumentError(f"SD mode {chosen!r} must be one of {MODES}")
    sd = Path(sd)
    sd.mkdir(parents=True, exist_ok=True)
    report = SdReport(chosen, int(link_min))
    if seed is not None:
        _seed_tree(sd, Path(seed), report)
    for src, rel in sd_links:
        clean = check_rel(rel, sd)
        _place(_source(src, "sd-link source"), sd / clean, clean, chosen, report)
    for src, rel in sd_files:
        clean = check_rel(rel, sd)
        _copy(_source(src, "sd-file source"), sd / clean, clean, report)
    return report


def _seed_tree(sd: Path, seed: Path, report: SdReport) -> None:
    """The seed's folders and files, in sorted order; a symlink in the seed is read through (as ``copytree`` did)."""
    chains: Dict[str, frozenset] = {}                       # walk path -> the (device, inode) of it and all its parents
    for folder, dirs, files in os.walk(seed, followlinks=True):
        dirs.sort()
        here = Path(folder)
        info = os.stat(folder)
        chain = chains.pop(folder, frozenset()) | {(info.st_dev, info.st_ino)}
        for name in list(dirs):                             # m12: a link back to a folder on the way here is a loop
            child = os.stat(here / name)
            if (child.st_dev, child.st_ino) in chain:
                dirs.remove(name)
            else:
                chains[str(here / name)] = chain
        (sd / here.relative_to(seed)).mkdir(parents=True, exist_ok=True)
        for name in sorted(files):
            src = (here / name).resolve()
            rel = (here / name).relative_to(seed).as_posix()
            if not src.is_file():
                continue
            if src.stat().st_size >= report.link_min:
                _place(src, sd / rel, rel, report.mode, report)
            else:
                _copy(src, sd / rel, rel, report)


def guard(report: SdReport) -> List[str]:
    """The hard-linked files whose source changed (size, mtime or gone) since ``populate``."""
    changed = []
    for rel, (source, size, mtime_ns) in sorted(report.linked.items()):
        try:
            info = Path(source).stat()
        except OSError:
            changed.append(rel)
            continue
        if info.st_size != size or info.st_mtime_ns != mtime_ns:
            changed.append(rel)
    return changed


def copy_out(sd: Path, rel: str, dest: Path) -> int:
    """Copy the SD file ``rel`` (checked by :func:`check_rel`) to ``dest``; returns its size. ArgumentError when the
    path is bad or names no file."""
    clean = check_rel(rel, sd)
    src = Path(sd) / clean
    if not src.is_file():
        raise ArgumentError(f"SD file {clean} does not exist")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest.stat().st_size
