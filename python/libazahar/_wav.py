"""WAV files, both ways. Writer: a 16-bit stereo PCM WAV file from a batch's audio. Reader (``read_wav_48k_mono``): any
PCM WAV turned into the microphone feed the host wants. Pure: standard library only (numpy samples work too)."""
from __future__ import annotations

import struct
from array import array
import sys
from pathlib import Path
from typing import Any, Union

from ._paths import write_whole
from .errors import ArgumentError

__all__ = ["wav_bytes", "write_wav", "read_wav_48k_mono", "MIC_MAX_BYTES", "MIC_RATE"]

HEADER_BYTES = 44
MIC_RATE = 48000
MIC_MAX_BYTES = 8 * 1024 * 1024            # AZH_MIC_MAX_BYTES in host/azhost.h: 87 s of 48 kHz mono s16le
MAX_WAV_FILE_BYTES = 96 * 1024 * 1024      # a bigger input file is refused before it is read
MIN_RATE, MAX_RATE = 8000, 192000
FORMAT_PCM, FORMAT_EXTENSIBLE = 1, 0xFFFE
BLOCK = 1 << 16                            # output samples made per block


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
    """Write the WAV file to ``path``, whole or not at all; returns the number of stereo frames in it."""
    data = wav_bytes(samples, rate)
    write_whole(Path(path), data)
    return (len(data) - HEADER_BYTES) // 4


def _parse_fmt(body: bytes) -> "tuple[int, int, int]":
    """``(channels, rate, bits)`` of a PCM ``fmt `` chunk; ArgumentError for anything but 8 or 16 bit integer PCM."""
    if len(body) < 16:
        raise ArgumentError("WAV: the fmt chunk is shorter than 16 bytes")
    tag, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", body)
    if tag == FORMAT_EXTENSIBLE:
        if len(body) < 40:
            raise ArgumentError("WAV: the EXTENSIBLE fmt chunk is shorter than 40 bytes")
        (sub_tag,) = struct.unpack_from("<H", body, 24)       # the first two bytes of the subformat GUID
        if sub_tag != FORMAT_PCM:
            raise ArgumentError(f"WAV: EXTENSIBLE subformat {sub_tag} is not integer PCM")
    elif tag != FORMAT_PCM:
        raise ArgumentError(f"WAV: format {tag} is not integer PCM (float and compressed files are not read)")
    if bits not in (8, 16):
        raise ArgumentError(f"WAV: {bits}-bit samples are not read (only 8 and 16 bit)")
    if channels not in (1, 2):
        raise ArgumentError(f"WAV: {channels} channels are not read (only mono and stereo)")
    if not MIN_RATE <= rate <= MAX_RATE:
        raise ArgumentError(f"WAV: sample rate {rate} Hz is outside {MIN_RATE}..{MAX_RATE}")
    return channels, rate, bits


def _chunks(data: bytes) -> "tuple[bytes, bytes]":
    """``(fmt body, data body)`` of a RIFF/WAVE file. A data size that runs past the end of the file is cut to it."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ArgumentError("WAV: not a RIFF/WAVE file")
    fmt = pcm = None
    pos = 12
    while pos + 8 <= len(data) and pcm is None:
        name = data[pos:pos + 4]
        (size,) = struct.unpack_from("<I", data, pos + 4)
        body = data[pos + 8:pos + 8 + size]
        if name == b"fmt " and fmt is None:
            fmt = body
        elif name == b"data":
            pcm = body
        pos += 8 + size + (size & 1)
    if fmt is None:
        raise ArgumentError("WAV: no fmt chunk")
    if pcm is None:
        raise ArgumentError("WAV: no data chunk")
    return fmt, pcm


_RECENTRE_8 = bytes(value ^ 0x80 for value in range(256))      # unsigned 8-bit -> two's complement, as one table


def _mono_block(pcm: "memoryview", channels: int, bits: int, start: int, stop: int) -> "array[int]":
    """Input frames ``start`` to ``stop`` of ``pcm`` as one signed 16-bit channel: 8-bit is unsigned and re-centred
    (``(byte - 128) << 8``), stereo is averaged (``(left + right) >> 1``). Only that slice is decoded."""
    width = bits // 8
    raw = pcm[start * channels * width:stop * channels * width]
    wide = array("h")
    if bits == 8:
        buf = bytearray(2 * len(raw))
        buf[1::2] = bytes(raw).translate(_RECENTRE_8)          # low byte 0, high byte the re-centred sample
        wide.frombytes(bytes(buf))
    else:
        wide.frombytes(bytes(raw))
    if sys.byteorder == "big":
        wide.byteswap()
    if channels == 1:
        return wide
    return array("h", [(left + right) >> 1 for left, right in zip(wide[0::2], wide[1::2])])


def _out_count(frames: int, rate: int) -> int:
    """Samples at 48000 Hz for ``frames`` input samples: ``ceil((frames - 1) * 48000 / rate) + 1``, so the last input
    sample is always the last output sample."""
    return ((frames - 1) * MIC_RATE + rate - 1) // rate + 1


def _convert(pcm: bytes, channels: int, bits: int, rate: int, frames: int) -> "array[int]":
    """The 48000 Hz mono feed, made block by block: each block of ``BLOCK`` output samples decodes only the input
    frames it reads (one more than it spans, the interpolation neighbour), so no whole-file list ever exists. Linear
    resample in exact integer arithmetic (the same bytes on every machine); the last output sample is the last input
    sample, so no tail is lost."""
    view = memoryview(pcm)
    last = frames - 1
    out_count = _out_count(frames, rate)
    out = array("h")
    for start in range(0, out_count, BLOCK):
        stop = min(start + BLOCK, out_count)
        if rate == MIC_RATE:
            out.extend(_mono_block(view, channels, bits, start, stop))
            continue
        low_in = min(start * rate // MIC_RATE, last)
        high_in = min((stop - 1) * rate // MIC_RATE + 1, last)
        mono = _mono_block(view, channels, bits, low_in, high_in + 1)
        block = []
        for i in range(start, stop):
            index, frac = divmod(i * rate, MIC_RATE)
            if index >= last:
                block.append(mono[last - low_in])
            else:
                low = mono[index - low_in]
                block.append(low + (mono[index + 1 - low_in] - low) * frac // MIC_RATE)
        out.extend(block)
    return out


def read_wav_48k_mono(source: Union[str, Path, bytes]) -> bytes:
    """The microphone feed for a WAV: little-endian signed 16-bit mono samples at 48000 Hz. ``source`` is a path or the
    file's bytes. Reads integer PCM (also WAVE_FORMAT_EXTENSIBLE with the PCM subformat), 8-bit (unsigned) or 16-bit,
    mono or stereo (the channels are averaged), 8000-192000 Hz. Raises ArgumentError for anything else, for a file
    without samples, an unreadable file, and for audio over ``MIC_MAX_BYTES`` (8 MiB, 87 s) after the resample."""
    if isinstance(source, (bytes, bytearray)):
        data = bytes(source)
    else:
        path = Path(source)
        try:
            if path.stat().st_size > MAX_WAV_FILE_BYTES:
                raise ArgumentError(f"WAV {path}: the file is over {MAX_WAV_FILE_BYTES} bytes")
            data = path.read_bytes()
        except OSError as exc:
            raise ArgumentError(f"WAV {path}: cannot read it: {exc.strerror or exc}") from exc
    fmt, pcm = _chunks(data)
    channels, rate, bits = _parse_fmt(fmt)
    frames = len(pcm) // (channels * bits // 8)
    if frames == 0:
        raise ArgumentError("WAV: the file holds no audio samples")
    if _out_count(frames, rate) * 2 > MIC_MAX_BYTES:      # before any decoding: a huge file costs nothing
        raise ArgumentError(f"WAV: {_out_count(frames, rate) * 2} bytes of 48 kHz audio are over the "
                            f"{MIC_MAX_BYTES} byte (87 s) limit")
    out = _convert(pcm, channels, bits, rate, frames)
    if sys.byteorder == "big":
        out = array("h", out)
        out.byteswap()
    return out.tobytes()
