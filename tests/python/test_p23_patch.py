"""Phase 23, rows A1 and A2 (docs/plans/phase-23.md section 5): the IPS and BPS patch readers. No emulator."""
from __future__ import annotations

import struct
import tracemalloc
import zlib

import pytest

from libazahar import _patch
from libazahar._patch import PatchError, apply_patch
from p23_patches import bps_edits, make_bps, make_ips

WRONG_FILE = "This patch was made for a different file (the checksum does not match)."
SOURCE = b"abcdefgh"


def refused(source: bytes, patch: bytes) -> str:
    with pytest.raises(PatchError) as info:
        apply_patch(source, patch, "fix.bps")
    return str(info.value)


def test_a1_ips_gives_the_bytes_written_out_by_hand() -> None:
    patch = (b"PATCH"
             b"\x00\x00\x01" b"\x00\x02" b"XY"                  # a plain record
             b"\x00\x00\x04" b"\x00\x00" b"\x00\x03" b"z"       # a run of 3
             b"\x45\x4f\x46" b"\x00\x02" b"hi"                  # offset 0x454F46 spells "EOF"; the output grows
             b"EOF")
    assert apply_patch(SOURCE, patch, "fix.ips") == b"aXYdzzzh" + bytes(0x454F46 - 8) + b"hi"
    assert apply_patch(SOURCE, b"PATCH" b"\x00\x00\x00" b"\x00\x01" b"A" b"EOF" b"\x00\x00\x03",
                       "fix.ips") == b"Abc"


def test_a1_bps_gives_the_bytes_written_out_by_hand() -> None:
    target = b"abXYfgh" + b"XYfgh" * 8 + b"bc"
    body = (b"BPS1" b"\x88" b"\xb1" b"\x82md"                   # 8 bytes in, 49 out, 2 bytes of metadata
            b"\x84"                                             # source read 2
            b"\x85XY"                                           # target read 2
            b"\x8a\x8a"                                         # source copy 3, forward 5
            b"\x1f\x80\x84"                                     # target copy 40 (a number of 2 bytes) from 2, over itself
            b"\x86\x8f")                                        # source copy 2, back 7
    body += struct.pack("<II", zlib.crc32(SOURCE), zlib.crc32(target))
    assert apply_patch(SOURCE, body + struct.pack("<I", zlib.crc32(body)), "fix.bps") == target


def test_a2_bad_patches_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    good = bps_edits(SOURCE, {2: b"XY"})
    assert apply_patch(SOURCE, good, "fix.bps") == b"abXYefgh"
    assert refused(b"abcdefg", good) == WRONG_FILE              # another size
    assert refused(b"abcdefgX", good) == WRONG_FILE             # the same size, other bytes

    # A BPS cut inside its literal bytes, then given a correct checksum of its own again; and a changed byte.
    one = make_bps(SOURCE, b"XYZW", [("target_read", b"XYZW")])
    cut = one[:-14] + one[-12:-4]
    assert "is damaged (data of 4 bytes at byte " in refused(SOURCE, cut + struct.pack("<I", zlib.crc32(cut)))
    flipped = bytearray(good)
    flipped[8] ^= 1
    assert "is damaged (wrong checksum of the patch at byte " in refused(SOURCE, bytes(flipped))
    wrong_output = make_bps(SOURCE, b"Q", [("target_read", b"R")])
    assert "is damaged (wrong checksum of the output at byte " in refused(SOURCE, wrong_output)

    # An IPS cut inside a record, inside a run, and before its end mark.
    ips = make_ips([(1, b"XY"), (4, (3, 0x7A))])
    for keep, record in ((11, 5), (18, 12), (len(ips) - 3, len(ips) - 3)):
        assert refused(SOURCE, ips[:keep]) == f"patch fix.bps is damaged (record at byte {record})"

    assert refused(SOURCE, b"nothing") == "patch fix.bps is neither an IPS nor a BPS file"
    monkeypatch.setattr(_patch, "MAX_BYTES", len(good) - 1)
    assert "the limit is" in refused(SOURCE, good)


def test_a2_lying_patches_are_refused_without_the_memory_they_ask_for() -> None:
    lies = [
        (make_bps(SOURCE, b"", [], claimed=1 << 60), f"claims {1 << 60} bytes"),
        (make_bps(SOURCE, b"", [], claimed=900 << 20), f"output ends after 0 of {900 << 20} bytes"),
        (make_bps(SOURCE, b"ab", [("source_copy", 1 << 40, 2)]), f"source copy at offset {1 << 40}"),
    ]
    for patch, what in lies:
        tracemalloc.start()
        try:
            text = refused(SOURCE, patch)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        assert what in text and "is damaged" in text
        assert peak < 1 << 20
