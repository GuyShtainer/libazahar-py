"""Shared helpers of the phase 9 live tests: boot the probe app with its control file, read its log ring, and the
per-kind input scripts of the exact-inputs test (docs/plans/phase-9.md, rows 904 and 905)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import probe_ring as pr
from libazahar import Buttons, Circle, CStick, Emulator, Touch

REPO = Path(__file__).resolve().parents[2]
NUMBERS = REPO / "runs" / "p9" / "904-live-numbers.txt"
RING_BYTES = pr.HEADER_SIZE + 512 * pr.SLOT_SIZE
OFFSETS_MS = (0, 8, 15)


def note(line: str) -> None:
    """One line to stderr and to runs/p9/904-live-numbers.txt (the report's tables are cut from it)."""
    print(line, file=sys.stderr)
    NUMBERS.parent.mkdir(parents=True, exist_ok=True)
    with open(NUMBERS, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def boot_probe(probe_app: Tuple[Path, Path], core: Path, workdir: Path, *, ir_period_ms: int = 0, fault_frame: int = 0,
               exit_at: int = 0, **kwargs) -> Emulator:
    """An Emulator on the probe app with ``sdmc:/probe/control.txt`` holding the non-zero settings."""
    app, elf = probe_app
    seed = workdir / "seed"
    (seed / "probe").mkdir(parents=True, exist_ok=True)
    lines = [f"{k}={v}" for k, v in (("ir_period_ms", ir_period_ms), ("fault_frame", fault_frame),
                                      ("exit_at", exit_at)) if v]
    (seed / "probe" / "control.txt").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return Emulator(app, workdir / "run", sd_seed=seed, elf=elf, core=core, **kwargs)


def read_ring(emu: Emulator) -> pr.Ring:
    return pr.parse_ring(emu.memory.read("g_probe_ring", RING_BYTES))


# kind -> (items for the changes, extractor of one sample, reset item, what the guest field is)
def _buttons(i: int):
    return Buttons(1 << (i % 8))


def _zlzr(i: int):
    return (Buttons.ZL, Buttons.ZR, Buttons.ZL | Buttons.ZR)[i % 3]


def _circle(i: int):
    v = 6000 + 700 * i
    return Circle(v if i % 2 == 0 else -v, -v if i % 3 == 0 else v)


def _cstick(i: int):
    v = 6000 + 700 * i
    return CStick(-v if i % 2 == 0 else v, v if i % 3 == 0 else -v)


def _touch(i: int):
    return Touch(20 + 9 * i, 30 + 6 * i)


KINDS: Dict[str, Tuple[Callable[[int], object], Callable[[pr.Sample], tuple], object]] = {
    "buttons": (_buttons, lambda s: (s.hid_keys & 0xFFF,), Buttons(0)),
    "zl_zr": (_zlzr, lambda s: (s.ir_keys & 0xC000,), Buttons(0)),
    "circle": (_circle, lambda s: (s.circle_x, s.circle_y), Circle(0, 0)),
    "cstick": (_cstick, lambda s: (s.cstick_x, s.cstick_y), CStick(0, 0)),
    "touch": (_touch, lambda s: (s.touch_x, s.touch_y), Touch.up),
}
CHANGES = 30
SPACING = 8
FIRST = 10                      # batch frame of the first change; a reset of the kind's own field sits at frame 1
BATCH = FIRST + SPACING * CHANGES + 10


def change_frames() -> List[int]:
    return [FIRST + SPACING * i for i in range(CHANGES)]


def run_kind(emu: Emulator, kind: str, **flags) -> Tuple[Dict[int, List[Optional[int]]], int]:
    """Run one batch of 30 changes of ``kind``; returns ({offset ms: [observed slot - predicted slot per change]}, D).
    A change that was not seen is None; a transition at no predicted slot adds a 999.

    Predicted slot of the change at batch frame f: the guest logs one slot per VBlank, so slot = absolute frame of f
    minus D, where D = (last absolute frame) - (slots logged), read at the end of the batch (the VBlank that ends the
    batch is not logged yet). Rule (b'): the entry for frame f is written just before VBlank f, so a read after that
    VBlank sees it at every offset."""
    make, extract, reset = KINDS[kind]
    items = [(1, reset)] + [(f, make(i)) for i, f in enumerate(change_frames())]
    result = emu.run(BATCH, inputs=items, **flags)
    ring = read_ring(emu)
    d = result.last_frame - ring.header.head
    by_slot = {fr.frame: fr for fr in ring.frames}
    out: Dict[int, List[Optional[int]]] = {}
    for j, ms in enumerate(OFFSETS_MS):
        series = {k: extract(fr.samples[j]) for k, fr in by_slot.items()}
        lo = result.first_frame - 1 + 3 - d
        changes = sorted(k for k in series if k > lo and k - 1 in series and series[k] != series[k - 1])
        predicted = [result.first_frame - 1 + f - d for f in change_frames()]
        deltas: List[Optional[int]] = []
        for p in predicted:
            near = [k for k in changes if abs(k - p) <= 3]
            deltas.append(near[0] - p if near else None)
        extra = [k for k in changes if all(abs(k - p) > 3 for p in predicted)]
        out[ms] = deltas + [999] * len(extra)
    return out, d
