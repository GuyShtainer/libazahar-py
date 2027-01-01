"""Phase 53, the memory and Old-model patches of core lazpy.10 (0050 to 0053, 0055): rows C1, C2 and C8 of
docs/plans/phase-53.md section 9, and the guest memory after a state load (patch 0053).

One boot a fixture, one small test a part. Needs our patched core (LAZ_CORE) and build/testapp.3dsx.
  LAZ_REF_CORE   the lazpy.9 core C2 compares pictures with (C2 is skipped without it)
  LAZ_P53_RUN    where the runs go (default: pytest's temporary folder)
C1 needs macOS `footprint`; it sets MallocLargeCache=0, as the host does for free_state_buffers."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict

import pytest

import testapp_log
from core_kind import is_lazpy_core
from libazahar import Emulator


REPO = Path(__file__).resolve().parents[2]
APP = REPO / "build" / "testapp.3dsx"
CORE = os.environ.get("LAZ_CORE", "")
LIMIT_MB = 1024
BLOCK = 0x10000          # more than a host page on every system
MARK = 0xA5A5A5A5

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not is_lazpy_core(CORE) or not APP.is_file(),
                                                   reason="needs LAZ_CORE (a lazpy core) and build/testapp.3dsx")]


@pytest.fixture(scope="module")
def run_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    given = os.environ.get("LAZ_P53_RUN")
    return Path(given) if given else tmp_path_factory.mktemp("p53core1")


def _seed(root: Path, **keys: object) -> Path:
    testapp_log.write_control(root, **keys)
    return root


def _footprint_mb(pid: int) -> float:
    text = subprocess.run(["footprint", str(pid)], capture_output=True, text=True, errors="replace").stdout
    found = re.search(r"Footprint:\s+([\d.]+)\s+(KB|MB|GB)", text)
    assert found, "footprint printed no total"
    return float(found.group(1)) * {"KB": 1 / 1024, "MB": 1, "GB": 1024}[found.group(2)]


@pytest.fixture(scope="module")
def memory_per_copy(run_root: Path) -> Dict[str, float]:
    """C1: a fresh boot (600 frames, one save), then a boot from that state and 3 saves."""
    if sys.platform != "darwin":
        pytest.skip("C1 reads the footprint with macOS `footprint`")
    before = os.environ.get("MallocLargeCache")
    os.environ["MallocLargeCache"] = "0"
    seed = _seed(run_root / "c1-seed", draw="3d", cube=1)
    state = run_root / "c1.state"
    seen: Dict[str, float] = {}
    try:
        with Emulator(APP, run_root / "c1-fresh", sd_seed=seed) as emu:
            emu.run(600)
            seen["fresh"] = _footprint_mb(emu._client.pid)
            emu.save_state(state)
        with Emulator(APP, run_root / "c1-state", state=state) as emu:
            emu.run(600)
            seen["state"] = _footprint_mb(emu._client.pid)
            for _ in range(3):
                emu.save_state(run_root / "c1-again.state")
            emu.run(60)
            seen["saved3"] = _footprint_mb(emu._client.pid)
    finally:
        if before is None:
            del os.environ["MallocLargeCache"]
        else:
            os.environ["MallocLargeCache"] = before
    print("C1 footprint MB:", {k: round(v) for k, v in seen.items()})
    return seen


@pytest.mark.parametrize("when", ["fresh", "state", "saved3"])
def test_c1_one_copy_takes_at_most_one_gigabyte(memory_per_copy: Dict[str, float], when: str) -> None:
    assert memory_per_copy[when] <= LIMIT_MB


def _zero_block(emu: Emulator, window: str) -> int:
    """The address of the last all-zero block in the last run of `window`."""
    domain = [d for d in emu.memory.domains() if d.name.split(".")[0] == window][-1]
    for addr in range(domain.base + domain.size - BLOCK, domain.base - 1, -BLOCK):
        if emu.memory.read(addr, BLOCK) == bytes(BLOCK):
            return addr
    raise AssertionError(f"no zero block in {domain.name}")


@pytest.fixture(scope="module")
def loaded_memory(run_root: Path) -> Dict[str, int]:
    """Patch 0053: one word deep inside an empty block, saved, overwritten and loaded back. The word is not the first
    of its page: a load that judges a page empty by its first bytes would lose it."""
    seen: Dict[str, int] = {}
    with Emulator(APP, run_root / "load", sd_seed=_seed(run_root / "load-seed", draw="3d", cube=1)) as emu:
        emu.run(120)
        at = {window: _zero_block(emu, window) + 0x104 for window in ("linear", "vram")}
        for addr in at.values():
            emu.memory.write_u32(addr, MARK)
        emu.save_state(run_root / "load.state")
        for addr in at.values():
            emu.memory.write_u32(addr, ~MARK & 0xFFFFFFFF)
        emu.load_state(run_root / "load.state")
        for window, addr in at.items():
            seen[window] = emu.memory.u32(addr)
        emu.run(30)
    return seen


@pytest.mark.parametrize("window", ["linear", "vram"])
def test_a_load_brings_back_what_was_saved(loaded_memory: Dict[str, int], window: str) -> None:
    assert loaded_memory[window] == MARK


def _picture(core: str, run_root: Path, name: str) -> bytes:
    seed = _seed(run_root / (name + "-seed"), draw="3d", cube=1, uploads=8)
    with Emulator(APP, run_root / name, sd_seed=seed, core=core) as emu:
        emu.run(300)
        return b"".join(shot.tobytes() for shot in emu.screens())


def test_c2_uploaded_textures_look_as_with_lazpy9(run_root: Path) -> None:
    reference = os.environ.get("LAZ_REF_CORE")
    if not reference:
        pytest.skip("C2 needs LAZ_REF_CORE")
    new, old = _picture(CORE, run_root, "c2-new"), _picture(reference, run_root, "c2-ref")
    assert any(new)
    assert new == old


@pytest.fixture(scope="module")
def old_console(run_root: Path) -> Dict[str, int]:
    """C8: testapp on an Old 3DS with 64 MB asked for. The ZL, ZR and C-stick half of C8 is not here: libctru opens
    ir:rst only on a New 3DS, so testapp reads none of them on an Old one with any core."""
    options = {"citra_lazpy_3dsx_memory": "64"}
    try:
        emu = Emulator(APP, run_root / "c8", model="old", options=options)
    except Exception as exc:          # a core before lazpy.10 has no such option: it shows its own size
        if "citra_lazpy_3dsx_memory" not in str(exc):
            raise
        emu = Emulator(APP, run_root / "c8-without", model="old")
    with emu:
        emu.run(120)
        return {"memory": emu.memory.u32(0x1FF80040)}


