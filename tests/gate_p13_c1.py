#!/usr/bin/env python3
"""Phase 13 lane C1 gate: the HOME, gyro and stereo-touch checks of core lazpy.4 (patches 0016, 0017, 0019).

    python3 -I tests/gate_p13_c1.py --core <dylib> --host <libazhost.dylib> --app <testapp.3dsx> --out <dir> [--only NAME]

Names: home1, home2, home_off, gyro, touch. One line per check, ``C1 <name>: PASS|FAIL <numbers>``, last line
``C1: k/N PASS``; exit 0 only when all pass. The mic rate (patch 0018) is tests/p11_e2e.py check 10, run separately.

HOME needs two things the Python layer does not have yet (lane P): the HOME button bit (0x1000, host/input.c) and a touch
under stereo. This script lifts both client-side checks in its own process; the host library does the real validation.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Callable, Dict, List

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "tests"))

HOME_BIT = 0x1000
TILT = (500, -250, -750, 20000, -30000, 40000)            # accel mg x3, gyro mdps x3 (as tests/p11_e2e.py)
MOTION_ROW = re.compile(r"^motion f=(\d+) ax=(-?\d+) ay=(-?\d+) az=(-?\d+) gx=(-?\d+) gy=(-?\d+) gz=(-?\d+)$")


class Failed(Exception):
    """A check's expectation did not hold."""


def need(ok: bool, text: str) -> None:
    """Raise Failed(text) unless ok."""
    if not ok:
        raise Failed(text)


class Ctx:
    """Paths and a way to boot the test app on the dev core."""

    def __init__(self, core: Path, app: Path, out: Path) -> None:
        self.core, self.app, self.out = core, app, out

    def emulator(self, name: str, options: Dict[str, str], emu_motion: bool = False, **control: object):
        """An Emulator on the test app with a control file; ``options`` are core options."""
        import testapp_log
        from libazahar import Emulator
        seed = self.out / f"seed-{name}"
        shutil.rmtree(seed, ignore_errors=True)
        testapp_log.write_control(seed, **control)
        work = self.out / name
        shutil.rmtree(work, ignore_errors=True)
        return Emulator(self.app, work, sd_seed=seed, core=self.core, options=options, motion=emu_motion)


def lines(emu) -> List[str]:
    """The test app's complete log lines."""
    path = emu.sd / "testapp" / "log.txt"
    text = path.read_text(errors="replace") if path.is_file() else ""
    return text[: text.rfind("\n") + 1].splitlines()


def last_frame(emu) -> int:
    """The test app's last logged frame number."""
    frames = [int(m.group(1)) for line in lines(emu) for m in [re.match(r"f=(\d+)", line)] if m]
    return frames[-1] if frames else 0


def press(emu, mask: int = HOME_BIT, hold: int = 8, after: int = 60) -> int:
    """Hold ``mask`` for ``hold`` frames then run ``after`` more; returns the app frame of the first held frame."""
    first = last_frame(emu) + 1
    emu.run(hold + after, inputs=[(1, mask), (1 + hold, 0)])
    return first


def event_frames(emu, key: str) -> List[int]:
    """The frame numbers of log lines that start with ``key`` and end ``frame=N``."""
    out = []
    for line in lines(emu):
        match = re.match(rf"{key}\b.*\bframe=(\d+)", line)
        if match:
            out.append(int(match.group(1)))
    return out


def check_home1(ctx: Ctx) -> str:
    """home=1 (HOME refused by the app): each of two presses logs home_rejected within 3 frames; no suspend."""
    with ctx.emulator("home1", {"citra_lazpy_home": "on"}, home=1) as emu:
        emu.run(150)
        p1 = press(emu)
        p2 = press(emu)
        got = event_frames(emu, "home_rejected")
        need(len(got) == 2, f"home_rejected lines {got} (presses at {p1} and {p2})")
        for press_frame, seen in zip((p1, p2), got):
            need(0 <= seen - press_frame <= 3, f"press at {press_frame} logged at {seen}")
        need(not event_frames(emu, "suspend"), "a suspend line under home=1")
        return f"presses {p1},{p2} -> home_rejected {got}"


def check_home2(ctx: Ctx) -> str:
    """home=2 (HOME allowed, app hooks suspend/restore): two trips, each logged, the app keeps drawing."""
    with ctx.emulator("home2", {"citra_lazpy_home": "on"}, home=2) as emu:
        emu.run(150)
        p1 = press(emu)
        p2 = press(emu)
        before = last_frame(emu)
        emu.run(60)
        after = last_frame(emu)
        sus, res = event_frames(emu, "suspend"), event_frames(emu, "restore")
        need(len(sus) == 2 and len(res) == 2, f"suspend {sus} restore {res}")
        host_log = (emu.workdir / "host.log").read_text(errors="replace")
        need("Home Menu failed to launch" not in host_log,
             "the core tried to load the Home Menu (the round trip is back in PrepareToJumpToHomeMenu)")
        need(after - before >= 55, f"frame counter {before} -> {after} after the second trip: the app stopped drawing")
        return f"presses {p1},{p2} -> suspend {sus} restore {res}, frames {before} -> {after}"


def check_home_off(ctx: Ctx) -> str:
    """Option off (the default): the host refuses HOME with a plain error and the app logs nothing."""
    from libazahar.errors import LibAzaharError
    for hook in (1, 2):
        with ctx.emulator(f"homeoff{hook}", {}, home=hook) as emu:
            emu.run(150)
            try:
                emu.run(20, inputs=[(1, HOME_BIT)])
            except LibAzaharError as exc:
                text = str(exc)
            else:
                raise Failed(f"home={hook}: HOME was accepted with the option off")
            need("buttons" in text and "mask" in text, f"home={hook}: refusal text {text!r}")
            need(not event_frames(emu, "home_rejected") and not event_frames(emu, "suspend"), "the app saw HOME")
    return f"refused for home=1 and home=2: {text}"


def motion_rows(emu) -> List[List[int]]:
    """The steady motion rows (frame >= 20) as [gx, gy, gz]."""
    rows = []
    for line in lines(emu):
        match = MOTION_ROW.match(line)
        if match and int(match.group(1)) >= 20:
            rows.append([int(match.group(i)) for i in (5, 6, 7)])
    return rows


def check_gyro(ctx: Ctx) -> str:
    """exact_inputs=True with a held gyro: every steady row shows the same value (the frame-time stretch is gone)."""
    from libazahar import Motion
    with ctx.emulator("gyro", {}, emu_motion=True, motion=1) as emu:
        emu.run(300, inputs=[(1, Motion(*TILT))], exact_inputs=True)
        rows = motion_rows(emu)
    need(len(rows) >= 10, f"only {len(rows)} steady motion rows")
    distinct = {tuple(r) for r in rows}
    need(len(distinct) == 1, f"{len(distinct)} distinct gyro values in {len(rows)} rows: {sorted(distinct)[:4]}")
    gx, gy, gz = rows[-1]
    need(gx > 0 and gy > 0 and gz < 0, f"gyro signs {rows[-1]}")
    return f"{len(rows)} rows, one value (gx,gy,gz)=({gx},{gy},{gz})"


def check_touch(ctx: Ctx) -> str:
    """Under side-by-side-full stereo a touch at x=200 (right-eye copy with the current host mapping) reads 40, not 320 (the host's present mapping)."""
    from libazahar import Emulator, Touch
    Emulator._check_touch = lambda self, items: None            # the refusal is lane P's to lift
    results = []
    for x, y in ((200, 100), (250, 60)):
        import testapp_log
        seed = ctx.out / f"seed-touch{x}"
        shutil.rmtree(seed, ignore_errors=True)
        testapp_log.write_control(seed, stereo=1)
        work = ctx.out / f"touchrun{x}"
        shutil.rmtree(work, ignore_errors=True)
        with Emulator(ctx.app, work, sd_seed=seed, core=ctx.core, stereo=True) as emu:
            emu.run(80, inputs=[(1, Touch(x, y))])
            rows = [testapp_log.parse_line(line) for line in lines(emu)]
        frames = [r for r in rows if r and r.get("kind") == "frame" and r["td"] == 1]
        need(len(frames) >= 10, f"touch ({x},{y}): only {len(frames)} touched rows")
        seen = {(r["tx"], r["ty"]) for r in frames[10:]}
        results.append(((x, y), sorted(seen)))
    # x: the right-eye copy minus width / 2 (200 -> 40, 250 -> 140); y is the host's present 400x480 mapping doubled
    want = {(200, 100): [(40, 200)], (250, 60): [(140, 120)]}
    for point, seen in results:
        need(seen == want[point], f"touch {point}: guest read {seen}, want {want[point]}")
    return "; ".join(f"touch {p} -> {s}" for p, s in results)


CHECKS: Dict[str, Callable[[Ctx], str]] = {"home1": check_home1, "home2": check_home2, "home_off": check_home_off,
                                           "gyro": check_gyro, "touch": check_touch}


def main(argv: List[str]) -> int:
    """Run the checks; returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--app", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--only", action="append", choices=sorted(CHECKS))
    args = parser.parse_args(argv)
    for name in ("core", "host", "app"):
        if not Path(getattr(args, name)).is_file():
            print(f"missing --{name} {getattr(args, name)}", file=sys.stderr)
            return 2
    os.environ["LAZ_HOST"] = str(Path(args.host).resolve())
    from libazahar import _abi
    _abi.AZH_BUTTONS_MASK = 0x0000DFFF                      # the host library still validates against its own mask
    ctx = Ctx(Path(args.core).resolve(), Path(args.app).resolve(), Path(args.out).resolve())
    ctx.out.mkdir(parents=True, exist_ok=True)
    names = args.only or list(CHECKS)
    passed = 0
    for name in names:
        try:
            print(f"C1 {name}: PASS {CHECKS[name](ctx)}", flush=True)
            passed += 1
        except Exception as exc:  # noqa: BLE001 - one line per check, any failure is a FAIL
            print(f"C1 {name}: FAIL {type(exc).__name__}: {exc}", flush=True)
    print(f"C1: {passed}/{len(names)} PASS")
    return 0 if passed == len(names) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
