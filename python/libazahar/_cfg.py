"""The console user name in the CFG save, patched in place (docs/plans/phase-11.md D8).

The core's software keyboard answers with this name. The config file is ``0x8000`` bytes: ``u16 entries``, ``u16
data offset``, then ``{u32 id, u32 offset, u16 size, u16 flags}`` per block. It is never deleted: the core would draw a
new random console id. The original block is kept in ``config.lazpy-orig`` so a later default run sees it again.
"""
from __future__ import annotations

import struct
from pathlib import Path
from typing import Tuple

from .errors import ArgumentError, HostError

__all__ = ["MAX_CHARS", "ORIG_SUFFIX", "config_file", "find_block", "patch", "restore", "encode"]

USERNAME_BLOCK = 0xA0000
USERNAME_SIZE = 28             # 10 UTF-16LE chars (20 bytes), a zero u32, the ng_word u32 (cfg.h UsernameBlock)
MAX_CHARS = 10
ORIG_SUFFIX = ".lazpy-orig"
NAND_ID = "0" * 32


def config_file(workdir: Path) -> Path:
    """Where the core keeps the CFG save inside ``workdir``."""
    return (Path(workdir) / "sys" / "Azahar" / "nand" / "data" / NAND_ID / "sysdata" / "00010017" / "00000000" / "config")


def encode(text: str) -> bytes:
    """``text`` as the 20 name bytes: UTF-16LE, zero padded; 1 to 10 UTF-16 units and no NUL, else ArgumentError."""
    if not isinstance(text, str) or not text:
        raise ArgumentError("keyboard_text must be a non-empty string")
    if "\0" in text:
        raise ArgumentError("keyboard_text must not hold a NUL character")
    try:
        raw = text.encode("utf-16-le")
    except UnicodeEncodeError:
        raise ArgumentError("keyboard_text is not valid Unicode text") from None
    if len(raw) > 2 * MAX_CHARS:
        raise ArgumentError(f"keyboard_text is {len(raw) // 2} characters; the console name holds at most {MAX_CHARS}")
    return raw.ljust(2 * MAX_CHARS, b"\0")


def find_block(data: bytes, block_id: int = USERNAME_BLOCK) -> Tuple[int, int]:
    """``(offset, size)`` of block ``block_id`` in a config file's bytes; HostError when the table has no such block."""
    if len(data) < 4:
        raise HostError("the config file is shorter than its header")
    count, _ = struct.unpack_from("<HH", data, 0)
    if 4 + 12 * count > len(data):
        raise HostError("the config file's block table runs past its end")
    for index in range(count):
        ident, offset, size, _flags = struct.unpack_from("<IIHH", data, 4 + 12 * index)
        if ident == block_id:
            if offset + size > len(data):
                raise HostError("the config file's name block runs past its end")
            return offset, size
    raise HostError(f"the config file has no block 0x{block_id:X}")


def _name_span(data: bytes) -> Tuple[int, int]:
    offset, size = find_block(data)
    if size != USERNAME_SIZE:
        raise HostError(f"the config file's name block is {size} bytes, not {USERNAME_SIZE}")
    return offset, offset + 2 * MAX_CHARS


def patch(path: Path, text: str) -> None:
    """Set the console name in the config file at ``path`` in place. The first patch saves the original name bytes
    next to the file (``config.lazpy-orig``); later patches keep that first copy."""
    name = encode(text)
    try:
        data = path.read_bytes()
        start, end = _name_span(data)
        orig = path.with_name(path.name + ORIG_SUFFIX)
        if not orig.exists():
            orig.write_bytes(data[start:end])
        with open(path, "r+b") as handle:
            handle.seek(start)
            handle.write(name)
    except OSError as exc:
        raise HostError(f"cannot patch the config file {path}: {exc.strerror or exc}") from exc


def restore(path: Path) -> bool:
    """Put the original name back and delete the saved copy; True when there was a saved copy to restore."""
    orig = path.with_name(path.name + ORIG_SUFFIX)
    if not orig.is_file():
        return False
    try:
        saved = orig.read_bytes()
        if path.is_file():
            start, end = _name_span(path.read_bytes())
            if len(saved) != end - start:
                raise HostError(f"{orig} is {len(saved)} bytes, not {end - start}")
            with open(path, "r+b") as handle:
                handle.seek(start)
                handle.write(saved)
        orig.unlink()
    except OSError as exc:
        raise HostError(f"cannot restore the config file {path}: {exc.strerror or exc}") from exc
    return True
