"""``installed=``: a .cia file's program put on the emulated SD card as an installed title, so that a running program can
jump to it."""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Tuple, Union

from . import _ncch
from .errors import ArgumentError, HostError

__all__ = ["Title", "check", "place"]

_ZEROS = "0" * 32                                       # the card's two console ids


@dataclass(frozen=True)
class Title:
    """One .cia as it will lie on the card: its title id, title metadata and ``(content id, offset, size)`` list."""

    source: Path
    title_id: int
    metadata: bytes
    contents: Tuple[Tuple[int, int, int], ...]


def check(paths: Iterable[Union[str, Path]], home: bool, state: object) -> Tuple[Title, ...]:
    """Read every file of ``installed=`` and refuse, before anything is made, what cannot be installed."""
    if isinstance(paths, (str, Path)):
        raise ArgumentError("installed is a list of .cia files, not one path")
    paths = [Path(path).resolve() for path in paths]
    if not paths:
        return ()
    if not home:
        raise ArgumentError("installed needs home=True: without it a program cannot jump to an installed title")
    if state is not None:
        raise ArgumentError("installed cannot be combined with state=: the state carries its own card")
    return tuple(_read(path) for path in paths)


def _read(path: Path) -> Title:
    if not path.is_file():
        raise ArgumentError(f"installed: {path} is not a file")
    try:
        cia = _ncch.Cia(path)
        title_id, contents = cia.title_id, cia.contents     # also checks the metadata's layout
        with path.open("rb") as handle:
            handle.seek(cia._tmd_at)
            metadata = handle.read(cia._tmd_size)
    except OSError as exc:
        raise HostError(f"installed: cannot read {path}: {exc.strerror or exc}") from exc
    if any(content.encrypted for content in contents if content.present):
        raise _ncch.encrypted_error(path)
    body = _ncch._SIGNATURE_BODY[struct.unpack_from(">I", metadata)[0]]
    records = _ncch._TMD_RECORD.iter_unpack(
        metadata[body + _ncch._TMD_RECORDS:][:len(contents) * _ncch._TMD_RECORD.size])
    present = tuple((record[0], content.offset, content.size)
                    for record, content in zip(records, contents) if content.present)
    if not present:
        raise ArgumentError(f"installed: {path} holds no program")
    return Title(path, title_id, metadata, present)


def place(titles: Iterable[Title], sd: Path) -> None:
    """Write each title into ``sd``, as an installed title lies on a console's card."""
    for title in titles:
        folder = (sd / "Nintendo 3DS" / _ZEROS / _ZEROS / "title" / f"{title.title_id >> 32:08x}"
                  / f"{title.title_id & 0xFFFFFFFF:08x}" / "content")
        try:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "00000000.tmd").write_bytes(title.metadata)
            with title.source.open("rb") as source:
                for content_id, offset, size in title.contents:
                    with (folder / f"{content_id:08x}.app").open("wb") as out:
                        for piece in _ncch._pieces(source, title.source, offset, size, "a content"):
                            out.write(piece)
        except OSError as exc:
            raise HostError(f"installed: cannot put {title.source} on the card: {exc.strerror or exc}") from exc
