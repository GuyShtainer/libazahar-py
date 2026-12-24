"""The RomFS of a 3DS app: the reader and the builder of its level-3 block (docs/plans/phase-23.md, steps C1, C2).

Written from public format descriptions: the RomFS page of the 3dbrew wiki, and Azahar's ``core/file_sys/layered_fs.cpp``
and ``layered_fs.h`` (2126.2), read on 2026-12-24. The hash, the hash table sizes and the entry order are ported from
there, so that file's notice stands here:

    Copyright 2020-2026 Citra Emulator Project / Azahar Emulator Project
    Licensed under GPLv2 or any later version

Standard library only. The block is untrusted input: every offset and size is checked before it is used.
"""
from __future__ import annotations

import os
import stat
import struct
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO, Dict, Iterator, List, Mapping, Optional, Set, Tuple

from . import _ncch
from .errors import ArgumentError

_HEADER = struct.Struct("<10I")          # own length; (offset, length) of four tables; offset of the file data
_DIR = struct.Struct("<6I")              # parent, next sibling, first child, first file, next in bucket, name length
_FILE = struct.Struct("<2I2Q2I")         # parent, next sibling, data offset, data length, next in bucket, name length
_UNUSED = 0xFFFFFFFF
_MAX_TABLE = 64 << 20                    # one entry table is read into memory
_MAX_PATH = 4096                         # characters; deeper trees would make the paths grow with the square
_PIECE = 1 << 20
_LEAD = 0x1000                           # zeros before the level-3 block of a file made here
_PAD = 0x200


class RomfsDamaged(ArgumentError):
    """A RomFS block that cannot be read; ``what`` says why, without the file's name."""

    def __init__(self, name: str, what: str) -> None:
        super().__init__(f"{name} is damaged: {what}")
        self.name, self.what = name, what

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (RomfsDamaged, (self.name, self.what))


@dataclass
class _File:
    size: int
    offset: int = 0                      # in the base file, when source is None
    source: Optional[Path] = None        # a replaced or added file


@dataclass
class _Dir:
    dirs: Dict[str, "_Dir"] = field(default_factory=dict)
    files: Dict[str, _File] = field(default_factory=dict)
    folded: Optional[Dict[str, str]] = None      # _fold(name) -> name, made when a new name is first looked up


class _Table:
    """One entry table (of directories or of files) and what of it has been walked."""

    def __init__(self, data: bytes, layout: struct.Struct, label: str, name: str) -> None:
        self.data, self.layout, self.label, self.name = data, layout, label, name
        self.seen: Set[int] = set()
        self.used = 0                    # bytes of the entries walked; more than the table means they overlap

    def entry(self, at: int) -> Tuple[Tuple[int, ...], str]:
        """The fixed fields and the name of the entry at ``at``; each entry may be asked for once."""
        where = f"RomFS {self.label} entry at byte {at}"
        if at in self.seen:
            raise RomfsDamaged(self.name, f"{where} is linked twice (a loop)")
        self.seen.add(at)
        start = at + self.layout.size
        if start > len(self.data):
            raise RomfsDamaged(self.name, f"{where} lies past the end of its table")
        fields = self.layout.unpack_from(self.data, at)
        length = fields[-1]
        if length % 2 or length > len(self.data) - start:
            raise RomfsDamaged(self.name, f"{where} has a name of a wrong length")
        self.used += self.layout.size + length
        if self.used > len(self.data):
            raise RomfsDamaged(self.name, f"{where} overlaps another entry")
        return fields, self.data[start:start + length].decode("utf-16-le", "surrogatepass")

    def chain(self, first: int) -> Iterator[Tuple[Tuple[int, ...], str]]:
        """The entry at ``first`` and its siblings. A name that cannot be a path part is damage."""
        at = first
        while at != _UNUSED:
            fields, name = self.entry(at)
            if not name or "/" in name or "\0" in name:
                raise RomfsDamaged(self.name, f"RomFS {self.label} entry at byte {at} has an unusable name")
            yield fields, name
            at = fields[1]


def _load(f: BinaryIO, offset: int, size: int) -> _Dir:
    """The tree of the level-3 block that lies at ``offset`` of ``f`` and is ``size`` bytes long."""
    name = str(getattr(f, "name", "the RomFS"))
    end = f.seek(0, 2)
    if offset < 0 or size < _HEADER.size or offset + size > end:
        raise RomfsDamaged(name, "the RomFS does not fit in the file")
    f.seek(offset)
    header = _HEADER.unpack(f.read(_HEADER.size))
    if header[0] != _HEADER.size:
        raise RomfsDamaged(name, "the RomFS header has a wrong length")
    data_at = header[9]

    def table(at: int, length: int, layout: struct.Struct, label: str) -> _Table:
        if length > _MAX_TABLE or at + length > size:
            raise RomfsDamaged(name, f"the RomFS {label} table does not fit (offset {at}, {length} bytes)")
        f.seek(offset + at)
        return _Table(f.read(length), layout, label, name)

    dirs = table(header[3], header[4], _DIR, "directory")
    files = table(header[7], header[8], _FILE, "file")
    root = _Dir()
    fields, _ = dirs.entry(0)            # the root: its name is empty and it has no siblings
    todo = [(root, fields, 0)]
    while todo:
        node, fields, path_length = todo.pop()
        for entry, part in files.chain(fields[3]):
            data_offset, data_size = entry[2], entry[3]
            if data_size and data_at + data_offset + data_size > size:
                raise RomfsDamaged(name, f"the data of RomFS file {part!r} lies past the end")
            if part in node.files:
                raise RomfsDamaged(name, f"the RomFS names {part!r} twice in one folder")
            node.files[part] = _File(data_size, offset + data_at + data_offset if data_size else offset)
        for entry, part in dirs.chain(fields[2]):
            if part in node.dirs or part in node.files:
                raise RomfsDamaged(name, f"the RomFS names {part!r} twice in one folder")
            if path_length + len(part) > _MAX_PATH:
                raise RomfsDamaged(name, "a RomFS path is too long")
            node.dirs[part] = child = _Dir()
            todo.append((child, entry, path_length + len(part) + 1))
    return root


def read_tree(f: BinaryIO, offset: int, size: int) -> Dict[str, Tuple[int, int]]:
    """Every file of the level-3 block at ``offset`` of ``f``, ``size`` bytes long: ``"dir/name"`` -> (offset in ``f``,
    size). Empty folders are not listed. Raises ``ArgumentError`` ("... is damaged: ...") for a block that lies."""
    found: Dict[str, Tuple[int, int]] = {}
    todo = [("", _load(f, offset, size))]
    while todo:
        prefix, node = todo.pop()
        for name, entry in node.files.items():
            found[prefix + name] = (entry.offset, entry.size)
        todo.extend((f"{prefix}{name}/", child) for name, child in node.dirs.items())
    return found


def _align(value: int, to: int) -> int:
    return (value + to - 1) // to * to


def _units(name: str) -> bytes:
    return name.encode("utf-16-le", "surrogatepass")


def _sorted(names: Mapping[str, object]) -> List[str]:
    """By UTF-16 units (big-endian bytes compare as the units do), so every system gives the same order."""
    return sorted(names, key=lambda name: name.encode("utf-16-be", "surrogatepass"))


def _hash(name: str, parent: int) -> int:
    value = parent ^ 123456789
    for (unit,) in struct.iter_unpack("<H", _units(name)):
        value = ((value >> 5) | (value << 27)) & 0xFFFFFFFF
        value ^= unit
    return value


def _hash_table_size(count: int) -> int:
    if count < 3:
        return 3
    if count < 19:
        return count | 1
    while any(count % prime == 0 for prime in (2, 3, 5, 7, 11, 13, 17)):
        count += 1
    return count


def _fold(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


def _same_but_for_case(part: str, node: _Dir) -> Optional[str]:
    """The name in ``node`` that differs from ``part`` only in case (or in how an accent is encoded), else None; then
    ``part`` is noted as a name of ``node``, which the caller adds. The folded names are kept, one dict per folder:
    folding every name for every new one took seconds for some thousand new files."""
    if node.folded is None:
        node.folded = {}
        for name in (*node.dirs, *node.files):
            node.folded.setdefault(_fold(name), name)
    other = node.folded.setdefault(_fold(part), part)
    return None if other == part else other


def _add(root: _Dir, key: str, source: Path, added: Set[int]) -> None:
    """Put the file ``source`` at ``key`` ("dir/name") of the tree, in place of the file that has that name.
    ``added`` holds the ids of the entries made by earlier calls: two keys must not name one file."""
    parts = unicodedata.normalize("NFC", key).split("/")
    try:
        key.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ArgumentError(f"romfs/{key!r}: the name is not valid text") from exc
    if any(part in ("", ".", "..") or "\0" in part for part in parts):
        raise ArgumentError(f"romfs/{key}: not a usable file name")
    node = root
    for depth, part in enumerate(parts):
        path = "/".join(parts[:depth + 1])
        is_last = depth == len(parts) - 1
        if part not in node.dirs and part not in node.files:
            other = _same_but_for_case(part, node)
            if other is not None:
                there = "/".join(parts[:depth] + [other])
                raise ArgumentError(f"romfs/{path} and romfs/{there} differ only in case or accent encoding")
        if part in (node.files if not is_last else node.dirs):
            raise ArgumentError(f"romfs/{path} is both a file and a folder")
        if not is_last:
            node = node.dirs.setdefault(part, _Dir())
    info = os.stat(source)
    if not stat.S_ISREG(info.st_mode):
        raise ArgumentError(f"{source} is not a regular file")
    if id(node.files.get(parts[-1])) in added:
        raise ArgumentError(f"romfs/{'/'.join(parts)} is given twice")
    node.files[parts[-1]] = entry = _File(info.st_size, source=Path(source))
    added.add(id(entry))


def _metadata(root: _Dir) -> Tuple[bytes, List[Tuple[int, _File]]]:
    """The header, hash tables and entry tables of the tree, and its files with their offsets in the data part."""
    # The core's order (PrepareBuild): a folder's files, then the entries of its subfolders, then into each of them.
    dirs: List[Tuple[str, _Dir, int]] = [("", root, 0)]      # name, folder, index of the parent
    files: List[Tuple[str, _File, int]] = []
    children: Dict[int, List[int]] = {}
    own_files: Dict[int, List[int]] = {}
    todo = [0]
    while todo:
        at = todo.pop()
        node = dirs[at][1]
        own_files[at] = []
        for name in _sorted(node.files):
            own_files[at].append(len(files))
            files.append((name, node.files[name], at))
        children[at] = []
        for name in _sorted(node.dirs):
            children[at].append(len(dirs))
            dirs.append((name, node.dirs[name], at))
        todo.extend(reversed(children[at]))

    def offsets(names: List[str], layout: struct.Struct) -> Tuple[List[int], int]:
        out, total = [], 0
        for name in names:
            out.append(total)
            total += layout.size + _align(len(_units(name)), 4)
        return out, total

    dir_at, dir_bytes = offsets([entry[0] for entry in dirs], _DIR)
    file_at, file_bytes = offsets([entry[0] for entry in files], _FILE)
    next_dir = {a: b for row in children.values() for a, b in zip(row, row[1:])}
    next_file = {a: b for row in own_files.values() for a, b in zip(row, row[1:])}
    dir_hash = [_UNUSED] * _hash_table_size(len(dirs))
    file_hash = [_UNUSED] * _hash_table_size(len(files))
    dir_table, file_table = bytearray(), bytearray()

    def chain_in(table: List[int], name: str, parent: int, entry_at: int) -> int:
        bucket = _hash(name, parent) % len(table)            # a new entry goes to the head of its chain
        old, table[bucket] = table[bucket], entry_at
        return old

    def put_name(table: bytearray, name: str) -> None:
        raw = _units(name)
        table += raw + bytes(_align(len(raw), 4) - len(raw))

    for index, (name, _, parent) in enumerate(dirs):
        table_next = chain_in(dir_hash, name, dir_at[parent], dir_at[index])
        dir_table += _DIR.pack(
            dir_at[parent], dir_at[next_dir[index]] if index in next_dir else _UNUSED,
            dir_at[children[index][0]] if children[index] else _UNUSED,
            file_at[own_files[index][0]] if own_files[index] else _UNUSED, table_next, len(_units(name)))
        put_name(dir_table, name)
    placed: List[Tuple[int, _File]] = []
    data_end = 0
    for index, (name, entry, parent) in enumerate(files):
        table_next = chain_in(file_hash, name, dir_at[parent], file_at[index])
        file_table += _FILE.pack(dir_at[parent], file_at[next_file[index]] if index in next_file else _UNUSED,
                                 data_end, entry.size, table_next, len(_units(name)))
        put_name(file_table, name)
        placed.append((data_end, entry))
        data_end += _align(entry.size, 16)

    dir_hash_at = _HEADER.size
    dir_table_at = dir_hash_at + 4 * len(dir_hash)
    file_hash_at = dir_table_at + dir_bytes
    file_table_at = file_hash_at + 4 * len(file_hash)
    data_at = _align(file_table_at + file_bytes, 16)
    head = _HEADER.pack(_HEADER.size, dir_hash_at, 4 * len(dir_hash), dir_table_at, dir_bytes,
                        file_hash_at, 4 * len(file_hash), file_table_at, file_bytes, data_at)
    head += struct.pack(f"<{len(dir_hash)}I", *dir_hash) + dir_table
    head += struct.pack(f"<{len(file_hash)}I", *file_hash) + file_table
    return head + bytes(data_at - len(head)), placed


def _copy(source: BinaryIO, out: BinaryIO, size: int, what: Path) -> None:
    left = size
    while left:
        piece = source.read(min(left, _PIECE))
        if not piece:
            raise ArgumentError(f"{what} changed while it was read: it is shorter than at the start")
        out.write(piece)
        left -= len(piece)


def build(out: Path, base: Optional[Tuple[Path, int, int]], files: Mapping[str, Path]) -> None:
    """Write to ``out`` 0x1000 zero bytes, then a level-3 block padded to 0x200: the files of ``base`` (path, offset
    and size of a level-3 block; None for an app without a RomFS) plus ``files`` ("dir/name" -> the file that replaces
    or adds it). The same inputs give the same bytes. Raises ``ArgumentError`` for a damaged base, for a name that
    clashes with another in case or between file and folder, and for a file that changes size while it is read;
    ``OSError`` passes through. ``out`` may be left half written after an error."""
    root = _Dir()
    if base is not None:
        with open(base[0], "rb") as f:
            root = _load(f, base[1], base[2])
    added: Set[int] = set()
    for key in _sorted(files):
        _add(root, key, files[key], added)
    head, placed = _metadata(root)
    end = _LEAD + len(head) + (placed[-1][0] + placed[-1][1].size if placed else 0)
    if end >= _ncch._COPY_LIMIT:         # before a byte is written: many entries may share their data
        raise ArgumentError(f"the copy of {out} would reach 4 GiB")
    with open(out, "wb") as target:
        target.write(bytes(_LEAD))
        target.write(head)
        for data_offset, entry in placed:
            target.seek(_LEAD + len(head) + data_offset)     # the alignment gaps read as zeros
            if entry.source is None:
                assert base is not None
                with open(base[0], "rb") as source:
                    source.seek(entry.offset)
                    _copy(source, target, entry.size, base[0])
            else:
                with open(entry.source, "rb") as source:
                    _copy(source, target, entry.size, entry.source)
                    if source.read(1):
                        raise ArgumentError(f"{entry.source} changed while it was read: it is longer than at the start")
        last = placed[-1] if placed else (0, _File(0))
        end = _LEAD + len(head) + last[0] + _align(last[1].size, 16)
        target.truncate(_align(end, _PAD))
