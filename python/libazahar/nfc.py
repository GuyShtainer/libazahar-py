"""A made-up NFC tag file and its layout checker.

``make_test_tag`` builds a 540-byte plain tag file entirely from our own code: no real tag, no key, no signature maths.
``check_tag`` accepts only that plain layout and refuses an encrypted file by its layout alone; this project has no keys
and cannot decrypt anything. Pure Python: no emulator import.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from .errors import ArgumentError

__all__ = ["make_test_tag", "check_tag", "NfcState", "STATE_NAMES", "TAG_SIZE"]

TAG_SIZE = 540
STATE_NAMES = ("off", "ready", "searching", "found", "removed", "mounted", "partly_mounted")

# Field offsets of the 540-byte plain layout.
OFF_LOCK_BYTES = 0x000
OFF_STATIC_LOCK = 0x002
OFF_CONTAINER = 0x004
OFF_HMAC_DATA = 0x008
OFF_CONSTANT = 0x028
OFF_WRITE_COUNTER = 0x029
OFF_VERSION = 0x02B
OFF_SETTINGS = 0x02C
OFF_NAME = 0x038
OFF_OWNER = 0x04C
OFF_APP_ID64 = 0x0AC
OFF_APP_WRITE_COUNTER = 0x0B4
OFF_APP_AREA_ID = 0x0B6
OFF_REGISTER_BLOCK = 0x0BA
OFF_APP_AREA = 0x0DC
OFF_HMAC_TAG = 0x1B4
OFF_UID = 0x1D4
OFF_NINTENDO_ID = 0x1DB
OFF_MODEL = 0x1DC
OFF_SALT = 0x1E8
OFF_DYNAMIC_LOCK = 0x208
OFF_CFG0 = 0x20C
OFF_CFG1 = 0x210
OFF_PASSWORD = 0x214

APP_AREA_SIZE = 0xD8
NAME_UNITS = 10

# (offset, size) of every field in order; they must tile the file exactly.
_FIELDS = ((OFF_LOCK_BYTES, 2), (OFF_STATIC_LOCK, 2), (OFF_CONTAINER, 4), (OFF_HMAC_DATA, 32), (OFF_CONSTANT, 1),
           (OFF_WRITE_COUNTER, 2), (OFF_VERSION, 1), (OFF_SETTINGS, 0x20), (OFF_OWNER, 0x60), (OFF_APP_ID64, 8),
           (OFF_APP_WRITE_COUNTER, 2), (OFF_APP_AREA_ID, 4), (OFF_REGISTER_BLOCK, 0x22), (OFF_APP_AREA, APP_AREA_SIZE),
           (OFF_HMAC_TAG, 32), (OFF_UID, 7), (OFF_NINTENDO_ID, 1), (OFF_MODEL, 12), (OFF_SALT, 32),
           (OFF_DYNAMIC_LOCK, 4), (OFF_CFG0, 4), (OFF_CFG1, 4), (OFF_PASSWORD, 8))


def _check_layout() -> None:
    pos = 0
    for off, size in _FIELDS:
        if off != pos:
            raise AssertionError(f"nfc layout gap at 0x{pos:X}")
        pos += size
    if pos != TAG_SIZE:
        raise AssertionError(f"nfc layout adds up to {pos}, not {TAG_SIZE}")


_check_layout()

_STATIC_LOCK = 0xE00F
_CONTAINER = 0xEEFF10F1
_DYNAMIC_LOCK = 0x000F0001
_CFG0 = 0x04000000
_CFG1 = 0x0000005F
_TAG_TYPE = 2
_CONSTANT = 0xA5
# These three bytes are ours, chosen for this project's made-up tags.
_UID0 = 0x4C
_UID1 = 0x5A
_NINTENDO_ID = 0xA7
_DATE_2000_01_01 = (0 << 9) | (1 << 5) | 1

_SIZE_TEXT = "a tag file is 540 bytes, this has {}"
_LAYOUT_TEXT = "not a plain (unencrypted) tag file; this project has no keys and cannot decrypt one"


@dataclass(frozen=True)
class NfcState:
    """The NFC service state: its name from ``STATE_NAMES`` and whether a tag is on the reader."""
    state: str
    tag_on: bool


def make_test_tag(path: Union[str, Path, None] = None, *, serial: int = 1, name: str = "lazpy",
                  character_id: int = 0xFEED, app_id: Optional[int] = None, app_data: bytes = b"") -> bytes:
    """Build a made-up 540-byte plain tag; the same input gives the same bytes. With ``path`` also write it there.

    ``serial`` 0..0xFFFFFFFF, ``name`` 1..10 UTF-16 units, ``character_id`` 0..0xFFFF (a test value), ``app_id``
    1..0xFFFFFFFF, ``app_data`` up to 0xD8 bytes and only with ``app_id``. A bad value is an ``ArgumentError``,
    raised before anything is written.
    """
    if not isinstance(serial, int) or isinstance(serial, bool) or not 0 <= serial <= 0xFFFFFFFF:
        raise ArgumentError(f"serial {serial!r} is out of range, it must be 0..0xFFFFFFFF")
    if not isinstance(character_id, int) or isinstance(character_id, bool) or not 0 <= character_id <= 0xFFFF:
        raise ArgumentError(f"character_id {character_id!r} is out of range, it must be 0..0xFFFF")
    if not isinstance(name, str):
        raise ArgumentError(f"name {name!r} must be text of 1..10 UTF-16 units")
    try:
        name_bytes = name.encode("utf-16-be")
    except UnicodeEncodeError:
        raise ArgumentError(f"name {name!r} cannot be encoded as UTF-16") from None
    if not 1 <= len(name_bytes) // 2 <= NAME_UNITS:
        raise ArgumentError(f"name {name!r} has {len(name_bytes) // 2} UTF-16 units, it must have 1..{NAME_UNITS}")
    if app_id is not None and (not isinstance(app_id, int) or isinstance(app_id, bool)
                               or not 1 <= app_id <= 0xFFFFFFFF):
        raise ArgumentError(f"app_id {app_id!r} is out of range, it must be 1..0xFFFFFFFF")
    app_data = bytes(app_data)
    if len(app_data) > APP_AREA_SIZE:
        raise ArgumentError(f"app_data has {len(app_data)} bytes, the limit is {APP_AREA_SIZE}")
    if app_data and app_id is None:
        raise ArgumentError("app_data needs an app_id; none was given")

    buf = bytearray(TAG_SIZE)
    uid = bytearray(7)
    uid[0], uid[1] = _UID0, _UID1
    uid[2] = (serial >> 24) & 0xFF
    uid[3] = 0x88 ^ uid[0] ^ uid[1] ^ uid[2]
    uid[4], uid[5], uid[6] = serial & 0xFF, (serial >> 8) & 0xFF, (serial >> 16) & 0xFF
    buf[OFF_UID:OFF_UID + 7] = uid
    buf[OFF_NINTENDO_ID] = _NINTENDO_ID
    buf[OFF_LOCK_BYTES] = uid[4] ^ uid[5] ^ uid[6] ^ _NINTENDO_ID
    struct.pack_into("<H", buf, OFF_STATIC_LOCK, _STATIC_LOCK)
    struct.pack_into("<I", buf, OFF_CONTAINER, _CONTAINER)
    buf[OFF_CONSTANT] = _CONSTANT
    flags = 1 << 4
    if app_id is not None:
        flags |= 1 << 5
    buf[OFF_SETTINGS] = flags
    struct.pack_into(">HH", buf, OFF_SETTINGS + 4, _DATE_2000_01_01, _DATE_2000_01_01)
    buf[OFF_NAME:OFF_NAME + len(name_bytes)] = name_bytes
    if app_id is not None:
        struct.pack_into(">I", buf, OFF_APP_AREA_ID, app_id)
        buf[OFF_APP_AREA:OFF_APP_AREA + len(app_data)] = app_data
    struct.pack_into("<H", buf, OFF_MODEL, character_id)
    buf[OFF_MODEL + 7] = _TAG_TYPE
    struct.pack_into("<I", buf, OFF_DYNAMIC_LOCK, _DYNAMIC_LOCK)
    struct.pack_into("<II", buf, OFF_CFG0, _CFG0, _CFG1)
    out = bytes(buf)
    if path is not None:
        Path(path).write_bytes(out)
    return out


def check_tag(data: bytes) -> bytes:
    """Return ``bytes(data)`` if it is a 540-byte plain tag file, else raise ``ArgumentError``.

    No padding, no cutting, and no decryption: an encrypted file is refused by its layout.
    """
    data = bytes(data)
    if len(data) != TAG_SIZE:
        raise ArgumentError(_SIZE_TEXT.format(len(data)))
    uid = data[OFF_UID:OFF_UID + 7]
    ok = (
        (0x88 ^ uid[0] ^ uid[1] ^ uid[2]) == uid[3]
        and data[OFF_LOCK_BYTES] == (uid[4] ^ uid[5] ^ uid[6] ^ data[OFF_NINTENDO_ID])
        and struct.unpack_from("<H", data, OFF_STATIC_LOCK)[0] == _STATIC_LOCK
        and struct.unpack_from("<I", data, OFF_CONTAINER)[0] == _CONTAINER
        and data[OFF_MODEL + 7] == _TAG_TYPE
        and (struct.unpack_from("<I", data, OFF_DYNAMIC_LOCK)[0] & 0xFFFFFF) == _DYNAMIC_LOCK & 0xFFFFFF
        and struct.unpack_from("<I", data, OFF_CFG0)[0] == _CFG0
        and struct.unpack_from("<I", data, OFF_CFG1)[0] == _CFG1
    )
    if not ok:
        raise ArgumentError(_LAYOUT_TEXT)
    return data
