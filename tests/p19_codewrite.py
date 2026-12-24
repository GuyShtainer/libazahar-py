#!/usr/bin/env python3
"""Does a write to code memory take effect? (docs/plans/phase-19.md, row M6). A one-off measurement.

    LAZ_HOST=<host library> nice -n 10 python3 -I tests/p19_codewrite.py --core <core> --out <folder>
        [--app testapp.3dsx] [--elf testapp.elf] [--plant same]

The test app (bp=2) calls ``bp_core1(x)`` on core 1 every 10 frames, x being the app's frame, and logs the running
total, which grows by x + 1. The script rewrites the ``add r3, r3, #1`` at ``bp_core1+8`` to ``#100`` while the app
runs, so a call that uses the new instruction grows the total by x + 100. ``--plant same`` writes the old instruction
instead and must report "no effect". Writes <out>/codewrite.json; the last line is PASS or FAIL (exit 0 or 1).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for _folder in (REPO / "tools", REPO / "tests", REPO / "python"):
    sys.path.insert(0, str(_folder))
import testapp_log  # noqa: E402
from libazahar import Emulator  # noqa: E402

SITE = "bp_core1+8"
OLD_WORD = 0xE2833001           # add r3, r3, #1
NEW_WORD = 0xE2833064           # add r3, r3, #100
OLD_EXTRA = 1                   # total grows by x + this
NEW_EXTRA = 100
WARMUP_FRAMES = 300
BLOCK_FRAMES = 60
CALL_EVERY = 10                 # LAZ_CORE1_EVERY in testapp/source/hooks.h
ALIGN_AT = 5                    # writes happen between two calls, never next to one
MIN_CALLS = 5
CORE1_RE = re.compile(r"bp_core1 f=(\d+) calls=(\d+) value=(\d+)$")
FRAME_RE = re.compile(r"f=(\d+) ")


def sha256_of(path: Path) -> str:
    """The file's sha256 as hex."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def log_lines(emu: Emulator) -> list:
    """The app's complete log lines so far."""
    text = (emu.sd / "testapp" / "log.txt").read_text(errors="replace")
    return text[: text.rfind("\n") + 1].splitlines()


def app_frame(emu: Emulator) -> int:
    """The newest frame number the app logged."""
    frames = [int(m.group(1)) for m in map(FRAME_RE.match, log_lines(emu)) if m]
    if not frames:
        raise RuntimeError("the app logged no frame")
    return frames[-1]


def call_rows(emu: Emulator) -> list:
    """Every logged core-1 call as ``{f, calls, value}``."""
    found = [m for m in map(CORE1_RE.match, log_lines(emu)) if m]
    return [{"f": int(m[1]), "calls": int(m[2]), "value": int(m[3])} for m in found]


def with_difference(rows: list, first: int) -> list:
    """Rows ``first``.. with ``difference`` to the row before, ``extra`` = difference - x (x = 10 * calls) and
    ``sane``: the calls are consecutive and the row was logged at frame x or x + 1, so x is what we take it to be."""
    out = []
    for before, row in zip(rows[first - 1:], rows[first:]):
        x = CALL_EVERY * row["calls"]
        difference = (row["value"] - before["value"]) % (1 << 32)
        sane = row["calls"] == before["calls"] + 1 and 0 <= row["f"] - x <= 1
        out.append({**row, "x": x, "difference": difference, "extra": difference - x, "sane": sane})
    return out


def reading(rows: list) -> str:
    """One block's verdict: ``old``, ``new``, ``mixed`` (calls disagree) or ``unclear`` (too few or odd rows)."""
    if len(rows) < MIN_CALLS or not all(r["sane"] and r["extra"] in (OLD_EXTRA, NEW_EXTRA) for r in rows):
        return "unclear"
    extras = {r["extra"] for r in rows}
    if len(extras) > 1:
        return "mixed"
    return "new" if NEW_EXTRA in extras else "old"


def align(emu: Emulator) -> int:
    """Run single frames until the app's frame ends in ALIGN_AT; returns that frame."""
    for _ in range(3 * CALL_EVERY):
        frame = app_frame(emu)
        if frame % CALL_EVERY == ALIGN_AT:
            return frame
        emu.run(1)
    raise RuntimeError(f"the app's frame never ended in {ALIGN_AT} (now {app_frame(emu)})")


def block(emu: Emulator, name: str) -> dict:
    """Run one block of frames and return its rows, the instruction word now in memory and the verdict."""
    first = len(call_rows(emu))
    result = emu.run(BLOCK_FRAMES)
    if result.stop is not None:
        raise RuntimeError(f"{name}: unexpected debug stop {result.stop}")
    rows = with_difference(call_rows(emu), first)
    return {"name": name, "frames": result.frames, "word": f"0x{emu.memory.u32(SITE):08X}", "reading": reading(rows),
            "rows": rows}


def breakpoint_cycle(emu: Emulator) -> None:
    """Add and remove a breakpoint on bp_target, which the app calls only at frame 120 (long past)."""
    emu.breakpoints.add("bp_target")
    emu.breakpoints.remove("bp_target")


def measure(emu: Emulator, written: int) -> tuple:
    """The steps of M6. Returns (blocks, writes), each write as the word written and the word read back."""
    blocks, writes = [], []

    def write(word: int) -> None:
        align(emu)
        emu.memory.write_u32(SITE, word)
        back = emu.memory.u32(SITE)
        writes.append({"app_frame": app_frame(emu), "wrote": f"0x{word:08X}", "read_back": f"0x{back:08X}"})
        if back != word:
            raise RuntimeError(f"read back 0x{back:08X} after writing 0x{word:08X}")

    emu.run(WARMUP_FRAMES)
    found = emu.memory.u32(SITE)
    if found != OLD_WORD:
        raise RuntimeError(f"{SITE} holds 0x{found:08X}, expected 0x{OLD_WORD:08X}: this is not the expected app")
    align(emu)
    rows = call_rows(emu)
    baseline = with_difference(rows, len(rows) - BLOCK_FRAMES // CALL_EVERY)
    blocks.append({"name": "baseline", "word": f"0x{found:08X}", "reading": reading(baseline), "rows": baseline})

    write(written)
    blocks.append(block(emu, "step1_write_new"))
    align(emu)
    breakpoint_cycle(emu)
    blocks.append(block(emu, "step2_breakpoint"))
    write(OLD_WORD)
    blocks.append(block(emu, "step3a_write_old"))
    align(emu)
    breakpoint_cycle(emu)
    blocks.append(block(emu, "step3b_breakpoint"))
    return blocks, writes


def answer(readings: dict) -> str:
    """The plan's question answered from the block readings."""
    step1, step2, undone = (readings[k] for k in ("step1_write_new", "step2_breakpoint", "step3b_breakpoint"))
    if readings["baseline"] != "old" or "unclear" in readings.values():
        return "unclear"
    if step1 == "new":
        return "the write takes effect at once"
    if step1 == "mixed":
        return "the write takes effect in some calls"
    if step2 == "new" and undone == "old":
        return "only after a breakpoint was added and removed"
    if step2 == "old":
        return "no effect"
    return "unclear"


def passed(readings: dict) -> bool:
    """The plan's pass rule: step 2 takes effect and step 3 undoes it the same way."""
    return (readings["baseline"] == "old" and readings["step2_breakpoint"] == "new"
            and readings["step3b_breakpoint"] == "old" and "unclear" not in readings.values())


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--core", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--app", type=Path, default=REPO / "build" / "testapp.3dsx")
    parser.add_argument("--elf", type=Path, default=REPO / "build" / "testapp.elf")
    parser.add_argument("--plant", choices=("same",), help="write the old instruction: must report 'no effect'")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    host = os.environ.get("LAZ_HOST")
    if not host:
        raise SystemExit("set LAZ_HOST to the published host library")
    files = {"core": args.core, "host": Path(host), "app": args.app, "elf": args.elf}
    sums = {name: sha256_of(path) for name, path in files.items()}
    for name, digest in sums.items():
        print(f"{name} sha256 {digest[:12]}")

    out = args.out.resolve()
    work, seed = out / "work", out / "seed"
    out.mkdir(parents=True, exist_ok=True)
    testapp_log.write_control(seed, bp=2)
    with Emulator(args.app, work, core=args.core, elf=args.elf, sd_seed=seed, fresh_sd=True) as emu:
        site = emu.symbols["bp_core1"].addr + 8
        blocks, writes = measure(emu, OLD_WORD if args.plant else NEW_WORD)
        shutil.copyfile(emu.sd / "testapp" / "log.txt", out / "app-log.txt")
    shutil.copyfile(work / "host.log", out / "host.log")
    shutil.rmtree(work)
    shutil.rmtree(seed)

    readings = {b["name"]: b["reading"] for b in blocks}
    verdict = "PASS" if passed(readings) else "FAIL"
    report = {"when": datetime.datetime.now().isoformat(timespec="seconds"), "platform": sys.platform,
              "sha256": sums, "plant": args.plant, "site": f"0x{site:08X}", "writes": writes, "blocks": blocks,
              "readings": readings, "answer": answer(readings), "verdict": verdict}
    (out / "codewrite.json").write_text(json.dumps(report, indent=1) + "\n")

    print(f"site {SITE} = 0x{site:08X}; writes {writes}")
    for b in blocks:
        print(f"{b['name']}: {b['reading']} (word {b['word']})")
        for r in b["rows"]:
            print(f"  f={r['f']} calls={r['calls']} value={r['value']} difference={r['difference']} "
                  f"difference-x={r['extra']}{'' if r['sane'] else ' ODD'}")
    print(f"answer: {report['answer']}")
    print(verdict)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
