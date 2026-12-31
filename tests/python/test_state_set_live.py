# SPDX-License-Identifier: GPL-3.0-or-later
"""A saved state holds only values the core set (patch 0080). macOS fills fresh heap memory with 0xAA when
``MallocScribble`` is set, so a field nobody gave a start value differs between a plain run and a filled one. Each
scene boots once each way, in the same folder, and the two unpacked states must be equal everywhere."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, List

import pytest

import testapp_log as tl
from conftest import need_source_app
from dsp_component import write_component
from libazahar import Emulator
from test_p57_core_live import _unpacked

pytestmark = [pytest.mark.slow, pytest.mark.skipif(sys.platform != "darwin", reason="MallocScribble is macOS's")]

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
TONE = REPO / "build" / "testapp-tone.3dsx"
FILL = "MallocScribble"
# Files (the log, sdtime's writes, wakes' and origin's reads), the second core, kernel objects made and closed
# (limits), 3D drawing with textures and both eyes, microphone and motion sensors. origin's fatal frame is not reached.
BUSY = dict(draw="3d", cube=1, view=1, stereo=1, bp=2, busy=20, origin=150, limits=1, core1=1, svcinfo=1, sdtime=1,
            wakes=1, mic=1, motion=1)


def test_the_fill_works(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without this the other tests would pass on a system that ignores the variable."""
    code = ("import ctypes; c = ctypes.CDLL(None); c.malloc.restype = ctypes.c_void_p; "
            "p = c.malloc(ctypes.c_size_t(512)); print(ctypes.string_at(p, 512).count(0xAA))")
    monkeypatch.setenv(FILL, "1")
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
    assert int(out) == 512, out


def _state(host_paths: Any, core: Path, folder: Path, scene: str) -> bytes:
    """A fresh boot of ``scene`` and its unpacked state, without the time of saving."""
    seed = folder / "seed"
    if scene == "sound":
        write_component(seed)
        (seed / "tone").mkdir(parents=True, exist_ok=True)
        (seed / "tone" / "control.txt").write_text("voices=2\n")
        app, elf, frames = TONE, None, 200
    else:
        keys = BUSY if scene == "busy" else {}
        tl.write_control(seed, **keys)
        app, elf, frames = host_paths.app, ELF, 140 if keys else 100
    with Emulator(app, folder / "run", sd_seed=seed, core=core, elf=elf, fixed_ids=True) as emu:
        emu.run(frames)
        emu.save_state(folder / "state")
        state = (folder / "state").read_bytes()
    shutil.rmtree(folder)  # the next boot runs in the same folder: the state holds the paths of the run
    return _unpacked(state)


def _places(one: bytes, two: bytes) -> List[List[int]]:
    """The differing stretches of two states as [first, last]; bytes at most 4 apart are one stretch."""
    found: List[List[int]] = []
    block = 1 << 16
    for base in range(0, min(len(one), len(two)), block):
        if one[base:base + block] == two[base:base + block]:
            continue
        for i in range(base, min(base + block, len(one), len(two))):
            if one[i] != two[i]:
                if found and i - found[-1][1] <= 4:
                    found[-1][1] = i
                else:
                    found.append([i, i])
    return found


@pytest.mark.parametrize("scene", ["plain", "busy", "sound"])
def test_a_state_holds_only_set_values(host_paths, lazpy_core: Path, workdir: Path, monkeypatch: pytest.MonkeyPatch,
                                       scene: str) -> None:
    need_source_app(ELF)
    if scene == "sound" and not TONE.is_file():
        pytest.skip(f"needs {TONE}: run make testapp-tone")
    folder = workdir / "same"
    monkeypatch.delenv(FILL, raising=False)
    plain = _state(host_paths, lazpy_core, folder, scene)
    monkeypatch.setenv(FILL, "1")
    filled = _state(host_paths, lazpy_core, folder, scene)
    places = _places(plain, filled)
    print(f"U {scene}: state {len(plain)} and {len(filled)} bytes, {len(places)} places differ")
    for first, last in places[:60]:
        print(f"  {first} +{last - first + 1} {plain[first:last + 1][:12].hex()} -> {filled[first:last + 1][:12].hex()}")
    assert (len(plain), len(places)) == (len(filled), 0), len(places)


def test_an_older_state_loads(host_paths, lazpy_core: Path, workdir: Path) -> None:
    """A state made with the core before patch 0080 (LAZ_OLD_CORE) loads here and runs on to the same counts."""
    old = os.environ.get("LAZ_OLD_CORE")
    if not old:
        pytest.skip("LAZ_OLD_CORE names no core to compare with")
    need_source_app(ELF)
    seed = workdir / "seed"
    tl.write_control(seed, **BUSY)
    state = workdir / "old.state"
    seen = {}
    for name, core in (("old", Path(old)), ("new", lazpy_core)):
        with Emulator(host_paths.app, workdir / "run", sd_seed=seed, core=core, elf=ELF, fixed_ids=True) as emu:
            if name == "old":
                emu.run(140)
                emu.save_state(state)
            else:
                emu.load_state(state)
            after = [(emu.run(1).stop, emu.cycles) for _ in range(5)]
            seen[name] = after, emu.memory.read(0x00100000, 0x1000)
        shutil.rmtree(workdir / "run")
    print(f"U old state on the new core: cycles {[c for _, c in seen['old'][0]]} and {[c for _, c in seen['new'][0]]}")
    assert seen["old"] == seen["new"]
