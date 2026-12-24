"""libazahar._ncch: rows B1 (encrypted forms) and B2 (bytes out and in) of phase 23. Fast, no emulator."""
from __future__ import annotations

import struct
import tracemalloc

import pytest
from p23_files import TITLE_ID, make_cia, make_ncch, make_ncsd, make_smdh, pack_code

from libazahar import ArgumentError, BootError
from libazahar import _ncch
from libazahar.title import title_info

CODE = bytes(range(256)) * 16


def test_encrypted_forms_are_refused_and_plain_ones_pass(tmp_path):
    plain, locked = make_ncch(CODE), make_ncch(CODE, flags=0x01)
    cases = {
        "07.cxi": (plain, False),
        "04.cxi": (make_ncch(CODE, flags=0x04), False),
        "01.cxi": (locked, True),
        "01.3ds": (make_ncsd(locked), True),
        "plain.cia": (make_cia([plain]), False),
        "record.cia": (make_cia([plain], encrypted=[0]), True),
        "program.cia": (make_cia([locked]), True),
        "second.cia": (make_cia([plain, plain], encrypted=[1]), True),
        "other.bin": (b"3DSX" + bytes(600), False),
    }
    for name, (blob, refused) in cases.items():
        path = tmp_path / name
        path.write_bytes(blob)
        if not refused:
            _ncch.check_plain(path)
            continue
        with pytest.raises(BootError) as caught:
            _ncch.check_plain(path)
        assert type(caught.value) is BootError and _ncch.is_refusal(caught.value), name
        assert str(caught.value) == f"{path} is encrypted. libazahar runs unencrypted homebrew only."
    with pytest.raises(BootError, match="^the-users-file is encrypted"):
        _ncch.check_plain(tmp_path / "01.cxi", shown="the-users-file")
    assert not _ncch.is_refusal(BootError("other"))


def damaged(call, what):
    with pytest.raises(ArgumentError, match="is damaged: .*" + what):
        call()


def test_code_icon_and_romfs_come_out(tmp_path):
    code = b"start of the code" + b"abcdefgh" * 600 + bytes(range(200)) + bytes(3000)
    packed = pack_code(code)
    assert len(packed) < len(code) // 4
    icon, romfs = b"SMDH" + bytes(100), bytes(0x1000) + b"level three".ljust(0x200, b".")
    app = tmp_path / "app.cxi"
    app.write_bytes(make_ncch(packed, compress=True, icon=icon, banner=b"banner", romfs=romfs))
    ncch = _ncch.Ncch(app)
    assert (ncch.plain, ncch.title_id, ncch.product_code) == (True, TITLE_ID, "CTR-P-LAZF")
    assert ncch.code() == code
    assert ncch.icon() == icon
    offset, size = ncch.romfs()
    assert app.read_bytes()[offset:offset + size] == romfs[0x1000:]
    app.write_bytes(make_ncch(CODE))
    assert (_ncch.Ncch(app).code(), _ncch.Ncch(app).romfs(), _ncch.Ncch(app).icon()) == (CODE, None, b"")

    # a footer that claims 2 GiB; the stream starts with a match, which fails at once if anything is unpacked
    lie = b"\x00\x00\x80" + struct.pack("<II", 8 << 24 | 11, 0x7FFFFFF0)
    app.write_bytes(make_ncch(lie, compress=True))
    tracemalloc.start()
    try:
        with pytest.raises(ArgumentError) as caught:
            _ncch.Ncch(app).code()
        assert tracemalloc.get_traced_memory()[1] < 8 << 20
    finally:
        tracemalloc.stop()
    assert "is damaged: the code claims" in str(caught.value)


def test_a_program_leaves_a_cia_takes_new_code_and_romfs_and_lying_cias_are_refused(tmp_path):
    icon, banner = make_smdh("from the icon"), b"banner bytes"
    program = make_ncch(pack_code(b"old code" * 600), compress=True, icon=icon, banner=banner)
    other = make_ncch(CODE[::-1])
    app, out, copy = tmp_path / "app.cia", tmp_path / "app.cxi", tmp_path / "copy.cxi"
    good = make_cia([program, other], meta=bytes(0x123))
    app.write_bytes(good)
    cia = _ncch.Cia(app)
    cia.write_program(out)
    assert out.read_bytes() == program
    assert (cia.title_id, len(cia.contents), good[cia.meta_offset:]) == (TITLE_ID, 2, bytes(0x123))

    info = title_info(app)                   # no SMDH in this short meta block: the program's icon names it
    assert (info.short_title, info.title_id, info.product_code) == ("from the icon", TITLE_ID, "CTR-P-LAZF")
    app.write_bytes(make_cia([program[:0x18F] + b"\x00" + program[0x190:]]))
    info = title_info(app)
    assert (info.short_title, info.title_id, info.product_code) == ("", TITLE_ID, "CTR-P-LAZF")
    app.write_bytes(good)

    code, romfs = b"new code" * 700, tmp_path / "romfs.bin"
    romfs.write_bytes(bytes(0x1000) + b"new block".ljust(0x400, b"!"))
    _ncch.Ncch(out).write(copy, code, romfs)
    made, ncch = copy.read_bytes(), _ncch.Ncch(copy)
    assert (ncch.code(), ncch.icon()) == (code, icon)
    offset, size = ncch.romfs()
    assert made[offset:offset + size] == romfs.read_bytes()[0x1000:]
    with copy.open("rb") as handle:
        at, length = ncch._section(handle, b"banner")
    assert made[at:at + length] == banner
    assert made[0x18F] == 0x05 and struct.unpack_from("<I", made, 0x104)[0] * 0x200 == len(made)
    assert made[0x200:0x20D] == program[0x200:0x20D] and made[0x20E:len(program)] == program[0x20E:]

    out.unlink()
    for blob, what in ((good[:cia.program_offset + 64], "past the end"),
                       (good.replace(program, program[:-1] + b"\x01"), "sha256"),
                       (make_cia([program, other], present=[1]), "first program is missing")):
        app.write_bytes(blob)
        damaged(lambda: _ncch.Cia(app).write_program(out), what)
        assert not out.exists()
