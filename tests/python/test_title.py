"""libazahar.title: 3DSX, CIA, NCCH and NCSD readers, ``Emulator.title`` and the ``info`` command. Fast, no emulator.

Every file is built here byte by byte, so a wrong offset is planted on purpose (the RED for laz-1109).
"""
from __future__ import annotations

import struct
from pathlib import Path

import pytest

from libazahar import ArgumentError
from libazahar.emulator import Emulator
from libazahar.title import TitleInfo, title_info

REPO = Path(__file__).resolve().parents[2]
SMDH_BYTES = 0x36C0


def smdh(short: str = "lazpy test app", long_: str = "libazahar-py test app", publisher: str = "libazahar-py",
         language: int = 1) -> bytes:
    blob = bytearray(b"SMDH" + struct.pack("<HH", 0, 0) + bytes(SMDH_BYTES - 8))
    at = 8 + language * 0x200
    for offset, text in ((0, short), (0x80, long_), (0x180, publisher)):
        raw = text.encode("utf-16-le")
        blob[at + offset:at + offset + len(raw)] = raw
    return bytes(blob)


def make_3dsx(*, with_smdh: bool = True, header_size: int = 0x2C, **kw: object) -> bytes:
    body = smdh(**kw) if with_smdh else b""
    head = b"3DSX" + struct.pack("<HHIIIIII", header_size, 0x20, 0, 0, 0x10, 0, 0, 0)
    ext = struct.pack("<III", 0x2C, len(body), 0) if header_size >= 0x2C else b""
    return head + ext + body + bytes(64)


def ncch_header(title_id: int = 0x0004000000ABCD00, code: str = "CTR-P-LAZP") -> bytes:
    blob = bytearray(0x200)
    blob[0x100:0x104] = b"NCCH"
    blob[0x118:0x120] = struct.pack("<Q", title_id)
    blob[0x150:0x150 + len(code)] = code.encode()
    return bytes(blob)


def make_cia(*, ticket: int = 0x350, tmd: int = 0xB34) -> bytes:
    certs, meta = 0xA00, 0x3AC0
    head = struct.pack("<IHHIIIIQ", 0x2020, 0, 0, certs, ticket, tmd, meta, 0x1000).ljust(0x2020, b"\0")
    at = 0x2040
    for part in (certs, ticket, tmd, 0x1000):            # the meta block comes after the contents
        at = (at + part + 63) // 64 * 64
    return head.ljust(at, b"\0") + bytes(0x400) + smdh() + bytes(meta - 0x400 - SMDH_BYTES) + bytes(32)


def test_3dsx_short_title(tmp_path):
    app = tmp_path / "a.3dsx"
    app.write_bytes(make_3dsx())
    info = title_info(app)
    assert info.kind == "3dsx"
    assert info.short_title == "lazpy test app"
    assert info.long_title == "libazahar-py test app"
    assert info.publisher == "libazahar-py"


def test_3dsx_falls_back_to_first_language(tmp_path):
    app = tmp_path / "a.3dsx"
    app.write_bytes(make_3dsx(language=3))
    assert title_info(app).short_title == "lazpy test app"


def test_3dsx_without_smdh_has_empty_titles(tmp_path):
    for blob in (make_3dsx(with_smdh=False), make_3dsx(header_size=0x20)):
        app = tmp_path / "b.3dsx"
        app.write_bytes(blob)
        info = title_info(app)
        assert (info.kind, info.short_title) == ("3dsx", "")


def test_3dsx_smdh_past_the_end_is_empty_not_a_crash(tmp_path):
    blob = bytearray(make_3dsx())
    struct.pack_into("<I", blob, 0x20, 0xFFFFFF00)
    app = tmp_path / "c.3dsx"
    app.write_bytes(bytes(blob))
    assert title_info(app).short_title == ""


def test_cia_reads_meta_smdh(tmp_path):
    app = tmp_path / "a.cia"
    app.write_bytes(make_cia())
    info = title_info(app)
    assert (info.kind, info.short_title) == ("cia", "lazpy test app")


def test_ncch_ids(tmp_path):
    app = tmp_path / "a.cxi"
    app.write_bytes(ncch_header())
    info = title_info(app)
    assert info.kind == "ncch"
    assert info.title_id == 0x0004000000ABCD00
    assert info.product_code == "CTR-P-LAZP"


def test_ncsd_reads_partition_zero(tmp_path):
    blob = bytearray(0x4000)
    blob[0x100:0x104] = b"NCSD"
    struct.pack_into("<II", blob, 0x120, 0x20, 0x100)
    app = tmp_path / "a.3ds"
    app.write_bytes(bytes(blob) + ncch_header())
    info = title_info(app)
    assert (info.kind, info.product_code) == ("ncsd", "CTR-P-LAZP")


@pytest.mark.parametrize("blob", [b"", b"3D", b"hello world" * 40, b"\x7fELF" + bytes(100)])
def test_unknown_files_are_refused(tmp_path, blob):
    app = tmp_path / "x.bin"
    app.write_bytes(blob)
    with pytest.raises(ArgumentError):
        title_info(app)


def test_missing_file_is_refused(tmp_path):
    with pytest.raises(ArgumentError):
        title_info(tmp_path / "nope.3dsx")


def test_real_test_app_when_built():
    app = REPO / "build" / "testapp.3dsx"
    if not app.is_file():
        pytest.skip("build/testapp.3dsx is not built here")
    assert title_info(app).short_title == "lazpy test app"


def bare_emulator(app: Path) -> Emulator:
    emu = Emulator.__new__(Emulator)
    emu._app, emu._title = app, None
    return emu


def test_emulator_title_property(tmp_path):
    app = tmp_path / "a.3dsx"
    app.write_bytes(make_3dsx())
    emu = bare_emulator(app)
    assert emu.title.short_title == "lazpy test app"
    assert emu.title is emu.title
    junk = tmp_path / "j.elf"
    junk.write_bytes(b"\x7fELF" + bytes(50))
    assert bare_emulator(junk).title == TitleInfo(junk, "unknown")
