#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""What rewind costs (row V4 of docs/plans/phase-21.md). A measurement, not a test: there is no limit to fail.

    python3 -I tools/rewind_cost.py SCENE... --workdir DIR [--frames 1800] [--core PATH] [--json FILE]

SCENE is a name or a scene file of tools/scenes.py. Per scene two copies run, one after the other, without and with
``Rewind()``: frames per second over ``--frames`` frames; each point's seconds and bytes; one ``back(300)`` (less when
fewer frames can be reached, and the table says how many); then 300 times ``run(1)``. Run it once per machine, on a
quiet one (tools/quiet_run.py), with DIR on an SSD: it stops when DIR's disk has less than 4 GB free. LAZ_HOST names the
host library. DIR/<scene number> must not exist.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenes  # noqa: E402  (puts the package and the test helpers on sys.path)
from libazahar import Emulator, Rewind, _paths, _rewind  # noqa: E402

NEEDED_FREE = 4 * 10 ** 9
BACK_FRAMES = 300
SINGLE_RUNS = 300


def timed(call) -> float:
    began = time.monotonic()
    call()
    return time.monotonic() - began


def watch_points(emu: Emulator, points: List[dict]) -> None:
    """Time every point the emulator saves from now on and note its size."""
    rewinder = emu._rewind
    save = rewinder._save

    def timed_save(frame: int) -> None:
        kept = len(rewinder.ring.points)
        newest = rewinder.ring.points[-1] if kept else None
        seconds = timed(lambda: save(frame))
        if rewinder.ring.points and rewinder.ring.points[-1] is not newest:
            points.append({"frame": frame, "seconds": seconds, "bytes": rewinder.ring.points[-1].bytes})

    rewinder._save = timed_save


def measure(spec: str, folder: Path, core: Path, frames: int, on: bool) -> dict:
    """One copy of the scene, with or without rewind."""
    emu = scenes.open_scene(spec, folder / ("on" if on else "off"), core, base=folder / "base")
    out: dict = {}
    with emu:
        if on:
            _rewind.attach(emu, Rewind())
            out["points"] = []
            watch_points(emu, out["points"])
        inputs = scenes.walk(spec, frames)
        out["seconds"] = timed(lambda: emu.run(frames, inputs=inputs))
        out["fps"] = frames / out["seconds"]
        if on:
            back = min(BACK_FRAMES, emu.frame_total - emu.rewind_range[0])
            out["back_frames"] = back
            out["back_seconds"] = timed(lambda: emu.back(back))
        saved = len(out.get("points", ()))
        out["single_runs_seconds"] = timed(lambda: [emu.run(1) for _ in range(SINGLE_RUNS)])
        if on:
            del out["points"][saved:]       # a point saved in the loop above is not part of the column
    return out


def line(name: str, off: dict, on: dict) -> str:
    points = on["points"]
    seconds = sum(p["seconds"] for p in points) / len(points) if points else 0.0
    megabytes = sum(p["bytes"] for p in points) / len(points) / 2 ** 20 if points else 0.0
    return (f"| {name} | {off['fps']:.0f} | {on['fps']:.0f} | {len(points)} | {seconds:.2f} | {megabytes:.1f} | "
            f"{on['back_seconds']:.2f} ({on['back_frames']}) | {off['single_runs_seconds']:.2f} | "
            f"{on['single_runs_seconds']:.2f} |")


HEAD = ("| scene | frames/s off | frames/s on | points | s per point | MiB per point | back s (frames) | "
        f"{SINGLE_RUNS} x run(1) s off | {SINGLE_RUNS} x run(1) s on |\n" + "|---" * 9 + "|")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenes", nargs="+", metavar="SCENE")
    parser.add_argument("--workdir", required=True, type=Path)
    parser.add_argument("--frames", type=int, default=1800)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    if args.frames < 1:
        parser.error("--frames must be 1 or more")
    args.workdir.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(args.workdir).free
    print(f"free space: {free / 10 ** 9:.1f} GB")
    if free < NEEDED_FREE:
        print(f"rewind_cost: {NEEDED_FREE / 10 ** 9:.0f} GB free are needed", file=sys.stderr)
        return 1
    core = args.core or _paths.core_path()
    results, lines = {}, []
    for number, spec in enumerate(args.scenes):
        name = Path(spec).stem
        folder = args.workdir / str(number)
        folder.mkdir()
        off = measure(spec, folder, core, args.frames, on=False)
        on = measure(spec, folder, core, args.frames, on=True)
        results[name] = {"frames": args.frames, "off": off, "on": on}
        lines.append(line(name, off, on))
    print(HEAD)
    print("\n".join(lines))
    if args.json:
        args.json.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
