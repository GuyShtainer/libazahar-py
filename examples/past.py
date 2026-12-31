#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Who wrote that? Follow a bad pointer back after a crash (docs/USING.md 12x), on the source-built test app.

    make testapp
    PYTHONPATH=python python3 examples/past.py

The test app's key origin=40 stores a bad address, copies it to a pointer two frames later and reads through the pointer
two frames after that, which crashes. Needs our core (tools/fetch.sh --lazpy-core, or LAZ_CORE)."""
from __future__ import annotations

from pathlib import Path

from libazahar import Emulator, Rewind

REPO = Path(__file__).resolve().parents[1]
WORK = REPO / "runs" / "example-past"


def main() -> None:
    (WORK / "seed" / "testapp").mkdir(parents=True, exist_ok=True)
    (WORK / "seed" / "testapp" / "control.txt").write_text("origin=40\n")
    with Emulator(REPO / "build" / "testapp.3dsx", WORK / "run", sd_seed=WORK / "seed", fresh_sd=True,
                  elf=REPO / "build" / "testapp.elf", rewind=Rewind(every=20, debug=True)) as emu:
        result = emu.run(100)
        print(f"frame {emu.frame_total}: {result.stopped_by}, {result.crash.exception if result.crash else ''}")
        fault = emu.past.fault()
        assert fault is not None
        print(f"{fault.kind} of {fault.size} bytes at {fault.addr:#010x} in {fault.function}")
        # Stand before the failing load. It reads through a register that origin_use loaded from origin_ptr, and
        # origin_copy loaded what it stores there from origin_src (GDB's or section 12k's listing shows both).
        emu.past.fault(go=True)
        for name in ("origin_ptr", "origin_src"):
            place = emu.past.last(name, "w", go=True)       # the last write, and the guest goes there
            print(f"{name}: written in frame {place.frame} by {place.function}, held {place.value.hex()} before")
    print("past ok")


if __name__ == "__main__":
    main()
