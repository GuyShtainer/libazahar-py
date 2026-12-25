"""Phase 26 rows U1 to U3: texture formats, the sheet, depth values. Pure Python, no core.

Texel places are worked out by hand: inside a tile the index interleaves x0 y0 x1 y1 x2 y2, so (0,0) is 0, (1,0) is 1,
(3,5) is 0b100111 = 39, and (13,2) is in the second tile: 64 + 0b011001 = 89.
"""
from __future__ import annotations

from array import array
from types import SimpleNamespace

import pytest

from libazahar import _controls, _sheet, _textures, images
from libazahar.errors import ArgumentError, StateError

_PLACES = ((0, 0, 0), (1, 0, 1), (3, 5, 39), (13, 2, 89))          # (x, y, index in memory) of a 16x8 texture


def _pixel(rgba: bytes, width: int, x: int, y: int) -> tuple:
    return tuple(rgba[(y * width + x) * 4:(y * width + x) * 4 + 4])


def _le(word: int) -> bytes:
    return word.to_bytes(2, "little")


# name, format number, then for each of the four places (stored bytes, expected RGBA)
_PLAIN = (
    ("RGBA8", 0, [(bytes((0x44, 0x33, 0x22, 0x11)), (0x11, 0x22, 0x33, 0x44)),      # memory A, B, G, R
                  (bytes((1, 2, 3, 4)), (4, 3, 2, 1)),
                  (bytes((0, 0, 255, 9)), (9, 255, 0, 0)),
                  (bytes((255, 7, 0, 0)), (0, 0, 7, 255))]),
    ("RGB8", 1, [(bytes((0x33, 0x22, 0x11)), (0x11, 0x22, 0x33, 255)),              # memory B, G, R
                 (bytes((1, 2, 3)), (3, 2, 1, 255)),
                 (bytes((255, 0, 0)), (0, 0, 255, 255)),
                 (bytes((0, 0, 9)), (9, 0, 0, 255))]),
    ("RGB5A1", 2, [(_le(0xF801), (255, 0, 0, 255)),          # R 31, A 1
                   (_le(16 << 6), (0, 132, 0, 0)),           # G 16 -> 128 | 4
                   (_le(3 << 1 | 1), (0, 0, 24, 255)),       # B 3 -> 24 | 0
                   (_le(1 << 11 | 2 << 6 | 4 << 1), (8, 16, 33, 0))]),
    ("RGB565", 3, [(_le(0xF800), (255, 0, 0, 255)),
                   (_le(32 << 5), (0, 130, 0, 255)),         # G 32 -> 128 | 2
                   (_le(3), (0, 0, 24, 255)),
                   (_le(1 << 11 | 1 << 5 | 1), (8, 4, 8, 255))]),
    ("RGBA4", 4, [(_le(0x1234), (17, 34, 51, 68)), (_le(0xF000), (255, 0, 0, 0)),
                  (_le(0x0A0F), (0, 170, 0, 255)), (_le(0x00C5), (0, 0, 204, 85))]),
    ("IA8", 5, [(bytes((16, 128)), (128, 128, 128, 16)), (bytes((255, 1)), (1, 1, 1, 255)),     # memory alpha, int.
                (bytes((0, 200)), (200, 200, 200, 0)), (bytes((5, 6)), (6, 6, 6, 5))]),
    ("RG8", 6, [(bytes((16, 128)), (128, 16, 0, 255)), (bytes((255, 1)), (1, 255, 0, 255)),     # memory G, R
                (bytes((0, 200)), (200, 0, 0, 255)), (bytes((5, 6)), (6, 5, 0, 255))]),
    ("I8", 7, [(bytes((v,)), (v, v, v, 255)) for v in (10, 20, 30, 40)]),
    ("A8", 8, [(bytes((v,)), (0, 0, 0, v)) for v in (10, 20, 30, 40)]),
    ("IA4", 9, [(b"\xa5", (170, 170, 170, 85)), (b"\x0f", (0, 0, 0, 255)),                       # high nibble int.
                (b"\xf0", (255, 255, 255, 0)), (b"\x12", (17, 17, 17, 34))]),
)


@pytest.mark.parametrize("name,number,texels", _PLAIN, ids=[row[0] for row in _PLAIN])
def test_u1_plain_formats(name, number, texels):
    step = len(texels[0][0])
    data = bytearray(128 * step)
    for (_, _, index), (stored, _) in zip(_PLACES, texels):
        data[index * step:(index + 1) * step] = stored
    assert _textures.size_of(16, 8, 16, name, 0) == len(data)
    rgba = _textures.decode(bytes(data), 16, 8, 16, number, 0)
    assert [_pixel(rgba, 16, x, y) for x, y, _ in _PLACES] == [expected for _, expected in texels]


@pytest.mark.parametrize("name", ["I4", "A4"])
def test_u1_nibble_formats(name):
    data = bytearray(64)
    data[0] = 0x21          # texel 0 is the low nibble (1), texel 1 the high one (2)
    data[19] = 0x90         # texel 39 = 2 * 19 + 1: high nibble
    data[44] = 0x70         # texel 89 = 2 * 44 + 1: high nibble
    rgba = _textures.decode(bytes(data), 16, 8, 16, name, 0)
    values = (17, 34, 153, 119)
    expected = [(v, v, v, 255) if name == "I4" else (0, 0, 0, v) for v in values]
    assert [_pixel(rgba, 16, x, y) for x, y, _ in _PLACES] == expected


# Block A: two 4-bit colours, halves left and right. R 8|2, G 4|6, B 1|15, so (136,68,17) and (34,102,255).
# Tables: 1 = (5,17) for the first half (bits 37-39), 3 = (13,42) for the second (bits 34-36).
_SIZE_A = 1 << 4 | 1 << 13                  # by 4x + y: texels (1,0) and (3,1) take the large value
_SIGN_A = 1 << 8 | 1 << 13                  # texels (2,0) and (3,1) subtract
_BLOCK_A = (_SIZE_A | _SIGN_A << 16 | 1 << 37 | 3 << 34
            | 8 << 60 | 2 << 56 | 4 << 52 | 6 << 48 | 1 << 44 | 15 << 40).to_bytes(8, "little")
_EXPECT_A = ((0, 0, (141, 73, 22)),         # first half +5
             (1, 0, (153, 85, 34)),         # first half +17
             (2, 0, (21, 89, 242)),         # second half -13
             (3, 1, (0, 60, 213)))          # second half -42, red stops at 0
# Block B: differential, halves top and bottom (bit 32). R 10 delta -2, G 20 delta +3, B 31 delta -4:
# (82,165,255) and, from 8, 23, 27, (66,189,222). Tables 0 = (2,8) and 7 = (47,183).
_SIZE_B = 1 << 13 | 1 << 7                  # texels (3,1) and (1,3)
_SIGN_B = 1 << 2                            # texel (0,2)
_BLOCK_B = (_SIZE_B | _SIGN_B << 16 | 1 << 32 | 1 << 33 | 0 << 37 | 7 << 34
            | 10 << 59 | 6 << 56 | 20 << 51 | 3 << 48 | 31 << 43 | 4 << 40).to_bytes(8, "little")
_EXPECT_B = ((0, 0, (84, 167, 255)),        # top +2, blue stops at 255
             (3, 1, (90, 173, 255)),        # top +8
             (0, 2, (19, 142, 175)),        # bottom -47
             (1, 3, (249, 255, 255)))       # bottom +183


def test_u1_etc1():
    data = bytearray(64)                    # two tiles of four 8-byte blocks
    data[0:8] = _BLOCK_A                    # tile 0, block 0: x 0..3, y 0..3
    data[8:16] = _BLOCK_B                   # tile 0, block 1: x 4..7, y 0..3
    rgba = _textures.decode(bytes(data), 16, 8, 16, "ETC1", 0)
    for block_x, expected in ((0, _EXPECT_A), (4, _EXPECT_B)):
        assert [_pixel(rgba, 16, block_x + x, y) for x, y, _ in expected] == [rgb + (255,) for _, _, rgb in expected]


def test_u1_etc1a4():
    # alpha nibbles by 4x + y: (0,0) 0 -> 1, (1,0) 4 -> 2, (2,0) 8 -> 15, (3,1) 13 -> 7
    alpha = (1 | 2 << 16 | 15 << 32 | 7 << 52).to_bytes(8, "little")
    data = bytearray(128)
    data[96:112] = alpha + _BLOCK_A         # tile 1, block 2: x 8..11, y 4..7
    rgba = _textures.decode(bytes(data), 16, 8, 16, 13, 0)
    got = [_pixel(rgba, 16, 8 + x, 4 + y) for x, y, _ in _EXPECT_A]
    assert got == [rgb + (a,) for (_, _, rgb), a in zip(_EXPECT_A, (17, 34, 255, 119))]


def test_u1_shadow_with_a_wider_stride():
    data = bytearray(16 * 16 * 4)                       # 8x16 texels in rows of 16: a row of tiles is 128 texels
    for index, high in ((0, 10), (1, 20), (39, 30), (128, 40)):
        data[index * 4:index * 4 + 4] = bytes((high, 0xEE, 0xDD, 0x55))     # depth high first, then stencil
    rgba = _textures.decode(bytes(data), 8, 16, 16, 0, 2)
    got = [_pixel(rgba, 8, x, y) for x, y in ((0, 0), (1, 0), (3, 5), (0, 8))]
    assert got == [(v, v, v, 255) for v in (10, 20, 30, 40)]


def _row(address, width=8, height=8, format=0):
    return SimpleNamespace(kind=0, face=0, address=address, width=width, height=height, format=format, levels=1,
                           stride=width, uses=1, flipped=False, viewport=None)


def _read(address: int, size: int) -> bytes:
    if address == 0x999000:
        raise ArgumentError("not inside one memory region")
    return bytes((200, 30, 20, 10)) * (size // 4)           # every RGBA8 texel: R 10, G 20, B 30, A 200


def _boxes(sheet):
    width, _, rgba = images._decode_png(sheet.path)
    return [{_pixel(rgba, width, x + dx, y + dy) for dx in range(w) for dy in range(h)}
            for _, _, (x, y, w, h) in sheet.drawn]


def test_u2_a_bad_texture_does_not_stop_the_sheet(tmp_path):
    unknown, unreadable = _row(0x100000, format="0x0E"), _row(0x999000)
    rows = [_row(0x18000000), unknown, unreadable, _row(0x18012340, 16, 8)]
    sheet = _sheet.draw(rows, _read, tmp_path / "s.png", dropped=3)
    assert [(n, box[2:]) for n, _, box in sheet.drawn] == [(0, (8, 8)), (3, (16, 8))]
    assert _boxes(sheet) == [{(10, 20, 30, 255)}] * 2                       # opaque unless alpha=True
    assert [row for row, _ in sheet.skipped] == [unknown, unreadable]
    assert "unknown texture format '0x0E'" in sheet.skipped[0][1]
    assert sheet.skipped[1][1] == "not inside one memory region"
    assert sheet.dropped == 3


def test_u2_limit_budget_and_empty_list(tmp_path):
    large, small = _row(0x100000, 16, 16), _row(0x200000)                   # 256 and 64 texels
    limited = _sheet.draw([large, small], _read, tmp_path / "limit.png", limit=1)
    assert [n for n, _, _ in limited.drawn] == [0]
    assert limited.skipped == ((small, "over the limit"),)
    budgeted = _sheet.draw([large, small], _read, tmp_path / "budget.png", budget=100)
    assert [n for n, _, _ in budgeted.drawn] == [1]
    assert budgeted.skipped == ((large, "over the texel budget"),)
    with pytest.raises(StateError, match="no texture was used yet: run a frame first"):
        _sheet.draw([], _read, tmp_path / "none.png")
    assert not (tmp_path / "none.png").exists()


@pytest.mark.parametrize("name,number,stored,value", [
    ("D16", 0, b"\x34\x12", 0x1234),
    ("D24", 2, b"\x56\x34\x12", 0x123456),                  # low byte first
    ("D24S8", 3, b"\x56\x34\x12\xab", 0x123456),            # the stencil byte is dropped
], ids=["D16", "D24", "D24S8"])
def test_u3_depth_values(name, number, stored, value):
    data = bytearray(64 * len(stored))
    data[39 * len(stored):40 * len(stored)] = stored        # texel (3,5)
    values = _textures.depth_values(bytes(data), 8, 8, 8, number)
    assert values.typecode == "I" and values[5 * 8 + 3] == value and sum(values) == value
    grey = _textures.decode(bytes(data), 8, 8, 8, name, 4)  # a picture of a depth target: the top 8 bits
    assert _pixel(grey, 8, 3, 5) == (0x12, 0x12, 0x12, 255)


def test_u3_upright_turn_of_a_target_240_wide():
    data = bytearray(240 * 8 * 2)
    data[1877 * 2:1877 * 2 + 2] = b"\x01\x00"       # column 239, row 0: tile 29, x 7 -> 29 * 64 + 21
    data[34 * 2:34 * 2 + 2] = b"\x02\x00"           # column 0, row 5: tile 0, y 5 -> 34
    turned = _textures.upright(240, 8, _textures.depth_values(bytes(data), 240, 8, 240, "D16"), 4)
    assert isinstance(turned, array) and len(turned) == 8 * 240
    assert turned[0] == 1                           # out(0, 0) = memory(column 239, row 0)
    assert turned[239 * 8 + 5] == 2                 # out(5, 239) = memory(column 0, row 5)
    assert sum(turned) == 3


def _listed(kind, address, width, height, number, uses):
    """One row of the core's list, as the worker returns it."""
    return _controls._TEXTURE_ROW.pack(kind, 0, address, width, height, number, 1, width, uses, 0, 0, 0, 0, 0, 0, 0)


def test_u2_u3_the_calls_of_emu_gpu(tmp_path):
    depth = bytearray(240 * 8 * 2)
    depth[1877 * 2:1877 * 2 + 2] = b"\x34\x12"                             # column 239, row 0
    listed = (b"".join((_listed(4, 0x3000, 8, 8, 0, 2), _listed(0, 0x1000, 16, 8, 0, 9), _listed(3, 0x2000, 240, 8, 0, 9),
                        _listed(4, 0x4000, 240, 8, 0, 5), _listed(4, 0x5000, 8, 8, 0, 5))), 7)

    def request(op, *args):
        if op == "tex_list":
            return listed
        assert op == "read_phys"
        address, size = args
        if address == 0x2000:                       # RGBA8 is A, B, G, R in memory: red only at column 239, row 0
            data = bytearray(size)
            data[1877 * 4:1877 * 4 + 4] = b"\xff\x00\x00\xff"
            return bytes(data)
        return bytes(depth) if address == 0x4000 else _read(address, size)

    gpu = _controls.Gpu(request, lambda kind, args: None)
    texture, = gpu.textures()
    picture = gpu.picture(texture)
    assert (picture.width, picture.height) == (16, 8) and _pixel(picture.rgba, 16, 15, 7) == (10, 20, 30, 200)
    screen = gpu.picture(gpu.targets()[1])                                  # a colour target 240 wide is turned
    assert (screen.width, screen.height) == (8, 240) and _pixel(screen.rgba, 8, 0, 0) == (255, 0, 0, 255)

    sheet = gpu.save_textures(tmp_path / "sheet.png", alpha=True)           # the targets are not in it
    assert [row for _, row, _ in sheet.drawn] == [texture] and sheet.dropped == 7
    assert _boxes(sheet) == [{(10, 20, 30, 200)}]

    image = gpu.depth_image()                                               # most uses, the first of two equal ones
    assert (image.width, image.height, image.bits, image.values[0]) == (8, 240, 16, 0x1234)
    assert (gpu.depth_image(turn=False).width, gpu.depth_image(gpu.targets()[0]).width) == (240, 8)
    with pytest.raises(ArgumentError):
        gpu.depth_image(texture)
    listed = (b"", 0)
    with pytest.raises(StateError, match="no depth target"):
        gpu.depth_image()
