"""The console user name (docs/plans/phase-11.md D8), the birthday and the console's own ids in the CFG save, patched
in place.

The core's software keyboard answers with this name. The config file is ``0x8000`` bytes: ``u16 entries``, ``u16
data offset``, then ``{u32 id, u32 offset, u16 size, u16 flags}`` per block; a block of 4 bytes or less has its data in
the offset field. The file is never deleted: the core would draw a new random console id. The original name is kept in
``config.lazpy-orig`` (the original birthday in ``config.lazpy-birthday``) so a later default run sees it again.
"""
from __future__ import annotations

import datetime
import operator
import struct
from pathlib import Path
from typing import Callable, Dict, Tuple

from .errors import ArgumentError, HostError

__all__ = ["MAX_CHARS", "ORIG_SUFFIX", "config_file", "find_block", "patch", "restore", "encode", "console_ids",
           "set_console_ids", "encode_birthday", "patch_birthday", "restore_birthday"]

USERNAME_BLOCK = 0xA0000
USERNAME_SIZE = 28             # 10 UTF-16LE chars (20 bytes), a zero u32, the ng_word u32 (cfg.h UsernameBlock)
MAX_CHARS = 10
ORIG_SUFFIX = ".lazpy-orig"
BIRTHDAY_BLOCK = 0xA0001
BIRTHDAY_SIZE = 2              # u8 month, u8 day: small enough to sit in the row's offset field
BIRTHDAY_SUFFIX = ".lazpy-birthday"
NAND_ID = "0" * 32
IN_ROW_BYTES = 4                # a block up to this size holds its data in the row's offset field
CONSOLE_ID_BLOCKS = {0x90000: 8, 0x90001: 8, 0x90002: 4}       # block id: size; the core writes one id into the first two


def config_file(workdir: Path) -> Path:
    """Where the core keeps the CFG save inside ``workdir``."""
    return (Path(workdir) / "sys" / "Azahar" / "nand" / "data" / NAND_ID / "sysdata" / "00010017" / "00000000" / "config")


def encode(text: str, what: str = "keyboard_text") -> bytes:
    """``text`` as the 20 name bytes: UTF-16LE, zero padded; 1 to 10 UTF-16 units and no NUL, else ArgumentError naming
    the argument ``what``."""
    if not isinstance(text, str) or not text:
        raise ArgumentError(f"{what} must be a non-empty string")
    if "\0" in text:
        raise ArgumentError(f"{what} must not hold a NUL character")
    try:
        raw = text.encode("utf-16-le")
    except UnicodeEncodeError:
        raise ArgumentError(f"{what} is not valid Unicode text") from None
    if len(raw) > 2 * MAX_CHARS:
        raise ArgumentError(f"{what} is {len(raw) // 2} characters; the console name holds at most {MAX_CHARS}")
    return raw.ljust(2 * MAX_CHARS, b"\0")


def find_block(data: bytes, block_id: int = USERNAME_BLOCK) -> Tuple[int, int]:
    """``(offset, size)`` of block ``block_id`` in a config file's bytes; HostError when the table has no such block."""
    _, offset, size = _row(data, block_id)
    return offset, size


def _row(data: bytes, block_id: int) -> Tuple[int, int, int]:
    """``(where the block's row starts, its offset field, its size)``; HostError when there is no such block or its data
    runs past the end."""
    if len(data) < 4:
        raise HostError("the config file is shorter than its header")
    count, _ = struct.unpack_from("<HH", data, 0)
    if 4 + 12 * count > len(data):
        raise HostError("the config file's block table runs past its end")
    for index in range(count):
        row = 4 + 12 * index
        ident, offset, size, _flags = struct.unpack_from("<IIHH", data, row)
        if ident == block_id:
            if size > IN_ROW_BYTES and offset + size > len(data):
                raise HostError(f"the config file's block 0x{block_id:X} runs past its end")
            return row, offset, size
    raise HostError(f"the config file has no block 0x{block_id:X}")


def _name_span(data: bytes) -> Tuple[int, int]:
    offset, size = find_block(data)
    if size != USERNAME_SIZE:
        raise HostError(f"the config file's name block is {size} bytes, not {USERNAME_SIZE}")
    return offset, offset + 2 * MAX_CHARS


def encode_birthday(birthday: Tuple[int, int]) -> bytes:
    """``(month, day)`` as the 2 birthday bytes; a real date of a leap year (so 29 February is one), else
    ArgumentError."""
    try:
        month, day = (operator.index(part) for part in birthday)
        datetime.date(2000, month, day)
    except (TypeError, ValueError, OverflowError):
        raise ArgumentError(f"birthday must be (month, day) of a real date, not {birthday!r}") from None
    return bytes((month, day))


def _birthday_span(data: bytes) -> Tuple[int, int]:
    row, _, size = _row(data, BIRTHDAY_BLOCK)
    if size != BIRTHDAY_SIZE:
        raise HostError(f"the config file's birthday block is {size} bytes, not {BIRTHDAY_SIZE}")
    return row + 4, row + 4 + BIRTHDAY_SIZE


Span = Callable[[bytes], Tuple[int, int]]       # config bytes to (start, end) of the bytes to patch


def _patch_span(path: Path, span: Span, value: bytes, suffix: str) -> None:
    """Write ``value`` over ``span`` of the config file in place; the first time, keep the old bytes in ``suffix``."""
    try:
        data = path.read_bytes()
        start, end = span(data)
        orig = path.with_name(path.name + suffix)
        if not orig.exists():
            orig.write_bytes(data[start:end])
        with open(path, "r+b") as handle:
            handle.seek(start)
            handle.write(value)
    except OSError as exc:
        raise HostError(f"cannot patch the config file {path}: {exc.strerror or exc}") from exc


def _restore_span(path: Path, span: Span, suffix: str) -> bool:
    """Undo ``_patch_span`` and delete the saved copy; True when there was one."""
    orig = path.with_name(path.name + suffix)
    if not orig.is_file():
        return False
    try:
        saved = orig.read_bytes()
        if path.is_file():
            start, end = span(path.read_bytes())
            if len(saved) != end - start:
                raise HostError(f"{orig} is {len(saved)} bytes, not {end - start}")
            with open(path, "r+b") as handle:
                handle.seek(start)
                handle.write(saved)
        orig.unlink()
    except OSError as exc:
        raise HostError(f"cannot restore the config file {path}: {exc.strerror or exc}") from exc
    return True


def patch(path: Path, text: str) -> None:
    """Set the console name in the config file at ``path`` in place. The first patch saves the original name bytes
    next to the file (``config.lazpy-orig``); later patches keep that first copy."""
    _patch_span(path, _name_span, encode(text), ORIG_SUFFIX)


def restore(path: Path) -> bool:
    """Put the original name back and delete the saved copy; True when there was a saved copy to restore."""
    return _restore_span(path, _name_span, ORIG_SUFFIX)


def patch_birthday(path: Path, birthday: Tuple[int, int]) -> None:
    """Set the console's birthday ``(month, day)`` in the config file at ``path`` in place; the original is saved next
    to the file (``config.lazpy-birthday``) as ``patch`` does for the name."""
    _patch_span(path, _birthday_span, encode_birthday(birthday), BIRTHDAY_SUFFIX)


def restore_birthday(path: Path) -> bool:
    """Put the original birthday back and delete the saved copy; True when there was a saved copy to restore."""
    return _restore_span(path, _birthday_span, BIRTHDAY_SUFFIX)


def console_ids(index: int) -> Dict[int, bytes]:
    """The id blocks of copy ``index``: made up by us and the same on every run. They have the shape the core gives its
    random ones: a number below 0x10000, and a 64-bit id with that number in its top 16 bits."""
    number = 0x5A00 + index + 1
    console_id = (number << 48) | (0x4C5A0000 + index + 1)
    wide = struct.pack("<Q", console_id)
    return dict(zip(CONSOLE_ID_BLOCKS, (wide, wide, struct.pack("<I", number))))


def set_console_ids(path: Path, index: int) -> None:
    """Give the config file at ``path`` the fixed console ids of copy ``index``, in place. HostError, with nothing written,
    when a block is missing or has another size."""
    try:
        data = path.read_bytes()
        writes = [(_data_at(data, block_id), value) for block_id, value in console_ids(index).items()]
        with open(path, "r+b") as handle:
            for start, value in writes:
                handle.seek(start)
                handle.write(value)
    except OSError as exc:
        raise HostError(f"cannot patch the config file {path}: {exc.strerror or exc}") from exc


def _data_at(data: bytes, block_id: int) -> int:
    """Where the data of a console id block starts."""
    row, offset, size = _row(data, block_id)
    if size != CONSOLE_ID_BLOCKS[block_id]:
        raise HostError(f"the config file's block 0x{block_id:X} is {size} bytes, not {CONSOLE_ID_BLOCKS[block_id]}")
    return row + 4 if size <= IN_ROW_BYTES else offset
