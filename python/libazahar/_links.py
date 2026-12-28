"""Game files linked onto the SD card and left out of states (docs/plans/roadmap-4.md 4.4). No emulator in here.

The owner's file is never given to the guest. ``way()`` says what the guest gets instead: ``clone`` (macOS: an APFS
clone, else a copy), ``link`` (Windows: a hard link to a private copy in ``<workdir>/libazahar-links/``, which the host then links
instead of copying at each save and load) or ``copy`` (Linux).

A state saved with its files left out has ``<path>.links`` (JSON) in place of ``<path>.meta``; when ``.meta`` is there
too, ``.links`` is ignored. A load builds a private copy of such a state with the files put back.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from ._live_sd import _clone, check_rel, default_mode
from .errors import ArgumentError, StateError

VERSION = 1
BLOCK = 1024 * 1024
SETTLED_NS = 2_500_000_000      # a file this old when it was summed cannot change again within the same clock tick


@dataclass(frozen=True)
class Link:
    """One linked file: its SD place, the owner's file and what that file held when it was placed. ``private`` is the
    copy in ``<workdir>/libazahar-links/`` that the SD place is a hard link to (the ``link`` way only)."""

    place: str
    source: str
    size: int
    mtime_ns: int
    sha256: str
    private: Optional[Path] = None


@dataclass(frozen=True)
class Saved:
    """What ``<path>.links`` holds: the text of the state's ``.meta`` and the files that were left out."""

    meta: str
    files: Tuple[Link, ...]


def way() -> str:
    """``clone``, ``link`` or ``copy``: how this system places a linked file."""
    if sys.platform.startswith("linux"):
        return "copy"
    return default_mode()


# ---- the arguments ----
def check_places(places: Sequence[str]) -> None:
    """ArgumentError when two places are the same file (the SD card ignores case) or one lies inside another."""
    seen = sorted(tuple(place.casefold().split("/")) for place in places)
    for first, second in zip(seen, seen[1:]):
        if second[:len(first)] == first:
            raise ArgumentError(f"sd_links: the SD place {'/'.join(second)!r} is given twice, or lies inside another")


def check_pairs(sd_links: Iterable[Tuple[Any, str]]) -> List[Tuple[Path, str]]:
    """``(source, place)`` pairs with the source resolved and the place clean; ArgumentError for a source that is not a
    file, a bad place or a place given twice."""
    pairs = []
    try:
        items = [(Path(source), place) for source, place in sd_links]
    except (TypeError, ValueError):
        raise ArgumentError("sd_links must be a list of (source file, SD place) pairs") from None
    for source, place in items:
        if not source.is_file():
            raise ArgumentError(f"sd_links: source {source} is not a file")
        pairs.append((source.resolve(), check_rel(place)))
    check_places([place for _, place in pairs])
    return pairs


def within(file: Path, folder: Path) -> bool:
    """True when ``file`` lies in ``folder``, by the folder itself, not by its spelling (case, symlinks). OSError."""
    if not folder.is_dir():
        return False
    # os.path.isdir, not Path.is_dir: before Python 3.14 that raises for a parent we may not read (the root of a share)
    return any(os.path.samefile(parent, folder) for parent in file.resolve().parents if os.path.isdir(parent))


def check_outside(pairs: Iterable[Tuple[Path, str]], sd: Path) -> None:
    """ArgumentError when a source lies on the SD card ``sd`` that it would be placed on."""
    for source, _ in pairs:
        if within(source, sd):
            raise ArgumentError(f"sd_links: source {source} lies on this emulator's own SD card, where it would be "
                                "replaced: keep it elsewhere")


# ---- <path>.links ----
def _parse(data: Any) -> Saved:
    """The JSON of a ``.links`` file as ``Saved``; ValueError, KeyError or TypeError when it has another shape."""
    files = []
    for row in data["files"]:
        place, source, sha = row["place"], row["source"], row["sha256"]
        size, mtime_ns = row["size"], row["mtime_ns"]
        if not all(isinstance(v, str) for v in (place, source, sha)) or not all(type(v) is int for v in (size, mtime_ns)):
            raise ValueError("a row of another shape")
        files.append(Link(check_rel(place), source, size, mtime_ns, sha))
    if not files or not isinstance(data["meta"], str) or type(data["state_size"]) is not int:
        raise ValueError("no files, meta or state size")
    check_places([link.place for link in files])
    return Saved(data["meta"], tuple(files))


def read_links(path: Path) -> Optional[Saved]:
    """What the state at ``path`` left out; None for a state with its ``.meta`` or with no ``.links``. StateError for a
    damaged or unknown ``.links`` and for a state file that is not the one it was written for."""
    links_file = Path(f"{path}.links")
    if Path(f"{path}.meta").exists() or not links_file.exists():
        return None
    try:
        data = json.loads(links_file.read_text(encoding="utf-8"))
        version = data["version"]
        if version != VERSION:
            raise StateError(f"{links_file} has version {version!r}; this libazahar reads version {VERSION}")
        saved = _parse(data)
    except (OSError, ValueError, KeyError, TypeError, ArgumentError) as exc:
        raise StateError(f"cannot read {links_file}: it is damaged ({type(exc).__name__}: {exc})") from exc
    try:
        size = os.stat(path).st_size
    except OSError as exc:
        raise StateError(f"not a complete state: cannot read {path}: {exc.strerror or exc}") from exc
    if size != data["state_size"]:
        raise StateError(f"not a complete state: {path} is {size} bytes, {links_file} was written for "
                         f"{data['state_size']} (a later save was cut off)")
    return saved


def left_out(path: Path) -> Set[str]:
    """The SD places (case folded) that the state at ``path`` left out; empty for any other state."""
    saved = read_links(Path(path).resolve())
    return set() if saved is None else {link.place.casefold() for link in saved.files}


# ---- the files of one emulator ----
def _copy_hash(source: Path, dest: Path) -> str:
    """Copy ``source`` to ``dest`` and return the sha256 of the bytes written."""
    digest = hashlib.sha256()
    with open(source, "rb") as reader, open(dest, "wb") as writer:
        for block in iter(lambda: reader.read(BLOCK), b""):
            digest.update(block)
            writer.write(block)
    return digest.hexdigest()


def _clone_or_copy(source: Path, dest: Path) -> None:
    try:
        _clone(source, dest)
    except OSError:
        shutil.copyfile(source, dest)


class Store:
    """The linked files of one emulator: its ``<workdir>/libazahar-links`` folder and the sha256 of each source seen."""

    def __init__(self, workdir: Path) -> None:
        self.folder = Path(workdir) / "libazahar-links"
        self._sums: Dict[str, Tuple[int, int, str]] = {}      # source: (size, mtime_ns, sha256)
        self._made = 0

    def sha(self, source: Path) -> str:
        """The sha256 of ``source``, worked out again only when its size or time changed. OSError when unreadable."""
        info, now = os.stat(source), time.time_ns()
        known = self._sums.get(str(source))
        if known is not None and known[:2] == (info.st_size, info.st_mtime_ns):
            return known[2]
        digest = hashlib.sha256()
        with open(source, "rb") as reader:
            for block in iter(lambda: reader.read(BLOCK), b""):
                digest.update(block)
        self._keep(source, info, now, digest.hexdigest())
        return digest.hexdigest()

    def _keep(self, source: Path, info: os.stat_result, now: int, digest: str) -> None:
        """Remember a sum, but not of a file written just before ``now``: a second write in the same tick of the file
        clock (15 ms on Windows, 2 s on FAT) can leave size and time as they were."""
        if abs(now - info.st_mtime_ns) > SETTLED_NS:
            self._sums[str(source)] = (info.st_size, info.st_mtime_ns, digest)
        else:
            self._sums.pop(str(source), None)

    def _next(self, prefix: str = "") -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        self._made += 1
        return self.folder / f"{prefix}{self._made}"

    def place(self, source: Path, dest: Path, place: str) -> Link:
        """Put ``source`` at ``dest`` (the SD place ``place``) by ``way()``; the name that was there is removed first,
        never written into. Raises OSError."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_symlink() or dest.is_file():
            dest.unlink()
        info, now = os.stat(source), time.time_ns()
        chosen, private, digest = way(), None, None
        if chosen == "link":
            private = self._next()
            digest = _copy_hash(source, private)
            self._keep(source, info, now, digest)
            try:
                os.link(private, dest)
            except OSError:                                    # no hard links here: a plain copy
                shutil.copyfile(private, dest)
                private.unlink()
                private = None
        elif chosen == "clone":
            _clone_or_copy(source, dest)
        else:
            shutil.copyfile(source, dest)
        return Link(place, str(source), info.st_size, info.st_mtime_ns, digest or self.sha(source), private)

    def _entries(self) -> List[Path]:
        """What this class makes in the folder: numbered private copies and ``state-<n>`` folders. Nothing else."""
        if self.folder.is_symlink() or not self.folder.is_dir():
            return []
        return [p for p in self.folder.iterdir() if re.fullmatch(r"(state-)?[0-9]+", p.name)]

    def trim(self, links: Iterable[Link] = ()) -> None:
        """Delete what ``links`` do not use; a delete that fails is not an error. The folder goes when it is empty."""
        keep = {link.private for link in links}
        for path in self._entries():
            if path in keep:
                continue
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                with contextlib.suppress(OSError):
                    path.unlink()
        with contextlib.suppress(OSError):
            self.folder.rmdir()

    def unshare(self, tree: Path) -> None:
        """Give ``tree`` its own copy of every file in it that is a hard link to a private copy, so that the running
        guest cannot change it. Raises OSError."""
        ids = set()
        for path in self._entries():
            if path.is_file():
                info = os.lstat(path)
                ids.add((info.st_dev, info.st_ino))
        if not ids:
            return
        for base, _, names in os.walk(tree):
            for name in names:
                path = os.path.join(base, name)
                info = os.lstat(path)
                if info.st_nlink > 1 and (info.st_dev, info.st_ino) in ids:
                    shutil.copy2(path, path + ".unshare")
                    os.replace(path + ".unshare", path)

    # ---- load ----
    def check_sources(self, saved: Saved, overrides: Mapping[str, Path], sd: Path) -> List[Link]:
        """The files of ``saved`` with the sources to take them from (``overrides`` by case folded place). StateError
        with the file's name for a source that is missing, is not the file that was left out, or lies on the emulator's
        own SD card ``sd``, which the load empties."""
        links = []
        for row in saved.files:
            source = Path(overrides.get(row.place.casefold(), row.source))
            what = f"{source}, the file the state left out at {row.place},"
            try:
                if not source.is_file():
                    raise StateError(f"{what} is missing")
                if within(source, sd):
                    raise StateError(f"{what} lies on this emulator's own SD card, which a load empties: keep it elsewhere")
                size = os.stat(source).st_size
                if size != row.size:
                    raise StateError(f"{what} is {size} bytes, not {row.size}: it is not the same file")
                if self.sha(source) != row.sha256:
                    raise StateError(f"{what} holds other bytes than at the save: it is not the same file")
            except OSError as exc:
                raise StateError(f"{what} cannot be read: {exc.strerror or exc}") from exc
            links.append(Link(row.place, str(source), row.size, row.mtime_ns, row.sha256))
        return links

    def _copy_tree(self, source: Path, dest: Path) -> None:
        """The state's ``.sd`` as a new folder that shares no written byte with it: clones on the Mac, else copies."""
        for base, dirs, names in os.walk(source):
            for name in [*dirs, *names]:
                if os.path.islink(os.path.join(base, name)):
                    raise StateError(f"{os.path.join(base, name)} is a symlink: a state holds none")
        if way() == "clone":
            with contextlib.suppress(OSError):
                _clone_tree(source, dest)
                return
            shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(source, dest, copy_function=shutil.copyfile)

    def build_copy(self, path: Path, saved: Saved, links: Sequence[Link]) -> Tuple[Path, List[Link]]:
        """A private, complete copy of the state at ``path``: its state file, its ``.sd`` with the files of ``links``
        put in, and its ``.meta``. Returns the copy's path and the links as placed. StateError."""
        sd = Path(f"{path}.sd")
        if not sd.is_dir():
            raise StateError(f"not a complete state ({sd} is missing)")
        try:
            folder = self._next("state-")
            folder.mkdir()
            copy = folder / "state"
            try:
                os.link(path, copy)                            # the host only reads it
            except OSError:
                shutil.copyfile(path, copy)
            copy_sd = Path(f"{copy}.sd")
            self._copy_tree(sd, copy_sd)
            placed = []
            for link in links:
                dest = copy_sd / check_rel(link.place, copy_sd)
                done = self.place(Path(link.source), dest, link.place)
                if done.sha256 != link.sha256:
                    raise StateError(f"{link.source}, the file the state left out at {link.place}, changed while it was "
                                     "copied")
                placed.append(done)
            Path(f"{copy}.meta").write_bytes(saved.meta.encode("utf-8", "surrogateescape"))
        except (OSError, ArgumentError) as exc:
            raise StateError(f"cannot build a copy of the state {path}: {exc}") from exc
        return copy, placed

    # ---- save ----
    def _check_saved(self, sd: Path, link: Link) -> Path:
        """The linked file inside the state's ``.sd``; StateError when it is not what was placed there."""
        inside = sd / link.place
        what = f"cannot leave {link.place} out of the state, which is saved whole:"
        try:
            if not inside.is_file():
                raise StateError(f"{what} the app deleted it")
            if self.sha(Path(link.source)) != link.sha256:
                raise StateError(f"{what} its source {link.source} changed")
            if os.stat(inside).st_size != link.size or _sha_of(inside) != link.sha256:
                raise StateError(f"{what} the app wrote to it")
        except OSError as exc:
            raise StateError(f"{what} {exc.strerror or exc}") from exc
        return inside

    def _leave_out(self, path: Path, links: Sequence[Link]) -> None:
        """Check every linked file of the saved state, write ``.links``, then remove ``.meta`` and the files."""
        inside = [self._check_saved(Path(f"{path}.sd"), link) for link in links]
        rows = [{"place": k.place, "source": k.source, "size": k.size, "mtime_ns": k.mtime_ns, "sha256": k.sha256}
                for k in links]
        try:
            meta = Path(f"{path}.meta").read_bytes().decode("utf-8", "surrogateescape")
            data = {"version": VERSION, "state_size": os.stat(path).st_size, "meta": meta, "files": rows}
            pending = Path(f"{path}.links.tmp")
            pending.write_text(json.dumps(data, indent=1), encoding="ascii")
            os.replace(pending, f"{path}.links")
            Path(f"{path}.meta").unlink()
            for file in inside:
                file.unlink()
        except OSError as exc:
            raise StateError(f"cannot leave the linked files out of {path}: {exc.strerror or exc}") from exc

    def finish_save(self, path: Path, links: Sequence[Link], leave_out: bool) -> None:
        """After the host saved ``path``: leave the linked files out when asked, and on the ``link`` way give the state
        its own copies, also after a refusal. A state that could not get them is made incomplete. StateError."""
        try:
            if leave_out:
                self._leave_out(path, links)
        finally:
            if way() == "link":
                try:
                    self.unshare(Path(f"{path}.sd"))
                except OSError as exc:
                    for tail in (".meta", ".links"):
                        with contextlib.suppress(OSError):
                            os.unlink(f"{path}{tail}")
                    raise StateError(f"cannot give the state {path} its own copy of the linked files, so it is not "
                                     f"complete: {exc.strerror or exc}") from exc


def _sha_of(path: Path) -> str:
    """The sha256 of a file that is read once (nothing is kept)."""
    return Store(path.parent).sha(path)


def _clone_tree(source: Path, dest: Path) -> None:
    """``source`` cloned as the new folder ``dest`` with one ``cp``; OSError when it cannot."""
    done = subprocess.run(["cp", "-c", "-R", str(source), str(dest)], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise OSError(done.stderr.strip() or f"cp -c -R exit {done.returncode}")


# ---- an old .links file, while the host saves ----
def _mark(path: Path) -> Optional[Tuple[int, int, int]]:
    try:
        info = os.stat(path)
    except OSError:
        return None
    return info.st_ino, info.st_size, info.st_mtime_ns


@contextlib.contextmanager
def old_links_removed(path: Path) -> Iterator[None]:
    """Remove ``<path>.links`` for the host's save inside. A save that fails before it wrote the state file (a refusal)
    gets it back: the old state is still there and must still load. Not when a ``.meta`` stood beside it: then the state
    was saved whole by an older version, and ``.links`` belongs to the one before."""
    links_file = Path(f"{path}.links")
    try:
        old = links_file.read_bytes()
    except FileNotFoundError:
        old = None
    except OSError as exc:
        raise StateError(f"cannot read {links_file}: {exc.strerror or exc}") from exc
    before, stale = _mark(path), Path(f"{path}.meta").exists()
    if old is not None:
        try:
            links_file.unlink()
        except OSError as exc:
            raise StateError(f"cannot remove {links_file}: {exc.strerror or exc}") from exc
    try:
        yield
    except BaseException:
        if old is not None and not stale and _mark(path) == before:
            with contextlib.suppress(OSError):
                links_file.write_bytes(old)
        raise
