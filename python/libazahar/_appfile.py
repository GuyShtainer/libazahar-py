"""The file an instance boots: the user's app, or a changed copy in the workdir (docs/plans/phase-23.md, step C3).

Written from public format descriptions (NCCH, CIA and RomFS after the 3dbrew wiki, by way of ``_ncch`` and
``_romfs``; the patch formats by way of ``_patch``), 2026-12-24. Standard library only.

The user's files are only ever opened for reading. In the boot folder only three names are ours: ``<stem><suffix>``,
``<stem>.part`` and ``<stem>.part2``. Beside it, in the workdir, ``libazahar-romfs`` is ours too: a folder for the
RomFS block while a copy is made.
"""
from __future__ import annotations

import os
import shutil
import stat
import struct
from contextlib import suppress
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import _patch
from ._ncch import Cia, Ncch, check_plain, encrypted_error, is_refusal
from ._romfs import build
from .errors import ArgumentError, BootError, HostError

__all__ = ["prepare", "check_other_overrides"]

_CODE_NAMES = ("code.bin", "code.ips", "code.bps")
_ACCEPTED = "romfs/<path>, code.bin, code.ips, code.bps (the code files also under exefs/)"
_NEEDS_NCCH = "mods= needs a .cxi or .cia; use patch= for other files"
_SCRATCH = "libazahar-romfs"                                    # in the workdir, one fixed name
_CORE_SUFFIXES = (".romfs", ".exefs", ".exheader", ".exefsdir")  # the core reads these beside the file it boots
_SYSTEM_FILES = ("thumbs.db", "desktop.ini")                    # Windows makes these by itself
_UPDATE_MASK = 0x0000000E00000000                               # Azahar's GetModId (ncch_container.cpp)


def _kind(path: Path) -> str:
    """"ncch", "cia" or "other", by content."""
    with path.open("rb") as handle:
        head = handle.read(0x104)
    if head[0x100:] == b"NCCH":
        return "ncch"
    if head[0x100:] != b"NCSD" and head[:4] == struct.pack("<I", 0x2020):
        return "cia"
    return "other"


def _read_whole(path: Path, what: str) -> bytes:
    """A file that has to be held in memory; its size on disk is judged before a byte of it is read."""
    info = os.stat(path)
    if not stat.S_ISREG(info.st_mode):
        raise ArgumentError(f"{path} is not a regular file")
    if info.st_size > _patch.MAX_BYTES:
        raise ArgumentError(f"{path} is {info.st_size} bytes; {what} may be at most {_patch.MAX_BYTES}")
    with path.open("rb") as handle:
        data = handle.read(info.st_size + 1)
    if len(data) != info.st_size:
        raise ArgumentError(f"{path} changed while it was read")
    return data


def _entries(folder: Path) -> List[os.DirEntry]:
    """The entries of a folder of ``mods``, sorted by name, hidden ones and Windows' own (``Thumbs.db``,
    ``desktop.ini``) left out. A link is refused."""
    with os.scandir(folder) as scan:
        found = sorted((e for e in scan if not e.name.startswith(".") and e.name.casefold() not in _SYSTEM_FILES),
                       key=lambda e: e.name)
    for entry in found:
        if entry.is_symlink():
            raise ArgumentError(f"mods: {entry.path} is a symlink; put the file itself there")
        if not (entry.is_dir(follow_symlinks=False) or entry.is_file(follow_symlinks=False)):
            raise ArgumentError(f"mods: {entry.path} is neither a file nor a folder")
    return found


def _scan_mods(mods: Path) -> Tuple[Optional[Path], Dict[str, Path]]:
    """(the one code file or None, "dir/name" -> file for the RomFS). Only names and kinds are looked at."""
    if not mods.is_dir():
        raise ArgumentError(f"mods: {mods} is not a folder")
    code: List[Path] = []
    romfs: Dict[str, Path] = {}
    todo: List[Tuple[Path, str]] = [(mods, "")]          # (folder, its place: "", "exefs/" or "romfs/...")
    while todo:
        folder, place = todo.pop()
        for entry in _entries(folder):
            is_dir = entry.is_dir(follow_symlinks=False)
            if place.startswith("romfs/"):
                if is_dir:
                    todo.append((Path(entry.path), f"{place}{entry.name}/"))
                else:
                    romfs[place[len("romfs/"):] + entry.name] = Path(entry.path)
            elif is_dir and not place and entry.name in ("romfs", "exefs"):
                todo.append((Path(entry.path), entry.name + "/"))
            elif not is_dir and entry.name in _CODE_NAMES:
                code.append(Path(entry.path))
            else:
                raise ArgumentError(f"mods: {entry.path} is not a name that is read; accepted: {_ACCEPTED}")
    if len(code) > 1:
        first, second = sorted(code)[:2]
        raise ArgumentError(f"mods: {first} and {second} both give the code; keep one")
    if not code and not romfs:
        raise ArgumentError(f"mods: {mods} holds no file; accepted: {_ACCEPTED}")
    return (code[0] if code else None), romfs


def _new_code(program: Ncch, source: Path) -> bytes:
    """The code that ``source`` (code.bin, code.ips or code.bps) makes of the program's own; the length must stay."""
    old = program.code()
    if source.name == "code.bin":
        size = os.stat(source).st_size
        new = _read_whole(source, "the code") if size == len(old) else None
    else:
        new = _patch.apply_patch(old, _read_whole(source, "a patch"), str(source))
        size = len(new)
    if size != len(old):
        raise ArgumentError(f"{source} gives {size} bytes of code, the app's own code has {len(old)}; "
                            "the length must stay the same")
    return new


def _refuse_sources_inside(folder: Path, sources: List[Path]) -> None:
    """Refuse an input that lies in a folder of ours: writing or cleaning there could destroy it."""
    if not folder.is_dir():
        return
    for source in sources:
        places = (source.resolve(), source.parent.resolve() / source.name)      # where it leads, and where it is
        if any(os.path.samefile(parent, folder) for place in places for parent in place.parents):
            raise ArgumentError(f"{source} lies in {folder}, where the copy is made; move it somewhere else")


def _refuse_core_files(final: Path) -> None:
    """Refuse a file beside the copy that the core would read into it unseen."""
    for suffix in _CORE_SUFFIXES:
        path = final.with_name(final.name + suffix)
        if os.path.lexists(path):
            raise ArgumentError(f"{path} would add files to the app that a state cannot see; remove it")


def _remove_scratch(scratch: Path) -> None:
    """Remove what has the scratch folder's name. A link is removed itself and never followed."""
    if scratch.is_dir() and not scratch.is_symlink():
        shutil.rmtree(scratch)
    else:
        scratch.unlink(missing_ok=True)


def prepare(app: Path, boot_dir: Path, patch: Optional[Path], mods: Optional[Path]) -> Path:
    """The file to boot: ``app`` itself when nothing has to change, else a copy in ``boot_dir``.

    A copy is made for a ``.cia`` (its first program), for ``patch`` (one IPS or BPS file, applied to ``app``) and for
    ``mods`` (a folder of replaced files, for a ``.cxi`` or ``.cia``). No input is changed. Raises ``ArgumentError``
    for a bad or damaged input, ``BootError`` for an encrypted one (also after the patch) and ``HostError`` when a
    file cannot be read or written. After an error neither ``.part`` stays in ``boot_dir``; a copy that was there
    before stays, unless this call had already replaced it.
    """
    app, boot_dir = Path(app), Path(boot_dir)
    patch = None if patch is None else Path(patch)
    try:
        kind = _kind(app)
        check_plain(app)
        if kind != "cia" and patch is None and mods is None:
            return app
        code_file, romfs_files = None, {}
        if mods is not None:
            if kind == "other":
                raise ArgumentError(_NEEDS_NCCH)
            code_file, romfs_files = _scan_mods(Path(mods))
        if boot_dir.is_symlink():
            raise ArgumentError(f"{boot_dir} is a symlink; the copy is not made through it")
        sources = [p for p in (app, patch, code_file, *romfs_files.values()) if p is not None]
        for ours in (boot_dir, boot_dir.parent / _SCRATCH):
            _refuse_sources_inside(ours, sources)
        final = boot_dir / (app.stem + (".cxi" if kind == "cia" else app.suffix))
        parts = (boot_dir / f"{app.stem}.part2", boot_dir / f"{app.stem}.part")
        _refuse_core_files(final)
        made = not boot_dir.exists()
        boot_dir.mkdir(parents=True, exist_ok=True)
        replaced = False
        try:
            current = _make(app, parts, patch, code_file, romfs_files)
            os.replace(current, final)
            replaced = True
            for ours in parts:
                if ours.name.casefold() != final.name.casefold():   # an app named *.part keeps its copy
                    ours.unlink(missing_ok=True)
        except BaseException:
            for ours in (*parts, final) if replaced else parts:
                with suppress(OSError):
                    ours.unlink()
            if made:
                with suppress(OSError):
                    boot_dir.rmdir()                     # fails, rightly, when somebody else's file is in it
            raise
        return final
    except OSError as exc:
        raise HostError(f"cannot prepare {app}: {exc.filename2 or exc.filename or boot_dir}: "
                        f"{exc.strerror or exc}") from exc


def _make(app: Path, parts: Tuple[Path, Path], patch: Optional[Path], code_file: Optional[Path],
          romfs_files: Dict[str, Path]) -> Path:
    """Patch, unpack, replace: each step reads the file of the one before and writes the other ``.part``. Returns
    the file that holds the finished copy."""
    part2, part = parts
    current = app

    def target() -> Path:
        out = part2 if current == part else part
        out.unlink(missing_ok=True)                      # a link left there must not be written through
        return out

    # The RomFS block needs a file of its own, outside the folder that holds only our three names.
    scratch = part.parent.parent / _SCRATCH
    _remove_scratch(scratch)                             # a killed start leaves one behind
    scratch.mkdir()
    block = scratch / "romfs"
    try:
        try:
            if patch is not None:
                data = _patch.apply_patch(_read_whole(app, "a file to patch"), _read_whole(patch, "a patch"),
                                          str(patch))
                out = target()
                out.write_bytes(data)
                current = out
                check_plain(current, shown=app)
            if _kind(current) == "cia":
                out = target()
                Cia(current).write_program(out)
                current = out
            if code_file is not None or romfs_files:
                program = Ncch(current)
                code = None if code_file is None else _new_code(program, code_file)
                if romfs_files:
                    old = program.romfs()
                    build(block, None if old is None else (current, *old), romfs_files)
                out = target()
                program.write(out, code, block if romfs_files else None)
                current = out
        except BootError as exc:                         # name the user's file, never one of ours
            if is_refusal(exc):
                raise encrypted_error(app) from None
            raise
        except ArgumentError as exc:
            text = str(exc)
            for ours in (part2, part, block):            # ".part2" first: ".part" is its prefix
                text = text.replace(str(ours), str(app))
            if text == str(exc):
                raise
            raise ArgumentError(text) from None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return current


def _folders(root: Path, names: Tuple[str, ...]) -> List[Path]:
    """The folders ``root/name/...``, each name compared without case, as the Mac and Windows do."""
    found = [root]
    for name in names:
        found = [child for folder in found if folder.is_dir() for child in folder.iterdir()
                 if child.name.casefold() == name.casefold()]
    return [folder for folder in found if folder.is_dir()]


def _mod_ids(title_id: int) -> Tuple[int, ...]:
    """The ids whose ``load/mods`` folder the core may read: the app's own, and for an update the base app's."""
    if title_id & 0xFF00000000 == 0x0E00000000:
        return title_id, title_id & ~_UPDATE_MASK
    return (title_id,)


def check_other_overrides(title_id: Optional[int], workdir: Path, sd: Path, seed: Optional[Path]) -> None:
    """Raise ``ArgumentError`` when the core would add files of its own to the app: a ``load/mods/<ID>`` folder in
    the workdir (for an update also the base app's), or ``luma/titles/<ID>`` on the SD card or in its seed. A state cannot see those files, so they do
    not go together with ``patch=`` or ``mods=``. Nothing to check for an app without a title id."""
    if title_id is None:
        return
    name = f"{title_id:016X}"
    places = [(Path(workdir), ("sys", "Azahar", "load", "mods", f"{mod:016X}")) for mod in _mod_ids(title_id)]
    places.append((Path(sd), ("luma", "titles", name)))
    if seed is not None:
        places.append((Path(seed), ("luma", "titles", name)))
    try:
        for root, names in places:
            found = _folders(root, names)
            if found:
                raise ArgumentError(f"{found[0]} would add files to the app that a state cannot see; remove it to "
                                    "use patch= or mods=")
    except OSError as exc:
        raise HostError(f"cannot look for other replaced files: {exc.filename}: {exc.strerror or exc}") from exc
