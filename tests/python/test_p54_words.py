"""Helpers of the phase 54 tests (no test of its own): boot the test app with a control.txt and read the words that its
measuring keys leave in memory (testapp/README.md; the layouts are the enums of testapp/source/limits.c and times.c)."""
from __future__ import annotations

import re
import struct
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from libazahar import Emulator

DONE = 0x600D0054
TICKS_PER_MS = 268111.856          # the guest clock that svcGetSystemTick counts, on every model
_WORDS = re.compile(r"words name=(\w+) addr=0x([0-9a-f]+) n=(\d+)")


def seed_of(work: Path, control: str) -> Path:
    seed = work / "seed"
    (seed / "testapp").mkdir(parents=True, exist_ok=True)
    (seed / "testapp" / "control.txt").write_text(control)
    return seed


def core_line(work: Path) -> str:
    """Print the core's version line of the boot in ``work`` (which core ran) and return it."""
    log = (work / "run" / "host.log").read_text(errors="replace")
    line = next(line for line in log.splitlines() if "version" in line and "Azahar" in line)
    print(line)
    return line


def boot(paths: Any, work: Path, control: str, *, app: Optional[Path] = None, **settings: Any) -> Emulator:
    work.mkdir(parents=True, exist_ok=True)
    emu = Emulator(app or paths.app, work / "run", sd_seed=seed_of(work, control), core=paths.core, **settings)
    core_line(work)
    return emu


def places(emu: Emulator) -> Dict[str, Tuple[int, int]]:
    """``{name: (address, count)}`` of every word set the app has announced so far."""
    log = emu.sd / "testapp" / "log.txt"
    text = log.read_text(errors="replace") if log.exists() else ""
    return {name: (int(addr, 16), int(count)) for name, addr, count in _WORDS.findall(text)}


def peek(emu: Emulator, place: Tuple[int, int]) -> Tuple[int, ...]:
    return struct.unpack(f"<{place[1]}I", emu.memory.read(place[0], 4 * place[1]))


def words(emu: Emulator, *names: str, frames: int = 3600) -> Dict[str, Tuple[int, ...]]:
    """Run until every one of ``names`` says it is done (its word 0), and return the words of each."""
    for _ in range(frames // 30):
        emu.run(30)
        found = places(emu)
        if all(name in found and peek(emu, found[name])[0] == DONE for name in names):
            return {name: peek(emu, found[name]) for name in names}
    raise AssertionError(f"no {', '.join(names)} in {frames} frames; announced: {sorted(places(emu))}")
