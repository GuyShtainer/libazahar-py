"""The RomFS of a 3DS app: the reader and the builder of its level-3 block (docs/plans/phase-23.md, steps C1, C2).

Written from public format descriptions: the RomFS page of the 3dbrew wiki, and Azahar's ``core/file_sys/layered_fs.cpp``
and ``layered_fs.h`` (2126.2), read on 2026-12-24. The hash, the hash table sizes and the entry order are ported from
there, so that file's notice stands here:

    Copyright 2020-2026 Citra Emulator Project / Azahar Emulator Project
    Licensed under GPLv2 or any later version

Standard library only. The block is untrusted input: every offset and size is checked before it is used.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO, Dict, Iterator, Optional, Set, Tuple

from .errors import ArgumentError

_HEADER = struct.Struct("<10I")          # own length; (offset, length) of four tables; offset of the file data
_DIR = struct.Struct("<6I")              # parent, next sibling, first child, first file, next in bucket, name length
_FILE = struct.Struct("<2I2Q2I")         # parent, next sibling, data offset, data length, next in bucket, name length
_UNUSED = 0xFFFFFFFF
_MAX_TABLE = 64 << 20                    # one entry table is read into memory
_MAX_PATH = 4096                         # characters; deeper trees would make the paths grow with the square


class RomfsDamaged(ArgumentError):
    """A RomFS block that cannot be read; ``what`` says why, without the file's name."""

    def __init__(self, name: str, what: str) -> None:
        super().__init__(f"{name} is damaged: {what}")
        self.what = what

    def __reduce__(self):  # type: ignore[no-untyped-def]
        return (RomfsDamaged, (str(self.args[0]).split(" is damaged: ")[0], self.what))


@dataclass
class _File:
    size: int
    offset: int = 0                      # in the base file, when source is None
    source: Optional[Path] = None        # a replaced or added file


@dataclass
class _Dir:
    dirs: Dict[str, "_Dir"] = field(default_factory=dict)
    files: Dict[str, _File] = field(default_factory=dict)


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
