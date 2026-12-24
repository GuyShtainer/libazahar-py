#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Time the four state calls: raw and file save, raw and file load (docs/plans/phase-19.md section 3, M1).

    python3 -I tools/state_times.py --scene testapp-3d --scene SCENE.json [--rounds 10] --core C --out O [--plant slow]

The caller sets ``LAZ_HOST``. Writes ``O/state_times.json`` and ``O/host-<scene>.log``, prints a table and ends with
``PASS`` (exit 0), ``FAIL`` (1) or ``LOADED`` (3: a time limit was missed on a machine not known to be quiet, which is
no result). The verdict is quiet only under ``tools/quiet_run.py``. ``--plant slow`` adds 3 s to every save and 11 s
to every load inside the timed part, and its failure counts on any machine. Work folders (they hold the SD card) are
deleted, also after an error. Not yet run on Windows.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import platform
import re
import shutil
import signal
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
for _folder in (REPO / "tools", REPO / "tests", REPO / "python"):
    sys.path.insert(0, str(_folder))
import quiet_run  # noqa: E402
import scenes  # noqa: E402
from speed_table import load_now  # noqa: E402

CALLS = ("raw save", "file save", "raw load", "file load")
ODD_ORDER = CALLS
EVEN_ORDER = ("file save", "raw save", "file load", "raw load")
GAP_FRAMES = 30                 # between any two calls, so none profits from the flush of the one before
AFTER_FRAMES = 60               # timed: back() pays for slow first frames too
SCENE_SECONDS = 240.0           # a scene stops after this, never under MIN_ROUNDS
MIN_ROUNDS = 6
SAVE_LIMIT_S = {"testapp": 1.0, "real": 2.0}
LOAD_LIMIT_S = 10.0
FILE_RAW_RATIO = 1.25
SPACING_FRAMES = 600
PLANT_SAVE_S, PLANT_LOAD_S = 3.0, 11.0
SAVE_LINE = re.compile(r"(raw )?state save k=(-?\d+) bytes=(\d+)")
LOAD_LINE = re.compile(r"(raw )?state load ")
EXIT = {"PASS": 0, "FAIL": 1, "LOADED": 3}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _timed(call: Callable[[], Any], delay: float) -> Tuple[float, Any]:
    """(seconds, result) of ``call``; ``delay`` is the planted sleep, inside the timed part."""
    begin = time.perf_counter()
    if delay:
        time.sleep(delay)
    result = call()
    return time.perf_counter() - begin, result


def _round(emu: Any, number: int, folder: Path, plant: bool) -> Dict[str, Any]:
    """One round of the four calls and the timed run after them; its state files are deleted."""
    order = ODD_ORDER if number % 2 else EVEN_ORDER
    state = folder / f"state-{number}"
    raw: List[bytes] = []
    calls: Dict[str, Callable[[], Any]] = {
        "raw save": lambda: raw.append(emu.save_raw_state()),
        "file save": lambda: emu.save_state(state),
        "raw load": lambda: emu.load_raw_state(raw[0]),
        "file load": lambda: emu.load_state(state),
    }
    row: Dict[str, Any] = {"round": number, "order": list(order), "load_before": load_now(), "seconds": {}}
    for index, name in enumerate(order):
        if index:
            emu.run(GAP_FRAMES)
        delay = (PLANT_SAVE_S if name.endswith("save") else PLANT_LOAD_S) if plant else 0.0
        row["seconds"][name], _ = _timed(calls[name], delay)
    row["run_after_s"], _ = _timed(lambda: emu.run(AFTER_FRAMES), 0.0)
    row["raw_bytes_returned"] = len(raw[0])
    for leftover in folder.glob(state.name + "*"):
        if leftover.is_dir():
            shutil.rmtree(leftover)
        else:
            leftover.unlink()
    return row


def _log_lines(text: str) -> Dict[str, List[Any]]:
    """The state lines of a host.log: ``k``, ``bytes`` per save kind and the save and load lines word for word."""
    found: Dict[str, List[Any]] = {"raw k": [], "raw bytes": [], "file k": [], "file bytes": [], "lines": []}
    for line in text.splitlines():
        save = SAVE_LINE.search(line)
        if save:
            kind = "raw" if save.group(1) else "file"
            found[f"{kind} k"].append(int(save.group(2)))
            found[f"{kind} bytes"].append(int(save.group(3)))
        if save or LOAD_LINE.search(line):
            found["lines"].append(line)
    return found


def measure(spec: str, label: str, rounds: int, core: Path, out: Path, plant: bool) -> Dict[str, Any]:
    """Every raw number of one scene. Raises what the emulator raises, and RuntimeError when host.log does not hold
    one save line for each save."""
    app = Path(scenes.load_scene(spec)["app"])
    result: Dict[str, Any] = {"scene": label, "spec": spec, "kind": "testapp" if spec in scenes.TESTAPP_SCENES
                              else "real", "app_sha256": _sha256(app), "rounds_asked": rounds, "rounds": []}
    work = Path(tempfile.mkdtemp(prefix="work-", dir=out))
    try:
        boot = time.perf_counter()
        emu = scenes.open_scene(spec, work / "run", core)
        try:
            result["to_start_s"] = time.perf_counter() - boot
            begin = time.monotonic()
            for number in range(1, rounds + 1):
                if number > MIN_ROUNDS and time.monotonic() - begin >= SCENE_SECONDS:
                    break
                result["rounds"].append(_round(emu, number, work, plant))
            result["rounds_s"] = time.monotonic() - begin
        finally:
            emu.close()
            host_log = work / "run" / "host.log"
            if host_log.is_file():
                shutil.copyfile(host_log, out / f"host-{label}.log")
        result["host_log"] = _log_lines((out / f"host-{label}.log").read_text(encoding="utf-8", errors="replace"))
    finally:
        shutil.rmtree(work)
    for kind in ("raw", "file"):
        saves = len(result["host_log"][f"{kind} k"])
        if saves != len(result["rounds"]):
            raise RuntimeError(f"{label}: host.log has {saves} {kind} save lines for {len(result['rounds'])} rounds")
    return result


def judge(result: Dict[str, Any]) -> Dict[str, Any]:
    """The medians and the three limits of one scene's numbers."""
    seconds = {name: [row["seconds"][name] for row in result["rounds"]] for name in CALLS}
    table = {name: {"median": statistics.median(values), "lowest": min(values), "highest": max(values),
                    "round 1": values[0]} for name, values in seconds.items()}
    save_limit = SAVE_LIMIT_S[result["kind"]]
    worst_save = max(table["raw save"]["median"], table["file save"]["median"])
    worst_load = max(table["raw load"]["median"], table["file load"]["median"])
    ks = result["host_log"]["raw k"] + result["host_log"]["file k"]
    after = [row["run_after_s"] for row in result["rounds"]]
    return {
        "calls": table,
        "run_after": {"median": statistics.median(after), "lowest": min(after), "highest": max(after),
                      "round 1": after[0]},
        "bytes": {kind: sorted(set(result["host_log"][f"{kind} bytes"])) for kind in ("raw", "file")},
        "k": sorted(set(ks)),
        "file_over_raw_save": table["file save"]["median"] / table["raw save"]["median"],
        "save_limit_s": save_limit, "worst_save_median_s": worst_save, "save_ok": worst_save <= save_limit,
        "load_limit_s": LOAD_LIMIT_S, "worst_load_median_s": worst_load, "load_ok": worst_load <= LOAD_LIMIT_S,
        "k_ok": not any(ks),
        "spacing_if_save_slow": SPACING_FRAMES * math.ceil(worst_save / save_limit),
    }


def verdict(judged: List[Dict[str, Any]], machine: str, plant: bool) -> str:
    """``PASS``, ``FAIL`` or ``LOADED``. A ``k`` other than 0 fails on any machine; a missed time limit fails only on
    a quiet one or when it was planted."""
    if not all(one["k_ok"] for one in judged):
        return "FAIL"
    if all(one["save_ok"] and one["load_ok"] for one in judged):
        return "PASS"
    return "FAIL" if plant or machine == "quiet" else "LOADED"


def _print_scene(result: Dict[str, Any], one: Dict[str, Any]) -> None:
    mark = {True: "ok", False: "OVER"}
    print(f"\n{result['scene']}: {len(result['rounds'])} of {result['rounds_asked']} rounds, "
          f"boot to start {result['to_start_s']:.1f} s, rounds {result['rounds_s']:.1f} s (seconds below)")
    print(f"  {'call':<10}{'median':>9}{'lowest':>9}{'highest':>9}{'round 1':>9}")
    for name, row in list(one["calls"].items()) + [("run(60)", one["run_after"])]:
        print(f"  {name:<10}" + "".join(f"{row[key]:>9.3f}" for key in ("median", "lowest", "highest", "round 1")))
    print(f"  bytes raw {one['bytes']['raw']}, file {one['bytes']['file']}; "
          f"file/raw save {one['file_over_raw_save']:.2f} (rule at {FILE_RAW_RATIO}, needs a quiet run)")
    print(f"  save median {one['worst_save_median_s']:.3f} <= {one['save_limit_s']:g} s: {mark[one['save_ok']]}; "
          f"load median {one['worst_load_median_s']:.3f} <= {one['load_limit_s']:g} s: {mark[one['load_ok']]}; "
          f"k {one['k']}: {'ok' if one['k_ok'] else 'NOT 0'}")
    if not one["save_ok"]:
        print(f"  rewind spacing by the plan's rule: {one['spacing_if_save_slow']} frames")


def _parse(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scene", action="append", required=True, help="testapp-2d, testapp-3d, tone or a JSON")
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plant", choices=("slow",))
    args = parser.parse_args(argv)
    if args.rounds < 1:
        parser.error("--rounds must be at least 1")
    if not os.environ.get("LAZ_HOST"):
        parser.error("set LAZ_HOST to the host library to measure")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    """Measure every scene, write the JSON after each one, print the table and the verdict."""
    args = _parse(argv)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))     # so that the work folders are still deleted
    begin = time.monotonic()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    core = args.core.resolve()
    host = Path(os.environ["LAZ_HOST"]).resolve()
    report: Dict[str, Any] = {
        "started": datetime.datetime.now().isoformat(timespec="seconds"), "plant": args.plant,
        "core_sha256": _sha256(core), "host_sha256": _sha256(host),
        "machine": {"platform": platform.platform(), "arch": platform.machine(), "cpus": os.cpu_count()},
        "load_start": load_now(), "scenes": [],
    }
    print(f"core {report['core_sha256'][:12]}  host {report['host_sha256'][:12]}  plant {args.plant}")
    for index, spec in enumerate(args.scene):
        label = spec if spec in scenes.TESTAPP_SCENES else f"real{index}"
        result = measure(spec, label, args.rounds, core, out, args.plant == "slow")
        result["judged"] = judge(result)
        report["scenes"].append(result)
        (out / "state_times.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        _print_scene(result, result["judged"])

    log = os.environ.get("LAZ_QUIET_LOG")
    report["quiet"] = quiet_run.verdict_so_far(Path(log)) if log else "loaded"
    report["load_end"] = load_now()
    report["wall_s"] = time.monotonic() - begin
    report["verdict"] = verdict([one["judged"] for one in report["scenes"]], report["quiet"], args.plant is not None)
    (out / "state_times.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"\nmachine {report['quiet']}{'' if log else ' (no quiet_run)'}, load {report['load_start']:.1f} -> "
          f"{report['load_end']:.1f}, whole command {report['wall_s']:.0f} s")
    print(report["verdict"])
    return EXIT[report["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
