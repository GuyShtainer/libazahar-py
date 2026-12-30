"""Which console an emulator is, Old 3DS or New 3DS, and which one made a state (docs/plans/phase-49.md part 1).
Standard library only, and no import of the emulator."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Sequence, Tuple, Union

from .errors import ArgumentError, StateError

__all__ = ["MODELS", "OPTION", "VALUES", "NAMES", "CRASH_HINT", "NEW_STATE_BYTES", "of_pairs", "state_model",
           "raw_model", "check", "TIMES", "TIMES_HELP", "times_key", "times_of"]

MODELS = ("old", "new")
TIMES = ("sd", "calls", "cpu")                           # what times= can name: "sd" core lazpy.11, the others lazpy.12
TIMES_HELP = f"one or more of {', '.join(TIMES)}, joined by ',' (no space)"
OPTION = "citra_is_new_3ds"
VALUES = {"old": "Old 3DS", "new": "New 3DS"}
NAMES = {"old": "an Old 3DS", "new": "a New 3DS"}
CRASH_HINT = ("On the Old 3DS model, with a core before lazpy.9, this can be an app that starts a thread on core 2 or 3, "
              "which only a New 3DS has.")
# A New 3DS state always holds four memories whole, so its unpacked size is at least their sum:
# 268,435,456 main + 6,291,456 video + 4,194,304 New extra + 524,288 DSP memory.
NEW_STATE_BYTES = 279_445_504

_STATE_MAGIC, _ZSTD_MAGIC = b"CST\x1b", b"\x28\xb5\x2f\xfd"
_STATE_HEAD = 256                   # the core's own header; one zstd frame follows it
_RAW_HEAD = 104                     # what a raw state has in front of the core's bytes (host/azh_pure.h)
_PEEK = _STATE_HEAD + 18            # the longest zstd frame header is 18 bytes


def times_key(name: str) -> str:
    """The core's boot option of one name of TIMES (the word `calls` is the option `call_times`)."""
    return f"citra_lazpy_{'call' if name == 'calls' else name}_times"


def times_of(value: object) -> Tuple[str, ...]:
    """The names of a ``times=`` value, in the order of TIMES; None is none of them. ArgumentError for anything else."""
    if value is None:
        return ()
    names = value.split(",") if isinstance(value, str) else []
    if not names or len(set(names)) < len(names) or not set(names) <= set(TIMES):
        raise ArgumentError(f"times must be {TIMES_HELP}, or None, not {value!r}")
    return tuple(name for name in TIMES if name in names)


def of_pairs(pairs: Sequence[Tuple[str, str]]) -> Optional[str]:
    """The console that the core option ``pairs`` give (the last one of the name wins; none of the name is New), or
    None for a value that is neither of the two texts: the host refuses it itself."""
    value = dict(pairs).get(OPTION, VALUES["new"])
    return next((model for model, text in VALUES.items() if text == value), None)


def _size(frame: bytes) -> Optional[int]:
    """The unpacked size that the header of the zstd ``frame`` holds, or None."""
    if len(frame) < 5 or frame[:4] != _ZSTD_MAGIC:
        return None
    descriptor = frame[4]
    single = bool(descriptor & 0x20)
    length = (1 if single else 0, 2, 4, 8)[descriptor >> 6]
    if not length or descriptor & 0x08:                 # no size in the header, or the reserved bit
        return None
    start = 5 + (0 if single else 1) + (0, 1, 2, 4)[descriptor & 3]     # window byte, dictionary id
    field = frame[start:start + length]
    if len(field) != length:
        return None
    return int.from_bytes(field, "little") + (256 if length == 2 else 0)


def _of_state(head: bytes) -> Optional[str]:
    """``"old"``, ``"new"`` or None for the first bytes of a core's state."""
    if head[:4] != _STATE_MAGIC:
        return None
    size = _size(head[_STATE_HEAD:])
    if size is None:
        return None
    return "new" if size >= NEW_STATE_BYTES else "old"


def state_model(path: Union[str, "os.PathLike[str]"]) -> Optional[str]:
    """The console that made the state file at ``path``: ``"old"``, ``"new"``, or None when the file cannot be read or
    does not say. It reads the headers only and never raises."""
    try:
        with open(Path(path), "rb") as handle:
            return _of_state(handle.read(_PEEK))
    except (OSError, TypeError, ValueError):
        return None


def raw_model(data: Union[bytes, bytearray, memoryview]) -> Optional[str]:
    """As :func:`state_model`, for the bytes of ``save_raw_state``."""
    try:
        head = bytes(memoryview(data).cast("B")[_RAW_HEAD:_RAW_HEAD + _PEEK])
    except (TypeError, ValueError):
        return None
    return _of_state(head)


def check(found: Optional[str], model: Optional[str]) -> None:
    """StateError when the state's console ``found`` and the emulator's ``model`` are both known and differ."""
    if found is None or model is None or found == model:
        return
    raise StateError(f"this state is from {NAMES[found]}, this emulator is {NAMES[model]}: open it in a new "
                     f"Emulator(state=...) without model= and without {OPTION} in options=")
