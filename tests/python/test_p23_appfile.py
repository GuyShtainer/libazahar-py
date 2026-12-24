"""Row C2 of docs/plans/phase-23.md: the user's file is never changed, and the rules of the boot folder hold."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Callable, Dict, Optional

import pytest

import p23_files
import p23_patches
from libazahar import ArgumentError, _appfile, _patch
from libazahar._appfile import check_other_overrides, prepare
from libazahar._ncch import ENCRYPTED_TEXT, Ncch, is_refusal
from libazahar._romfs import build, read_tree
from libazahar.errors import BootError, HostError

CODE = bytes(range(256)) * 16
OLD_A, NEW_A = b"file a original", b"file a patched!"
NEW_B = b"file b replaced, and longer than it was before"


def files(folder: Path, contents: Dict[str, bytes]) -> Path:
    for name, data in contents.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
    return folder


def region(folder: Path) -> bytes:
    """A RomFS region with a.txt and b.txt, as an NCCH holds it."""
    source = files(folder / "romfs-in", {"a.txt": OLD_A, "b.txt": b"file b original"})
    build(folder / "region", None, {name: source / name for name in ("a.txt", "b.txt")})
    return (folder / "region").read_bytes()


def digests(root: Path) -> Dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def differences(old: bytes, new: bytes) -> Dict[int, bytes]:
    assert len(old) == len(new)
    return {at: new[at:at + 1] for at in range(len(old)) if old[at] != new[at]}


def test_c2_the_copy(tmp_path: Path) -> None:
    inputs = tmp_path / "in"
    inputs.mkdir()
    ncch = p23_files.make_ncch(CODE, romfs=region(tmp_path))
    app, boot = inputs / "app.cia", tmp_path / "work" / "libazahar-boot"
    app.write_bytes(p23_files.make_cia([ncch]))
    (inputs / "app.cxi").write_bytes(ncch)
    assert prepare(inputs / "app.cxi", boot, None, None) == inputs / "app.cxi" and not boot.exists()

    # The patch changes a.txt inside the .cia, and the program's sha256 in the title metadata with it.
    patched = p23_files.make_cia([ncch.replace(OLD_A, NEW_A)])
    (inputs / "fix.bps").write_bytes(p23_patches.bps_edits(app.read_bytes(), differences(app.read_bytes(), patched)))
    files(inputs / "mods", {"romfs/b.txt": NEW_B, "romfs/.DS_Store": b"hidden",
                            "exefs/code.ips": p23_patches.make_ips([(4, b"NEW!")])})
    files(boot, {"stranger.txt": b"not ours"})
    elsewhere = files(tmp_path / "elsewhere", {"romfs": b"somebody's"})
    scratch = boot.parent / "libazahar-romfs"           # as a killed start leaves it, or here: a link in its place
    try:
        scratch.symlink_to(elsewhere, target_is_directory=True)
    except OSError:
        files(scratch, {"romfs": b"left behind"})        # Windows without the right to make links
    for name in ("romfs/Thumbs.db", "Desktop.ini"):
        files(inputs / "mods", {name: b"made by Windows"})
    before = digests(inputs)

    out = prepare(app, boot, inputs / "fix.bps", inputs / "mods")

    assert out == boot / "app.cxi"
    assert Ncch(out).code() == CODE[:4] + b"NEW!" + CODE[8:]
    whole = out.read_bytes()
    with open(out, "rb") as f:
        tree = {name: whole[at:at + size] for name, (at, size) in read_tree(f, *Ncch(out).romfs()).items()}
    assert tree == {"a.txt": NEW_A, "b.txt": NEW_B}
    assert digests(inputs) == before
    assert sorted(os.listdir(boot)) == ["app.cxi", "stranger.txt"]
    assert os.listdir(boot.parent) == ["libazahar-boot"]                  # the RomFS scratch folder is gone
    assert (elsewhere / "romfs").read_bytes() == b"somebody's"
    assert prepare(app, boot, inputs / "fix.bps", inputs / "mods").read_bytes() == whole


def test_c2_refusals_leave_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = tmp_path / "in"
    inputs.mkdir()
    ncch = p23_files.make_ncch(CODE, romfs=region(tmp_path))
    app, cia, other = inputs / "app.cxi", inputs / "bad.cia", inputs / "app.3dsx"
    app.write_bytes(ncch)
    broken = bytearray(ncch)
    broken[int.from_bytes(ncch[0x1B0:0x1B4], "little") * 0x200 + 0x1000] = 0      # the RomFS header's length
    cia.write_bytes(p23_files.make_cia([bytes(broken)]))
    other.write_bytes(b"3DSX" + bytes(0x200))
    (inputs / "on.bps").write_bytes(p23_patches.bps_edits(ncch, {0x18F: b"\x01"}))
    mods = {name: files(tmp_path / "mods" / str(index), contents) for index, (name, contents) in enumerate({
        "good": {"romfs/b.txt": NEW_B},
        "unknown": {"exheader.bin": b"x"},
        "case": {"romfs/B.txt": NEW_B},
        "longer": {"code.bin": CODE + b"x"},
        "two": {"code.bin": CODE, "exefs/code.ips": b"PATCHEOF"},
    }.items())}
    boot = tmp_path / "work" / "libazahar-boot"
    files(boot, {"stranger.txt": b"not ours"})
    before = digests(inputs)

    def refused(text: str, source: Path, patch: Optional[Path] = None, folder: Optional[str] = None,
                kind: type = ArgumentError) -> BaseException:
        with pytest.raises(kind) as caught:
            prepare(source, boot, patch, None if folder is None else mods[folder])
        assert text in str(caught.value)
        assert digests(inputs) == before
        assert os.listdir(boot) == ["stranger.txt"] and os.listdir(boot.parent) == ["libazahar-boot"]
        return caught.value

    refused("exheader.bin is not a name that is read; accepted: romfs/<path>", app, folder="unknown")
    refused("romfs/B.txt and romfs/b.txt differ only in case", app, folder="case")
    refused(f"gives {len(CODE) + 1} bytes of code, the app's own code has {len(CODE)}", app, folder="longer")
    refused("both give the code", app, folder="two")
    refused("mods= needs a .cxi or .cia; use patch= for other files", other, folder="good")
    encrypted = refused("", app, patch=inputs / "on.bps", kind=BootError)
    assert is_refusal(encrypted) and str(encrypted) == ENCRYPTED_TEXT.format(app)
    damaged = refused("is damaged: the RomFS header", cia, folder="good")          # read from our unpacked copy
    assert str(damaged).startswith(f"{cia} is damaged")

    mods["link"] = files(tmp_path / "mods" / "link", {"romfs/a.txt": NEW_A})
    try:
        (mods["link"] / "romfs" / "b.txt").symlink_to(app)
    except OSError:
        pass                                             # Windows without the right to make links
    else:
        refused("b.txt is a symlink", app, folder="link")

    with monkeypatch.context() as patched:
        patched.setattr(_patch, "MAX_BYTES", 64)
        refused(f"{app} is {len(ncch)} bytes; a file to patch may be at most 64", app, patch=inputs / "on.bps")

    def interrupted(self: Ncch, out: Path, code: object, romfs: object) -> None:
        out.write_bytes(b"half")
        raise KeyboardInterrupt

    with monkeypatch.context() as patched:
        patched.setattr(_appfile.Ncch, "write", interrupted)
        refused("", app, folder="good", kind=KeyboardInterrupt)

    # A file the core would read beside the copy.
    (boot / "app.cxi.romfs").write_bytes(b"x")
    with pytest.raises(ArgumentError, match="app.cxi.romfs would add files"):
        prepare(app, boot, None, mods["good"])
    (boot / "app.cxi.romfs").unlink()

    # A failed start leaves the copy of the one before.
    copy = prepare(app, boot, None, mods["good"])
    was = copy.read_bytes()
    with pytest.raises(HostError, match="missing.bps"):
        prepare(app, boot, inputs / "missing.bps", None)
    assert copy.read_bytes() == was and sorted(os.listdir(boot)) == ["app.cxi", "stranger.txt"]
    copy.unlink()

    # An OSError on our own file: the copy's name is taken by a folder, so it cannot be moved into place.
    (boot / "app.cxi").mkdir()
    with pytest.raises(HostError, match="app.cxi"):
        prepare(app, boot, None, mods["good"])
    assert sorted(os.listdir(boot)) == ["app.cxi", "stranger.txt"]
    (boot / "app.cxi").rmdir()


def test_c2_the_folders(tmp_path: Path) -> None:
    ncch = p23_files.make_ncch(CODE)
    boot = tmp_path / "work" / "libazahar-boot"
    mods = files(tmp_path / "mods", {"code.bin": CODE[::-1]})

    # The app itself in the boot folder: refused, and it is not cleaned away.
    inside = files(boot, {"app.cxi": ncch}) / "app.cxi"
    with pytest.raises(ArgumentError, match="lies in"):
        prepare(inside, boot, None, mods)
    assert inside.read_bytes() == ncch
    patch = files(boot, {"fix.bps": b"BPS1"}) / "fix.bps"
    with pytest.raises(ArgumentError, match="fix.bps lies in"):
        prepare(files(tmp_path / "beside", {"app.cxi": ncch}) / "app.cxi", boot, patch, None)
    assert patch.read_bytes() == b"BPS1"

    app = files(tmp_path / "in", {"app.cxi": ncch}) / "app.cxi"
    elsewhere = files(tmp_path / "elsewhere", {"app.cxi": b"somebody's", "app.part": b"somebody's"})
    link = tmp_path / "work2" / "libazahar-boot"
    link.parent.mkdir()
    try:
        link.symlink_to(elsewhere, target_is_directory=True)
    except OSError:
        pass                                             # Windows without the right to make links
    else:
        before = digests(elsewhere)
        with pytest.raises(ArgumentError, match="is a symlink"):
            prepare(app, link, None, mods)
        assert digests(elsewhere) == before

    # Replaced files of the core's own kind, in the seed, the folder's name in lower case.
    seed = tmp_path / "seed"
    (seed / "luma" / "titles" / f"{p23_files.TITLE_ID:016x}").mkdir(parents=True)
    check: Callable[[Optional[int]], None] = lambda title: check_other_overrides(title, tmp_path / "work",
                                                                               tmp_path / "work" / "sdmc", seed)
    check(None)
    check(p23_files.TITLE_ID + 1)
    with pytest.raises(ArgumentError, match="luma"):
        check(p23_files.TITLE_ID)

    # The SD card itself, and for an update the core's mods folder of the base app.
    other = p23_files.TITLE_ID + 1
    (tmp_path / "work" / "sdmc" / "luma" / "titles" / f"{other:016X}").mkdir(parents=True)
    with pytest.raises(ArgumentError, match="luma"):
        check(other)
    base = 0x0004000000ABCD00
    (tmp_path / "work" / "sys" / "Azahar" / "load" / "mods" / f"{base:016X}").mkdir(parents=True)
    with pytest.raises(ArgumentError, match=f"{base:016X}"):
        check(base | 0x0000000E00000000)
