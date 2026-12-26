"""Row A2 of docs/plans/roadmap-5.md 4.5: the test app gets the arguments of ``Emulator(args=)``, also after a reset,
and without the option it gets none. Two boots."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import pytest

from conftest import HostPaths, need_source_app
from libazahar import Emulator

pytestmark = pytest.mark.slow


def seen_by_the_app(emu: Emulator) -> Tuple[int, List[bytes]]:
    """libctru's ``__system_argc`` and the strings of ``__system_argv``."""
    count = emu.memory.u32("__system_argc")
    table = emu.memory.u32("__system_argv")
    return count, [emu.memory.read(emu.memory.u32(table + 4 * i), 32).split(b"\0")[0] for i in range(count)]


def test_a2_the_app_gets_them_also_after_a_reset(host_paths: HostPaths, tmp_path: Path) -> None:
    elf = need_source_app()
    want = (3, [b"sdmc:/" + host_paths.app.name.encode(), b"--level", b"3"])
    with Emulator(host_paths.app, tmp_path / "w", core=host_paths.core, elf=elf, args=["--level", "3"]) as emu:
        emu.run(60)
        assert seen_by_the_app(emu) == want
        emu.reset()
        emu.run(60)
        assert seen_by_the_app(emu) == want
    with Emulator(host_paths.app, tmp_path / "plain", core=host_paths.core, elf=elf) as emu:
        emu.run(60)
        assert seen_by_the_app(emu) == (0, [])
