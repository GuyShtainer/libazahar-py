"""libazahar._picture_in: read a user's picture (PNG path, array, tuple) and name the cameras. Fast, no emulator."""
from __future__ import annotations

import random
import struct
import tracemalloc
import zlib
from pathlib import Path
from typing import List, Optional

import pytest

from libazahar import ArgumentError
from libazahar._picture_in import WHICH, camera_ids, load_picture

SIG = b"\x89PNG\r\n\x1a\n"


def chunk(kind: bytes, body: bytes, crc: Optional[int] = None) -> bytes:
    crc = zlib.crc32(kind + body) if crc is None else crc
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", crc)


def paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def filter_row(kind: int, row: bytes, prev: bytes, bpp: int) -> bytes:
    """The encoder side of each PNG filter, written from the spec, so the reader is checked against it."""
    out = bytearray()
    for i, x in enumerate(row):
        a = row[i - bpp] if i >= bpp else 0
        b = prev[i]
        c = prev[i - bpp] if i >= bpp else 0
        guess = (0, a, b, (a + b) // 2, paeth(a, b, c))[kind]
        out.append((x - guess) & 255)
    return bytes(out)


def png(width: int, height: int, rows: List[bytes], *, colour: int = 2, filters=(0,), depth: int = 8,
        interlace: int = 0, idat_parts: int = 1, palette: Optional[bytes] = None, raw: Optional[bytes] = None,
        bad_crc: bool = False) -> bytes:
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    if raw is None:
        prev = bytes(width * bpp)
        lines = []
        for y, row in enumerate(rows):
            kind = filters[y % len(filters)]
            lines.append(bytes([kind]) + filter_row(kind, row, prev, bpp))
            prev = row
        raw = b"".join(lines)
    packed = zlib.compress(raw, 6)
    size = -(-len(packed) // idat_parts)
    idats = b"".join(chunk(b"IDAT", packed[i:i + size]) for i in range(0, len(packed), size))
    header = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, interlace),
                   0 if bad_crc else None)
    plte = chunk(b"PLTE", palette) if palette is not None else b""
    return SIG + header + plte + idats + chunk(b"IEND", b"")


def rgb_rows(width: int, height: int, seed: int = 1) -> List[bytes]:
    rng = random.Random(seed)
    return [bytes(rng.randrange(256) for _ in range(width * 3)) for _ in range(height)]


def save(tmp_path: Path, data: bytes, name: str = "room.png") -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("kind", [0, 1, 2, 3, 4])
def test_each_filter_alone_gives_the_exact_pixels(tmp_path: Path, kind: int) -> None:
    rows = rgb_rows(9, 6, seed=kind)       # random bytes: sums wrap past 255 in every filter
    assert load_picture(save(tmp_path, png(9, 6, rows, filters=(kind,)))) == (9, 6, b"".join(rows))


def test_all_five_filters_in_one_picture_and_str_path(tmp_path: Path) -> None:
    rows = rgb_rows(11, 10, seed=7)
    path = save(tmp_path, png(11, 10, rows, filters=(0, 1, 2, 3, 4)))
    assert load_picture(str(path)) == (11, 10, b"".join(rows))


def test_two_idats_split_in_mid_row(tmp_path: Path) -> None:
    rows = rgb_rows(20, 8, seed=3)
    assert load_picture(save(tmp_path, png(20, 8, rows, filters=(4, 3), idat_parts=2)))[2] == b"".join(rows)


def test_palette_picture(tmp_path: Path) -> None:
    palette = bytes([10, 20, 30, 200, 100, 50, 255, 0, 1])
    rows = [bytes([0, 1, 2, 1]), bytes([2, 2, 0, 1])]
    data = png(4, 2, rows, colour=3, palette=palette, filters=(1, 4))
    want = b"".join(palette[i * 3:i * 3 + 3] for row in rows for i in row)
    assert load_picture(save(tmp_path, data)) == (4, 2, want)


def test_grey_and_grey_alpha_and_rgba(tmp_path: Path) -> None:
    grey = [bytes([0, 128, 255]), bytes([5, 6, 7])]
    assert load_picture(save(tmp_path, png(3, 2, grey, colour=0, filters=(4,))))[2] == \
        b"".join(bytes([v] * 3) for row in grey for v in row)
    ga = [bytes([10, 99, 20, 0, 30, 255])]
    assert load_picture(save(tmp_path, png(3, 1, ga, colour=4, filters=(3,))))[2] == bytes([10] * 3 + [20] * 3 + [30] * 3)
    rgba = [bytes([1, 2, 3, 4, 5, 6, 7, 8]), bytes([9, 10, 11, 12, 13, 14, 15, 0])]
    assert load_picture(save(tmp_path, png(2, 2, rgba, colour=6, filters=(2,)))) == \
        (2, 2, bytes([1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15]))


def test_one_pixel(tmp_path: Path) -> None:
    assert load_picture(save(tmp_path, png(1, 1, [bytes([7, 8, 9])], filters=(4,)))) == (1, 1, bytes([7, 8, 9]))


def test_array_with_three_and_four_channels() -> None:
    np = pytest.importorskip("numpy")
    a3 = np.arange(2 * 3 * 3, dtype=np.uint8).reshape(2, 3, 3)
    assert load_picture(a3) == (3, 2, a3.tobytes())
    a4 = np.arange(2 * 3 * 4, dtype=np.uint8).reshape(2, 3, 4)
    assert load_picture(a4) == (3, 2, a4[:, :, :3].tobytes())


def test_tuple() -> None:
    assert load_picture((2, 1, bytes(range(6)))) == (2, 1, bytes(range(6)))


def test_which_names() -> None:
    assert camera_ids("all") == (0, 1, 2)
    assert camera_ids("outer") == (0, 2)
    assert camera_ids("outer_right") == (0,)
    assert camera_ids("inner") == (1,)
    assert camera_ids("outer_left") == (2,)
    with pytest.raises(ArgumentError, match="unknown camera 'front'.*all, outer, outer_right, outer_left, inner"):
        camera_ids("front")


# ---- refusals ----
def refused(source, text: str) -> None:
    with pytest.raises(ArgumentError, match=text):
        load_picture(source)


def test_sixteen_bit(tmp_path: Path) -> None:
    refused(save(tmp_path, png(1, 1, [b""], depth=16, raw=b"\x00" * 7)), r"room\.png is a 16-bit PNG: save it as 8-bit")


def test_interlaced(tmp_path: Path) -> None:
    refused(save(tmp_path, png(1, 1, [bytes(3)], interlace=1)), r"room\.png is an interlaced PNG")


def test_cut_short(tmp_path: Path) -> None:
    refused(save(tmp_path, png(4, 4, [], raw=b"\x00" * 20)), r"room\.png is cut short")


def test_three_thousand_wide(tmp_path: Path) -> None:
    refused(save(tmp_path, png(3000, 1, [], raw=b"\x00")), r"room\.png is 3000x1: each side must be 1 to 2048")
    refused((3000, 1, bytes(9000)), r"picture tuple is 3000x1")


def test_zero_side(tmp_path: Path) -> None:
    refused(save(tmp_path, png(0, 5, [], raw=b"")), r"is 0x5")


def test_broken_crc(tmp_path: Path) -> None:
    refused(save(tmp_path, png(1, 1, [bytes(3)], bad_crc=True)), r"room\.png: .*bad CRC in the IHDR chunk")


def test_palette_index_past_the_end(tmp_path: Path) -> None:
    data = png(2, 1, [bytes([0, 5])], colour=3, palette=bytes(6))
    refused(save(tmp_path, data), r"room\.png has a palette index 5 but the palette has 2 colours")


def test_palette_missing(tmp_path: Path) -> None:
    refused(save(tmp_path, png(1, 1, [bytes([0])], colour=3)), r"room\.png is a palette PNG with no usable palette")


def test_unknown_colour_type_and_filter(tmp_path: Path) -> None:
    header = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 5, 0, 0, 0))
    refused(save(tmp_path, SIG + header + chunk(b"IDAT", zlib.compress(b"\x00\x00")) + chunk(b"IEND", b"")),
            r"PNG colour type 5, which is unknown")
    refused(save(tmp_path, png(1, 1, [], raw=b"\x07\x00\x00\x00")), r"row filter 7, which does not exist")


def test_not_a_png_and_missing_file(tmp_path: Path) -> None:
    refused(save(tmp_path, b"GIF89a....", "room.gif"), r"room\.gif is not a PNG")
    refused(tmp_path / "nothing.png", r"cannot read the picture .*nothing\.png")


def test_a_small_png_that_unpacks_huge_is_refused_without_the_memory(tmp_path: Path) -> None:
    bomb = zlib.compress(bytes(64 * 1024 * 1024), 9)
    assert len(bomb) < 1024 * 1024
    header = chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
    path = save(tmp_path, SIG + header + chunk(b"IDAT", bomb) + chunk(b"IEND", b""))
    tracemalloc.start()
    try:
        refused(path, r"room\.png has more pixel data than its header says")
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 10 * 1024 * 1024, peak


def test_float_array_and_wrong_shape() -> None:
    np = pytest.importorskip("numpy")
    refused(np.zeros((2, 2, 3), dtype=np.float32), r"picture array has dtype float32")
    refused(np.zeros((2, 2), dtype=np.uint8), r"picture array has shape \(2, 2\)")
    refused(np.zeros((2, 2, 2), dtype=np.uint8), r"shape \(2, 2, 2\)")


def test_tuple_with_one_byte_missing_and_other_types() -> None:
    refused((2, 2, bytes(11)), r"picture tuple is 2x2 so it needs 12 bytes of RGB, it has 11")
    refused(42, r"must be a PNG path")


def test_a_path_with_a_nul_character() -> None:
    refused("a\0b.png", r"cannot read the picture 'a\\x00b\.png'.*check the path")
