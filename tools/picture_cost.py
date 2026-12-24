#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The cost of one raw picture per frame (docs/plans/phase-19.md, row M3).

    python3 -I tools/quiet_run.py --log O/load.tsv -- python3 -I tools/picture_cost.py \
        --scene testapp-3d [--scene SCENE.json] --repeats 5 --core C --out O [--plant slow]

Three ways over the same 600 frames, in turn: (a) ``run(600)``; (b) ``run(1)`` 600 times; (c) ``run(1)``, ``screens()``
and a copy of both, 600 times. Each way starts from one raw state taken at the scene's start, runs 30 untimed frames
and is then timed. Pass: the lowest (c) of every scene is above 60 frames a second. A pass counts on a loaded machine;
a fail there is ``LOADED``, not ``FAIL``. ``--plant slow`` adds a 20 ms sleep per picture, so (c) must fail whatever
the load. The machine counts as loaded unless ``tools/quiet_run.py`` runs this and has seen only quiet so far.
Writes ``picture_cost.json`` (``picture_cost-plant-slow.json``) in ``--out``; the work folders are deleted at the end.
The Windows side of this script has not been run yet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import signal
import statistics
import sys
import time
from pathlib import Path
from typing import List, Optional

REPO = Path(__file__).resolve().parents[1]
for _folder in (REPO / "tools", REPO / "python"):
    sys.path.insert(0, str(_folder))
import quiet_run  # noqa: E402
import scenes  # noqa: E402
from libazahar import Emulator, _paths, images  # noqa: E402

FRAMES = 600
SETTLE_FRAMES = 30              # untimed, after each state load
LIMIT_FPS = 60.0
PLANT_SLEEP_S = 0.020
WAYS = ("a", "b", "c")


def timed_way(emu: Emulator, way: str, inputs: list, sleep_s: float) -> float:
    """Run ``FRAMES`` frames in this way and return the wall seconds; ``sleep_s`` is added after each picture."""
    by_frame: dict = {}
    for frame, item in inputs:
        by_frame.setdefault(frame, []).append((1, item))
    begin = time.perf_counter()
    if way == "a":
        emu.run(FRAMES, inputs=inputs)
    else:
        for frame in range(1, FRAMES + 1):
            emu.run(1, inputs=by_frame.get(frame, ()))
            if way == "c":
                # numpy gives views of the instance's map (copy them); without numpy they are bytes copies already
                kept = [s if isinstance(s, bytes) else s.copy() for s in emu.screens()]
                if sleep_s:
                    time.sleep(sleep_s)
                del kept
    return time.perf_counter() - begin


def measure(spec: str, workdir: Path, core: Path, repeats: int, sleep_s: float) -> dict:
    """One scene: every raw time, and a digest of the last picture of each way (equal when the ways ran alike)."""
    inputs = scenes.walk(spec, FRAMES)
    rows: List[dict] = []
    with scenes.open_scene(spec, workdir, core) as emu:
        start_frame = emu.frame_total
        state = emu.save_raw_state()
        for repeat in range(1, repeats + 1):
            for way in WAYS:
                emu.load_raw_state(state)
                emu.run(SETTLE_FRAMES)
                seconds = timed_way(emu, way, inputs, sleep_s)
                rows.append({"repeat": repeat, "way": way, "seconds": seconds, "fps": FRAMES / seconds,
                             "end_picture": images.digest(emu.screens())})
    return {"start_frame": start_frame, "state_bytes": len(state), "rows": rows}


def summarize(rows: List[dict]) -> dict:
    """Lowest and median frames a second of each way, the cost of a call (b - a) and of a picture (c - b) in ms from
    the median times, and whether every way ended on the same picture."""
    fps = {way: [row["fps"] for row in rows if row["way"] == way] for way in WAYS}
    ms = {way: 1000.0 * statistics.median(row["seconds"] for row in rows if row["way"] == way) / FRAMES
          for way in WAYS}
    return {"lowest_fps": {way: min(values) for way, values in fps.items()},
            "median_fps": {way: statistics.median(values) for way, values in fps.items()},
            "call_ms": ms["b"] - ms["a"], "picture_ms": ms["c"] - ms["b"],
            "same_end_picture": len({row["end_picture"] for row in rows}) == 1}


def verdict(lowest_c: List[float], machine_state: str, planted: bool) -> str:
    """``PASS``, ``FAIL`` or ``LOADED`` for the lowest (c) of every scene. Load only makes a run slower, so a pass
    always counts; a fail on a loaded machine is no result, unless the slowness was planted."""
    if all(value > LIMIT_FPS for value in lowest_c):
        return "PASS"
    return "FAIL" if planted or machine_state == "quiet" else "LOADED"


def machine_state() -> str:
    """``quiet`` or ``loaded``; ``loaded`` when no ``quiet_run.py`` watches this run."""
    log = os.environ.get("LAZ_QUIET_LOG")
    return quiet_run.verdict_so_far(Path(log)) if log else "loaded"


def _sum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _table(results: dict, state: str) -> str:
    note = "" if state == "quiet" else "  (loaded: b-a and c-b are not results)"
    lines = [f"frames a second over {FRAMES} frames, lowest / median; costs in ms{note}",
             f"{'scene':<12}{'(a) run(600)':>18}{'(b) run(1)':>18}{'(c) +screens':>18}{'b-a':>8}{'c-b':>8}  same end"]
    for name, result in results.items():
        s = result["summary"]
        cells = "".join(f"{s['lowest_fps'][w]:>10.1f} /{s['median_fps'][w]:>6.1f}" for w in WAYS)
        lines.append(f"{name:<12}{cells}{s['call_ms']:>8.3f}{s['picture_ms']:>8.3f}  "
                     f"{'yes' if s['same_end_picture'] else 'NO'}")
    return "\n".join(lines)


def _parse(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scene", action="append", required=True, help="testapp-3d or a scene JSON; repeatable")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plant", choices=("slow",))
    args = parser.parse_args(argv)
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    """Measure every scene, write the JSON, print the table and the verdict; exit 0 only for ``PASS``."""
    args = _parse(argv)
    # a plain kill must still remove the work folders: a scene's card can hold files that must not stay
    signal.signal(signal.SIGTERM, lambda number, _frame: sys.exit(128 + number))
    out, core = args.out.resolve(), args.core.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = out / f"work-{os.getpid()}"
    host = _paths.host_path()
    record = {"what": "M3 picture cost", "plant": args.plant, "frames": FRAMES, "repeats": args.repeats,
              "settle_frames": SETTLE_FRAMES, "limit_fps": LIMIT_FPS,
              "core_sha256": _sum(core), "host_sha256": _sum(host),
              "machine": {"system": platform.system(), "release": platform.release(), "arch": platform.machine(),
                          "cpus": os.cpu_count(), "python": platform.python_version()},
              "started": time.strftime("%Y-%m-%d %H:%M:%S"), "scenes": {}}
    print(f"core {record['core_sha256'][:12]}  host {record['host_sha256'][:12]}", flush=True)
    begin = time.perf_counter()
    try:
        for index, spec in enumerate(args.scene):
            name = spec if spec in scenes.TESTAPP_SCENES else Path(spec).resolve().parent.name
            app_sum = _sum(Path(scenes.load_scene(spec)["app"]))
            print(f"{name}: app {app_sum[:12]}", flush=True)
            sleep_s = PLANT_SLEEP_S if args.plant == "slow" else 0.0
            result = measure(spec, work / f"scene{index}", core, args.repeats, sleep_s)
            result.update(app_sha256=app_sum, summary=summarize(result["rows"]))
            record["scenes"][name] = result
    finally:
        shutil.rmtree(work, ignore_errors=True)
    record["machine_state"] = machine_state()
    record["whole_seconds"] = time.perf_counter() - begin
    lowest = [result["summary"]["lowest_fps"]["c"] for result in record["scenes"].values()]
    record["verdict"] = verdict(lowest, record["machine_state"], args.plant is not None)
    path = out / ("picture_cost-plant-slow.json" if args.plant else "picture_cost.json")
    path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(_table(record["scenes"], record["machine_state"]))
    if work.exists():
        print(f"picture_cost: the work folder could not be removed: {work}", file=sys.stderr)
    planted = "planted slow: " if args.plant else ""
    print(f"{planted}lowest (c) {min(lowest):.1f} frames a second, must be above {LIMIT_FPS:g}; machine "
          f"{record['machine_state']}; {record['whole_seconds']:.0f} s: {record['verdict']}")
    return 0 if record["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
