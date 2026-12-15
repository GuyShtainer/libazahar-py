"""Lane p12-fix (laz-1200 S4), no emulator: the block-wise WAV decode gives the same bytes as the whole-file path it
replaced. ``_reference`` is the old whole-file code, kept here for the comparison only."""
import random
import struct
import sys
from array import array

import pytest

from libazahar import _wav
from libazahar._wav import MIC_RATE, read_wav_48k_mono


def _reference(data: bytes) -> bytes:
    fmt, pcm = _wav._chunks(data)
    channels, rate, bits = _wav._parse_fmt(fmt)
    frame = channels * bits // 8
    pcm = pcm[: len(pcm) // frame * frame]
    if bits == 8:
        wide = array("h", [(byte - 128) << 8 for byte in pcm])
    else:
        wide = array("h")
        wide.frombytes(pcm)
        if sys.byteorder == "big":
            wide.byteswap()
    mono = wide if channels == 1 else array("h", [(a + b) >> 1 for a, b in zip(wide[0::2], wide[1::2])])
    if rate == MIC_RATE:
        out = mono
    else:
        last = len(mono) - 1
        out = array("h")
        for i in range(_wav._out_count(len(mono), rate)):
            index, frac = divmod(i * rate, MIC_RATE)
            if index >= last:
                out.append(mono[last])
            else:
                low = mono[index]
                out.append(low + (mono[index + 1] - low) * frac // MIC_RATE)
    if sys.byteorder == "big":
        out = array("h", out)
        out.byteswap()
    return out.tobytes()


def make(rng, frames, channels, bits, rate, extra=0):
    width = channels * bits // 8
    body = bytes(rng.randrange(256) for _ in range(frames * width + extra))
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * width, width, bits)
    chunks = b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(body)) + body
    if len(body) & 1:
        chunks += b"\0"
    return b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks


@pytest.mark.parametrize("block", [7, 64, 1000])
@pytest.mark.parametrize("bits", [8, 16])
@pytest.mark.parametrize("channels", [1, 2])
@pytest.mark.parametrize("rate", [8000, 44100, 48000, 96000, 192000])
def test_blocks_equal_whole_file(monkeypatch, block, bits, channels, rate):
    monkeypatch.setattr(_wav, "BLOCK", block)
    rng = random.Random(rate * 31 + bits + channels + block)
    for frames, extra in ((1, 0), (2, 0), (block - 1, 0), (block, 1), (block + 1, 0), (3 * block + 5, 1), (1999, 0)):
        data = make(rng, frames, channels, bits, rate, extra)      # extra: a half frame at the end, dropped as before
        assert read_wav_48k_mono(data) == _reference(data), (frames, extra)


def test_default_block_size_seam():
    rng = random.Random(5)
    for rate, frames in ((44100, 65536 * 2), (48000, 65536 + 1), (96000, 140001)):
        data = make(rng, frames, 2, 16, rate)
        assert read_wav_48k_mono(data) == _reference(data)
    data = make(rng, 80000, 1, 8, 8000)
    assert read_wav_48k_mono(data) == _reference(data)
