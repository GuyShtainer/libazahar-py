"""A 16-bit stereo PCM WAV file from a batch's audio. Pure: standard library only (numpy samples work too)."""
from __future__ import annotations

import struct
from array import array
import sys
from pathlib import Path
from typing import Any

__all__ = ["wav_bytes", "write_wav"]

HEADER_BYTES = 44


def _pcm(samples: Any) -> bytes:
    """Little-endian int16 interleaved bytes of ``samples``: a numpy ``(n, 2)`` array or an ``array('h')``."""
    if hasattr(samples, "astype"):
        return samples.astype("<i2").tobytes()
    data = bytearray(samples.tobytes())
    if sys.byteorder == "big":
        flipped = array("h", samples)
        flipped.byteswap()
        data = bytearray(flipped.tobytes())
    return bytes(data)


def wav_bytes(samples: Any, rate: int) -> bytes:
    """The whole WAV file: a 44-byte header (``data`` size counts only the samples) and the samples."""
    pcm = _pcm(samples)
    header = (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 2, rate, rate * 4, 4, 16)
              + b"data" + struct.pack("<I", len(pcm)))
    return header + pcm


def write_wav(path: Path, samples: Any, rate: int) -> int:
    """Write the WAV file to ``path``; returns the number of stereo frames in it."""
    data = wav_bytes(samples, rate)
    Path(path).write_bytes(data)
    return (len(data) - HEADER_BYTES) // 4
