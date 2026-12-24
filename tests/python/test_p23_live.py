"""Rows V1 and V2 of docs/plans/phase-23.md: the core boots the prepared copy of a ``.cia`` with a patch and replaced
files, and a state keeps them in another workdir. Two boots, no pictures."""
from __future__ import annotations

import hashlib
import struct
from pathlib import Path
from typing import NamedTuple

import pytest

import p23_patches
from libazahar import Buttons, Emulator, elf as elf_file, title_info
from libazahar._ncch import Cia

pytestmark = pytest.mark.slow

TITLE_ID = 0x000400000FF3FE00
CODE_BASE = 0x100000
FILES = struct.Struct("<5I16s16s")          # files_state of testapp-files/source/main.c
MAGIC = 0x454C4946
OLD_A, NEW_A = b"file a original", b"file a patched!"
NEW_B = b"file b replaced, and longer than it was before"


class Files(NamedTuple):
    """``g_files`` of the test app."""

    magic: int
    frame: int
    built: int
    reads: int
    save_result: int
    a: bytes
    b: bytes


def files_state(emu: Emulator) -> Files:
    return Files(*FILES.unpack(emu.memory.read(emu.symbols["g_files"].addr, FILES.size)))


def patch_of(cia: Path) -> bytes:
    """A BPS for the ``.cia`` itself: new bytes in a.txt, and the first program's new sha256 in the title metadata."""
    raw = cia.read_bytes()
    program = Cia(cia).contents[0]
    old = raw[program.offset:program.offset + program.size]
    assert old.count(OLD_A) == 1 and raw.count(program.sha256) == 1
    new = old.replace(OLD_A, NEW_A)
    return p23_patches.bps_edits(raw, {program.offset + old.index(OLD_A): NEW_A,
                                       raw.index(program.sha256): hashlib.sha256(new).digest()})


def test_v1_v2_a_patched_and_modded_cia_boots_and_its_state_loads_elsewhere(
        host_lib: Path, lazpy_core: Path, files_app: tuple, tmp_path: Path) -> None:
    cia, elf = files_app
    info = title_info(cia)
    assert (info.short_title, info.title_id, info.product_code) == ("lazpy files app", TITLE_ID, "CTR-P-LAZF")

    fix, mods, state = tmp_path / "fix.bps", tmp_path / "mods", tmp_path / "v1.state"
    fix.write_bytes(patch_of(cia))
    (mods / "romfs").mkdir(parents=True)
    (mods / "romfs" / "b.txt").write_bytes(NEW_B)
    built_at = elf_file.symbols(elf)["k_built"].addr - CODE_BASE        # in the code, which loads at CODE_BASE
    (mods / "code.ips").write_bytes(p23_patches.make_ips([(built_at, struct.pack("<I", 0x22222222))]))
    original = cia.read_bytes()

    # V1: the unpacked, patched and rebuilt copy boots, and its save data is where save_dir says
    with Emulator(cia, tmp_path / "w1", core=lazpy_core, elf=elf, patch=fix, mods=mods) as emu:
        emu.run(30)
        first = files_state(emu)
        assert (emu.save_dir / "save.txt").read_bytes() == b"saved"
        emu.save_state(state)
    assert (first.magic, first.built, first.save_result) == (MAGIC, 0x22222222, 0), first
    assert (first.a, first.b, first.reads) == (NEW_A + b"\0", NEW_B[:16], 2), first
    assert cia.read_bytes() == original

    # V2: the state in another workdir, nothing left of the first one's copy; A reads b.txt again
    (tmp_path / "w1" / "libazahar-boot").rename(tmp_path / "w1" / "gone")
    with Emulator(cia, tmp_path / "w2", core=lazpy_core, elf=elf, state=state, patch=fix, mods=mods) as emu:
        emu.run(5, inputs=[(1, Buttons.A), (3, Buttons(0))])
        second = files_state(emu)
    assert (second.reads, second.b, second.built) == (first.reads + 1, NEW_B[:16], 0x22222222), second
