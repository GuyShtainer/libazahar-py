#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Does saving a state change the run? (docs/plans/phase-19.md section 3, M2)

    python3 -I tools/save_effect.py --scene testapp-3d [--scene ...] --core C --out O [--plant poke]

Four runs per scene, each from a copy of the same base, 1800 frames of ``scenes.walk`` in three batches of 600:
N1 and N2 save nothing (N2 is the control), F saves a file state after 600 and 1200, R a raw state there. Compared
with N1: a picture every 100 frames, the sound of each batch, the test app's log rows (testapp scenes that write one),
a sha256 list of the SD folder at the end, and all memory of ``domains()`` in 64 KB blocks, read once, after frame
1800. After F's memory is read, F loads its state of 600, runs 600 frames again and is compared with itself at 1200.
``--plant poke`` runs N1, N2 and F only and writes ``watch_word`` in F after frame 700: the report must name its block.

Writes ``<out>/save_effect.json`` and ends with ``PASS`` or ``FAIL`` (a scene where N1 differs from N2 says nothing
about saving and makes the result ``FAIL``). The caller sets ``LAZ_HOST`` and holds the machine's emulator lock.
The work folders (``<out>/work``, with copies of the SD seed) are deleted at the end, also after an error. The script
has not been run on Windows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
for _folder in (REPO / "tools", REPO / "tests", REPO / "python"):
    sys.path.insert(0, str(_folder))
import quiet_run  # noqa: E402
import scenes  # noqa: E402
import testapp_log  # noqa: E402
from libazahar import Buttons, Emulator  # noqa: E402

BATCH = 600
BATCHES = 3
SHOT_FRAMES = tuple(range(100, BATCH + 1, 100))
POKE_AFTER = 100                    # frames into the second batch: after frame 700
POKE_SYMBOL = "watch_word"          # the test app writes it only with watch=, so a poke stays
POKE_VALUE = 0x5AFE5AFE
BLOCK = 0x10000
READ = 64 * BLOCK                   # one memory request
LOG_FILE = "testapp/log.txt"
# every field of a log row that must repeat: SAME of tests/python/test_determinism.py
SAME = ("v", "s", "k", "t", "tx", "ty", "td", "cx", "cy")
KINDS = ("pictures", "log", "sound", "sd", "memory")

Digests = Dict[str, str]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for piece in iter(lambda: stream.read(1 << 20), b""):
            digest.update(piece)
    return digest.hexdigest()


def first_diff(expected: dict, got: dict) -> Optional[dict]:
    """None when the two maps are equal, else the first differing key (in key order) and how many keys differ."""
    differ = sorted(k for k in set(expected) | set(got) if expected.get(k) != got.get(k))
    if not differ:
        return None
    return {"first": differ[0], "count": len(differ), "expected": expected.get(differ[0]), "got": got.get(differ[0]),
            "keys": differ[:50]}


def log_rows(emu: Emulator) -> dict:
    path = emu.sd / LOG_FILE
    if not path.is_file():
        return {}
    frames, _ = testapp_log.parse_log(path)
    return {f"{i:06d}": [row[key] for key in SAME] for i, row in enumerate(frames)}


def sd_list(emu: Emulator) -> Digests:
    return {p.relative_to(emu.sd).as_posix(): file_sha(p) for p in sorted(emu.sd.rglob("*")) if p.is_file()}


def memory_blocks(emu: Emulator) -> Tuple[Digests, int]:
    """sha256 of every 64 KB block of every domain, keyed ``base+size:block`` (never by name), and the bytes read."""
    out: Digests = {}
    total = 0
    for domain in emu.memory.domains():
        for start in range(0, domain.size, READ):
            data = emu.memory.read(domain.base + start, min(READ, domain.size - start))
            total += len(data)
            for at in range(0, len(data), BLOCK):
                key = f"{domain.base:08x}+{domain.size:08x}:{(start + at) // BLOCK:05d}"
                out[key] = sha(data[at:at + BLOCK])
    return out, total


class Record:
    """What one run produced."""

    def __init__(self) -> None:
        self.data: Dict[str, dict] = {kind: {} for kind in KINDS}
        self.info: dict = {"saves": [], "batches": [], "sound_not_zero": False, "memory_bytes": 0}


def run_piece(emu: Emulator, frames: int, inputs: list, first: int, record: Record, sound: hashlib._Hash,
              shots: Tuple[int, ...]) -> None:
    """``run`` once; ``first`` is the scene frame before it, so that pictures are keyed by scene frame."""
    result = emu.run(frames, inputs=inputs, shots=shots, audio=True)
    if result.frames != frames or result.stopped_by != "frames":
        raise RuntimeError(f"the batch ran {result.frames} of {frames} frames, stopped by {result.stopped_by}")
    for frame in shots:
        shot = result.shots[frame]          # hashed at once: a load can repeat the frame numbers in the file names
        record.data["pictures"][f"{first + frame:05d}"] = file_sha(shot.top) + " " + file_sha(shot.bottom)
    raw = result.audio.tobytes()
    sound.update(raw)
    if raw.strip(b"\0"):
        record.info["sound_not_zero"] = True
    record.info["batches"].append({"frames": frames, "sound_bytes": len(raw), "rate": result.audio_rate,
                                   "frame_total": result.frame_total})


def run_batch(emu: Emulator, spec: str, index: int, record: Record, poke: bool = False) -> None:
    """Batch ``index`` (0..2) of 600 frames; with ``poke`` it is split after frame 100 to write guest memory."""
    inputs = scenes.walk(spec, BATCH)
    sound = hashlib.sha256()
    first = BATCH * index
    if poke:
        run_piece(emu, POKE_AFTER, [i for i in inputs if i[0] <= POKE_AFTER], first, record, sound,
                  tuple(f for f in SHOT_FRAMES if f <= POKE_AFTER))
        address = emu.symbols[POKE_SYMBOL].addr
        old = emu.memory.u32(address)
        emu.memory.write_u32(address, POKE_VALUE)
        record.info["poke"] = {"symbol": POKE_SYMBOL, "addr": address, "old": old, "new": POKE_VALUE,
                               "after_frame": first + POKE_AFTER}
        run_piece(emu, BATCH - POKE_AFTER, [(f - POKE_AFTER, item) for f, item in inputs if f > POKE_AFTER],
                  first + POKE_AFTER, record, sound,
                  tuple(f - POKE_AFTER for f in SHOT_FRAMES if f > POKE_AFTER))
    else:
        run_piece(emu, BATCH, inputs, first, record, sound, SHOT_FRAMES)
    record.data["sound"][f"batch{index + 1}"] = sound.hexdigest()


def one_run(name: str, spec: str, core: Path, folder: Path, base: Path, out: Path, label: str,
            plant: Optional[str]) -> Tuple[Record, Optional[dict]]:
    """One of N1, N2, F, R; the second value is F's ``back()`` check."""
    record = Record()
    back = None
    emu = scenes.open_scene(spec, folder / "run", core, base=base)
    try:
        record.info["start_frame"] = emu.frame_total
        state600 = folder / "states" / "at600"
        state600.parent.mkdir(parents=True, exist_ok=True)
        at1200: Dict[str, dict] = {}
        for index in range(BATCHES):
            run_batch(emu, spec, index, record, poke=plant == "poke" and name == "F" and index == 1)
            if index == 1:
                at1200 = {"log": log_rows(emu), "sd": sd_list(emu),            # before F's save at 1200
                          "pictures": {k: v for k, v in record.data["pictures"].items() if BATCH < int(k) <= 2 * BATCH}}
            if index < 2 and name in ("F", "R"):
                before = emu.frame_total
                if name == "F":
                    path = state600 if index == 0 else folder / "states" / "at1200"
                    info = emu.save_state(path)
                    record.info["saves"].append({"kind": "file", "k": info.k, "bytes": path.stat().st_size,
                                                 "frame_before": before, "frame_after": emu.frame_total})
                else:
                    data = emu.save_raw_state()
                    record.info["saves"].append({"kind": "raw", "k": emu.frame_total - before, "bytes": len(data),
                                                 "frame_before": before, "frame_after": emu.frame_total})
                    del data
        record.data["log"] = log_rows(emu)
        record.data["sd"] = sd_list(emu)
        record.data["memory"], record.info["memory_bytes"] = memory_blocks(emu)
        record.info["regions"] = [[d.name, d.base, d.size] for d in emu.memory.domains()]
        record.info["end_frame"] = emu.frame_total
        if name == "F":
            emu.load_state(state600)
            emu.set_input(Buttons(0))                           # nothing was held at frame 600
            again = Record()
            run_batch(emu, spec, 1, again)
            back = {"frame_after": emu.frame_total,
                    "pictures": first_diff(at1200["pictures"], again.data["pictures"]),
                    "log": first_diff(at1200["log"], log_rows(emu)),
                    "sd": first_diff(at1200["sd"], sd_list(emu)),
                    "compared": {"pictures": len(at1200["pictures"]), "log": len(at1200["log"]),
                                 "sd": len(at1200["sd"])}}
    finally:
        emu.close()
        host_log = folder / "run" / "host.log"
        if host_log.is_file():
            shutil.copyfile(host_log, out / f"{label}-{name}-host.log")
        shutil.rmtree(folder, ignore_errors=True)
    return record, back


def check_not_empty(label: str, record: Record) -> None:
    """A comparison of two empty things would pass: refuse it."""
    needed = ["pictures", "sound", "sd", "memory"] + (["log"] if label in ("testapp-2d", "testapp-3d") else [])
    for kind in needed:
        if not record.data[kind]:
            raise RuntimeError(f"{label}: nothing to compare in {kind!r}")


def compare(first: Record, other: Record) -> dict:
    return {kind: first_diff(first.data[kind], other.data[kind]) for kind in KINDS}


def cell(diff: Optional[dict], count: int) -> str:
    if count == 0:
        return "none"
    return f"same({count})" if diff is None else f"DIFF {diff['count']}/{count}"


def print_row(pair: str, diffs: dict, counts: Dict[str, int]) -> None:
    print(f"  {pair:<12}" + "".join(f"{cell(diffs.get(k), counts[k]) if k in diffs else '-':<16}" for k in KINDS))
    for kind in KINDS:
        if diffs.get(kind):
            print(f"    {pair} {kind}: first difference at {diffs[kind]['first']} ({diffs[kind]['count']} differ)")


def run_scene(spec: str, label: str, core: Path, out: Path, plant: Optional[str]) -> dict:
    work = out / "work" / label
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    result: dict = {"scene": label, "app_sha256": file_sha(Path(scenes.load_scene(spec)["app"])), "runs": {},
                    "compare": {}, "back": None}
    records: Dict[str, Record] = {}
    print(f"\nscene {label}\n  {'against N1':<12}" + "".join(f"{k:<16}" for k in KINDS), flush=True)
    try:
        for name in ("N1", "N2", "F") if plant else ("N1", "N2", "F", "R"):
            record, back = one_run(name, spec, core, work / name, work / "base", out, label, plant)
            check_not_empty(label, record)
            records[name] = record
            result["runs"][name] = {"info": record.info, "data": record.data}
            if name == "N1":
                continue
            counts = {kind: len(records["N1"].data[kind]) for kind in KINDS}
            result["compare"][name] = compare(records["N1"], record)
            print_row(name, result["compare"][name], counts)
            sys.stdout.flush()
            if back is not None:
                result["back"] = back
            if name == "N2" and any(result["compare"]["N2"].values()):
                result["verdict"] = "NO ANSWER (N1 differs from N2)"
                return result
    finally:
        shutil.rmtree(work, ignore_errors=True)
    back = result["back"]
    print_row("back()/F1200", {k: back[k] for k in ("pictures", "log", "sd")},
              dict(back["compared"], sound=0, memory=0))
    info = {name: record.info for name, record in records.items()}
    sound = any(i["sound_not_zero"] for i in info.values())
    saves = " ".join(f"{n}:k={s['k']},bytes={s['bytes']}" for n, i in info.items() for s in i["saves"])
    print(f"  memory {info['N1']['memory_bytes']} bytes in {len(info['N1']['regions'])} regions; sound "
          f"{'not all zero' if sound else 'ALL ZERO, so it says nothing'}; {saves}")
    failed = [name for name in result["compare"] if name != "N2" and any(result["compare"][name].values())]
    if label == "tone" and not sound:
        failed.append("tone is silent")
    result["sound_counts"] = sound
    result["verdict"] = "FAIL (" + ", ".join(failed) + ")" if failed else "PASS"
    if plant == "poke":
        poke = records["F"].info["poke"]
        diff = result["compare"]["F"]["memory"]
        named = None
        for base_name, base, size in records["F"].info["regions"]:
            if base <= poke["addr"] < base + size:
                named = f"{base:08x}+{size:08x}:{(poke['addr'] - base) // BLOCK:05d}"
        result["poked_block"] = named
        result["poked_block_named"] = bool(diff and named in diff["keys"])
        print(f"  planted: {poke['symbol']} at 0x{poke['addr']:08x} written after frame {poke['after_frame']}, in block "
              f"{named}; memory F against N1: {diff['count'] if diff else 0} block(s) differ, first "
              f"{diff['first'] if diff else 'none'}; poked block named: {'yes' if result['poked_block_named'] else 'NO'}")
    return result


def load_now() -> Optional[float]:
    return os.getloadavg()[0] if hasattr(os, "getloadavg") else None


def main(argv: Optional[List[str]] = None) -> int:
    """Run the scenes, write the JSON; 0 for PASS, 1 for FAIL."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scene", action="append", required=True)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plant", choices=("poke",))
    args = parser.parse_args(argv)
    if args.plant and any(scene != "testapp-3d" for scene in args.scene):
        parser.error("--plant poke needs --scene testapp-3d (the poked word is that app's)")
    core = args.core.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    host = os.environ.get("LAZ_HOST")
    if not host:
        parser.error("set LAZ_HOST to the published host library")
    report = {"measurement": "M2", "plant": args.plant,
              "core_sha256": file_sha(core), "host_sha256": file_sha(Path(host)),
              "machine": {"platform": platform.platform(), "arch": platform.machine(), "cpus": os.cpu_count()},
              "load_start": load_now(), "scenes": []}
    print(f"core {report['core_sha256'][:12]}  host {report['host_sha256'][:12]}")
    labels = [s if s in scenes.TESTAPP_SCENES else "REAL" for s in args.scene]
    if len(set(labels)) != len(labels):
        parser.error("give each scene once, and at most one JSON scene")
    try:
        for spec, label in zip(args.scene, labels):
            report["scenes"].append(run_scene(spec, label, core, out, args.plant))
    finally:
        shutil.rmtree(out / "work", ignore_errors=True)
        report["load_end"] = load_now()
        log = os.environ.get("LAZ_QUIET_LOG")
        if log:
            report["quiet"] = quiet_run.verdict_so_far(Path(log))
        elif report["load_start"] is None:
            report["quiet"] = "unknown"
        else:
            report["quiet"] = "loaded" if max(report["load_start"], report["load_end"]) >= 6 else "quiet"
        (out / "save_effect.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for scene in report["scenes"]:
        print(f"app {scene['app_sha256'][:12]}  scene {scene['scene']}: {scene['verdict']}")
    verdict = "PASS" if all(s["verdict"] == "PASS" for s in report["scenes"]) else "FAIL"
    print(f"machine {report['quiet']} (load {report['load_start']} -> {report['load_end']})\n{verdict}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
