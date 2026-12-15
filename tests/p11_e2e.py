#!/usr/bin/env python3
"""Phase 11 end-to-end proof (docs/plans/phase-11.md section 6): eight checks on the test app, one line each.

Every check prints ``E2E <n> <name>: PASS|FAIL <numbers>``; the last line is ``E2E: <k>/8 PASS``; the exit code is 0
only when all eight pass (2 for a bad command line or a missing input). Output goes to ``--out`` (default
``runs/p11-e2e/<mac|pc|machine>/`` in the repo). Plain Python 3.10, pathlib only, so the PC can run it too.

The checks reuse what the live tests do (tests/python/test_p11_*_live.py, test_reset_live.py, test_live_recipe_live.py,
test_p11_golden.py, tests/data/p11-golden.json); nothing here is new emulator logic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "tests"))

CHEAT_WORD = 0x0BADF00D          # the cheat's new value for g_cheat_word (the app's own start value is 0x1A2B3C4D)
APP_WORD = 0x1A2B3C4D
KEYBOARD_TEXT = "LAZPY"
TILT = (500, -250, -750, 20000, -30000, 40000)       # accel mg x3, gyro mdps x3 (as test_p11_motion_live)
TILT_ACCEL = (256, -128, -384)                       # accel * 512 / 1000
GOLDEN = REPO / "tests" / "data" / "p11-golden.json"
GOLDEN_INPUTS = [(40, "A"), (90, ""), (150, "X|L"), (200, "")]      # as test_p11_golden
GOLDEN_FRAMES = 600
GOLDEN_SHOTS = (300, 600)
TIME_FIELDS = re.compile(r"\b(?:t|addr_global|addr_heap|size)=\S+")
START_RE = re.compile(r"^start addr_global=0x([0-9a-f]+) addr_heap=0x([0-9a-f]+)", re.M)
MOTION_ROW = re.compile(r"^motion f=(\d+) ax=(-?\d+) ay=(-?\d+) az=(-?\d+) gx=(-?\d+) gy=(-?\d+) gz=(-?\d+)$")


class CheckFailed(Exception):
    """A check's expectation did not hold; the message is the numbers printed after FAIL."""


def need(condition: bool, message: str) -> None:
    """Raise CheckFailed(message) unless ``condition``."""
    if not condition:
        raise CheckFailed(message)


def sha(path: Path) -> str:
    """sha256 hex of a file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def log_lines(emu) -> List[str]:
    """The test app's log lines (complete lines only) in the emulator's SD folder."""
    path = emu.sd / "testapp" / "log.txt"
    text = path.read_text(errors="replace") if path.is_file() else ""
    return text[: text.rfind("\n") + 1].splitlines()


def guest_lines(emu) -> List[str]:
    """The log lines without the ``s=`` tick and ``t=`` clock fields (they differ between boots)."""
    return [" ".join(re.sub(r"\b[st]=\S+", "", line).split()) for line in log_lines(emu) if line.strip()]


class Context:
    """The inputs every check shares: paths, the emulator constructor arguments and the shared workdir."""

    def __init__(self, app: Path, core: Path, out: Path) -> None:
        from libazahar import elf as _elf
        self.app, self.core, self.out = app, core, out
        self.elf = app.with_suffix(".elf")
        self.symbols = _elf.symbols(self.elf) if self.elf.is_file() else {}
        self.work = out / "work"
        self.emu = None                 # the shared emulator of checks 2 to 5
        self.word_addr = 0
        self.record_addrs: Tuple[int, int] = (0, 0)

    def emulator(self, workdir: Path, seed: Optional[Path] = None, **kwargs):
        """An Emulator on the test app and our core."""
        from libazahar import Emulator
        return Emulator(self.app, workdir, sd_seed=seed, core=self.core,
                        elf=self.elf if self.elf.is_file() else None, **kwargs)

    def seed(self, name: str, **control: object) -> Path:
        """A fresh SD seed folder under out/ holding the test app's control file."""
        import testapp_log
        folder = self.out / f"seed-{name}"
        shutil.rmtree(folder, ignore_errors=True)
        testapp_log.write_control(folder, **control)
        return folder


# ---- the eight checks: each returns the numbers to print after PASS ----
def check_title(ctx: Context) -> str:
    """1. title_info on the test app."""
    from libazahar import title_info
    info = title_info(ctx.app)
    need(info.short_title == "lazpy test app", f"short_title {info.short_title!r}")
    return f"short_title={info.short_title!r}"


def check_cheat_and_keyboard(ctx: Context) -> str:
    """2. Boot with cheats and keyboard_text; g_cheat_word and the kbd text are in the log."""
    need("g_cheat_word" in ctx.symbols, "the test app's ELF has no g_cheat_word (an old test app?)")
    ctx.word_addr = ctx.symbols["g_cheat_word"].addr
    emu = ctx.emulator(ctx.work, ctx.seed("main", cheatword=1, kbd=1), cheats=[f"0{ctx.word_addr:07X} {CHEAT_WORD:08X}"],
                       keyboard_text=KEYBOARD_TEXT)
    ctx.emu = emu
    for _ in range(20):                                      # the start line, then the hooks (up to 600 frames)
        emu.run(30)
        text = "\n".join(log_lines(emu))
        if START_RE.search(text) and "kbd " in text and "cheat f=" in text:
            break
    lines = log_lines(emu)
    match = START_RE.search("\n".join(lines))
    need(match is not None, "no start line in the app's log")
    ctx.record_addrs = (int(match.group(1), 16), int(match.group(2), 16))
    cheats = [row for row in lines if row.startswith("cheat ")]
    kbd = [row for row in lines if row.startswith("kbd ")]
    need(bool(cheats) and cheats[-1].endswith(f"word={CHEAT_WORD:08x}"), f"cheat rows {cheats[-2:]}")
    need(len(kbd) == 1 and kbd[0].endswith(f"text={KEYBOARD_TEXT}"), f"kbd rows {kbd}")
    return f"{cheats[-1]} | {kbd[0]}"


def check_memory(ctx: Context) -> str:
    """3. domains(), search for the cheated word (the ELF symbol among at most 4 hits), frame counter narrowed twice."""
    emu = ctx.emu
    domains = emu.memory.domains()
    names = {d.name.split(".")[0] for d in domains}
    need({"heap", "vram", "stack"} <= names, f"domains {sorted(names)}")
    found = emu.memory.search(CHEAT_WORD)
    # The symbol must be a hit. The phase 12 test app (L0) leaves one more copy of the word in its heap (0x8007ab0 on
    # Mac and PC, 2026-12-15), so a few extra hits are allowed; a missing symbol or a flood still fails.
    hits = list(found)
    need(ctx.word_addr in hits and len(hits) <= 4,
         f"search {CHEAT_WORD:#x} gave {[hex(a) for a in hits]}, symbol {ctx.word_addr:#x}")
    glob, heap = ctx.record_addrs
    frame0 = emu.memory.u32(glob + 4)
    counter = emu.memory.search(frame0)
    emu.run(15)
    counter.narrow("equal", emu.memory.u32(glob + 4))
    emu.run(15)
    counter.narrow("equal", emu.memory.u32(glob + 4))
    # The phase 11 test app's hook bookkeeping adds frame-tracking words (as test_p11_mem_live): both record addresses
    # must be present and the set small, so "exactly the two known addresses" of the plan is "at least those two, 8 at most".
    need({glob + 4, heap + 4} <= set(counter) and len(counter) <= 8, f"frame counter hits {[hex(a) for a in counter]}")
    return (f"domains={len(domains)} word@{ctx.word_addr:#x} counter_hits={len(counter)} "
            f"records={glob + 4:#x},{heap + 4:#x}")


def check_raw_state(ctx: Context) -> str:
    """4. save_raw_state, 60 frames, shot A; load_raw_state, 60 frames, shot B; A equals B."""
    emu = ctx.emu
    raw = emu.save_raw_state()
    first = emu.run(60, shots=[60]).shots[60]
    top_a, bottom_a = sha(first.top), sha(first.bottom)
    emu.load_raw_state(raw)
    second = emu.run(60, shots=[60]).shots[60]
    top_b, bottom_b = sha(second.top), sha(second.bottom)
    need(top_a == top_b and bottom_a == bottom_b, f"A {top_a[:12]}/{bottom_a[:12]} B {top_b[:12]}/{bottom_b[:12]}")
    return f"raw={len(raw)} bytes top={top_a[:12]} bottom={bottom_a[:12]}"


def check_reset(ctx: Context) -> str:
    """5. reset, 120 frames, the guest log equals a fresh boot's (same options)."""
    from libazahar.errors import HostError
    fresh_emu = ctx.emulator(ctx.out / "fresh", ctx.seed("fresh", cheatword=1, kbd=1),
                             cheats=[f"0{ctx.word_addr:07X} {CHEAT_WORD:08X}"], keyboard_text=KEYBOARD_TEXT)
    with fresh_emu:
        fresh_emu.run(120)
        fresh = guest_lines(fresh_emu)
    need(len(fresh) > 10, f"fresh boot logged {len(fresh)} lines")
    emu = ctx.emu
    emu.reset()
    try:
        emu.shot(ctx.out / "after-reset")
    except HostError as error:
        need("no frame has been delivered yet" in str(error), f"shot after reset: {error}")
    else:
        raise CheckFailed("a shot right after reset was not refused")
    emu.run(120)
    after = guest_lines(emu)
    need(len(after) >= len(fresh) and after[-len(fresh):] == fresh,
         f"log after reset ({len(after)} lines) differs from a fresh boot ({len(fresh)} lines)")
    return f"{len(fresh)} lines equal a fresh boot"


def check_motion(ctx: Context) -> str:
    """6. motion=True with a held tilt: accel exact, gyro by sign and non-zero only (the core scales it by frame time)."""
    from libazahar import Motion
    emu = ctx.emulator(ctx.out / "motion", ctx.seed("motion", motion=1), motion=True)
    with emu:
        emu.run(70, inputs=[(1, Motion(*TILT))])
        rows = []
        for line in log_lines(emu):
            match = MOTION_ROW.match(line)
            if match:
                rows.append(dict(zip(("f", "ax", "ay", "az", "gx", "gy", "gz"), map(int, match.groups()))))
    steady = [row for row in rows if row["f"] >= 20]
    need(len(steady) >= 4, f"only {len(steady)} steady motion rows")
    accel = {(row["ax"], row["ay"], row["az"]) for row in steady}
    need(accel == {TILT_ACCEL}, f"accel {sorted(accel)} want {TILT_ACCEL}")
    # input gyro (20, -30, 40) dps: the app's gx follows x (+), gy follows z (+), gz follows y (-)
    need(all(row["gx"] > 0 and row["gy"] > 0 and row["gz"] < 0 for row in steady), f"gyro signs {steady[-1]}")
    last = steady[-1]
    return f"accel={TILT_ACCEL} exact, gyro=({last['gx']},{last['gy']},{last['gz']}) signs ok (band not gated)"


class Live:
    """The live CLI as subprocesses under a private LAZ_LIVE_DIR (as tests/python/test_live_session_live.py)."""

    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx
        self.root = ctx.out / "live"
        self.env = dict(os.environ, LAZ_LIVE_DIR=str(self.root), LAZ_CORE=str(ctx.core))
        for name in ("LAZ_LIVE_TESTING", "LAZ_LIVE_HOLDER_SNIPPET"):
            self.env.pop(name, None)
        self.main = ("import sys;sys.path.insert(0,%r);from libazahar._cli import main;sys.exit(main(sys.argv[1:]))"
                     % str(REPO / "python"))

    def argv(self, *args: object) -> List[str]:
        """The command line of one ``python -m libazahar`` call."""
        return [sys.executable, "-I", "-c", self.main, *map(str, args)]

    def run(self, *args: object, timeout: int = 600) -> Tuple[int, dict]:
        """(exit code, JSON) of one CLI call; raises CheckFailed when stdout is not JSON."""
        done = subprocess.run(self.argv(*args), capture_output=True, text=True, timeout=timeout, env=self.env)
        try:
            return done.returncode, json.loads(done.stdout)
        except ValueError:
            raise CheckFailed(f"not JSON (exit {done.returncode}): {done.stdout[-300:]} {done.stderr[-600:]}") from None

    def do(self, name: str, steps: str) -> dict:
        """``live do`` with the steps (base64 on the command line, as the live tests do)."""
        import base64
        code, reply = self.run("live", "do", name, "--b64", base64.b64encode(steps.encode()).decode(), "--embed", "none")
        need(code == 0, f"live do {steps!r}: {reply}")
        return reply

    def replay(self, name: str, segment: int) -> dict:
        """``live recipe`` for a segment, its command run here; returns the recipe reply and the run's JSON."""
        code, reply = self.run("live", "recipe", name, "--segment", segment)
        need(code == 0, f"live recipe segment {segment}: {reply}")
        argv = [sys.executable, "-I", "-c", self.main, *reply["command"][3:],
                "--workdir", str(self.ctx.out / f"replay-{segment}"), "--json"]
        done = subprocess.run(argv, capture_output=True, text=True, timeout=900, env=self.env)
        need(done.returncode == 0, f"replay segment {segment} exit {done.returncode}: {done.stderr[-600:]}")
        return {"reply": reply, "run": json.loads(done.stdout)}


def same_shot(live_shot: dict, replay: dict, label: str) -> str:
    """Both sides of a live shot equal the replay's shot byte for byte; returns the hashes for the line."""
    shot = replay["run"]["result"]["shots"][str(replay["reply"]["frames"])]
    parts = []
    for side in ("top", "bottom"):
        live_hash, run_hash = sha(live_shot[side]), sha(shot[side])
        need(live_hash == run_hash, f"{label} {side}: live {live_hash[:12]} replay {run_hash[:12]}")
        parts.append(live_hash[:10])
    return "/".join(parts)


def check_live(ctx: Context) -> str:
    """7. A live session does the same in verbs (search, narrow, reset); live recipe replays to the same hashes."""
    live = Live(ctx)
    shutil.rmtree(live.root, ignore_errors=True)
    name = "e2e"
    started = False
    try:
        code, ready = live.run("live", "start", name, ctx.app, "--sd-seed", ctx.seed("live", marker=1),
                               "--log", "testapp/log.txt")
        started = True
        need(code == 0, f"live start: {ready}")
        live.do(name, "wait 40")
        code, listed = live.run("live", "domains", name)
        need(code == 0 and any(d["base"] <= ctx.word_addr < d["base"] + d["size"] for d in listed["domains"]),
             f"live domains: {listed}")
        code, found = live.run("live", "search", name, hex(APP_WORD), "--width", "4")
        need(code == 0 and ctx.word_addr in found["addresses"], f"live search: {found}")
        code, kept = live.run("live", "search", name, "--narrow", "equal", hex(APP_WORD))
        need(code == 0 and ctx.word_addr in kept["addresses"], f"live narrow: {kept}")
        before = live.do(name, "press A 6; wait 20")
        code, reset = live.run("live", "reset", name, "--embed", "none")
        need(code == 0 and reset["segment"] == 2, f"live reset: {reset}")
        code, refused = live.run("live", "shot", name)             # before a frame: refused, the session lives
        need(code == 2, f"live shot after reset exit {code}: {refused}")
        after = live.do(name, "wait 3; press B 6; wait 20")
        one, two = live.replay(name, 1), live.replay(name, 2)
        hashes_one = same_shot(before["shots"][-1], one, "segment 1")
        hashes_two = same_shot(after["shots"][-1], two, "segment 2")
    finally:
        if started:
            live.run("live", "stop", name)
    return f"search ok, reset segment 2, recipe replays equal seg1={hashes_one} seg2={hashes_two}"


def check_golden(ctx: Context) -> str:
    """8. A default run in the same workdir afterwards matches the golden digests (tests/data/p11-golden.json)."""
    from libazahar import Buttons
    ctx.emu.close()
    inputs = []
    for frame, spec in GOLDEN_INPUTS:
        buttons = Buttons(0)
        for part in filter(None, spec.split("|")):
            buttons |= getattr(Buttons, part)
        inputs.append((frame, buttons))
    emu = ctx.emulator(ctx.work, None, fresh_sd=True, options={"citra_init_ticks_override": "0"})   # cheats/keyboard off
    with emu:
        result = emu.run(GOLDEN_FRAMES, inputs=inputs, shots=list(GOLDEN_SHOTS))
        text = (emu.sd / "testapp" / "log.txt").read_text(errors="replace")
        lines = [" ".join(TIME_FIELDS.sub("", line).split()) for line in text[: text.rfind("\n") + 1].splitlines() if line.strip()]
        pngs = {}
        for frame in GOLDEN_SHOTS:
            pngs[f"{frame}-top"] = sha(result.shots[frame].top)
            pngs[f"{frame}-bottom"] = sha(result.shots[frame].bottom)
    want = json.loads(GOLDEN.read_text())
    need(pngs == want["png_sha256"], f"png digests differ: {pngs}")
    need(lines == want["log"], f"log differs: {len(lines)} lines vs {len(want['log'])}")
    return f"{len(lines)} log lines and {len(pngs)} png digests equal the golden"


CHECKS: List[Tuple[str, Callable[[Context], str]]] = [
    ("title_info", check_title),
    ("cheats+keyboard", check_cheat_and_keyboard),
    ("domains+search", check_memory),
    ("raw state", check_raw_state),
    ("reset", check_reset),
    ("motion", check_motion),
    ("live+recipe", check_live),
    ("default run golden", check_golden),
]


def default_out() -> Path:
    """runs/p11-e2e/<machine>/ in the repo."""
    machine = {"darwin": "mac", "win32": "pc"}.get(sys.platform, sys.platform)
    return REPO / "runs" / "p11-e2e" / machine


def parse_args(argv: Optional[List[str]]) -> argparse.Namespace:
    """The command line: --out, --core, --host, --app."""
    parser = argparse.ArgumentParser(prog="p11_e2e.py", description="Phase 11 end-to-end proof: eight checks on the test app.")
    parser.add_argument("--out", type=Path, default=None, help="output folder (default runs/p11-e2e/<machine>/ in the repo)")
    parser.add_argument("--core", type=Path, default=None, help="our core (default: LAZ_CORE, else the repo's lazpy core)")
    parser.add_argument("--host", type=Path, default=None, help="the host library (default: LAZ_HOST, else build/libazhost)")
    parser.add_argument("--app", type=Path, default=None, help="the test app .3dsx (default: LAZ_TESTAPP, else build/testapp.3dsx)")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """Run the eight checks; 0 when all pass, 1 when any fails, 2 for a bad command line or a missing input."""
    args = parse_args(argv)
    app = args.app or Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    if args.host:
        os.environ["LAZ_HOST"] = str(args.host)
    if args.core:
        os.environ["LAZ_CORE"] = str(args.core)
    from libazahar import _paths
    core = _paths.core_path()
    host = Path(os.environ.get("LAZ_HOST") or _paths.repo_root() / "build" / f"libazhost{_paths.SUFFIX}")
    for label, option, path in (("app", "app", app), ("core", "core", core), ("host library", "host", host)):
        if not Path(path).is_file():
            print(f"p11_e2e: {label} not found: {path} (pass --{option} or build it)", file=sys.stderr)
            return 2
    out = (args.out or default_out()).resolve()
    out.mkdir(parents=True, exist_ok=True)
    ctx = Context(Path(app).resolve(), core, out)
    passed = 0
    try:
        for number, (name, check) in enumerate(CHECKS, start=1):
            try:
                numbers = check(ctx)
                verdict = "PASS"
                passed += 1
            except Exception as error:      # a check's failure must not stop the next ones; the line carries the error
                verdict, numbers = "FAIL", f"{type(error).__name__}: {error}"
            print(f"E2E {number} {name}: {verdict} {numbers}", flush=True)
    finally:
        if ctx.emu is not None:
            ctx.emu.close()
    print(f"E2E: {passed}/{len(CHECKS)} PASS", flush=True)
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
