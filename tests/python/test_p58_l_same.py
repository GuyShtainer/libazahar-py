"""Phase 58, G4: with the pixel count off, core lazpy.14 does what the core before it did: the draw rows, the saved state
and the guest's clock over 60 frames of the 3D scene, and the host time. LAZ_OLD_CORE names the core before; without it,
skipped. The times are host times: run this file alone.

The state is compared whole, unpacked. A few of its bytes differ between two runs of the core before (leftovers of the
host's memory, never set by the core): their 16 byte blocks are named in the output, left out, and limited in number.
Patch 0080 is to make them 0."""
from __future__ import annotations

import os
import shutil
import statistics
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List, Tuple

import pytest

from conftest import need_source_app
from test_p54_words import boot
from test_p57_core_live import _END, _unpacked

pytestmark = pytest.mark.slow

CONTROL = "draw=3d\nview=1\n"
BLOCK = 16


def unset(one: bytes, two: bytes) -> List[int]:
    """The ``BLOCK`` byte blocks in which two runs of one core differ: a state holds a few bytes that the core never
    sets (leftovers of the host process, 33 of 300 million here)."""
    return [at for start in range(0, len(one), 1 << 16) if one[start:start + (1 << 16)] != two[start:start + (1 << 16)]
            for at in range(start, min(start + (1 << 16), len(one)), BLOCK) if one[at:at + BLOCK] != two[at:at + BLOCK]]


def without(state: bytes, blocks: List[int]) -> bytes:
    out = bytearray(state)
    for at in blocks:
        out[at:at + BLOCK] = bytes(len(out[at:at + BLOCK]))
    return bytes(out)


def cores(paths: Any) -> Tuple[Path, Path]:
    old = os.environ.get("LAZ_OLD_CORE")
    if not old:
        pytest.skip("not run: LAZ_OLD_CORE is not set; set it to the core before lazpy.14's pixel count")
    need_source_app(paths.app.with_suffix(".elf"))
    return Path(old), paths.core


def named(state: bytes, blocks: List[int]) -> str:
    """Each block by its place: an offset in guest memory, or one after its end (kernel, GPU and movie)."""
    end = state.rfind(_END) + len(_END)
    return ", ".join(f"{at}" if at < end else f"end+{at - end}" for at in blocks) or "none"


def play(paths: Any, core: Path, work: Path, watched: bool) -> Tuple[List[Any], bytes]:
    """``(clock, rows)`` of 60 frames from frame 90 on, and the whole state saved there, unpacked."""
    seen: List[Any] = []
    with boot(SimpleNamespace(app=paths.app, core=core), work, CONTROL, model="new") as emu:
        if watched:
            emu.gpu.watch(draws=True)
        emu.run(90)
        for _ in range(60):
            emu.run(1)
            rows = tuple((row.kind, row.address, row.vertices, row.width, row.height, row.pixels, row.followed)
                         for row in emu.gpu.draws()) if watched else ()
            seen.append((emu.cycles, rows))
        dsp = next(d for d in emu.memory.domains() if d.name.startswith("dsp"))
        emu.memory.write(dsp.base + dsp.size - len(_END), _END)
        emu.save_state(work / "state")
    state = _unpacked((work / "state").read_bytes())
    shutil.rmtree(work)  # the next core runs in the same folder: the state holds the paths of the run
    end = state.rfind(_END)
    assert end >= 0 and len(state) - end < 4 << 20, (end, len(state))
    return seen, state


@pytest.mark.parametrize("watched", [False, True], ids=["nothing watched", "draws watched"])
def test_g4_with_the_count_off_the_core_does_what_the_one_before_did(host_paths: Any, tmp_path: Path,
                                                                     watched: bool) -> None:
    old, new = cores(host_paths)
    before, state_before = play(host_paths, old, tmp_path / "same", watched)
    again, state_again = play(host_paths, old, tmp_path / "same", watched)
    now, state_now = play(host_paths, new, tmp_path / "same", watched)
    assert again == before, "the core before differs from itself"
    if watched:
        assert any(rows for _, rows in now), "no draw in 60 frames"
    assert [clock for clock, _ in now] == [clock for clock, _ in before], "the guest's clock differs"
    assert [rows for _, rows in now] == [rows for _, rows in before], "the draw rows differ"
    assert len(state_before) == len(state_again) == len(state_now), "the saved states differ in length"
    blocks = unset(state_before, state_again)
    different = unset(without(state_before, blocks), without(state_now, blocks))
    print(f"G4 state {len(state_now)} bytes, {len(state_now) - state_now.rfind(_END) - len(_END)} of them after guest "
          f"memory; {len(blocks)} blocks left out ({named(state_before, blocks)}), {len(different)} others differ "
          f"({named(state_before, different[:32])})")
    assert len(blocks) <= 32, "more than a few unset bytes: nothing was compared"
    assert not different, f"the saved states differ at {named(state_before, different[:8])}"


def seconds(paths: Any, core: Path, work: Path, watched: bool) -> float:
    with boot(SimpleNamespace(app=paths.app, core=core), work, CONTROL, model="new") as emu:
        if watched:
            emu.gpu.watch(draws=True)
        emu.run(30)
        start = time.perf_counter()
        emu.run(3000)
        return time.perf_counter() - start


@pytest.mark.parametrize("watched", [False, True], ids=["nothing watched", "draws watched"])
def test_g4_with_the_count_off_no_time_is_lost(host_paths: Any, tmp_path: Path, watched: bool) -> None:
    old, new = cores(host_paths)
    both = {"old": old, "new": new}
    times: dict = {"old": [], "new": []}
    for turn in range(7):
        for name in ("old", "new") if turn % 2 == 0 else ("new", "old"):
            times[name].append(seconds(host_paths, both[name], tmp_path / f"{name}{turn}", watched))
            shutil.rmtree(tmp_path / f"{name}{turn}")
    mid = {name: statistics.median(found) for name, found in times.items()}
    print(f"G4 time, median of 7: old {mid['old']:.3f} s, new {mid['new']:.3f} s, new/old {mid['new'] / mid['old']:.4f}; "
          + " ".join(f"{name}={[round(v, 3) for v in found]}" for name, found in times.items()))
    assert mid["new"] / mid["old"] <= 1.02
