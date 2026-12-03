"""Restore-boot probe (item laz-906, L2): rounds of side-by-side emulators, each booting from a restored state.

    python -I tools/restore_probe.py --core <dll> --app build/testapp.3dsx --workdir <dir> [--rounds 3] [--copies 2] [--frames 120]

One emulator boots the app and saves a state; then each round starts ``--copies`` emulators at once from it (``state=``),
runs ``--frames`` frames and closes. A copy that dies prints ``CRASH`` with the exit code and the last log lines. Keep
``--copies`` at 2 or below on the shared PC. Exit code 0 when every copy survived, 1 when one crashed (or the one that makes the state failed), 2 on a bad argument.
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
from pathlib import Path
from typing import Dict, List, Optional

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))

from libazahar import Emulator, HostCrashed, LibAzaharError      # noqa: E402


def one_copy(app: Path, state: Path, folder: Path, frames: int, out: Dict[int, str], index: int) -> None:
    """Boot from ``state``, run ``frames`` frames; store one result line in ``out[index]``."""
    try:
        with Emulator(app, folder, state=state) as emu:
            emu.run(frames)
        out[index] = "ok"
    except HostCrashed as exc:
        out[index] = (f"CRASH exit_code={exc.returncode} (0x{exc.returncode & 0xFFFFFFFF:08X})\n"
                      f"  host.log tail: {exc.log_tail.strip()[-600:]!r}\n  worker.err tail: {exc.err_tail.strip()[-600:]!r}")
    except LibAzaharError as exc:
        out[index] = f"ERROR {type(exc).__name__}: {str(exc)[:600]}"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--core", type=Path, required=True)
    ap.add_argument("--app", type=Path, default=REPO / "build" / "testapp.3dsx")
    ap.add_argument("--workdir", type=Path, required=True)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--copies", type=int, default=2)
    ap.add_argument("--frames", type=int, default=120)
    args = ap.parse_args(argv)
    if args.rounds < 1 or not 1 <= args.copies <= 2 or args.frames < 1 or not args.core.is_file() or not args.app.is_file():
        print("restore_probe: bad argument (--copies 1 or 2; --core and --app must be files)", file=sys.stderr)
        return 2
    os.environ["LAZ_CORE"] = str(args.core.resolve())
    os.environ.setdefault("LAZ_MAX_INSTANCES", str(args.copies))
    args.workdir.mkdir(parents=True, exist_ok=True)
    state = args.workdir / "probe.state"
    try:
        with Emulator(args.app, args.workdir / "maker") as emu:
            emu.run(60)
            emu.save_state(state)
    except LibAzaharError as exc:
        print(f"restore_probe: the emulator that makes the state failed: {type(exc).__name__}: {str(exc)[:600]}",
              file=sys.stderr)
        return 1
    print(f"core={args.core} copies={args.copies} frames={args.frames} state={state.stat().st_size} bytes")
    bad = 0
    for rnd in range(1, args.rounds + 1):
        results: Dict[int, str] = {}
        threads = [threading.Thread(target=one_copy, args=(args.app, state, args.workdir / f"r{rnd}c{i}", args.frames,
                                                           results, i)) for i in range(args.copies)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        for i in range(args.copies):
            print(f"round {rnd} copy {i}: {results.get(i, 'no result')}")
            bad += results.get(i) != "ok"
    print(f"restore_probe: {bad} of {args.rounds * args.copies} copies failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
