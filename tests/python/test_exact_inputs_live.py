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
