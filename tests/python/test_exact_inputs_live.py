"""X1 (docs/plans/phase-9.md row 904): with ``exact_inputs=True`` every scripted input is what every guest read sees
during its scripted frame, whatever the read time (0, 8, 15 ms after VBlank) and the guest's IR_RST period (the
default, and 20 ms). Five kinds (buttons, ZL/ZR, circle pad, C-stick, touch), 30 changes each, 3 repeats, and again
after ``load_state`` with each flag. Also the live NeedsLazpyCore refusal on a real lazpy.2 core.

Numbers (the per-offset table) go to runs/p9/904-live-numbers.txt and stderr."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Dict, List

import pytest

import d_helpers as dh
import p9_probe as pp
from libazahar import Emulator, NeedsLazpyCore

pytestmark = pytest.mark.slow

REPEATS = 3


def table(label: str, kind: str, got: Dict[int, List[object]], d: int) -> None:
    for ms in pp.OFFSETS_MS:
        pp.note(f"x1 {label} {kind} read@{ms}ms D={d} deltas={dict(sorted(Counter(map(str, got[ms])).items()))}")


def check_kind(label: str, kind: str, emu: Emulator, **flags) -> None:
    got, d = pp.run_kind(emu, kind, **flags)
    table(label, kind, got, d)
    for ms in pp.OFFSETS_MS:
        assert got[ms] == [0] * pp.CHANGES, (
            f"{label}: {kind} changes at the {ms} ms read are not on the predicted frame (observed minus predicted, "
            f"None = never seen, 999 = a change at no scripted frame): {got[ms]}")


@pytest.mark.parametrize("ir_ms", [0, 20], ids=["ir-default", "ir-20ms"])
def test_x1_every_change_on_its_frame(lazpy3_core, probe_app, workdir, ir_ms):
    """30 changes of each kind, 3 boots: observed minus predicted is 0 at every offset."""
    for repeat in range(REPEATS):
        folder = workdir / f"r{repeat}"
        folder.mkdir()
        with pp.boot_probe(probe_app, lazpy3_core, folder, ir_period_ms=ir_ms) as emu:
            emu.run(60)
            for kind in pp.KINDS:
                check_kind(f"ir={ir_ms or 'default'} repeat={repeat}", kind, emu, exact_inputs=True)


@pytest.mark.parametrize("flags", [dict(exact_inputs=True), dict(exact_inputs=True, stop_on_fault=True)],
                         ids=["exact", "exact+fault"])
def test_x1_after_load_state(lazpy3_core, probe_app, workdir, flags):
    """The same frames after ``load_state`` (the latch and the flag live in the frontend, not in the archive)."""
    with pp.boot_probe(probe_app, lazpy3_core, workdir) as emu:
        emu.run(60)
        state = workdir / "x1.state"
        emu.save_state(state)
        emu.run(25)
        emu.load_state(state)
        for kind in pp.KINDS:
            check_kind(f"after-load {sorted(flags)}", kind, emu, **flags)


def test_x1_flag_is_what_moves_the_frames(lazpy3_core, probe_app, workdir):
    """Control for the planted fault: without the flag at least one kind is not on the predicted frame at some read, so a
    host that drops the flag turns test_x1_every_change_on_its_frame RED."""
    off = 0
    with pp.boot_probe(probe_app, lazpy3_core, workdir) as emu:
        emu.run(60)
        for kind in pp.KINDS:
            got, d = pp.run_kind(emu, kind)
            table("flag-off", kind, got, d)
            off += sum(1 for ms in pp.OFFSETS_MS if got[ms] != [0] * pp.CHANGES)
    assert off > 0, "exact_inputs=False already lands every change on the predicted frame: the flag proves nothing"


def test_lazpy2_core_refuses_the_new_flags(old_core, host_paths, workdir):
    """A real lazpy.2 core: each flag raises NeedsLazpyCore, and the Emulator still runs after it."""
    with Emulator(host_paths.app, workdir, core=old_core) as emu:
        emu.run(5)
        for flags in (dict(exact_inputs=True), dict(stop_on_fault=True), dict(exact_inputs=True, stop_on_fault=True)):
            with pytest.raises(NeedsLazpyCore, match="lazpy.3"):
                emu.run(5, **flags)
        assert emu.run(5).stopped_by == "frames"


def _ring_view(ring) -> tuple:
    """What the guest read, frame by frame, with the two tick stamps left out of the frame on which the probe calls SVC
    0x11 (it is the one frame whose length differs by 1000 ticks between lazpy.2 and lazpy.3: patch 0015 implements that
    call, lazpy.2 does not). Every other frame, every sample and the header are compared whole."""
    skip = ring.header.svc11_frame
    return (ring.header, tuple((f.frame, f.flags, f.samples) + (() if f.frame == skip else (f.t_vblank, f.t_end))
                               for f in ring.frames))


def _digest_run(probe_app, core, folder, *, exact: bool):
    """Boot the probe app on ``core``, run the five per-kind input scripts back to back with ``exact_inputs=exact``, one
    shot on every frame. Returns (per-frame digest of the two screens, the probe ring after each kind as ``_ring_view``)."""
    from libazahar import images
    frames, rings = [], []
    with pp.boot_probe(probe_app, core, folder) as emu:
        emu.run(60)
        for kind in pp.KINDS:
            make, _extract, reset = pp.KINDS[kind]
            items = [(1, reset)] + [(f, make(i)) for i, f in enumerate(pp.change_frames())]
            for start in range(0, pp.BATCH, 64):            # a batch takes at most 64 shot frames; the held state carries over
                size = min(64, pp.BATCH - start)
                part = [(f - start, item) for f, item in items if start < f <= start + size]
                result = emu.run(size, inputs=part, shots=range(1, size + 1), exact_inputs=exact)
                assert sorted(result.shots) == list(range(1, size + 1)), f"{kind}: a shot is missing"
                for frame in sorted(result.shots):
                    shot = result.shots[frame]
                    frames.append(images.stats(shot.top).digest + images.stats(shot.bottom).digest)
            rings.append(_ring_view(pp.read_ring(emu)))
    return frames, rings


def test_s1_flag_off_is_bit_exact_with_lazpy2(lazpy3_core, old_core, probe_app, workdir):
    """S1 (docs/reviews/p9-as-built.md): one input script on the probe app, ``exact_inputs=False`` on the lazpy.3 core and
    on a lazpy.2 core: every per-frame screen digest, and the probe ring (what the guest read on each frame), are equal.
    The plant (LAZ_TEST_PLANT_RED=1) turns the flag on for the lazpy.3 run and must fail."""
    import os
    plant = os.environ.get("LAZ_TEST_PLANT_RED") == "1"
    (workdir / "new").mkdir()
    (workdir / "old").mkdir()
    new_frames, new_rings = _digest_run(probe_app, lazpy3_core, workdir / "new", exact=plant)
    old_frames, old_rings = _digest_run(probe_app, old_core, workdir / "old", exact=False)
    distinct = len(set(new_frames))
    pp.note(f"s1 frames={len(new_frames)} distinct screen digests={distinct} plant={plant}")
    assert len(new_frames) == len(old_frames) == len(pp.KINDS) * pp.BATCH
    first = next((i for i, (a, b) in enumerate(zip(new_frames, old_frames)) if a != b), None)
    assert first is None, f"screen digests differ first at script frame {first}"
    assert new_rings == old_rings, "the probe ring (what the guest read per frame) differs between lazpy.3 and lazpy.2"
