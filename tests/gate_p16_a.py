#!/usr/bin/env python3
"""Phase 16 lane A fact-check: F2 (may a .3dsx open cam:u and nfc:u) and F1 (state load during a camera capture).

    python3 -I tests/gate_p16_a.py f2|f1 --core CORE --app APP.3dsx --elf APP.elf --out DIR

Run it under the Mac lock. Prints RECORD lines and one summary line ``gate_p16_a <phase>: PASS|FAIL ...``; exit 0 on PASS.
"""
from __future__ import annotations

import argparse
import shutil
import struct
import sys
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from libazahar import Emulator  # noqa: E402

FMT = "<42I"          # g_camnfc, see testapp-camnfc/source/main.c
NAMES = ("magic version cam_init nfc_init mode waiting count bytes crc c0 c1 c2 c3 wait_rc nfc_state nfc_writes nfc_scans "
         + " ".join(f"r{i}" for i in range(24)) + " nres").split()
FRAMES = 120
WARM_MAX = 600


def read_state(emu: Emulator) -> dict:
    """The app's ``g_camnfc`` as a dict of unsigned words."""
    return dict(zip(NAMES, struct.unpack(FMT, emu.memory.read("g_camnfc", struct.calcsize(FMT)))))


def seed(out: Path, name: str, control: str) -> Path:
    """A fresh SD seed folder whose ``camnfc/control.txt`` holds ``control``."""
    folder = out / f"{name}-seed"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "camnfc").mkdir(parents=True)
    (folder / "camnfc" / "control.txt").write_text(control, encoding="utf-8")
    return folder


def log_text(emu: Emulator) -> str:
    """The app's log file as the guest has written it so far."""
    path = emu.sd / "camnfc" / "log.txt"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def f2(args: argparse.Namespace, out: Path) -> bool:
    """F2: log each init result for camera, nfc and both; pass when all are 0."""
    ok = True
    for mode in ("camera", "nfc", "both"):
        wd = out / f"f2-{mode}"
        shutil.rmtree(wd, ignore_errors=True)
        with Emulator(args.app, wd, sd_seed=seed(out, f"f2-{mode}", f"mode={mode}\n"), elf=args.elf, core=args.core) as emu:
            emu.run(180)
            st = read_state(emu)
            text = log_text(emu)
        want_cam, want_nfc = mode != "nfc", mode != "camera"
        good = st["magic"] == 0x434E464D and (st["cam_init"] == 0 and st["nfc_init"] == 0) and (want_cam or want_nfc)
        print(f"RECORD f2 mode={mode} camInit=0x{st['cam_init']:08X} nfcInit=0x{st['nfc_init']:08X} count={st['count']} "
              f"nres={st['nres']} results={[hex(st[f'r{i}']) for i in range(min(st['nres'], 24))]}")
        print("RECORD f2 log: " + text.replace("\n", " | "))
        ok = ok and good
    print(f"gate_p16_a f2: {'PASS' if ok else 'FAIL'} (every init result 0 in camera, nfc, both)")
    return ok


def sequence(emu: Emulator) -> List[Tuple[int, int, int]]:
    """FRAMES guest frames, one at a time: (count, last_crc, waiting) after each."""
    rows = []
    for _ in range(FRAMES):
        emu.run_frame()
        st = read_state(emu)
        rows.append((st["count"], st["crc"], st["waiting"]))
    return rows


def f1_ctx(args: argparse.Namespace, out: Path, ctx: str) -> bool:
    """F1 for one context: save while waiting, then unbroken / same-process load / new-process load, FRAMES frames each."""
    wd = out / f"f1-{ctx}"
    shutil.rmtree(wd, ignore_errors=True)
    state = out / f"f1-{ctx}.state"
    control = f"mode=camera\ncam=0\nsize=ctr\nfmt=rgb565\nctx={ctx}\n"
    with Emulator(args.app, wd, sd_seed=seed(out, f"f1-{ctx}", control), elf=args.elf, core=args.core) as emu:
        warm = 0
        while warm < WARM_MAX:
            emu.run(10)
            warm += 10
            st = read_state(emu)
            if st["count"] >= 5 and st["waiting"] == 1:
                break
        st = read_state(emu)
        print(f"RECORD f1 ctx={ctx} warm={warm} count={st['count']} waiting={st['waiting']} crc={st['crc']:08X} "
              f"results={[hex(st[f'r{i}']) for i in range(min(st['nres'], 24))]} wait_rc=0x{st['wait_rc']:08X}")
        if st["waiting"] != 1 or st["count"] < 5:
            print(f"gate_p16_a f1 ctx={ctx}: FAIL (app not waiting for a capture)")
            return False
        save = emu.save_state(state)
        print(f"RECORD f1 ctx={ctx} saved: waiting={read_state(emu)['waiting']} k={save.k}")
        ref = sequence(emu)
        ref_log = log_text(emu)
        emu.load_state(state)
        same = sequence(emu)
        same_log = log_text(emu)
    with Emulator(args.app, wd, state=state, elf=args.elf, core=args.core) as emu2:
        new = sequence(emu2)
        new_log = log_text(emu2)
    shifted_ref = ref[1:] + [ref[-1]]
    good_same, good_new = same == ref and same_log == ref_log, new == ref and new_log == ref_log
    detects = shifted_ref != ref and (same == shifted_ref) is False
    print(f"RECORD f1 ctx={ctx} ref_count={ref[0][0]}..{ref[-1][0]} same_count={same[0][0]}..{same[-1][0]} "
          f"new_count={new[0][0]}..{new[-1][0]} ref_crc={ref[-1][1]:08X} same_crc={same[-1][1]:08X} new_crc={new[-1][1]:08X}")
    print(f"RECORD f1 ctx={ctx} log_lines ref={ref_log.count(chr(10))} same={same_log.count(chr(10))} new={new_log.count(chr(10))}")
    ok = good_same and good_new and detects
    print(f"gate_p16_a f1 ctx={ctx}: {'PASS' if ok else 'FAIL'} same_process={good_same} new_process={good_new} "
          f"one_frame_off_is_caught={detects}")
    return ok


def main() -> int:
    """Run the phase named on the command line."""
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=("f2", "f1"))
    ap.add_argument("--core", required=True)
    ap.add_argument("--app", required=True)
    ap.add_argument("--elf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ctx", default="a,b")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.phase == "f2":
        return 0 if f2(args, out) else 1
    results = [f1_ctx(args, out, ctx) for ctx in args.ctx.split(",")]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
