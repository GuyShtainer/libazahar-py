"""Row A1 of docs/plans/roadmap-5.md 4.5: the bytes of ``Emulator(args=)``, the room for them and what is refused
before the first frame. The fake worker records the writes; no emulator."""
from __future__ import annotations

import struct
from pathlib import Path
from typing import List

import pytest

import p23_patches
from conftest import REPO, _missing
from libazahar import ArgumentError, Emulator
from test_p23_wiring import Client, clients  # noqa: F401  (the fixture)

ARGS = ["--level", "3"]


def expected(app: bytes, name: str) -> list:
    """The two writes, worked out as the first check of 4.4 does (runs/p36/args_check.py)."""
    code, rodata = struct.unpack_from("<II", app, 16)
    at = (0x100000 + ((code + 4095) & ~4095) + rodata + 3) & ~3
    strings = [b"sdmc:/" + name.encode(), b"--level", b"3"]
    blob = struct.pack("<I", 3) + b"".join(text + b"\0" for text in strings)
    return [(at, blob), (0x100018, struct.pack("<I", at))]


def fake_app(rodata: int = 100, mark: bytes = b"_prm", magic: bytes = b"3DSX") -> bytes:
    """A 3dsx header, three empty relocation headers and the first bytes of the code segment."""
    head = struct.pack("<4sHHIIIIII", magic, 32, 8, 0, 0, 0x1000, rodata, 0, 0)
    return head + bytes(24) + bytes(4) + mark + bytes(32)


def emulator(tmp_path: Path, app: Path, **kwargs: object) -> Emulator:
    return Emulator(app, tmp_path / "w", core=tmp_path / "core.dylib", **kwargs)


def test_a1_the_built_apps_get_the_list_behind_their_read_only_part(tmp_path: Path, clients: List[Client]) -> None:
    first = REPO / "build" / "testapp.3dsx"
    if not first.is_file():
        _missing(first, "run make testapp")
    for app in sorted(first.parent.glob("testapp*.3dsx")):
        emulator(tmp_path, app, args=ARGS).close()
        assert clients[-1].ops("write") == expected(app.read_bytes(), app.name), app.name


def test_a1_with_a_patch_the_booted_copy_is_read(tmp_path: Path, clients: List[Client]) -> None:
    app, fix = tmp_path / "app.3dsx", tmp_path / "fix.ips"
    app.write_bytes(fake_app(rodata=100))
    fix.write_bytes(p23_patches.make_ips([(20, struct.pack("<I", 164))]))       # a longer read-only segment
    emulator(tmp_path, app, args=ARGS, patch=fix)
    assert clients[-1].ops("write") == expected(fake_app(rodata=164), "app.3dsx")


def test_a1_without_args_nothing_is_written(tmp_path: Path, clients: List[Client]) -> None:
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"not even a 3dsx")
    emu = emulator(tmp_path, app)
    emu.reset()
    assert clients[-1].ops("write") == []


def test_a1_the_room_is_the_rest_of_the_page(tmp_path: Path, clients: List[Client]) -> None:
    app = tmp_path / "app.3dsx"
    app.write_bytes(fake_app(rodata=0x1000 - 40))
    fixed = 4 + len(b"sdmc:/app.3dsx\0")
    emulator(tmp_path, app, args=["x" * (40 - fixed - 1)]).close()      # exactly 40 bytes
    assert len(clients[-1].ops("write")[0][1]) == 40
    with pytest.raises(ArgumentError, match=r"^args need 41 bytes, the app has room for 40$"):
        emulator(tmp_path, app, args=["x" * (40 - fixed)])


@pytest.mark.parametrize("data, args, text", [
    (fake_app(), "--level", "list of strings"),
    (fake_app(), 3, "list of strings"),
    (fake_app(), ["a", 3], r"args\[1\] must be a str"),
    (fake_app(), ["a\0b"], "zero byte"),
    (fake_app(), ["\udcff"], "not valid Unicode"),
    (fake_app(mark=b"none"), ARGS, "no _prm mark"),
    (fake_app(magic=b"Z3DS"), ARGS, "does not begin with 3DSX"),        # the compressed form, a .cia, an .elf
    (b"3DSX", ARGS, "does not begin with 3DSX"),
    (fake_app(rodata=0x1000), ARGS, "has room for 0$"),
])
def test_a1_refusals(tmp_path: Path, clients: List[Client], data: bytes, args: object, text: str) -> None:
    app = tmp_path / "app.3dsx"
    app.write_bytes(data)
    with pytest.raises(ArgumentError, match=text):
        emulator(tmp_path, app, args=args)
    assert clients == []            # refused before a worker was made


def test_a1_args_with_a_state_is_refused(tmp_path: Path, clients: List[Client]) -> None:
    app = tmp_path / "app.3dsx"
    app.write_bytes(fake_app())
    with pytest.raises(ArgumentError, match="args cannot be combined with state="):
        emulator(tmp_path, app, args=ARGS, state=tmp_path / "s.state")
    assert clients == []
